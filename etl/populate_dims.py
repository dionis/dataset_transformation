import pandas as pd
from sqlalchemy.orm import Session
from models.tables import DimStation, DimSensor, DimMetricCatalog
from datetime import datetime

def poblar_dim_zone_y_sensor(session: Session, df: pd.DataFrame):
    # Cargar catálogos de métricas existentes para verificar
    existing_metrics = {m.metric_type for m in session.query(DimMetricCatalog).all()}
    
    # Si por alguna razón el catálogo de métricas está vacío, insertamos los básicos
    basics = [
        ('pressure', 'Line Pressure', 'kPa', 150.0, 80.0, 420.0, 550.0),
        ('flow_rate', 'Volumetric Flow Rate', 'm3/s', None, None, None, None),
        ('motor_temp', 'Motor Winding Temperature', 'C', 5.0, 0.0, 75.0, 90.0)
    ]
    for metric_type, display_name, unit, w_low, c_low, w_high, c_high in basics:
        if metric_type not in existing_metrics:
            m = DimMetricCatalog(
                metric_type=metric_type,
                display_name=display_name,
                unit=unit,
                default_warning_low=w_low,
                default_critical_low=c_low,
                default_warning_high=w_high,
                default_critical_high=c_high,
                typical_sample_interval_sec=60,
                is_active=True
            )
            session.add(m)
    session.flush()

    # 1. Poblar Estaciones basadas en Zonas
    station_cache = {st.station_id: st for st in session.query(DimStation).all()}
    
    # Obtener combinaciones únicas de zone_id y zone_name en el DataFrame
    unique_zones = df[['zone_id', 'zone_name']].dropna().drop_duplicates()
    
    for _, row in unique_zones.iterrows():
        zone_id = int(row['zone_id'])
        zone_name = str(row['zone_name'])
        station_id = f"PS-ZONE-{zone_id}"
        
        if station_id not in station_cache:
            station = DimStation(
                station_id=station_id,
                station_name=f"Estación de Bombeo - {zone_name}",
                address=f"Miami-Dade County, {zone_name}",
                latitude=25.7731,
                longitude=-80.2298,
                basin_id="BASIN-GENERIC",
                commissioned_date=datetime.strptime("2000-01-01", "%Y-%m-%d").date(),
                epa_priority_zone=3,
                n_pumps=2,
                has_backup_pump=True,
                has_emergency_power=True,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            session.add(station)
            session.flush()
            station_cache[station_id] = station

    # 2. Poblar Sensores físicos basados en sensor_id de CSV
    sensor_cache = {s.sensor_tag: s.sensor_id for s in session.query(DimSensor).all()}
    
    # Obtener combinaciones únicas de sensor_id y zone_id en el DataFrame
    unique_sensors = df[['sensor_id', 'zone_id']].dropna().drop_duplicates()
    
    for _, row in unique_sensors.iterrows():
        csv_sensor_id = str(row['sensor_id'])
        zone_id = int(row['zone_id'])
        station_id = f"PS-ZONE-{zone_id}"
        
        # Mapeamos los 3 sensores físicos para este nodo del CSV:
        # PT (Presión), FT (Caudal), TT (Temperatura)
        sensor_configs = [
            (f"PT-{csv_sensor_id}", 'pressure', 'kPa', 300.0, 150.0, 80.0, 420.0, 550.0),
            (f"FT-{csv_sensor_id}", 'flow_rate', 'm3/s', 0.08, 0.016, 0.005, 0.12, 0.15),
            (f"TT-{csv_sensor_id}", 'motor_temp', 'C', 20.0, 5.0, 0.0, 75.0, 90.0)
        ]
        
        for tag, m_type, unit, nom, w_low, c_low, w_high, c_high in sensor_configs:
            if tag not in sensor_cache:
                sensor = DimSensor(
                    sensor_tag=tag,
                    station_id=station_id,
                    asset_id=None,
                    metric_type=m_type,
                    unit=unit,
                    location_description=f"Sensor de {m_type} en {tag}",
                    nominal_value=nom,
                    warning_low=w_low,
                    critical_low=c_low,
                    warning_high=w_high,
                    critical_high=c_high,
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                session.add(sensor)
                session.flush()
                sensor_cache[tag] = sensor.sensor_id
                
    session.commit()
    return sensor_cache
