"""
=============================================================
  Script 2 — Análisis KPI y Generación de Reportes (CORREGIDO)
  Proyecto: Dashboard BI Inmobiliario EE.UU.
  UNIVALLE – Ingeniería de Datos – Business Intelligence
=============================================================
  Uso:
      python 02_analisis_kpi.py --db dw_inmobiliario.db --output reporte_kpi.xlsx

  Genera:
    - KPIs principales en consola
    - Excel con múltiples hojas: KPIs, Top Estados, Agencias,
      Perfil Ideal, Benchmark Zillow, Propiedades Críticas

  Nota: El dataset original tiene listing_age = -1 (sin dato), por lo que
        en el DW se ha imputado a 0. El KPI de rotación no es significativo.
        La tabla DIM_TIEMPO contiene una única fecha (RunDate fijo en todo el CSV),
        por lo que la tendencia semanal mostrará un solo punto.
"""

import argparse
import warnings
warnings.filterwarnings("ignore")

import pandas as pd
from sqlalchemy import create_engine, text


# ─────────────────────────────────────────────────────────────
#  CONEXIÓN AL DATA WAREHOUSE
# ─────────────────────────────────────────────────────────────
def conectar(ruta_db: str):
    engine = create_engine(f"sqlite:///{ruta_db}", echo=False)
    return engine


def query(engine, sql: str) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


# ─────────────────────────────────────────────────────────────
#  KPIs PRINCIPALES  (Requerimiento 1)
# ─────────────────────────────────────────────────────────────
def kpis_principales(engine) -> dict:
    """
    KPI Principal  : Velocidad de rotación (listing_age promedio)
    KPIs Secundarios: Precio promedio/sqft, Volumen total
    """
    sql = """
    SELECT
        COUNT(*)                            AS total_propiedades,
        ROUND(AVG(precio_sqft),    2)       AS precio_sqft_prom,
        ROUND(AVG(precio_venta),   0)       AS precio_venta_prom,
        ROUND(AVG(listing_age),    1)       AS listing_age_prom,
        SUM(es_critico)                     AS total_criticas,
        ROUND(SUM(es_critico)*100.0/COUNT(*), 2) AS pct_criticas,
        SUM(es_zillow)                      AS total_zillow,
        ROUND(SUM(es_zillow)*100.0/COUNT(*), 2)  AS pct_zillow
    FROM FACT_LISTINGS
    """
    kpis_df = query(engine, sql)
    sql_ages = "SELECT listing_age FROM FACT_LISTINGS"
    ages_df = query(engine, sql_ages)
    median_age = ages_df["listing_age"].median()
    
    row = kpis_df.iloc[0]
    result = row.to_dict()
    result["listing_age_mediana"] = round(median_age, 1)
    return result


# ─────────────────────────────────────────────────────────────
#  TOP ESTADOS POR PRECIO/SQFT  (Requerimiento 2 + 3)
# ─────────────────────────────────────────────────────────────
def top_estados(engine, top_n: int = 15) -> pd.DataFrame:
    sql = f"""
    SELECT
        u.state                             AS Estado,
        COUNT(*)                            AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)       AS Precio_Sqft_Prom,
        ROUND(AVG(f.precio_venta), 0)       AS Precio_Total_Prom,
        ROUND(AVG(f.listing_age),  1)       AS Dias_Mercado_Prom,
        SUM(f.es_critico)                   AS N_Criticas,
        ROUND(SUM(f.es_critico)*100.0/COUNT(*), 2) AS Pct_Criticas
    FROM FACT_LISTINGS f
    JOIN DIM_UBICACION u ON f.ubicacion_id = u.ubicacion_id
    GROUP BY u.state
    HAVING COUNT(*) >= 100
    ORDER BY Precio_Sqft_Prom DESC
    LIMIT {top_n}
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  ANÁLISIS DE ANTIGÜEDAD  (Requerimiento 4)
# ─────────────────────────────────────────────────────────────
def analisis_antiguedad(engine) -> pd.DataFrame:
    sql = """
    SELECT
        CASE
            WHEN p.antiguedad_anos BETWEEN 0  AND 10  THEN '0-10 años'
            WHEN p.antiguedad_anos BETWEEN 11 AND 20  THEN '11-20 años'
            WHEN p.antiguedad_anos BETWEEN 21 AND 30  THEN '21-30 años'
            WHEN p.antiguedad_anos BETWEEN 31 AND 50  THEN '31-50 años'
            WHEN p.antiguedad_anos BETWEEN 51 AND 70  THEN '51-70 años'
            ELSE '70+ años (oportunidad remodelación)'
        END                                     AS Rango_Antiguedad,
        COUNT(*)                                AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)           AS Precio_Sqft_Prom,
        ROUND(AVG(f.precio_venta), 0)           AS Precio_Total_Prom,
        ROUND(AVG(f.listing_age),  1)           AS Dias_Mercado_Prom
    FROM FACT_LISTINGS f
    JOIN DIM_PROPIEDAD p ON f.propiedad_id = p.propiedad_id
    GROUP BY Rango_Antiguedad
    ORDER BY MIN(p.antiguedad_anos)
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  BENCHMARK ZILLOW  (Requerimiento 5)
# ─────────────────────────────────────────────────────────────
def benchmark_zillow(engine) -> pd.DataFrame:
    sql = """
    SELECT
        CASE WHEN f.es_zillow = 1 THEN 'Zillow' ELSE 'Mercado General' END AS Segmento,
        COUNT(*)                             AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)        AS Precio_Sqft_Prom,
        ROUND(AVG(f.precio_venta), 0)        AS Precio_Total_Prom,
        ROUND(AVG(f.listing_age),  1)        AS Dias_Mercado_Prom,
        SUM(f.es_critico)                    AS N_Criticas,
        ROUND(SUM(f.es_critico)*100.0/COUNT(*), 2) AS Pct_Criticas
    FROM FACT_LISTINGS f
    GROUP BY f.es_zillow
    ORDER BY f.es_zillow DESC
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  PROPIEDADES CRÍTICAS  (Requerimiento 6)
# ─────────────────────────────────────────────────────────────
def propiedades_criticas(engine, top_n: int = 20) -> pd.DataFrame:
    sql = f"""
    SELECT
        f.listing_id,
        u.state                 AS Estado,
        u.city                  AS Ciudad,
        u.postcode              AS CP,
        f.precio_venta,
        f.precio_sqft,
        f.listing_age           AS Dias_En_Mercado,
        a.agency_name           AS Agencia,
        a.agent_name            AS Agente
    FROM FACT_LISTINGS f
    JOIN DIM_UBICACION u ON f.ubicacion_id = u.ubicacion_id
    JOIN DIM_AGENCIA   a ON f.agencia_id   = a.agencia_id
    WHERE f.es_critico = 1
    ORDER BY f.listing_age DESC
    LIMIT {top_n}
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  PERFIL DE PROPIEDAD IDEAL  (Requerimiento 7)
#  CORREGIDO: se excluyen valores -1 (desconocido) de bedroom/bathroom
# ─────────────────────────────────────────────────────────────
def perfil_ideal(engine) -> pd.DataFrame:
    """
    Identifica la combinación habitaciones/baños más frecuente
    en los 10 estados con mayor precio/sqft.
    Se filtran únicamente propiedades con bedroom_number > 0 y bathroom_number > 0
    para ignorar los valores -1 (desconocido) imputados en el ETL.
    """
    sql = """
    WITH top_estados AS (
        SELECT u.state
        FROM FACT_LISTINGS f
        JOIN DIM_UBICACION u ON f.ubicacion_id = u.ubicacion_id
        GROUP BY u.state
        HAVING COUNT(*) >= 200
        ORDER BY AVG(f.precio_sqft) DESC
        LIMIT 10
    )
    SELECT
        u.state                         AS Estado,
        p.bedroom_number                AS Habitaciones,
        p.bathroom_number               AS Banos,
        COUNT(*)                        AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)   AS Precio_Sqft_Prom,
        ROUND(AVG(f.precio_venta), 0)   AS Precio_Total_Prom,
        ROUND(AVG(f.listing_age),  1)   AS Dias_Mercado_Prom
    FROM FACT_LISTINGS f
    JOIN DIM_UBICACION u  ON f.ubicacion_id  = u.ubicacion_id
    JOIN DIM_PROPIEDAD p  ON f.propiedad_id  = p.propiedad_id
    WHERE u.state IN (SELECT state FROM top_estados)
      AND p.bedroom_number  BETWEEN 1 AND 6
      AND p.bathroom_number BETWEEN 1 AND 5
    GROUP BY u.state, p.bedroom_number, p.bathroom_number
    HAVING COUNT(*) >= 20
    ORDER BY u.state, N_Propiedades DESC
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  RENDIMIENTO DE AGENCIAS  (Requerimiento 8)
#  Se excluyen agencias con nombre 'Sin Agencia'
# ─────────────────────────────────────────────────────────────
def rendimiento_agencias(engine, top_n: int = 25) -> pd.DataFrame:
    sql = f"""
    SELECT
        a.agency_name                       AS Agencia,
        COUNT(*)                            AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)       AS Precio_Sqft_Prom,
        ROUND(AVG(f.precio_venta), 0)       AS Precio_Total_Prom,
        ROUND(AVG(f.listing_age),  1)       AS Dias_Mercado_Prom,
        MIN(f.listing_age)                  AS Dias_Min,
        MAX(f.listing_age)                  AS Dias_Max,
        SUM(f.es_critico)                   AS N_Criticas,
        ROUND(SUM(f.es_critico)*100.0/COUNT(*), 2) AS Pct_Criticas
    FROM FACT_LISTINGS f
    JOIN DIM_AGENCIA a ON f.agencia_id = a.agencia_id
    WHERE a.agency_name != 'Sin Agencia'
    GROUP BY a.agency_name
    HAVING COUNT(*) >= 50
    ORDER BY N_Propiedades DESC
    LIMIT {top_n}
    """
    return query(engine, sql)


def rendimiento_agentes(engine, top_n: int = 30) -> pd.DataFrame:
    sql = f"""
    SELECT
        a.agent_name                        AS Agente,
        a.agency_name                       AS Agencia,
        COUNT(*)                            AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)       AS Precio_Sqft_Prom,
        ROUND(AVG(f.listing_age),  1)       AS Dias_Mercado_Prom,
        SUM(f.es_critico)                   AS N_Criticas,
        ROUND(SUM(f.es_critico)*100.0/COUNT(*), 2) AS Pct_Criticas
    FROM FACT_LISTINGS f
    JOIN DIM_AGENCIA a ON f.agencia_id = a.agencia_id
    WHERE a.agent_name != 'Sin Agente'
    GROUP BY a.agent_name, a.agency_name
    HAVING COUNT(*) >= 20
    ORDER BY Dias_Mercado_Prom ASC
    LIMIT {top_n}
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  TENDENCIA SEMANAL  (Requerimiento 9)
#  Nota: como RunDate es fijo, esta consulta devolverá una sola fila.
# ─────────────────────────────────────────────────────────────
def tendencia_semanal(engine) -> pd.DataFrame:
    sql = """
    SELECT
        t.anio                          AS Año,
        t.semana                        AS Semana_ISO,
        t.run_date                      AS Fecha,
        COUNT(*)                        AS N_Propiedades,
        ROUND(AVG(f.precio_sqft),  2)   AS Precio_Sqft_Prom,
        ROUND(AVG(f.listing_age),  1)   AS Dias_Mercado_Prom,
        SUM(f.es_critico)               AS N_Criticas
    FROM FACT_LISTINGS f
    JOIN DIM_TIEMPO t ON f.tiempo_id = t.tiempo_id
    GROUP BY t.anio, t.semana, t.run_date
    ORDER BY t.anio, t.semana
    """
    return query(engine, sql)


# ─────────────────────────────────────────────────────────────
#  EXPORTAR A EXCEL
# ─────────────────────────────────────────────────────────────
def exportar_excel(resultados: dict, ruta_output: str) -> None:
    """
    Exporta todos los DataFrames a un Excel con múltiples hojas
    y formato profesional.
    """
    with pd.ExcelWriter(ruta_output, engine="openpyxl") as writer:
        for hoja, df in resultados.items():
            df.to_excel(writer, sheet_name=hoja[:31], index=False)

            # Aplicar formato básico
            ws = writer.sheets[hoja[:31]]
            from openpyxl.styles import PatternFill, Font, Alignment, Border, Side

            header_fill = PatternFill("solid", fgColor="1F4E79")
            header_font = Font(bold=True, color="FFFFFF", size=10)
            alt_fill    = PatternFill("solid", fgColor="DEEAF1")
            border      = Border(
                left  =Side(style="thin", color="C0C0C0"),
                right =Side(style="thin", color="C0C0C0"),
                top   =Side(style="thin", color="C0C0C0"),
                bottom=Side(style="thin", color="C0C0C0"),
            )

            for col_idx, cell in enumerate(ws[1], 1):
                cell.fill      = header_fill
                cell.font      = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border    = border

            for row_idx, row in enumerate(ws.iter_rows(min_row=2), 2):
                fill = alt_fill if row_idx % 2 == 0 else PatternFill()
                for cell in row:
                    cell.fill      = fill
                    cell.border    = border
                    cell.alignment = Alignment(horizontal="left")

            # Autoajustar ancho de columnas
            for col in ws.columns:
                max_len = max((len(str(c.value or "")) for c in col), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    print(f"\n  ✅  Reporte exportado → {ruta_output}")


# ─────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Análisis KPI — Dashboard BI Inmobiliario EE.UU."
    )
    parser.add_argument("--db",     default="dw_inmobiliario.db",
                        help="Ruta al Data Warehouse SQLite")
    parser.add_argument("--output", default="reporte_kpi.xlsx",
                        help="Ruta del Excel de salida")
    args = parser.parse_args()

    print("\n" + "╔" + "═"*58 + "╗")
    print("║   Análisis KPI — Dashboard BI Inmobiliario EE.UU.      ║")
    print("╚" + "═"*58 + "╝")

    engine = conectar(args.db)

    # ── KPIs Principales ─────────────────────────────────────
    print("\n  [KPIs Principales]")
    kpis = kpis_principales(engine)
    print(f"    Total propiedades       : {kpis['total_propiedades']:>12,.0f}")
    print(f"    Precio/sqft promedio    : ${kpis['precio_sqft_prom']:>11,.2f}")
    print(f"    Precio venta promedio   : ${kpis['precio_venta_prom']:>11,.0f}")
    print(f"    Listing age promedio    : {kpis['listing_age_prom']:>12.1f} días  ← KPI PRINCIPAL")
    print(f"    Listing age mediana     : {kpis['listing_age_mediana']:>12.1f} días")
    print(f"    Propiedades críticas    : {kpis['total_criticas']:>12,.0f}  ({kpis['pct_criticas']}%)")
    print(f"    Propiedades Zillow      : {kpis['total_zillow']:>12,.0f}  ({kpis['pct_zillow']}%)")

    # Advertencia sobre la limitación de listing_age si todos son cero
    if kpis['listing_age_prom'] == 0.0:
        print("\n  ⚠️  ADVERTENCIA: El dataset original no proporciona días reales en mercado")
        print("     (listing_age = -1). Se ha imputado a 0. El KPI de rotación no es representativo.")

    # ── Ejecutar todos los análisis ───────────────────────────
    print("\n  [Ejecutando consultas analíticas...]")
    resultados = {
        "Top Estados"         : top_estados(engine),
        "Benchmark Zillow"    : benchmark_zillow(engine),
        "Análisis Antigüedad" : analisis_antiguedad(engine),
        "Perfil Ideal"        : perfil_ideal(engine),
        "Rendimiento Agencias": rendimiento_agencias(engine),
        "Rendimiento Agentes" : rendimiento_agentes(engine),
        "Críticas (Top 100)"  : propiedades_criticas(engine, top_n=100),
        "Tendencia Semanal"   : tendencia_semanal(engine),
    }

    for nombre, df in resultados.items():
        print(f"    ✅  {nombre:<28} → {len(df):>6,} filas")

    # Si la tendencia semanal tiene solo una fila, lo notificamos
    if len(resultados["Tendencia Semanal"]) == 1:
        print("\n  ℹ️  NOTA: La tendencia semanal muestra un solo punto porque")
        print("     todas las propiedades tienen la misma fecha (RunDate).")

    # ── Exportar ─────────────────────────────────────────────
    exportar_excel(resultados, args.output)


if __name__ == "__main__":
    main()