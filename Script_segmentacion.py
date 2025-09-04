# %%
# Se importan las librerías requeridas para el proceso ETL
from sqlalchemy import create_engine  # Librería para crear conexiones con motores de bases de datos (en este caso PostgreSQL)
import pandas as pd  # Librería clave para manejo y análisis de datos estructurados en DataFrames
import numpy as np
import psycopg2  # Librería que permite la conexión y uso de bases de datos PostgreSQL

# %%

# Configuración de conexión
usuario = "postgres"
contraseña = "postgres"
host = "localhost"
puerto = "5432"
base_datos = "Prueba_Técnica_Analista_BI_ABC"

# Crear el motor de conexión
engine = create_engine(f'postgresql+psycopg2://{usuario}:{contraseña}@{host}:{puerto}/{base_datos}')

# Consulta SQL para traer operaciones de exportacion con capitulo de arancel 85
exportaciones_85 = """
SELECT 
     e."ID_Capitulo Del Arancel",
     e."NIT del exportador",
     e."Razón social actual Exportador",
     e."Valor FOB (USD)",
     COUNT(*) OVER (PARTITION BY e."NIT del exportador") as Numero_operaciones_cliente_expo
FROM public."Base_Exportaciones" e
WHERE e."ID_Capitulo Del Arancel" = 85;
"""

# Ejecutar la consulta y cargar los datos en un DataFrame
df_exportaciones_85 = pd.read_sql_query(exportaciones_85, engine)

# %%
# Consulta SQL para traer operaciones de importacion con capitulo de arancel 85
Importaciones_85 = """
SELECT 
    i."ID_Capitulo Del Arancel",
    i."NIT del Importador",
    i."Razón Social del Importador",
    i."Valor CIF (USD)",
    COUNT(*) OVER (PARTITION BY i."NIT del Importador") as Numero_operaciones_cliente_impo
FROM public."Base_Importaciones" i
WHERE i."ID_Capitulo Del Arancel" = 85;
"""
# Ejecutar la consulta y cargar los datos en un DataFrame
df_Importaciones_85 = pd.read_sql_query(Importaciones_85, engine)

# %%
# Se calculan percentiles para los valores de CIF (USD)
percentiles_CIF = df_Importaciones_85.groupby('Razón Social del Importador')['Valor CIF (USD)'].sum()
percentiles_CIF = percentiles_CIF.quantile([0.2, 0.4, 0.6, 0.8])

# Calcular percentiles para Número de operaciones de importación
percentiles_ops_impo = df_Importaciones_85.groupby('Razón Social del Importador')['numero_operaciones_cliente_impo'].first()
percentiles_ops_impo = percentiles_ops_impo.quantile([0.2, 0.4, 0.6, 0.8])

# %%
# Se calculan percentiles para los valores de FOB (USD)
percentiles_fob = df_exportaciones_85.groupby('Razón social actual Exportador')['Valor FOB (USD)'].sum()
percentiles_fob = percentiles_fob.quantile([0.2, 0.4, 0.6, 0.8])

# Calcular percentiles para Número de operaciones de exportación
percentiles_ops_expo = df_exportaciones_85.groupby('Razón social actual Exportador')['numero_operaciones_cliente_expo'].first()
percentiles_ops_expo = percentiles_ops_expo.quantile([0.2, 0.4, 0.6, 0.8])

# %%
# Se procede a calcular el valor total CIF por cliente para luego agruparlos de acuerdo a este valor 
clientes_cif = df_Importaciones_85.groupby('Razón Social del Importador')['Valor CIF (USD)'].sum().reset_index()

# Número de operaciones de importación se extraen del dataframe de importaciones filtrado, se agrupan por numero de operaciones  realizadas por cliente y se eliminan duplicados ya que el número de operaciones puede repetirse
clientes_ops_impo = df_Importaciones_85[['Razón Social del Importador', 'numero_operaciones_cliente_impo']].drop_duplicates()

# Unir ambos dataframes (clientes agrupados por valor CIF con el número de operaciones  de importación realizado por cada uno)
clientes_importadores = pd.merge(clientes_cif, clientes_ops_impo, on='Razón Social del Importador')

# Agrupar y sumar el valor FOB por cliente exportador:
clientes_fob = df_exportaciones_85.groupby('Razón social actual Exportador')['Valor FOB (USD)'].sum().reset_index()

# Número de operaciones de exportación por cliente exportador:
clientes_ops = df_exportaciones_85[['Razón social actual Exportador', 'numero_operaciones_cliente_expo']].drop_duplicates()

# Unir ambos dataframes (clientes agrupados por valor FOB con el número de operaciones  de exportación realizado por cada uno)
clientes_exportadores = pd.merge(clientes_fob, clientes_ops, on='Razón social actual Exportador')

# Se procede al cálculo y clasificación de los clientes de acuerdo a los percentiles: para ello se crea una función lambda 
# que pueda aser aplicada tanto a los valores de  CIF y FOB (USD) como al número d operaciones de importación y exportación por cliente:

def clasificar_percentil(valor, percentiles):
    if valor <= percentiles[0.2]:
        return 1  # 0-20%
    elif valor <= percentiles[0.4]:
        return 2  # 21-40%
    elif valor <= percentiles[0.6]:
        return 3  # 41-60%
    elif valor <= percentiles[0.8]:
        return 4  # 61-80%
    else:
        return 5  # 81-100%

# Aplicar clasificación para CIF
clientes_importadores['percentiles_CIF'] = clientes_importadores['Valor CIF (USD)'].apply(
    lambda x: clasificar_percentil(x, percentiles_CIF)
)

# Aplicar clasificación para operaciones de importación
clientes_importadores['percentil_operaciones_impo'] = clientes_importadores['numero_operaciones_cliente_impo'].apply(
    lambda x: clasificar_percentil(x, percentiles_ops_impo)
)

# Calcular puntuación total para clientes importadores
clientes_importadores['puntuacion_total'] = (
    clientes_importadores['percentiles_CIF'] + 
    clientes_importadores['percentil_operaciones_impo']
)

# Aplicar clasificación para FOB para clientes exportadores
clientes_exportadores['percentil_FOB'] = clientes_exportadores['Valor FOB (USD)'].apply(
    lambda x: clasificar_percentil(x, percentiles_fob)
)

# Aplicar clasificación para operaciones de exportación
clientes_exportadores['percentil_operaciones'] = clientes_exportadores['numero_operaciones_cliente_expo'].apply(
    lambda x: clasificar_percentil(x, percentiles_ops_expo)
)

# Calcular puntuación total para clientes exportadores:
clientes_exportadores['puntuacion_total'] = (
    clientes_exportadores['percentil_FOB'] + 
    clientes_exportadores['percentil_operaciones']
)

# Clasificar en categorías finales
def clasificar_segmento(puntuacion):
    if puntuacion <= 2:
        return 'Micro'
    elif puntuacion <= 4:
        return 'Pequeño'
    elif puntuacion <= 6:
        return 'Mediano'
    elif puntuacion <= 8:
        return 'Grande'
    else:
        return 'Corporativo'

clientes_importadores['segmento'] = clientes_importadores['puntuacion_total'].apply(clasificar_segmento)

clientes_exportadores['segmento'] = clientes_exportadores['puntuacion_total'].apply(clasificar_segmento)



# %%
clientes_importadores['conteo_clientes_imp'] = range(1, len(clientes_importadores) + 1)

# %%
clientes_exportadores['conteo_clientes_exp'] = range(1, len(clientes_exportadores) + 1)


# %%
clientesexp_nit = df_exportaciones_85.groupby('Razón social actual Exportador')['NIT del exportador'].first().reset_index()

# Unir con el dataframe de clientes_importadores
clientes_exportadores = pd.merge(clientes_exportadores, clientesexp_nit, on='Razón social actual Exportador')

# %%
clientesimp_nit = df_Importaciones_85.groupby('Razón Social del Importador')['NIT del Importador'].first().reset_index()

# Unir con el dataframe de clientes_importadores
clientes_importadores = pd.merge(clientes_importadores, clientesimp_nit, on='Razón Social del Importador')

# %%
#Se crean tablas en la base de datos con lso clientes clasificados para luego ser llamadas para crear el dasboard en power BI, ya que mi compoutador local no tiene el cliente para conectar el script de python directamente con el Power BI desktop
clientes_importadores.to_sql("clientes_importadores", engine, schema="public", if_exists="replace", index=False)
clientes_exportadores.to_sql("clientes_exportadores", engine, schema="public", if_exists="replace", index=False)


