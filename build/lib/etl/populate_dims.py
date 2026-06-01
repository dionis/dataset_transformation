import pandas as pd
from sqlalchemy.orm import Session
from models.tables import DimZone, DimSensor

def poblar_dim_zone_y_sensor(session: Session, df: pd.DataFrame):
    # Ejemplo: Asume que el CSV tiene columnas 'zone_name' y 'sensor_serial'
    zone_cache = {}
    sensor_cache = {}
    for _, row in df.iterrows():
        zone_name = row.get('zone_name', 'Zona Default')
        sensor_serial = row.get('sensor_serial', 'S/N')
        # Zona
        if zone_name not in zone_cache:
            zone = session.query(DimZone).filter_by(name=zone_name).first()
            if not zone:
                zone = DimZone(name=zone_name)
                session.add(zone)
                session.flush()  # Para obtener el id
            zone_cache[zone_name] = zone.id
        # Sensor
        if sensor_serial not in sensor_cache:
            sensor = session.query(DimSensor).filter_by(serial=sensor_serial).first()
            if not sensor:
                sensor = DimSensor(serial=sensor_serial, zone_id=zone_cache[zone_name])
                session.add(sensor)
                session.flush()
            sensor_cache[sensor_serial] = sensor.id
    session.commit()
    return zone_cache, sensor_cache
