"""
=============================================================
  Script 1 — ETL Pipeline Completo (VERSIÓN CORREGIDA)
  Proyecto: Dashboard BI Inmobiliario EE.UU.
  UNIVALLE – Ingeniería de Datos – Business Intelligence
  Autores: Caballero · Coca · Escalera
=============================================================
  Uso:
      python 01_etl_pipeline.py --input us_homes_data.csv --db dw_inmobiliario.db

  Requisitos:
      pip install pandas sqlalchemy tqdm
"""

import argparse
import os
import sys
import time
import warnings
warnings.filterwarnings("ignore")

import pandas as pd
from sqlalchemy import create_engine, text
from tqdm import tqdm

# ─────────────────────────────────────────────────────────────
#  CONFIGURACIÓN
# ─────────────────────────────────────────────────────────────
COLUMNAS_REQUERIDAS = [
    "property_id", "city", "state", "latitude", "longitude", "postcode",
    "price", "bedroom_number", "bathroom_number", "price_per_unit",
    "living_space", "land_space", "land_space_unit", "broker_id",
    "property_type", "property_status", "year_build", "total_num_units",
    "listing_age", "RunDate", "agency_name", "agent_name",
    "agent_phone", "is_owned_by_zillow"
]

UMBRAL_CRITICO_DIAS = 90  # Requerimiento 6: propiedad crítica > 90 días

# ─────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────
def log(msg: str, level: str = "INFO"):
    prefix = {"INFO": "✅", "WARN": "⚠️ ", "ERR": "❌"}.get(level, "  ")
    print(f"  {prefix}  {msg}")


def check_columns(df: pd.DataFrame) -> None:
    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in df.columns]
    if faltantes:
        log(f"Columnas faltantes en el CSV: {faltantes}", "ERR")
        sys.exit(1)
    log(f"Todas las columnas requeridas están presentes.")


# ─────────────────────────────────────────────────────────────
#  FASE 1: EXTRACCIÓN
# ─────────────────────────────────────────────────────────────
def extraer(ruta_csv: str) -> pd.DataFrame:
    print("\n" + "="*60)
    print("  FASE 1 — EXTRACCIÓN")
    print("="*60)

    if not os.path.exists(ruta_csv):
        log(f"Archivo no encontrado: {ruta_csv}", "ERR")
        sys.exit(1)

    t0 = time.time()
    log(f"Cargando: {ruta_csv}")

    # Intentar encodings comunes
    for enc in ["utf-8", "latin-1", "utf-8-sig"]:
        try:
            df = pd.read_csv(ruta_csv, encoding=enc, low_memory=False)
            log(f"Encoding detectado: {enc}")
            break
        except UnicodeDecodeError:
            continue
    else:
        log("No se pudo leer el archivo con ningún encoding.", "ERR")
        sys.exit(1)

    t1 = time.time()
    log(f"Filas cargadas  : {len(df):>10,}")
    log(f"Columnas        : {len(df.columns)}")
    log(f"Tiempo de carga : {t1-t0:.1f}s")

    check_columns(df)

    # Reporte de nulos antes de limpiar
    print("\n  [Nulos por columna clave]")
    cols_clave = ["price", "living_space", "latitude", "longitude",
                  "year_build", "listing_age", "agency_name"]
    for c in cols_clave:
        nulos = df[c].isnull().sum()
        pct   = nulos / len(df) * 100
        print(f"    {c:<25} {nulos:>8,}  ({pct:.2f}%)")

    return df


# ─────────────────────────────────────────────────────────────
#  FASE 2: TRANSFORMACIÓN
# ─────────────────────────────────────────────────────────────
def transformar(df: pd.DataFrame) -> pd.DataFrame:
    print("\n" + "="*60)
    print("  FASE 2 — TRANSFORMACIÓN")
    print("="*60)

    n_inicial = len(df)
    log(f"Registros iniciales: {n_inicial:,}")

    # ── 2.1 Tipos de datos ────────────────────────────────────
    log("Convirtiendo tipos de datos...")
    df["price"]          = pd.to_numeric(df["price"],          errors="coerce")
    df["living_space"]   = pd.to_numeric(df["living_space"],   errors="coerce")
    df["latitude"]       = pd.to_numeric(df["latitude"],       errors="coerce")
    df["longitude"]      = pd.to_numeric(df["longitude"],      errors="coerce")
    df["year_build"]     = pd.to_numeric(df["year_build"],     errors="coerce")
    df["listing_age"]    = pd.to_numeric(df["listing_age"],    errors="coerce")
    df["bedroom_number"] = pd.to_numeric(df["bedroom_number"], errors="coerce")
    df["bathroom_number"]= pd.to_numeric(df["bathroom_number"],errors="coerce")
    df["RunDate"]        = pd.to_datetime(df["RunDate"],        errors="coerce")

    # ── CORRECCIÓN 1: listing_age -1 se convierte en NaN (dato faltante) ──
    # El dataset usa -1 para indicar "sin dato". Lo reemplazamos por NaN.
    df["listing_age"] = df["listing_age"].replace(-1, pd.NA)
    # Luego los NaN se imputarán con 0 (puedes cambiar a mediana si prefieres)
    # Pero lo dejamos como 0 para no inventar valores irreales.
    # La imputación se hará más adelante, después de los filtros.

    # ── CORRECCIÓN 2: Imputar bedroom/bathroom con -1 (desconocido) ──
    # Así no se pierden filas en los joins del esquema estrella.
    df["bedroom_number"] = df["bedroom_number"].fillna(-1).astype(int)
    df["bathroom_number"] = df["bathroom_number"].fillna(-1).astype(int)

    # ── CORRECCIÓN 3: Intentar calcular living_space a partir de land_space ──
    # Para lotes que tienen terreno pero no área construida.
    # Convertir acres a sqft cuando living_space es nulo y land_space_unit es 'acres'
    mask_lote = (df["living_space"].isna()) & (df["land_space_unit"].str.lower() == "acres")
    if mask_lote.any():
        df.loc[mask_lote, "living_space"] = df.loc[mask_lote, "land_space"] * 43560
        log(f"Living_space imputado desde land_space (acres → sqft): {mask_lote.sum():,} lotes")
    # Para otros casos (por ejemplo, unidades en sqft directamente), no hacemos nada.

    # ── 2.2 Requerimiento 10a: Eliminar price <= 0 ────────────
    n_pre = len(df)
    df = df[df["price"] > 0]
    eliminados_precio = n_pre - len(df)
    log(f"Eliminados por price <= 0     : {eliminados_precio:,}")

    # ── 2.3 Requerimiento 10b: Eliminar living_space nulo (después de intentar imputar) ──
    n_pre = len(df)
    df = df.dropna(subset=["living_space"])
    eliminados_espacio = n_pre - len(df)
    log(f"Eliminados por living_space nulo: {eliminados_espacio:,}")

    # ── 2.4 Eliminar lat/lon nulos (sin coordenadas = sin mapa)
    n_pre = len(df)
    df = df.dropna(subset=["latitude", "longitude"])
    log(f"Eliminados por lat/lon nulo   : {n_pre - len(df):,}")

    # ── 2.5 Imputar year_build con mediana por estado ─────────
    nulos_yr = df["year_build"].isnull().sum()
    if nulos_yr > 0:
        df["year_build"] = df.groupby("state")["year_build"].transform(
            lambda x: x.fillna(x.median())
        )
    # Fallback 1: mediana global
    df["year_build"] = df["year_build"].fillna(df["year_build"].median())
    # Fallback 2: si aún hay NaN (todos eran nulos), usar año por defecto (2000)
    df["year_build"] = df["year_build"].fillna(2000)
    log(f"year_build imputados (mediana + default 2000): {nulos_yr:,}")

    # ── 2.6 Normalizar texto ──────────────────────────────────
    df["state"]        = df["state"].str.upper().str.strip()
    df["city"]         = df["city"].str.title().str.strip()
    df["agency_name"]  = df["agency_name"].fillna("Sin Agencia").str.strip()
    df["agent_name"]   = df["agent_name"].fillna("Sin Agente").str.strip()
    df["broker_id"]    = df["broker_id"].fillna("UNKNOWN").astype(str).str.strip()
    df["postcode"]     = df["postcode"].astype(str).str.strip()

    # ── 2.7 Campos calculados ─────────────────────────────────
    log("Calculando campos derivados...")

    # Precio por sqft (KPI principal de valor)
    df["precio_sqft"] = (df["price"] / df["living_space"]).round(2)

    # Antigüedad en años
    run_year = df["RunDate"].dt.year.fillna(pd.Timestamp.now().year)
    df["antiguedad_anos"] = (run_year - df["year_build"]).clip(lower=0).astype(int)

    # Propiedad crítica (Requerimiento 6: > 90 días)
    # Ahora listing_age ya tiene NaN reemplazados por -1 → NaN, entonces imputamos con 0
    df["listing_age"] = df["listing_age"].fillna(0).astype(int).clip(lower=0)
    df["es_critico"]  = (df["listing_age"] > UMBRAL_CRITICO_DIAS).astype(int)

    # Flag Zillow
    df["es_zillow"] = df["is_owned_by_zillow"].fillna(0).astype(int)

    # ── 2.8 Filtros de calidad ────────────────────────────────
    # Precio/sqft razonable (eliminar outliers extremos)
    n_pre = len(df)
    df = df[(df["precio_sqft"] > 1) & (df["precio_sqft"] < 100_000)]
    eliminados_outlier = n_pre - len(df)
    log(f"Eliminados por precio/sqft outlier: {eliminados_outlier:,}")
    if eliminados_outlier > 0:
        log(f"  Se eliminaron {eliminados_outlier:,} registros fuera del rango [1,100000]", "WARN")

    # ── 2.9 Resumen final ─────────────────────────────────────
    n_final = len(df)
    eliminados_total = n_inicial - n_final
    log(f"Registros finales  : {n_final:,}  ({(n_final/n_inicial)*100:.1f}% del original)")
    log(f"Total eliminados   : {eliminados_total:,}")
    log(f"Propiedades críticas (>90d): {df['es_critico'].sum():,}  ({df['es_critico'].mean()*100:.1f}%)")
    log(f"Propiedades Zillow : {df['es_zillow'].sum():,}")

    return df.reset_index(drop=True)


# ─────────────────────────────────────────────────────────────
#  FASE 3: CARGA — Star Schema
# ─────────────────────────────────────────────────────────────
def construir_dimensiones(df: pd.DataFrame):
    # DIM_UBICACION: garantiza unicidad por (state, city, postcode, lat, lon)
    cols_ubic = ["state", "city", "postcode", "latitude", "longitude"]
    dim_ubic = (df[cols_ubic]
                .drop_duplicates()
                .reset_index(drop=True))
    dim_ubic.index.name = "ubicacion_id"
    dim_ubic = dim_ubic.reset_index()

    # DIM_PROPIEDAD: ahora usamos subset para que cada combinación de las columnas
    # usadas en el join sea única.
    cols_prop_join = ["property_type", "property_status", "bedroom_number",
                      "bathroom_number", "year_build"]
    cols_prop_extra = ["antiguedad_anos", "total_num_units", "land_space", "land_space_unit"]
    dim_prop = (df[cols_prop_join + cols_prop_extra]
                .drop_duplicates(subset=cols_prop_join)
                .reset_index(drop=True))
    dim_prop.index.name = "propiedad_id"
    dim_prop = dim_prop.reset_index()

    # DIM_AGENCIA
    cols_age = ["broker_id", "agency_name", "agent_name", "agent_phone"]
    dim_age = (df[cols_age]
               .drop_duplicates(subset=["broker_id", "agent_name"])
               .reset_index(drop=True))
    dim_age.index.name = "agencia_id"
    dim_age = dim_age.reset_index()

    # DIM_TIEMPO (nota: RunDate es única en todo el dataset, pero mantenemos estructura)
    dim_tiempo = (df[["RunDate"]].drop_duplicates()
                  .rename(columns={"RunDate": "run_date"})
                  .sort_values("run_date")
                  .reset_index(drop=True))
    dim_tiempo["anio"]       = dim_tiempo["run_date"].dt.year
    dim_tiempo["mes"]        = dim_tiempo["run_date"].dt.month
    dim_tiempo["semana"]     = dim_tiempo["run_date"].dt.isocalendar().week.astype(int)
    dim_tiempo["trimestre"]  = dim_tiempo["run_date"].dt.quarter
    dim_tiempo["nombre_mes"] = dim_tiempo["run_date"].dt.strftime("%B")
    dim_tiempo["run_date"]   = dim_tiempo["run_date"].dt.strftime("%Y-%m-%d")
    dim_tiempo.index.name    = "tiempo_id"
    dim_tiempo = dim_tiempo.reset_index()

    return dim_ubic, dim_prop, dim_age, dim_tiempo


def cargar(df: pd.DataFrame, ruta_db: str) -> None:
    print("\n" + "="*60)
    print("  FASE 3 — CARGA EN EL DATA WAREHOUSE")
    print("="*60)

    engine = create_engine(f"sqlite:///{ruta_db}", echo=False)
    log(f"Conectado a: {ruta_db}")

    # ── Construir dimensiones ─────────────────────────────────
    log("Construyendo dimensiones...")
    dim_ubic, dim_prop, dim_age, dim_tiempo = construir_dimensiones(df)

    log(f"DIM_UBICACION   : {len(dim_ubic):,} registros")
    log(f"DIM_PROPIEDAD   : {len(dim_prop):,} registros")
    log(f"DIM_AGENCIA     : {len(dim_age):,} registros")
    log(f"DIM_TIEMPO      : {len(dim_tiempo):,} registros")

    # ── Guardar dimensiones ───────────────────────────────────
    log("Cargando dimensiones en el DW...")
    dim_ubic.to_sql("DIM_UBICACION",  engine, if_exists="replace", index=False)
    dim_prop.to_sql("DIM_PROPIEDAD",  engine, if_exists="replace", index=False)
    dim_age.to_sql( "DIM_AGENCIA",    engine, if_exists="replace", index=False)
    dim_tiempo.to_sql("DIM_TIEMPO",   engine, if_exists="replace", index=False)

    # ── Construir FACT_LISTINGS con FK ────────────────────────
    log("Resolviendo claves foráneas para FACT_LISTINGS...")

    df2 = df.copy()

    # FK ubicacion_id
    df2 = df2.merge(
        dim_ubic[["ubicacion_id", "state", "city", "postcode", "latitude", "longitude"]],
        on=["state", "city", "postcode", "latitude", "longitude"],
        how="left"
    )

    # FK propiedad_id
    df2 = df2.merge(
        dim_prop[["propiedad_id", "property_type", "property_status",
                  "bedroom_number", "bathroom_number", "year_build"]],
        on=["property_type", "property_status",
            "bedroom_number", "bathroom_number", "year_build"],
        how="left"
    )

    # FK agencia_id
    df2 = df2.merge(
        dim_age[["agencia_id", "broker_id", "agent_name"]],
        on=["broker_id", "agent_name"], how="left"
    )

    # FK tiempo_id
    df2["run_date_str"] = df2["RunDate"].dt.strftime("%Y-%m-%d")
    df2 = df2.merge(
        dim_tiempo[["tiempo_id", "run_date"]].rename(columns={"run_date": "run_date_str"}),
        on="run_date_str", how="left"
    )

    # Tabla de hechos final
    fact = df2[[
        "property_id", "ubicacion_id", "propiedad_id", "agencia_id", "tiempo_id",
        "price", "precio_sqft", "living_space", "listing_age",
        "es_critico", "es_zillow"
    ]].rename(columns={
        "property_id": "listing_id",
        "price":       "precio_venta"
    })

    log(f"FACT_LISTINGS   : {len(fact):,} registros")

    # Carga por chunks para datasets grandes
    log("Cargando FACT_LISTINGS (esto puede tomar un momento)...")
    chunksize = 50_000
    for i in tqdm(range(0, len(fact), chunksize), desc="  Cargando chunks"):
        chunk = fact.iloc[i:i+chunksize]
        chunk.to_sql("FACT_LISTINGS", engine,
                     if_exists="append" if i > 0 else "replace",
                     index=False)

    # ── Verificación ──────────────────────────────────────────
    print()
    with engine.connect() as conn:
        for tabla in ["DIM_UBICACION", "DIM_PROPIEDAD", "DIM_AGENCIA",
                      "DIM_TIEMPO", "FACT_LISTINGS"]:
            n = conn.execute(text(f"SELECT COUNT(*) FROM {tabla}")).scalar()
            log(f"  {tabla:<20} → {n:>10,} filas")

    log(f"\nData Warehouse generado exitosamente en: {ruta_db}")


# ─────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="ETL Pipeline — Dashboard BI Inmobiliario EE.UU."
    )
    parser.add_argument("--input", default="us_homes_data.csv",
                        help="Ruta al CSV de Kaggle")
    parser.add_argument("--db",    default="dw_inmobiliario.db",
                        help="Ruta al archivo SQLite de salida")
    args = parser.parse_args()

    print("\n" + "╔" + "═"*58 + "╗")
    print("║   ETL Pipeline — Dashboard BI Inmobiliario EE.UU.      ║")
    print("║   UNIVALLE · Ingeniería de Datos                        ║")
    print("╚" + "═"*58 + "╝")

    t_inicio = time.time()

    df = extraer(args.input)
    df = transformar(df)
    cargar(df, args.db)

    t_total = time.time() - t_inicio
    print(f"\n  🏁  Pipeline completado en {t_total:.1f}s\n")


if __name__ == "__main__":
    main()