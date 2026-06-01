import pyodbc

# Cambia estos valores por los de tu entorno si es necesario
driver = 'ODBC Driver 17 for SQL Server'
server = 'wasdmiamidade.database.windows.net'
database = 'free-sql-db-4296668'
username = 'CloudSAe04e7d33'
password = 'NuevaPassword123!'

conn_str = f"DRIVER={{{driver}}};SERVER={server};DATABASE={database};UID={username};PWD={password}"

try:
    with pyodbc.connect(conn_str, timeout=5) as conn:
        print("Conexión exitosa a SQL Server!")
except Exception as e:
    print("Error de conexión:", e)
