# ETL Pipeline — Miami-Dade WASD Telemetry (Kimball Star Schema)

Este proyecto implementa un pipeline de ingesta de telemetría SCADA hacia un **Kimball Star Schema** en SQL Server, optimizado para cargas masivas de alta velocidad usando `CLUSTERED COLUMNSTORE INDEX`.

## Arquitectura

```
csv_batches/          ← Archivos CSV de telemetría de entrada
etl/
  main.py             ← FastAPI app: /bulk-index/ y /upload-csv/
  populate_dims.py    ← Pobla Dim.Stations y Dim.Sensors dinámicamente
models/
  tables.py           ← Modelos SQLAlchemy: DimStation, DimSensor, FactReading, etc.
docs/
  CREATE_SQUEMA.sql.txt ← DDL completo del Star Schema
  CLEAN_SQUEMA.sql.txt  ← Script para limpiar y resetear la base de datos
```

### Tablas del Star Schema

| Tabla | Descripción |
|---|---|
| `Dim.Stations` | Estaciones de bombeo (master data) |
| `Dim.Sensors` | Sensores físicos por estación y tipo de métrica |
| `Dim.MetricCatalog` | Catálogo de tipos de métricas con unidades y umbrales |
| `Dim.PumpAssets` | Activos físicos (bombas/motores) por estación |
| `Fact.Readings` | Lecturas SCADA (~15B filas, `CLUSTERED COLUMNSTORE INDEX`) |
| `Ops.WorkOrders` | Órdenes de trabajo del CMMS |
| `Ops.EPAEvents` | Eventos de cumplimiento EPA |

### Vistas de Compatibilidad MCP

| Vista | Descripción |
|---|---|
| `dbo.scada_timeseries` | Expone `Fact.Readings + Dim.Sensors` en formato plano para el MCP |
| `dbo.work_orders` | Expone `Ops.WorkOrders` con datos de estación y activo |

## Requisitos

- Python 3.9+
- ODBC Driver 17 for SQL Server
- uv (Universal Virtualenv)

Instala dependencias con:
```bash
pip install uv
uv pip install --system --all-extras .
```

## Configuración

Copia `.env.example` a `.env` y configura la cadena de conexión:

```bash
# Desarrollo local (SQL Server Express)
SQLSERVER_CONN_STR=DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=miami_water;Trusted_Connection=yes;

# Producción (Azure SQL)
# SQLSERVER_CONN_STR=DRIVER={ODBC Driver 17 for SQL Server};SERVER=<server>.database.windows.net;DATABASE=<db>;UID=<user>;PWD=<password>;
```

## Inicialización de la Base de Datos

Antes de la primera carga, ejecuta el DDL para crear el esquema:

```bash
# Windows PowerShell
.venv\Scripts\python -c "
import pyodbc, re
conn = pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=miami_water;Trusted_Connection=yes;', autocommit=True)
cursor = conn.cursor()
sql = open('docs/CREATE_SQUEMA.sql.txt', encoding='utf-8').read()
for batch in re.split(r'^\s*GO\s*$', sql, flags=re.MULTILINE|re.IGNORECASE):
    b = batch.strip()
    if b: cursor.execute(b)
print('Esquema creado.')
"
```

Para limpiar y resetear completamente la base de datos, usa primero `CLEAN_SQUEMA.sql.txt`:

```bash
.venv\Scripts\python -c "
import pyodbc, re
conn = pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\SQLEXPRESS;DATABASE=miami_water;Trusted_Connection=yes;', autocommit=True)
cursor = conn.cursor()
for fname in ['docs/CLEAN_SQUEMA.sql.txt', 'docs/CREATE_SQUEMA.sql.txt']:
    sql = open(fname, encoding='utf-8').read()
    for batch in re.split(r'^\s*GO\s*$', sql, flags=re.MULTILINE|re.IGNORECASE):
        b = batch.strip()
        if b: cursor.execute(b)
    print(f'{fname} ejecutado.')
"
```

## Carga Masiva de CSV (Bulk Index)

### Paso 1 — Arrancar el servidor ETL

```bash
# Windows
.venv\Scripts\uvicorn etl.main:app --port 8001

# macOS / Linux
.venv/bin/uvicorn etl.main:app --port 8001
```

El servidor queda disponible en `http://127.0.0.1:8001`.

### Paso 2 — Lanzar la carga de todos los CSV

```bash
# PowerShell
Invoke-RestMethod -Method POST -Uri "http://127.0.0.1:8001/bulk-index/" | ConvertTo-Json

# bash / curl
curl -X POST http://127.0.0.1:8001/bulk-index/
```

Respuesta esperada:
```json
{
  "status": "ok",
  "files_processed": 6,
  "total_facts_inserted": 453000
}
```

### Paso 3 — Subir un CSV individual (opcional)

```bash
# PowerShell
Invoke-RestMethod -Method POST -Uri "http://127.0.0.1:8001/upload-csv/" `
  -Form @{ file = Get-Item "csv_batches\synthetic_batch_000.csv" }

# bash / curl
curl -X POST http://127.0.0.1:8001/upload-csv/ \
  -F "file=@csv_batches/synthetic_batch_000.csv"
```

### Transformación de métricas aplicada

Cada fila del CSV (formato ancho) se convierte en **3 lecturas** en `Fact.Readings` (formato estrecho):

| Columna CSV | Sensor Tag | Conversión | Unidad en BD |
|---|---|---|---|
| `pressure_bar` | `PT-{sensor_id}` | × 100 | `kPa` |
| `flow_lps` | `FT-{sensor_id}` | × 0.001 | `m3/s` |
| `temperature_c` | `TT-{sensor_id}` | sin cambio | `C` |

## Verificación

Para validar que los datos se cargaron correctamente:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8001/test-insert/" -Method POST
```

O directamente con pyodbc:

```python
import pyodbc
conn = pyodbc.connect("DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\\SQLEXPRESS;DATABASE=miami_water;Trusted_Connection=yes;")
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM Fact.Readings")
print("Total lecturas:", cursor.fetchone()[0])

cursor.execute("SELECT TOP 5 [timestamp], station_id, metric_type, value, unit FROM dbo.scada_timeseries ORDER BY [timestamp]")
for row in cursor.fetchall():
    print(row)
```


Este README es solo una guía inicial. Personaliza según tus necesidades.


## Preprocesamiento de datos CSV

Para transformar un archivo CSV original y generar datos sintéticos SCADA-like, usa el script:


### Uso del script de generación sintética

```bash
# Generar un único archivo sintético a partir de un CSV base
python preprocess/preprocess_csv.py --input datasets/water_leak_detection_1000_rows.csv --output_dir csv_batches

# Generar 5 archivos sintéticos adicionales (batches) cada 5 minutos
python preprocess/preprocess_csv.py --input datasets/water_leak_detection_1000_rows.csv --output_dir csv_batches --synthetic_days 30 --batch_minutes 5 --batches 5

# Generar 12 archivos sintéticos cada 10 minutos, comenzando en una fecha específica
python preprocess/preprocess_csv.py --input datasets/water_leak_detection_1000_rows.csv --output_dir csv_batches --synthetic_days 30 --batch_minutes 10 --batches 12 --fecha_inicio 2024-02-01
```

#### Argumentos principales

- `--input`: Ruta al archivo CSV de entrada (obligatorio)
- `--output_dir`: Carpeta donde se guardarán los archivos generados (default: ./csv_batches)
- `--synthetic_days`: Días sintéticos a replicar (default: 30)
- `--batch_minutes`: Minutos entre lotes de CSV (default: 5)
- `--batches`: Número de archivos CSV sintéticos a generar (0 = solo uno final)
- `--fecha_inicio`: Fecha de inicio para los datos sintéticos (default: 2024-01-01)

#### ¿Qué hace el script?

- Renombra y tipa columnas
- Convierte fechas a UTC
- Genera datos sintéticos con ruido aleatorio
- Guarda archivos en el directorio especificado