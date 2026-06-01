import pyodbc
import os

# Lee la cadena de conexión desde el .env
from dotenv import load_dotenv
load_dotenv()

conn_str = os.getenv("SQLSERVER_CONN_STR")

try:
    print("Intentando conectar a SQL Server...")
    conn = pyodbc.connect(conn_str, timeout=10)
    cursor = conn.cursor()
    cursor.execute("SELECT GETDATE()")
    row = cursor.fetchone()
    print(f"Conexión exitosa. Fecha/hora del servidor: {row[0]}")
    conn.close()
except Exception as e:
    print("No se pudo conectar a SQL Server:")
    print(e)
