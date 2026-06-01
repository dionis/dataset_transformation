from fastapi import FastAPI, UploadFile, File
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
import pandas as pd
import os

from models.tables import Base, DimZone, DimSensor, FactTelemetry
from .config import SQLSERVER_CONN_STR
from .populate_dims import poblar_dim_zone_y_sensor

app = FastAPI()
engine = create_engine(f'mssql+pyodbc:///?odbc_connect={SQLSERVER_CONN_STR}', fast_executemany=True)
SessionLocal = sessionmaker(bind=engine)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

@app.post("/upload-csv/")
def upload_csv(file: UploadFile = File(...)):
    df = pd.read_csv(file.file)
    session = SessionLocal()
    # Poblar dim_zone y dim_sensor desde el CSV
    zone_cache, sensor_cache = poblar_dim_zone_y_sensor(session, df)
    # Insertar en fact_telemetry usando el sensor_id correcto
    for _, row in df.iterrows():
        sensor_serial = row.get('sensor_serial', 'S/N')
        telemetry = FactTelemetry(
            timestamp_utc=row['timestamp_utc'],
            sensor_id=sensor_cache.get(sensor_serial, 1),
            pressure_bar=row.get('pressure_bar'),
            flow_lps=row.get('flow_lps'),
            temperature_c=row.get('temperature_c'),
            synthetic=row.get('synthetic', 0)
        )
        session.add(telemetry)
    session.commit()
    session.close()
    return {"status": "ok", "rows": len(df)}

@app.post("/bulk-index/")
def bulk_index():
    session = SessionLocal()
    csv_dir = os.path.join(os.path.dirname(__file__), '../csv_batches')
    files = [f for f in os.listdir(csv_dir) if f.endswith('.csv')]
    total = 0
    for fname in files:
        df = pd.read_csv(os.path.join(csv_dir, fname))
        zone_cache, sensor_cache = poblar_dim_zone_y_sensor(session, df)
        for _, row in df.iterrows():
            sensor_serial = row.get('sensor_serial', 'S/N')
            telemetry = FactTelemetry(
                timestamp_utc=row['timestamp_utc'],
                sensor_id=sensor_cache.get(sensor_serial, 1),
                pressure_bar=row.get('pressure_bar'),
                flow_lps=row.get('flow_lps'),
                temperature_c=row.get('temperature_c'),
                synthetic=row.get('synthetic', 0)
            )
            session.add(telemetry)
            total += 1
    session.commit()
    session.close()
    return {"status": "ok", "total_rows": total}
