import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pyodbc
from etl.config import SQLSERVER_CONN_STR

# Limpia la tabla fact_telemetry
with pyodbc.connect(SQLSERVER_CONN_STR) as conn:
    cursor = conn.cursor()
    cursor.execute("DELETE FROM fact_telemetry")
    conn.commit()
print("Tabla fact_telemetry limpiada.")
