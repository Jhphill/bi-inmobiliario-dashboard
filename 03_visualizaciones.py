"""
=============================================================
  Script 3 — Visualizaciones Estáticas (Matplotlib/Seaborn)
  Proyecto: Dashboard BI Inmobiliario EE.UU.
  UNIVALLE – Ingeniería de Datos – Business Intelligence
=============================================================
  Uso:
      python 03_visualizaciones.py --db dw_inmobiliario.db --output_dir ./graficos

  Genera archivos PNG de alta resolución para insertar en el
  reporte PDF o en presentaciones del proyecto.

  Requisitos:
      pip install matplotlib seaborn sqlalchemy pandas folium
"""

import argparse
import os
import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import seaborn as sns
from sqlalchemy import create_engine, text

# ─── Paleta corporativa ──────────────────────────────────────
BLUE_DARK   = "#1F4E79"
BLUE_MID    = "#2E75B6"
BLUE_LIGHT  = "#BDD7EE"
BLUE_VERY   = "#DEEAF1"
RED         = "#C00000"
GREEN       = "#375623"
ORANGE      = "#E36C0A"
GRAY        = "#7F7F7F"

CORP_PALETTE = [BLUE_DARK, BLUE_MID, BLUE_LIGHT, RED, GREEN, ORANGE, GRAY,
                "#4472C4", "#70AD47", "#FF0000"]

def setup_style():
    plt.rcParams.update({
        "font.family"       : "DejaVu Sans",
        "axes.spines.top"   : False,
        "axes.spines.right" : False,
        "axes.titlesize"    : 13,
        "axes.titleweight"  : "bold",
        "axes.titlecolor"   : BLUE_DARK,
        "axes.labelcolor"   : BLUE_DARK,
        "axes.labelsize"    : 10,
        "xtick.labelsize"   : 9,
        "ytick.labelsize"   : 9,
        "figure.facecolor"  : "white",
        "axes.facecolor"    : "#FAFAFA",
        "grid.color"        : "#E0E0E0",
        "grid.linestyle"    : "--",
        "grid.linewidth"    : 0.6,
    })


def conectar(ruta_db: str):
    return create_engine(f"sqlite:///{ruta_db}", echo=False)


def q(engine, sql: str) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 1: KPIs Dashboard (panel de tarjetas)
# ─────────────────────────────────────────────────────────────
def grafico_kpi_cards(engine, out_dir: str):
    row = q(engine, """
        SELECT COUNT(*) total, ROUND(AVG(precio_sqft),2) sqft,
               ROUND(AVG(listing_age),1) age,
               SUM(es_critico) criticas,
               ROUND(SUM(es_critico)*100.0/COUNT(*),2) pct_crit,
               SUM(es_zillow) zillow
        FROM FACT_LISTINGS
    """).iloc[0]

    fig, axes = plt.subplots(1, 4, figsize=(14, 3.5))
    fig.suptitle("KPIs Principales — Dashboard Inmobiliario EE.UU.",
                 fontsize=14, fontweight="bold", color=BLUE_DARK, y=1.02)

    cards = [
        (BLUE_DARK,  "KPI PRINCIPAL\nRotación",  f"{row['age']} días",    "Listing Age Promedio"),
        (BLUE_MID,   "Precio / Sqft",            f"${row['sqft']:,.0f}",  "Precio promedio por pie²"),
        (RED,        "Propiedades Críticas",      f"{int(row['criticas']):,}", f"{row['pct_crit']}% del total"),
        (GRAY,       "Total en Cartera",          f"{int(row['total']):,}", "Listados activos"),
    ]

    for ax, (color, titulo, valor, subtitulo) in zip(axes, cards):
        ax.set_facecolor(color)
        ax.text(0.5, 0.75, titulo,  ha="center", va="center", fontsize=9,
                fontweight="bold", color="white", transform=ax.transAxes)
        ax.text(0.5, 0.45, valor,   ha="center", va="center", fontsize=22,
                fontweight="bold", color="white", transform=ax.transAxes)
        ax.text(0.5, 0.18, subtitulo, ha="center", va="center", fontsize=8,
                color="#DDDDDD", transform=ax.transAxes)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_visible(False)

    plt.tight_layout()
    path = os.path.join(out_dir, "01_kpi_cards.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  01_kpi_cards.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 2: Top 10 estados por precio/sqft
# ─────────────────────────────────────────────────────────────
def grafico_top_estados(engine, out_dir: str):
    df = q(engine, """
        SELECT u.state Estado,
               ROUND(AVG(f.precio_sqft),2)  Precio_Sqft,
               ROUND(AVG(f.listing_age),1)  Dias_Prom,
               COUNT(*) N
        FROM FACT_LISTINGS f
        JOIN DIM_UBICACION u ON f.ubicacion_id = u.ubicacion_id
        GROUP BY u.state HAVING N >= 200
        ORDER BY Precio_Sqft DESC LIMIT 10
    """)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Barras: precio/sqft
    colors = [BLUE_DARK if i == 0 else BLUE_MID if i < 3 else BLUE_LIGHT
              for i in range(len(df))]
    bars = ax1.barh(df["Estado"][::-1], df["Precio_Sqft"][::-1],
                    color=colors[::-1], edgecolor="white", linewidth=0.5)
    for bar, val in zip(bars, df["Precio_Sqft"][::-1]):
        ax1.text(bar.get_width() + 2, bar.get_y() + bar.get_height()/2,
                 f"${val:,.0f}", va="center", fontsize=8, color=BLUE_DARK)
    ax1.set_title("Top 10 Estados — Precio Promedio / Sqft")
    ax1.set_xlabel("USD por pie cuadrado")
    ax1.axvline(df["Precio_Sqft"].mean(), color=RED, linestyle="--",
                linewidth=1.2, label=f"Promedio: ${df['Precio_Sqft'].mean():,.0f}")
    ax1.legend(fontsize=8)

    # Scatter: precio vs días en mercado
    sc = ax2.scatter(df["Dias_Prom"], df["Precio_Sqft"],
                     c=df["Precio_Sqft"], cmap="Blues", s=150,
                     edgecolors=BLUE_DARK, linewidths=0.8, zorder=5)
    for _, row in df.iterrows():
        ax2.annotate(row["Estado"], (row["Dias_Prom"], row["Precio_Sqft"]),
                     textcoords="offset points", xytext=(5, 3), fontsize=7)
    ax2.axvline(90, color=RED, linestyle="--", linewidth=1,
                label="Umbral crítico (90d)")
    ax2.set_title("Precio/Sqft vs. Velocidad de Venta")
    ax2.set_xlabel("Días promedio en mercado")
    ax2.set_ylabel("Precio / Sqft (USD)")
    ax2.legend(fontsize=8)
    plt.colorbar(sc, ax=ax2, label="Precio/sqft")

    plt.tight_layout()
    path = os.path.join(out_dir, "02_top_estados.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  02_top_estados.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 3: Benchmark Zillow vs. Mercado
# ─────────────────────────────────────────────────────────────
def grafico_zillow(engine, out_dir: str):
    df = q(engine, """
        SELECT
            CASE WHEN es_zillow=1 THEN 'Zillow' ELSE 'Mercado General' END Seg,
            COUNT(*) N,
            ROUND(AVG(precio_sqft),2) Sqft,
            ROUND(AVG(precio_venta),0) Precio,
            ROUND(AVG(listing_age),1) Dias,
            ROUND(SUM(es_critico)*100.0/COUNT(*),2) PctCrit
        FROM FACT_LISTINGS GROUP BY es_zillow
    """)

    metrics = ["Sqft", "Precio", "Dias", "PctCrit"]
    labels  = ["Precio/Sqft\n(USD)", "Precio Total\n(USD)", "Días en\nMercado", "% Propiedades\nCríticas"]

    fig, axes = plt.subplots(1, 4, figsize=(14, 4))
    fig.suptitle("Benchmark Competitivo: Mercado General vs. Zillow",
                 fontsize=13, fontweight="bold", color=BLUE_DARK)

    palette = {m: c for m, c in zip(df["Seg"], [BLUE_MID, RED])}
    colors  = [BLUE_MID, RED]

    for ax, metric, label in zip(axes, metrics, labels):
        vals = df.set_index("Seg")[metric]
        bars = ax.bar(vals.index, vals.values, color=colors[:len(vals)],
                      edgecolor="white", width=0.5)
        for bar, val in zip(bars, vals.values):
            fmt = f"${val:,.0f}" if metric in ["Sqft","Precio"] else f"{val:.1f}"
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(vals)*0.01,
                    fmt, ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.set_title(label, fontsize=9)
        ax.set_xticks(range(len(vals)))
        ax.set_xticklabels(vals.index, fontsize=8)
        ax.yaxis.set_visible(False)

    plt.tight_layout()
    path = os.path.join(out_dir, "03_benchmark_zillow.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  03_benchmark_zillow.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 4: Distribución de Listing Age (histograma + críticas)
# ─────────────────────────────────────────────────────────────
def grafico_listing_age(engine, out_dir: str):
    df = q(engine, """
        SELECT listing_age, es_zillow
        FROM FACT_LISTINGS
        WHERE listing_age >= 0 AND listing_age <= 400
    """)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Histograma
    ax1.hist(df[df["es_zillow"]==0]["listing_age"], bins=50,
             color=BLUE_MID, alpha=0.7, label="Mercado General", edgecolor="white")
    ax1.hist(df[df["es_zillow"]==1]["listing_age"], bins=50,
             color=RED, alpha=0.6, label="Zillow", edgecolor="white")
    ax1.axvline(90, color="black", linestyle="--", linewidth=1.5,
                label="Umbral crítico (90 días)")
    ax1.set_title("Distribución del Listing Age")
    ax1.set_xlabel("Días en el mercado")
    ax1.set_ylabel("Frecuencia")
    ax1.legend(fontsize=8)

    # Boxplot por segmento
    data = [df[df["es_zillow"]==0]["listing_age"].values,
            df[df["es_zillow"]==1]["listing_age"].values]
    bp = ax2.boxplot(data, labels=["Mercado General", "Zillow"],
                     patch_artist=True, notch=False,
                     medianprops=dict(color="white", linewidth=2))
    bp["boxes"][0].set_facecolor(BLUE_MID)
    if len(bp["boxes"]) > 1:
        bp["boxes"][1].set_facecolor(RED)
    ax2.axhline(90, color="black", linestyle="--", linewidth=1.2,
                label="Umbral crítico (90d)")
    ax2.set_title("Boxplot Listing Age por Segmento")
    ax2.set_ylabel("Días en el mercado")
    ax2.legend(fontsize=8)

    plt.tight_layout()
    path = os.path.join(out_dir, "04_listing_age.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  04_listing_age.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 5: Perfil ideal (heatmap habitaciones vs baños)
# ─────────────────────────────────────────────────────────────
def grafico_perfil_ideal(engine, out_dir: str):
    df = q(engine, """
        SELECT p.bedroom_number Hab, p.bathroom_number Ban,
               COUNT(*) N, ROUND(AVG(f.precio_sqft),2) Sqft
        FROM FACT_LISTINGS f
        JOIN DIM_PROPIEDAD p ON f.propiedad_id = p.propiedad_id
        WHERE p.bedroom_number BETWEEN 1 AND 6
          AND p.bathroom_number BETWEEN 1 AND 5
        GROUP BY Hab, Ban
    """)

    pivot_n    = df.pivot(index="Ban", columns="Hab", values="N").fillna(0)
    pivot_sqft = df.pivot(index="Ban", columns="Hab", values="Sqft").fillna(0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Perfil de Propiedad: Habitaciones vs. Baños",
                 fontsize=13, fontweight="bold", color=BLUE_DARK)

    sns.heatmap(pivot_n.astype(int), ax=ax1, cmap="Blues", annot=True,
                fmt=",d", linewidths=0.5, cbar_kws={"label": "N° Propiedades"},
                annot_kws={"size": 8})
    ax1.set_title("Volumen de Propiedades")
    ax1.set_xlabel("Habitaciones"); ax1.set_ylabel("Baños")

    # Resaltar celda 2-3 hab / 2 baños (perfil ideal)
    for hab_idx, hab in enumerate(pivot_n.columns):
        for ban_idx, ban in enumerate(pivot_n.index):
            if ban in [2] and hab in [2, 3]:
                ax1.add_patch(plt.Rectangle(
                    (hab_idx, ban_idx), 1, 1,
                    fill=False, edgecolor=RED, linewidth=3
                ))

    sns.heatmap(pivot_sqft, ax=ax2, cmap="YlOrRd", annot=True,
                fmt=".0f", linewidths=0.5,
                cbar_kws={"label": "Precio/Sqft (USD)"},
                annot_kws={"size": 8})
    ax2.set_title("Precio Promedio por Sqft")
    ax2.set_xlabel("Habitaciones"); ax2.set_ylabel("Baños")

    # Nota: cuadro rojo = perfil ideal (req. 7)
    patch = mpatches.Patch(edgecolor=RED, facecolor="none", linewidth=2,
                           label="Perfil ideal (2–3 hab / 2 baños)")
    ax1.legend(handles=[patch], loc="upper right", fontsize=7)

    plt.tight_layout()
    path = os.path.join(out_dir, "05_perfil_ideal.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  05_perfil_ideal.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 6: Rendimiento de Agencias (top 10)
# ─────────────────────────────────────────────────────────────
def grafico_agencias(engine, out_dir: str):
    df = q(engine, """
        SELECT a.agency_name Agencia,
               COUNT(*) N,
               ROUND(AVG(f.listing_age),1) Dias,
               ROUND(AVG(f.precio_sqft),2) Sqft,
               ROUND(SUM(f.es_critico)*100.0/COUNT(*),1) PctCrit
        FROM FACT_LISTINGS f
        JOIN DIM_AGENCIA a ON f.agencia_id = a.agencia_id
        WHERE a.agency_name != 'Sin Agencia'
        GROUP BY a.agency_name HAVING N >= 100
        ORDER BY Dias ASC LIMIT 10
    """)

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    fig.suptitle("Rendimiento de Top 10 Agencias",
                 fontsize=13, fontweight="bold", color=BLUE_DARK)

    # Lollipop: velocidad de venta
    colors = [GREEN if d < 60 else (BLUE_MID if d < 90 else RED)
              for d in df["Dias"]]
    axes[0].hlines(df["Agencia"], 0, df["Dias"], color="#CCCCCC", linewidth=1.5)
    axes[0].scatter(df["Dias"], df["Agencia"], color=colors, s=80, zorder=5)
    axes[0].axvline(90, color=RED, linestyle="--", linewidth=1.2, label="Crítico (90d)")
    for _, row in df.iterrows():
        axes[0].text(row["Dias"]+0.5, row["Agencia"], f"{row['Dias']}d",
                     va="center", fontsize=7)
    axes[0].set_title("Velocidad de Venta (días)")
    axes[0].set_xlabel("Días promedio en mercado")
    axes[0].legend(fontsize=7)

    # Barras: precio/sqft
    cmap = plt.cm.get_cmap("Blues", len(df))
    for i, (_, row) in enumerate(df.iterrows()):
        axes[1].barh(row["Agencia"], row["Sqft"],
                     color=cmap(i/(len(df)-1) + 0.3), edgecolor="white")
        axes[1].text(row["Sqft"]+0.5, row["Agencia"],
                     f"${row['Sqft']:,.0f}", va="center", fontsize=7)
    axes[1].set_title("Precio Promedio / Sqft (USD)")

    # Barras: % críticas
    crit_colors = [GREEN if p < 5 else (ORANGE if p < 10 else RED)
                   for p in df["PctCrit"]]
    axes[2].barh(df["Agencia"], df["PctCrit"],
                 color=crit_colors, edgecolor="white")
    axes[2].axvline(10, color="black", linestyle="--",
                    linewidth=1, label="Umbral 10%")
    for _, row in df.iterrows():
        axes[2].text(row["PctCrit"]+0.1, row["Agencia"],
                     f"{row['PctCrit']}%", va="center", fontsize=7)
    axes[2].set_title("% Propiedades Críticas (>90d)")
    axes[2].legend(fontsize=7)

    plt.tight_layout()
    path = os.path.join(out_dir, "06_rendimiento_agencias.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  06_rendimiento_agencias.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 7: Mapa de dispersión geográfica (EE.UU.)
# ─────────────────────────────────────────────────────────────
def grafico_mapa_scatter(engine, out_dir: str):
    """
    Scatter geográfico de propiedades (muestra de 10k) coloreado
    por precio/sqft. Sirve como proxy del mapa de calor.
    """
    df = q(engine, """
        SELECT u.latitude, u.longitude, f.precio_sqft, f.es_zillow
        FROM FACT_LISTINGS f
        JOIN DIM_UBICACION u ON f.ubicacion_id = u.ubicacion_id
        WHERE u.latitude BETWEEN 24 AND 50
          AND u.longitude BETWEEN -125 AND -65
          AND f.precio_sqft > 0
        ORDER BY RANDOM() LIMIT 15000
    """)

    fig, ax = plt.subplots(figsize=(14, 7))
    ax.set_facecolor("#EAF4FB")
    ax.set_xlim(-128, -63); ax.set_ylim(23, 50)

    # Propiedades mercado
    sc = ax.scatter(
        df[df["es_zillow"]==0]["longitude"],
        df[df["es_zillow"]==0]["latitude"],
        c=df[df["es_zillow"]==0]["precio_sqft"],
        cmap="YlOrRd", s=4, alpha=0.5, vmin=0, vmax=800
    )
    # Propiedades Zillow
    ax.scatter(
        df[df["es_zillow"]==1]["longitude"],
        df[df["es_zillow"]==1]["latitude"],
        color=BLUE_DARK, s=8, alpha=0.6, marker="^", label="Zillow"
    )

    plt.colorbar(sc, ax=ax, label="Precio / Sqft (USD)", shrink=0.6)
    ax.set_title("Distribución Geográfica de Propiedades — EE.UU.\n"
                 "Color: Precio/Sqft  |  Triángulo: Propiedades Zillow",
                 fontsize=12, fontweight="bold", color=BLUE_DARK)
    ax.set_xlabel("Longitud"); ax.set_ylabel("Latitud")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(out_dir, "07_mapa_scatter.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  ✅  07_mapa_scatter.png")


# ─────────────────────────────────────────────────────────────
#  GRÁFICO 8: Mapa de calor interactivo con Folium
# ─────────────────────────────────────────────────────────────
def grafico_heatmap_folium(engine, out_dir: str):
    """
    Genera un mapa HTML interactivo con heatmap de densidad
    y marcadores de propiedades críticas.
    """
    try:
        import folium
        from folium.plugins import HeatMap, MarkerCluster
    except ImportError:
        print("  ⚠️   folium no instalado. Ejecutar: pip install folium")
        print("       Omitiendo mapa interactivo.")
        return

    df = q(engine, """
        SELECT u.latitude lat, u.longitude lon, f.precio_sqft sqft,
               f.es_critico, f.es_zillow
        FROM FACT_LISTINGS f
        JOIN DIM_UBICACION u ON f.ubicacion_id = u.ubicacion_id
        WHERE u.latitude BETWEEN 24 AND 50
          AND u.longitude BETWEEN -125 AND -65
          AND f.precio_sqft > 0
        ORDER BY RANDOM() LIMIT 30000
    """)

    mapa = folium.Map(
        location=[39.5, -98.35],
        zoom_start=4,
        tiles="CartoDB positron"
    )

    # Heatmap de densidad
    heat_data = df[["lat", "lon", "sqft"]].values.tolist()
    HeatMap(
        heat_data,
        min_opacity=0.3,
        radius=10,
        blur=12,
        gradient={0.2: "#1F4E79", 0.5: "#2E75B6", 0.8: "orange", 1.0: "red"},
        name="Mapa de Calor — Precio/Sqft"
    ).add_to(mapa)

    # Clúster de propiedades críticas
    cluster = MarkerCluster(name="Propiedades Críticas (>90d)").add_to(mapa)
    criticas = df[df["es_critico"] == 1].head(500)
    for _, row in criticas.iterrows():
        folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=4,
            color="#C00000",
            fill=True,
            fill_color="#C00000",
            fill_opacity=0.7,
            tooltip=f"Crítica | ${row['sqft']:.0f}/sqft"
        ).add_to(cluster)

    folium.LayerControl().add_to(mapa)

    path = os.path.join(out_dir, "08_heatmap_interactivo.html")
    mapa.save(path)
    print(f"  ✅  08_heatmap_interactivo.html  (abrir en navegador)")


# ─────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Visualizaciones — Dashboard BI Inmobiliario EE.UU."
    )
    parser.add_argument("--db",         default="dw_inmobiliario.db")
    parser.add_argument("--output_dir", default="./graficos")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    setup_style()

    print("\n" + "╔" + "═"*58 + "╗")
    print("║   Generando Visualizaciones — BI Inmobiliario EE.UU.   ║")
    print("╚" + "═"*58 + "╝\n")

    engine = conectar(args.db)

    grafico_kpi_cards(engine,     args.output_dir)
    grafico_top_estados(engine,   args.output_dir)
    grafico_zillow(engine,        args.output_dir)
    grafico_listing_age(engine,   args.output_dir)
    grafico_perfil_ideal(engine,  args.output_dir)
    grafico_agencias(engine,      args.output_dir)
    grafico_mapa_scatter(engine,  args.output_dir)
    grafico_heatmap_folium(engine, args.output_dir)

    print(f"\n  🏁  Todos los gráficos guardados en: {args.output_dir}/\n")


if __name__ == "__main__":
    main()
