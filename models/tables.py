from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, BigInteger, Date, Numeric
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class DimStation(Base):
    __tablename__ = 'Stations'
    __table_args__ = {'schema': 'Dim'}
    station_id = Column(String(20), primary_key=True)
    station_name = Column(String(200), nullable=False)
    address = Column(String(300), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    basin_id = Column(String(20), nullable=True)
    commissioned_date = Column(Date, nullable=True)
    epa_priority_zone = Column(Integer, nullable=False, default=3)
    n_pumps = Column(Integer, nullable=False, default=1)
    has_backup_pump = Column(Boolean, nullable=False, default=False)
    has_emergency_power = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

class DimMetricCatalog(Base):
    __tablename__ = 'MetricCatalog'
    __table_args__ = {'schema': 'Dim'}
    metric_type = Column(String(50), primary_key=True)
    display_name = Column(String(100), nullable=False)
    unit = Column(String(20), nullable=False)
    description = Column(String(300), nullable=True)
    default_warning_low = Column(Float, nullable=True)
    default_critical_low = Column(Float, nullable=True)
    default_warning_high = Column(Float, nullable=True)
    default_critical_high = Column(Float, nullable=True)
    typical_sample_interval_sec = Column(Integer, nullable=False, default=60)
    is_active = Column(Boolean, nullable=False, default=True)

class DimPumpAsset(Base):
    __tablename__ = 'PumpAssets'
    __table_args__ = {'schema': 'Dim'}
    asset_id = Column(Integer, primary_key=True, autoincrement=True)
    station_id = Column(String(20), ForeignKey('Dim.Stations.station_id'), nullable=False)
    asset_tag = Column(String(50), nullable=False, unique=True)
    pump_model = Column(String(100), nullable=True)
    manufacturer = Column(String(100), nullable=True)
    motor_hp = Column(Float, nullable=True)
    motor_kw = Column(Float, nullable=True)
    voltage_v = Column(Integer, nullable=True)
    phases = Column(Integer, nullable=True)
    nominal_flow_m3s = Column(Float, nullable=True)
    nominal_pressure_kpa = Column(Float, nullable=True)
    nominal_current_a = Column(Float, nullable=True)
    nominal_rpm = Column(Integer, nullable=True)
    impeller_diameter_mm = Column(Integer, nullable=True)
    design_life_years = Column(Integer, nullable=True)
    install_date = Column(Date, nullable=True)
    last_overhaul_date = Column(Date, nullable=True)
    is_duty_pump = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False)

class DimSensor(Base):
    __tablename__ = 'Sensors'
    __table_args__ = {'schema': 'Dim'}
    sensor_id = Column(Integer, primary_key=True, autoincrement=True)
    sensor_tag = Column(String(50), nullable=False, unique=True)
    station_id = Column(String(20), ForeignKey('Dim.Stations.station_id'), nullable=False)
    asset_id = Column(Integer, ForeignKey('Dim.PumpAssets.asset_id'), nullable=True)
    metric_type = Column(String(50), ForeignKey('Dim.MetricCatalog.metric_type'), nullable=False)
    unit = Column(String(20), nullable=False)
    location_description = Column(String(200), nullable=True)
    nominal_value = Column(Float, nullable=True)
    warning_low = Column(Float, nullable=True)
    critical_low = Column(Float, nullable=True)
    warning_high = Column(Float, nullable=True)
    critical_high = Column(Float, nullable=True)
    installed_date = Column(Date, nullable=True)
    last_calibration = Column(Date, nullable=True)
    calibration_due = Column(Date, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False)

class FactReading(Base):
    __tablename__ = 'Readings'
    __table_args__ = {'schema': 'Fact'}
    reading_id = Column(BigInteger, primary_key=True, autoincrement=True)
    sensor_id = Column(Integer, nullable=False)
    timestamp_utc = Column(DateTime, nullable=False)
    value = Column(Float, nullable=False)
    quality_flag = Column(Integer, nullable=False, default=0)

class OpsWorkOrder(Base):
    __tablename__ = 'WorkOrders'
    __table_args__ = {'schema': 'Ops'}
    work_order_id = Column(String(50), primary_key=True)
    station_id = Column(String(20), ForeignKey('Dim.Stations.station_id'), nullable=False)
    asset_id = Column(Integer, ForeignKey('Dim.PumpAssets.asset_id'), nullable=True)
    created_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    wo_type = Column(String(30), nullable=False, default='corrective')
    failure_type = Column(String(100), nullable=True)
    component = Column(String(100), nullable=True)
    description = Column(String, nullable=True)
    cost_usd = Column(Numeric(10, 2), nullable=True)
    downtime_hours = Column(Numeric(8, 2), nullable=True)
    technician_id = Column(String(50), nullable=True)
    priority = Column(Integer, nullable=False, default=3)
    created_at_system = Column(DateTime, nullable=False)

class OpsEPAEvent(Base):
    __tablename__ = 'EPAEvents'
    __table_args__ = {'schema': 'Ops'}
    event_id = Column(BigInteger, primary_key=True, autoincrement=True)
    station_id = Column(String(20), ForeignKey('Dim.Stations.station_id'), nullable=False)
    work_order_id = Column(String(50), ForeignKey('Ops.WorkOrders.work_order_id'), nullable=True)
    event_type = Column(String(50), nullable=False)
    started_at = Column(DateTime, nullable=False)
    ended_at = Column(DateTime, nullable=True)
    volume_gallons = Column(Float, nullable=True)
    receiving_water = Column(String(100), nullable=True)
    cause = Column(String(300), nullable=True)
    corrective_action = Column(String(300), nullable=True)
    reported_to_epa = Column(Boolean, nullable=False, default=False)
    reported_at = Column(DateTime, nullable=True)
    epa_reference_no = Column(String(50), nullable=True)
    created_at = Column(DateTime, nullable=False)
