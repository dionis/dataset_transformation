from fastapi import FastAPI, UploadFile, File
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pandas as pd
import os
from datetime import datetime
import logging
import urllib.parse
import sys

from models.tables import Base, DimStation, DimSensor, FactReading
from .config import SQLSERVER_CONN_STR
from .populate_dims import poblar_dim_zone_y_sensor

app = FastAPI()

# URL-encode the connection string to prevent SQLAlchemy from misparsing semicolons/spaces
encoded_conn_str = urllib.parse.quote_plus(SQLSERVER_CONN_STR)
engine = create_engine(f'mssql+pyodbc:///?odbc_connect={encoded_conn_str}', fast_executemany=True)
SessionLocal = sessionmaker(bind=engine)

@app.on_event("startup")
def startup():
    # create_all will not fail if schemas/tables already exist
    Base.metadata.create_all(bind=engine)

def process_and_insert_dataframe(session, df: pd.DataFrame) -> int:
    """
    Procesa un DataFrame de telemetría y lo inserta en Fact.Readings en formato largo/estrecho
    utilizando bulk insert optimizado para Clustered Columnstore.
    """
    # 1. Poblar y actualizar dimensiones (estaciones y sensores)
    sensor_cache = poblar_dim_zone_y_sensor(session, df)
    
    # 2. Transformar formato ancho a formato largo para Fact.Readings
    readings = []
    
    # Asegurar conversión de timestamp_utc a datetime
    df['timestamp_utc_parsed'] = pd.to_datetime(df['timestamp_utc'])
    
    for row in df.itertuples(index=False):
        csv_sensor_id = str(row.sensor_id)
        timestamp_val = row.timestamp_utc_parsed
        
        # Métrica de Presión
        pressure_val = getattr(row, 'pressure_bar', None)
        if pd.notna(pressure_val):
            sensor_tag = f"PT-{csv_sensor_id}"
            sensor_id = sensor_cache.get(sensor_tag)
            if sensor_id:
                # Convertir bar a kPa: bar * 100
                readings.append({
                    'sensor_id': sensor_id,
                    'timestamp_utc': timestamp_val,
                    'value': float(pressure_val * 100.0),
                    'quality_flag': 0
                })
        
        # Métrica de Caudal
        flow_val = getattr(row, 'flow_lps', None)
        if pd.notna(flow_val):
            sensor_tag = f"FT-{csv_sensor_id}"
            sensor_id = sensor_cache.get(sensor_tag)
            if sensor_id:
                # Convertir lps a m3/s: lps * 0.001
                readings.append({
                    'sensor_id': sensor_id,
                    'timestamp_utc': timestamp_val,
                    'value': float(flow_val * 0.001),
                    'quality_flag': 0
                })
                
        # Métrica de Temperatura
        temp_val = getattr(row, 'temperature_c', None)
        if pd.notna(temp_val):
            sensor_tag = f"TT-{csv_sensor_id}"
            sensor_id = sensor_cache.get(sensor_tag)
            if sensor_id:
                readings.append({
                    'sensor_id': sensor_id,
                    'timestamp_utc': timestamp_val,
                    'value': float(temp_val),
                    'quality_flag': 0
                })
                
    # 3. Inserción masiva ultra-rápida (Bulk insert) usando SQLAlchemy Core insert
    if readings:
        session.execute(FactReading.__table__.insert(), readings)
        session.commit()
        
    return len(readings)

@app.post("/upload-csv/")
def upload_csv(file: UploadFile = File(...)):
    df = pd.read_csv(file.file, comment='#')
    session = SessionLocal()
    try:
        total_facts = process_and_insert_dataframe(session, df)
        session.close()
        return {"status": "ok", "rows_csv": len(df), "facts_inserted": total_facts}
    except Exception as e:
        session.rollback()
        session.close()
        return {"status": "error", "error": str(e)}

@app.post("/bulk-index/")
def bulk_index():
    # Configurar logger
    root_logger = logging.getLogger()
    if not root_logger.hasHandlers():
        logging.basicConfig(stream=sys.stderr, level=logging.INFO)
    logger = logging.getLogger("bulk-index")
    
    try:
        session = SessionLocal()
        csv_dir = os.path.join(os.path.dirname(__file__), '../csv_batches')
        files = [f for f in os.listdir(csv_dir) if f.endswith('.csv')]
        
        total_facts_inserted = 0
        processed_files = 0
        logger.info(f"Iniciando indexación masiva en {csv_dir} ({len(files)} archivos)")
        
        for fname in files:
            file_path = os.path.join(csv_dir, fname)
            logger.info(f"Procesando archivo: {fname}")
            
            df = pd.read_csv(file_path, comment='#')
            logger.info(f"  Leídas {len(df)} filas del CSV.")
            
            facts_in_file = process_and_insert_dataframe(session, df)
            logger.info(f"  --> Insertados {facts_in_file} hechos (readings) para el archivo {fname}")
            
            total_facts_inserted += facts_in_file
            processed_files += 1
            
        session.close()
        logger.info(f"Indexación masiva completada. Archivos procesados: {processed_files}, Total de hechos insertados: {total_facts_inserted}")
        return {"status": "ok", "files_processed": processed_files, "total_facts_inserted": total_facts_inserted}
    except Exception as exc:
        import traceback
        tb = traceback.format_exc()
        logger.error(f"Error global en bulk-index: {exc}\n{tb}")
        return {"status": "error", "error": str(exc), "traceback": tb}

@app.post("/test-insert/")
def test_insert():
    session = SessionLocal()
    logger = logging.getLogger("test-insert")
    try:
        # Asegurarse de que exista el catálogo básico de métricas y dimensiones de prueba
        test_df = pd.DataFrame([{
            'zone_id': 999,
            'zone_name': 'Zona Test',
            'sensor_id': 'S_TEST',
            'timestamp_utc': datetime.utcnow().isoformat(),
            'pressure_bar': 1.23,
            'flow_lps': 45.6,
            'temperature_c': 22.5
        }])
        
        # Poblar dimensiones
        sensor_cache = poblar_dim_zone_y_sensor(session, test_df)
        
        # Buscar el ID del sensor de presión de prueba creado
        sensor_id = sensor_cache.get("PT-S_TEST")
        if not sensor_id:
            raise Exception("No se pudo crear o encontrar el sensor de prueba PT-S_TEST en Dim.Sensors")
            
        # Insertar lectura de prueba en Fact.Readings
        reading = FactReading(
            sensor_id=sensor_id,
            timestamp_utc=datetime.utcnow(),
            value=123.0, # 1.23 bar * 100
            quality_flag=0
        )
        session.add(reading)
        session.commit()
        
        # Obtener total de registros en Fact.Readings
        count = session.query(FactReading).count()
        session.close()
        logger.info(f"Inserción de prueba exitosa. Total de registros: {count}")
        return {"status": "ok", "inserted": True, "total_rows": count}
    except Exception as e:
        session.rollback()
        logger.error(f"Error al insertar en prueba: {e}")
        session.close()
        return {"status": "error", "error": str(e)}
