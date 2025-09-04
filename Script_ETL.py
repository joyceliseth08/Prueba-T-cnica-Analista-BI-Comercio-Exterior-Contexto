# %%
# Se importan las librerías requeridas para el proceso ETL
from sqlalchemy import create_engine  # Librería para crear conexiones con motores de bases de datos (en este caso PostgreSQL)
import glob # Libreria para buscar archivos con extensiones o nombres específicos, leer varios archivos y realizar operaciones de forma más eficiente, como iterar sobre ellos 
import pandas as pd  # Librería clave para manejo y análisis de datos estructurados en DataFrames
import re  # Librería para uso de expresiones regulares, útil para limpiar texto
import os  # Librería que permite interactuar con el sistema de archivos del sistema operativo
import psycopg2  # Librería que permite la conexión y uso de bases de datos PostgreSQL

# %%
# Leer archivos de Excel de Exportaciones
ruta_exportaciones = r'E:\Computador\JOYCE\Busqueda contrato joyce\ABC_REPECEV_agencia de aduanas\Prueba\Prueba Tecnica Analista BI\Exportaciones_2025\Enero a Junio\61-99'

# Buscar todos los archivos Excel (.xlsx) en la carpeta exportaciones
archivos_excel = glob.glob(ruta_exportaciones + r"\*.xlsx")

# Leer solo la pestaña "Detalle", saltando las 2 primeras filas
df_exportaciones = pd.concat(
    [pd.read_excel(archivo, sheet_name="Detalle", skiprows=2) for archivo in archivos_excel],
    ignore_index=True
)
 

# %%
# Leer archivo de capítulos del arancel
ruta_Capitulos = r'E:\Computador\JOYCE\Busqueda contrato joyce\ABC_REPECEV_agencia de aduanas\Prueba\Prueba Tecnica Analista BI\Capitulo Del Arancel.xlsx'
df_capitulos = pd.read_excel(
    ruta_Capitulos,
    sheet_name="Cap_Exportaciones"
)

df_exportaciones = df_exportaciones.merge(
    df_capitulos[["Capitulo Del Arancel", "ID_Capitulo Del Arancel"]],
    on="Capitulo Del Arancel",
    how="left"
)

# %%
#Expo_duplicados = df_exportaciones[df_exportaciones.duplicated()] # en este caso no hay registros duplicados

# %%
# Limpiar y convertir la columna 'fila'con un conteo de registros
df_exportaciones["fila"] = range(1, len(df_exportaciones) + 1)

# %%
df_exportaciones["Fecha_Declaracion_DT"] = pd.to_datetime(
    df_exportaciones["Fecha de Declaración de Exportación Definitiva"].astype(str),
    format="%Y%m%d",
    errors="coerce"
).dt.date

# %%
# Leer archivos de Excel de Importaciones
ruta_Importaciones = r'E:\Computador\JOYCE\Busqueda contrato joyce\ABC_REPECEV_agencia de aduanas\Prueba\Prueba Tecnica Analista BI\Importaciones_2025\Enero a Junio\85-98'

# Buscar todos los archivos Excel (.xlsx) en la carpeta exportaciones
archivos_excel_imp = glob.glob(ruta_Importaciones + r"\*.xlsx")

# Leer solo la pestaña "Detalle", saltando las 2 primeras filas
df_Importaciones = pd.concat(
    [pd.read_excel(archivo, sheet_name="Detalle", skiprows=2) for archivo in archivos_excel_imp],
    ignore_index=True
)
# Optimizaria el codigo para que me traiga solamente las columnas necesarias para el analisis, ya que tardo 18 min44,6s cargando.

# %%
# Lista de columnas a eliminar luego de analizarlas y verificar que el 99% de su contenido son 0 (para efectos de agilizar cargue en la base de datos en el ejercicio)
columnas_eliminar = [
    "fila",
    "Periodicidad de la cuota",
    "Declaración de Cambio",
    "Fecha de Declaración de Cambio",
    "Subtotal arancel",
    "Contrato Plan Valllejo",
    "Fecha de Recibo",
    "Número de cuotas",
    "Valor cuota",
    "Subtotal de IVA",
    "Porcentaje de salvaguardia",
    "Base de Salvaguardia",
    "Valor de salvaguardia",
    "Salvaguardia pagada",
    "Salvaguardia USD",
    "Porcentaje de derechos compensatorios",
    "Base de Derechos Compensatorios",
    "Valor de derechos compensatorios",
    "Derechos compensatorios en USD",
    "Porcentaje de dumping",
    "Base de Dumping",
    "Valor de dumping",
    "Dumping Pagado",
    "Dumping (USD)",
    "Porcentaje de otros",
    "Base Otros",
    "Subtotal otros",
    "Total otros",
    "Otros pagados",
    "Valor a pagar"
]

# Eliminar columnas si existen en el DataFrame
df_Importaciones = df_Importaciones.drop(columns=[col for col in columnas_eliminar if col in df_Importaciones.columns])

# %%

# Leer archivo de capítulos del arancel
ruta_Capitulos = r'E:\Computador\JOYCE\Busqueda contrato joyce\ABC_REPECEV_agencia de aduanas\Prueba\Prueba Tecnica Analista BI\Capitulo Del Arancel.xlsx'
df_capitulos = pd.read_excel(
    ruta_Capitulos,
    sheet_name="Cap_Importaciones"
)
df_Importaciones = df_Importaciones.merge(
    df_capitulos[["Capitulo Del Arancel", "ID_Capitulo Del Arancel"]],
    on="Capitulo Del Arancel",
    how="left"
)

# %%
#Expo_duplicados_impo = df_Importaciones[df_Importaciones.duplicated()] 

# %%
# Limpiar y convertir la columna 'fila'con un conteo de registros
df_Importaciones["fila"] = range(1, len(df_Importaciones) + 1)

# %%
usuario = "postgres"
contraseña = "postgres"
host = "localhost"
puerto = "5432"
base_datos = "Prueba_Técnica_Analista_BI_ABC"

# Crea el motor de conexión usando SQLAlchemy y psycopg2
engine = create_engine(f'postgresql+psycopg2://{usuario}:{contraseña}@{host}:{puerto}/{base_datos}')

df_exportaciones.to_sql("Base_Exportaciones", engine, schema="public", if_exists="replace", index=False)
df_Importaciones.to_sql("Base_Importaciones", engine, schema="public", if_exists="replace", index=False)


