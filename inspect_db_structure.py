import pyodbc
import os
from dotenv import load_dotenv

load_dotenv()
conn_str = os.getenv("SQLSERVER_CONN_STR")

try:
    conn = pyodbc.connect(conn_str, timeout=10)
    cursor = conn.cursor()

    # Listar todas las tablas
    print('Tablas disponibles:')
    for row in cursor.tables(tableType='TABLE'):
        print(f"- {row.table_schem}.{row.table_name}")

    # Listar columnas de fact_telemetry
    print('\nColumnas de fact_telemetry:')
    for row in cursor.columns(table='fact_telemetry'):
        print(f"- {row.column_name} ({row.type_name})")

    # Estructura de tablas principales
    query = '''
    SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE, IS_NULLABLE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_NAME IN ('dim_zone', 'dim_sensor', 'fact_telemetry')
    ORDER BY TABLE_NAME, ORDINAL_POSITION
    '''
    cursor.execute(query)
    rows = cursor.fetchall()
    print("\nEstructura de tablas en la base de datos:")
    for row in rows:
        print(f"{row.TABLE_NAME:16} | {row.COLUMN_NAME:20} | {row.DATA_TYPE:10} | Nullable: {row.IS_NULLABLE}")

    # Conteo de registros en fact_telemetry
    print('\nConteo de registros en fact_telemetry:')
    cursor.execute('SELECT COUNT(*) FROM fact_telemetry')
    print(cursor.fetchone()[0])
    conn.close()
except Exception as e:
    print("Error al consultar la estructura de la base de datos:")
    print(e)
