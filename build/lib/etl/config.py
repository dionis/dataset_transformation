import os
from dotenv import load_dotenv

load_dotenv()

SQLSERVER_CONN_STR = os.getenv("SQLSERVER_CONN_STR", "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=miami_water;UID=sa;PWD=your_password")
