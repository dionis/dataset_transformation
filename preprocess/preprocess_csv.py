"""
Script de preprocesamiento para transformar un archivo CSV de telemetría de agua y generar datos sintéticos SCADA-like.

- Lee un CSV local
- Renombra columnas y ajusta tipos
- Genera datos sintéticos replicando patrones horarios
- Permite guardar un único CSV final o múltiples lotes en un directorio

Uso:
    python preprocess_csv.py --input archivo.csv --output_dir ./csv_batches --synthetic_days 30 --batch_minutes 5 --batches 12
"""
import os
import argparse
import numpy as np
import pandas as pd
from datetime import timedelta

def cargar_csv_local(path):
    df = pd.read_csv(path)
    return df

def transformar_dataframe(df):
    column_map = {
        'Sensor_ID': 'sensor_id',
        'Pipe Section': 'pipe_section',
        'Burst Status': 'burst_status',
        'Leak Status': 'leak_status',
        'Anomaly Score': 'anomaly_score',
        'Timestamp': 'timestamp',
        'Pressure (bar)': 'pressure_bar',
        'Flow Rate (L/s)': 'flow_lps',
        'Temperature (°C)': 'temperature_c'
    }
    df = df.rename(columns=column_map)
    status_map = {'Yes': 1, 'No': 0, 'True': 1, 'False': 0, True: 1, False: 0, 1: 1, 0: 0}
    df['burst_status'] = df['burst_status'].map(status_map).astype('Int64')
    df['leak_status'] = df['leak_status'].map(status_map).astype('Int64')
    if 'anomaly_score' in df.columns:
        df['anomaly_score'] = df['anomaly_score'].astype(float)
    df['timestamp_utc'] = pd.to_datetime(df['timestamp'], utc=True)
    df['timestamp_utc'] = df['timestamp_utc'].dt.tz_convert('UTC')
    df['synthetic'] = 0

    # --- Generar columnas faltantes con valores aleatorios ---
    zonas = ['Zona Norte', 'Zona Sur', 'Zona Este', 'Zona Oeste']
    pipes = ['A', 'B', 'C', 'D']
    sensor_types = ['Presion', 'Caudal', 'Temp']
    status_vals = [True, False]
    # zone_name
    if 'zone_name' not in df.columns:
        df['zone_name'] = np.random.choice(zonas, size=len(df))
    # zone_id
    if 'zone_id' not in df.columns:
        zona_map = {name: i+1 for i, name in enumerate(zonas)}
        df['zone_id'] = df['zone_name'].map(zona_map)
    # pipe_section
    if 'pipe_section' not in df.columns:
        df['pipe_section'] = np.random.choice(pipes, size=len(df))
    # sensor_type
    if 'sensor_type' not in df.columns:
        df['sensor_type'] = np.random.choice(sensor_types, size=len(df))
    # status
    if 'status' not in df.columns:
        df['status'] = np.random.choice(status_vals, size=len(df))

    return df

def generar_sintetico(df, dias_a_replicar=30, fecha_inicio=pd.Timestamp('2024-01-01', tz='UTC')):
    df['hora_base'] = df['timestamp_utc'].dt.time
    df_sintetico = pd.DataFrame()
    for i in range(dias_a_replicar):
        fecha_actual = fecha_inicio + pd.Timedelta(days=i)
        nuevos_timestamps = [pd.Timestamp.combine(fecha_actual.date(), t).tz_localize('UTC') for t in df['hora_base']]
        temp = df.copy()
        temp['timestamp_utc'] = nuevos_timestamps
        temp['synthetic'] = 1
        temp['pressure_bar'] += np.random.normal(0, 0.01, size=len(temp))
        temp['flow_lps'] += np.random.normal(0, 0.01, size=len(temp))
        temp['temperature_c'] += np.random.normal(0, 0.05, size=len(temp))
        df_sintetico = pd.concat([df_sintetico, temp], ignore_index=True)
    df_final = pd.concat([df, df_sintetico], ignore_index=True)
    df_final = df_final.drop(columns=['hora_base'])
    return df_final

def guardar_csv(df, output_path):
    df.to_csv(output_path, index=False)
    print(f"Archivo guardado en: {output_path}")

def generar_csv_sintetico(df_base, output_dir, minutos=5, repeticiones=10, nombre_base="synthetic_batch"):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    base_min = pd.to_timedelta(minutos, unit='m')
    # Mantener un set global de combinaciones (timestamp_utc, sensor_id)
    combinaciones_usadas = set()
    for i in range(repeticiones):
        temp = df_base.copy()
        offset = base_min * len(temp) * i
        temp['timestamp_utc'] = temp['timestamp_utc'] + offset
        temp['synthetic'] = 1
        temp['pressure_bar'] += np.random.normal(0, 0.01, size=len(temp))
        temp['flow_lps'] += np.random.normal(0, 0.01, size=len(temp))
        temp['temperature_c'] += np.random.normal(0, 0.05, size=len(temp))
        # Garantizar unicidad de (timestamp_utc, sensor_id)
        for idx, row in temp.iterrows():
            ts = row['timestamp_utc']
            sid = row['sensor_id']
            intento = 0
            while (str(ts), sid) in combinaciones_usadas:
                # Si ya existe, sumar 1 segundo hasta que sea único
                ts = ts + pd.Timedelta(seconds=1)
                intento += 1
                if intento > 1000:
                    raise Exception(f"No se pudo generar timestamp único para sensor_id={sid}")
            temp.at[idx, 'timestamp_utc'] = ts
            combinaciones_usadas.add((str(ts), sid))
        output_path = os.path.join(output_dir, f"{nombre_base}_{i+1:03d}.csv")
        temp.to_csv(output_path, index=False)
        print(f"Archivo generado: {output_path}")

def main():
    parser = argparse.ArgumentParser(description="Preprocesa y genera datos sintéticos a partir de un CSV de telemetría de agua.")
    parser.add_argument('--input', required=True, help='Ruta al archivo CSV de entrada')
    parser.add_argument('--output_dir', default='./csv_batches', help='Directorio de salida para los CSV')
    parser.add_argument('--synthetic_days', type=int, default=30, help='Días sintéticos a generar')
    parser.add_argument('--batch_minutes', type=int, default=5, help='Minutos entre lotes de CSV')
    parser.add_argument('--batches', type=int, default=0, help='Cantidad de archivos CSV sintéticos a generar (0 = solo uno final)')
    parser.add_argument('--fecha_inicio', default='2024-01-01', help='Fecha de inicio para los datos sintéticos (YYYY-MM-DD)')
    args = parser.parse_args()

    df = cargar_csv_local(args.input)
    df = transformar_dataframe(df)
    df_final = generar_sintetico(df, dias_a_replicar=args.synthetic_days, fecha_inicio=pd.Timestamp(args.fecha_inicio, tz='UTC'))

    if args.batches > 0:
        if not os.path.exists(args.output_dir):
            os.makedirs(args.output_dir)
            
        # Guardar primero los datos originales (reales) como el lote 000
        df_real = df_final[df_final['synthetic'] == 0]
        output_path_real = os.path.join(args.output_dir, 'synthetic_batch_000.csv')
        df_real.to_csv(output_path_real, index=False)
        print(f"Archivo generado (Datos Reales): {output_path_real}")
        
        # Generar el resto de lotes sintéticos
        generar_csv_sintetico(df_final[df_final['synthetic'] == 1], args.output_dir, minutos=args.batch_minutes, repeticiones=args.batches)
    else:
        # Guardar un único archivo final
        output_path = os.path.join(args.output_dir, 'water_leak_detection_synthetic.csv')
        if not os.path.exists(args.output_dir):
            os.makedirs(args.output_dir)
        guardar_csv(df_final, output_path)

if __name__ == "__main__":
    main()
