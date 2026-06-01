from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class DimZone(Base):
    __tablename__ = 'dim_zone'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)

class DimSensor(Base):
    __tablename__ = 'dim_sensor'
    id = Column(Integer, primary_key=True)
    serial = Column(String(100), nullable=False)
    zone_id = Column(Integer, ForeignKey('dim_zone.id'))

class FactTelemetry(Base):
    __tablename__ = 'fact_telemetry'
    id = Column(Integer, primary_key=True)
    timestamp_utc = Column(DateTime, nullable=False)
    sensor_id = Column(Integer, ForeignKey('dim_sensor.id'))
    pressure_bar = Column(Float)
    flow_lps = Column(Float)
    temperature_c = Column(Float)
    synthetic = Column(Integer)
