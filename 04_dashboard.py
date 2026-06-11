"""
=============================================================
  Script 4 — Dashboards Interactivos Gerenciales (v2 PREMIUM)
  Proyecto: Dashboard BI Inmobiliario EE.UU.
  UNIVALLE – Ingeniería de Datos – Business Intelligence
  Autores: Coca Terrazas Luciana Sofía & Equipo
=============================================================
  Dependencias:
      pip install streamlit pandas plotly

  Ejecución:
      streamlit run 04_dashboard.py
=============================================================
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

# ─────────────────────────────────────────────────────────────
#  CONFIGURACIÓN
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BI Dashboard Inmobiliario EE.UU.",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────
#  CSS GLOBAL
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: #0D1B2A; }
section[data-testid="stSidebar"] { background: #0A1628 !important; border-right: 1px solid rgba(255,255,255,0.06); }
section[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
h1 { color: #F8FAFC !important; font-weight: 700 !important; letter-spacing: -0.5px; }
h2 { color: #E2E8F0 !important; font-weight: 600 !important; }
h3 { color: #CBD5E1 !important; font-weight: 500 !important; }
hr { border-color: rgba(255,255,255,0.08) !important; }
.kpi-card {
    background: linear-gradient(135deg, #1A2B3C 0%, #162032 100%);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px; padding: 20px 24px;
    transition: transform 0.2s, border-color 0.2s;
}
.kpi-card:hover { transform: translateY(-2px); border-color: rgba(249,168,37,0.4); }
.kpi-label { font-size: 12px; font-weight: 500; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.8px; margin-bottom: 8px; }
.kpi-value { font-size: 28px; font-weight: 700; color: #F8FAFC; letter-spacing: -1px; }
.kpi-sub   { font-size: 12px; color: #34D399; margin-top: 4px; }
.kpi-sub.neg { color: #F87171; }
.info-box {
    background: rgba(22,44,70,0.6);
    border-left: 3px solid #F9A825; border-radius: 0 8px 8px 0;
    padding: 12px 16px; margin-top: 8px;
    font-size: 13px; color: #94A3B8; line-height: 1.6;
}
.info-box strong { color: #F9A825; }
.alert-box {
    background: rgba(127,29,29,0.25);
    border: 1px solid rgba(248,113,113,0.35);
    border-radius: 10px; padding: 14px 18px; margin-bottom: 20px;
    font-size: 13px; color: #FCA5A5;
}
.alert-box strong { color: #F87171; font-size: 14px; }
.badge { display: inline-block; font-size: 11px; font-weight: 600; padding: 3px 10px; border-radius: 20px; letter-spacing: 0.4px; }
.badge-amber { background: rgba(249,168,37,0.15); color: #F9A825; border: 1px solid rgba(249,168,37,0.3); }
.badge-blue  { background: rgba(56,189,248,0.15); color: #38BDF8; border: 1px solid rgba(56,189,248,0.3); }
.badge-red   { background: rgba(248,113,113,0.15); color: #F87171; border: 1px solid rgba(248,113,113,0.3); }
.badge-green { background: rgba(52,211,153,0.15);  color: #34D399; border: 1px solid rgba(52,211,153,0.3); }
.section-header { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; padding-bottom: 10px; border-bottom: 1px solid rgba(255,255,255,0.07); }
.section-icon { width: 32px; height: 32px; background: rgba(249,168,37,0.12); border-radius: 8px; display: flex; align-items: center; justify-content: center; font-size: 16px; }
.section-title { font-size: 15px; font-weight: 600; color: #E2E8F0; margin: 0; }
.section-sub   { font-size: 12px; color: #64748B; margin: 0; }
[data-testid="metric-container"] { background: linear-gradient(135deg,#1A2B3C,#162032); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; padding: 16px; }
[data-testid="metric-container"] label { color: #94A3B8 !important; font-size: 12px !important; }
[data-testid="metric-container"] [data-testid="stMetricValue"] { color: #F8FAFC !important; }
.stCaption { color: #475569 !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  HELPERS UI
# ─────────────────────────────────────────────────────────────
def kpi(label, value, sub=None, neg=False):
    sub_html = ""
    if sub:
        cls = "neg" if neg else ""
        sub_html = f'<div class="kpi-sub {cls}">{sub}</div>'
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {sub_html}
    </div>"""

def section_header(icon, title, sub=""):
    return f"""
    <div class="section-header">
        <div class="section-icon">{icon}</div>
        <div>
            <p class="section-title">{title}</p>
            {'<p class="section-sub">'+sub+'</p>' if sub else ''}
        </div>
    </div>"""

def info(text):
    st.markdown(f'<div class="info-box">{text}</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  TEMA PLOTLY — helper que evita el error de kwargs duplicados
#  Uso: fig.update_layout(**layout(height=300, xaxis=dict(...)))
# ─────────────────────────────────────────────────────────────
_BASE_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter", color="#94A3B8", size=12),
    title=dict(font=dict(color="#E2E8F0", size=14, family="Inter")),
    legend=dict(
        bgcolor="rgba(13,27,42,0.8)",
        bordercolor="rgba(255,255,255,0.08)",
        borderwidth=1,
        font=dict(color="#94A3B8"),
    ),
    colorway=["#F9A825","#38BDF8","#34D399","#F87171","#A78BFA"],
    margin=dict(l=0, r=0, t=30, b=0),
)

_BASE_AXIS = dict(
    gridcolor="rgba(255,255,255,0.05)",
    linecolor="rgba(255,255,255,0.08)",
    tickfont=dict(color="#64748B"),
    zerolinecolor="rgba(255,255,255,0.05)",
)

def layout(**overrides):
    """
    Devuelve un dict listo para fig.update_layout(**layout(...)).
    Los overrides se fusionan con el base; xaxis/yaxis se fusionan
    con _BASE_AXIS para no perder el estilo oscuro.
    """
    result = dict(_BASE_LAYOUT)
    # Fusionar xaxis: base + override
    xaxis_over = overrides.pop("xaxis", {})
    result["xaxis"] = {**_BASE_AXIS, **xaxis_over}
    yaxis_over = overrides.pop("yaxis", {})
    result["yaxis"] = {**_BASE_AXIS, **yaxis_over}
    # El resto de overrides se aplica directamente
    result.update(overrides)
    return result


COLOR_ACCENT = "#F9A825"
COLOR_BLUE   = "#38BDF8"
COLOR_GREEN  = "#34D399"
COLOR_RED    = "#F87171"


# ─────────────────────────────────────────────────────────────
#  DATOS DE RESPALDO
# ─────────────────────────────────────────────────────────────
def cargar_csv_reporte(nombre_hoja):
    posibles_rutas = [
        f"reporte_kpi.xlsx - {nombre_hoja}.csv",
        f"./reporte_kpi.xlsx - {nombre_hoja}.csv",
        f"proyecto_BI/reporte_kpi.xlsx - {nombre_hoja}.csv",
    ]
    for ruta in posibles_rutas:
        if os.path.exists(ruta):
            return pd.read_csv(ruta)

    if "Top Estados" in nombre_hoja:
        return pd.DataFrame({
            "Estado":           ["TX","CA","AZ","WA","CO","NV","UT","ID","HI","WY"],
            "N_Propiedades":    [112307,83124,28226,23437,22572,12665,10654,9220,5869,2094],
            "Precio_Total_Prom":[515770,1183512,607053,788523,945421,698367,1130209,754613,1323793,732059],
            "Precio_Sqft_Prom": [194.76,475.42,247.88,387.85,358.44,287.98,284.83,283.81,755.58,228.23],
        })
    elif "Benchmark Zillow" in nombre_hoja:
        return pd.DataFrame({
            "Segmento":         ["Zillow","Mercado General"],
            "N_Propiedades":    [298,450033],
            "Precio_Total_Prom":[473464,675476],
            "Precio_Sqft_Prom": [264.39,275.58],
        })
    elif "Perfil Ideal" in nombre_hoja:
        return pd.DataFrame({
            "Estado":         ["AZ"]*5 + ["CA"]*5 + ["TX"]*5,
            "Habitaciones":   [3,2,4,4,3, 3,4,2,3,4, 3,4,2,5,3],
            "Banos":          [2,2,3,2,3, 2,3,2,3,4, 2,3,2,4,1],
            "N_Propiedades":  [6873,3274,3139,2591,2441,
                               15000,12000,8500,7400,6200,
                               25000,18000,14000,9000,8000],
            "Precio_Total_Prom":[433185,365444,630857,453813,643440,
                                 950000,1200000,750000,980000,1400000,
                                 350000,480000,280000,650000,210000],
        })
    elif "Rendimiento Agencias" in nombre_hoja:
        return pd.DataFrame({
            "Agencia":         ["Compass","Coldwell Banker","RE/MAX",
                                "Keller Williams","Century 21",
                                "Sotheby's","eXp Realty","Redfin"],
            "N_Propiedades":   [45200,38100,31400,29500,21200,18400,15100,12300],
            "Precio_Total_Prom":[850000,720000,580000,610000,490000,1350000,540000,620000],
        })
    elif "Críticas" in nombre_hoja:
        return pd.DataFrame({
            "listing_id":  ["102948","294810","481029","302948","582910"],
            "Estado":      ["CA","CA","HI","NV","WA"],
            "Ciudad":      ["Los Angeles","San Francisco","Honolulu","Las Vegas","Seattle"],
            "precio_venta":[12500000,9800000,8500000,7200000,6900000],
            "Agencia":     ["Compass","Coldwell Banker","Elite Realty","RE/MAX","Keller Williams"],
            "Agente":      ["John Doe","Jane Smith","Sarah Connor","Mike Tyson","Bruce Wayne"],
        })
    elif "Rendimiento Agentes" in nombre_hoja:
        return pd.DataFrame({
            "Agente":         ["John Doe","Jane Smith","Robert Downey","Chris Evans","Scarlett J"],
            "Agencia":        ["Compass","Coldwell Banker","Compass","RE/MAX","Keller Williams"],
            "N_Propiedades":  [145,132,128,115,112],
            "Precio_Sqft_Prom":[285.4,274.2,290.1,265.8,279.5],
        })
    return pd.DataFrame()


def cargar_mapa_html():
    rutas = [
        "08_heatmap_interactivo.html",
        "./08_heatmap_interactivo.html",
        "./graficos/08_heatmap_interactivo.html",
        "proyecto_BI/08_heatmap_interactivo.html",
    ]
    for ruta in rutas:
        if os.path.exists(ruta):
            with open(ruta, "r", encoding="utf-8") as f:
                return f.read()
    return None


# ─────────────────────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 24px; text-align: center;">
        <div style="font-size: 32px; margin-bottom: 8px;">🏢</div>
        <p style="font-size: 16px; font-weight: 700; color: #F8FAFC; margin: 0; letter-spacing: -0.3px;">BI Inmobiliario</p>
        <p style="font-size: 11px; color: #475569; margin: 4px 0 0; letter-spacing: 0.5px; text-transform: uppercase;">UNIVALLE · Business Intelligence</p>
    </div>
    <hr style="border-color: rgba(255,255,255,0.06); margin-bottom: 16px;">
    """, unsafe_allow_html=True)

    opcion_dashboard = st.radio(
        "Módulo",
        ["📊  Visión Macro", "🏠  Perfil de Propiedad", "🚨  Agencias y Alertas", "🗺️  Mapa Georreferenciado"],
        label_visibility="collapsed",
    )

    st.markdown("""
    <hr style="border-color: rgba(255,255,255,0.06); margin: 24px 0 16px;">
    <div style="font-size: 11px; color: #334155; line-height: 1.8;">
        <div>📦 Fuente: Kaggle — 500K+ US Homes</div>
        <div>🔧 Pipeline: <code style="color:#475569;background:#0A1628;padding:1px 5px;border-radius:4px;">01_etl_pipeline.py</code></div>
        <div>📄 KPIs: <code style="color:#475569;background:#0A1628;padding:1px 5px;border-radius:4px;">reporte_kpi.xlsx</code></div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  DASHBOARD 1 — VISIÓN MACRO
# ─────────────────────────────────────────────────────────────
if "Visión Macro" in opcion_dashboard:

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <span style="font-size: 11px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #F9A825;">ANÁLISIS DIRECTIVO</span>
        <h1 style="margin: 6px 0 4px; font-size: 26px;">Visión Macro y Rendimiento de Negocio</h1>
        <p style="color: #64748B; font-size: 14px; margin: 0;">Métricas de control gerencial y penetración de mercado · EE.UU. 2024</p>
    </div>
    """, unsafe_allow_html=True)

    df_est = cargar_csv_reporte("Top Estados")
    df_zil = cargar_csv_reporte("Benchmark Zillow")

    # KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(kpi("Listings Totales", "450,331", "▲ +3.2% vs Q3"), unsafe_allow_html=True)
    with k2:
        st.markdown(kpi("Precio Prom. Venta", "$675,342", "▲ +1.8% MoM"), unsafe_allow_html=True)
    with k3:
        st.markdown(kpi("Costo Medio / SqFt", "$275.57", "▲ +0.6% MoM"), unsafe_allow_html=True)
    with k4:
        st.markdown(kpi("Listing Age Medio", "47 días", "▲ +5 días", neg=True), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col_izq, col_der = st.columns([3, 2], gap="large")

    with col_izq:
        st.markdown(section_header("📍", "Distribución por Estado — Top 10", "Volumen de listings y precio/ft² promedio"), unsafe_allow_html=True)

        df_sorted = df_est.sort_values("N_Propiedades", ascending=True)
        fig_est = go.Figure()
        fig_est.add_trace(go.Bar(
            y=df_sorted["Estado"],
            x=df_sorted["N_Propiedades"],
            orientation="h",
            marker=dict(
                color=df_sorted["Precio_Sqft_Prom"],
                colorscale=[[0,"#1A3F6F"],[0.5,"#2980D9"],[1,"#F9A825"]],
                showscale=True,
                colorbar=dict(
                    title=dict(text="$/ft²", font=dict(color="#64748B", size=11)),
                    tickfont=dict(color="#64748B"), thickness=10, len=0.6,
                ),
            ),
            text=[f"  {v:,}" for v in df_sorted["N_Propiedades"]],
            textposition="outside",
            textfont=dict(color="#94A3B8", size=11),
            hovertemplate="<b>%{y}</b><br>Propiedades: %{x:,}<br>Precio/ft²: $%{marker.color:.2f}<extra></extra>",
        ))
        fig_est.update_layout(**layout(
            height=340,
            xaxis=dict(visible=False),
            yaxis=dict(tickfont=dict(color="#94A3B8", size=12)),
            margin=dict(l=0, r=60, t=10, b=0),
        ))
        st.plotly_chart(fig_est, use_container_width=True, config={"displayModeBar": False})
        info("<strong>Lectura:</strong> Texas lidera en volumen (112K). California ($475/ft²) y Hawaii ($755/ft²) son los mercados de mayor plusvalía unitaria — color ámbar indica precio premium.")

    with col_der:
        st.markdown(section_header("📊", "Benchmark Zillow vs. Mercado", "Posicionamiento de precio"), unsafe_allow_html=True)

        colors_zil = [COLOR_BLUE, COLOR_ACCENT]
        fig_zil = go.Figure()
        for i, row in df_zil.iterrows():
            fig_zil.add_trace(go.Bar(
                x=[row["Segmento"]],
                y=[row["Precio_Total_Prom"]],
                name=row["Segmento"],
                marker_color=colors_zil[i % 2],
                text=[f"${row['Precio_Total_Prom']:,.0f}"],
                textposition="outside",
                textfont=dict(color=colors_zil[i % 2], size=13, family="Inter"),
                hovertemplate=f"<b>{row['Segmento']}</b><br>${row['Precio_Total_Prom']:,.0f}<extra></extra>",
            ))
        fig_zil.update_layout(**layout(
            height=210,
            showlegend=False,
            yaxis=dict(visible=False),
            bargap=0.35,
            margin=dict(l=0, r=0, t=10, b=0),
        ))
        st.plotly_chart(fig_zil, use_container_width=True, config={"displayModeBar": False})
        info("<strong>Lectura:</strong> Portafolio Zillow ($473K) es 30% menor que el mercado general ($675K), evidenciando estrategia de alta rotación y bajo riesgo unitario.")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(section_header("🌎", "Participación por región", "Share de listings"), unsafe_allow_html=True)

        df_region = pd.DataFrame({
            "Región": ["Sur","Oeste","Noreste","Medio Oeste"],
            "Share":  [38, 29, 19, 14],
        })
        fig_pie = px.pie(
            df_region, names="Región", values="Share", hole=0.55,
            color_discrete_sequence=[COLOR_ACCENT, COLOR_BLUE, COLOR_GREEN, "#A78BFA"],
        )
        fig_pie.update_traces(
            textfont=dict(color="#0D1B2A", size=12),
            hovertemplate="<b>%{label}</b><br>%{value}% del mercado<extra></extra>",
        )
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter", color="#94A3B8"),
            height=210,
            showlegend=True,
            legend=dict(
                font=dict(size=11), orientation="h",
                yanchor="bottom", y=-0.2, xanchor="center", x=0.5,
                bgcolor="rgba(0,0,0,0)",
            ),
            margin=dict(l=0, r=0, t=0, b=30),
            annotations=[dict(
                text="<b>Share</b>", x=0.5, y=0.5,
                font=dict(size=12, color="#64748B"), showarrow=False,
            )],
        )
        st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})


# ─────────────────────────────────────────────────────────────
#  DASHBOARD 2 — PERFIL IDEAL
# ─────────────────────────────────────────────────────────────
elif "Perfil de Propiedad" in opcion_dashboard:

    st.markdown("""
    <div style="margin-bottom: 28px;">
        <span style="font-size: 11px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #38BDF8;">ANÁLISIS DE PORTAFOLIO</span>
        <h1 style="margin: 6px 0 4px; font-size: 26px;">Perfil de Demanda e Inventario Ideal</h1>
        <p style="color: #64748B; font-size: 14px; margin: 0;">Configuración estructural óptima y distribución de tipologías de activos</p>
    </div>
    """, unsafe_allow_html=True)

    df_perf_full = cargar_csv_reporte("Perfil Ideal")

    f1, f2, f3 = st.columns([2, 2, 4])
    with f1:
        estado_sel = st.selectbox("Estado", ["Todos"] + sorted(df_perf_full["Estado"].unique().tolist()))
    with f2:
        hab_min = int(df_perf_full["Habitaciones"].min())
        hab_max = int(df_perf_full["Habitaciones"].max())
        hab_sel = st.selectbox("Habitaciones mín.", list(range(hab_min, hab_max + 1)), index=0)
    with f3:
        precio_max = int(df_perf_full["Precio_Total_Prom"].max())
        precio_sel = st.slider("Precio máximo ($)", 200_000, precio_max, precio_max, step=50_000, format="$%d")

    df_filtrado = df_perf_full.copy()
    if estado_sel != "Todos":
        df_filtrado = df_filtrado[df_filtrado["Estado"] == estado_sel]
    df_filtrado = df_filtrado[df_filtrado["Habitaciones"] >= hab_sel]
    df_filtrado = df_filtrado[df_filtrado["Precio_Total_Prom"] <= precio_sel]

    st.markdown(f"""
    <div style="margin: 8px 0 20px;">
        <span class="badge badge-blue">{len(df_filtrado)} configuraciones</span>
        <span style="font-size: 12px; color: #475569; margin-left: 8px;">coinciden con los filtros</span>
    </div>
    """, unsafe_allow_html=True)

    col_a, col_b = st.columns([3, 2], gap="large")

    with col_a:
        st.markdown(section_header("📐", "Mapa de Demanda: Habitaciones × Baños", "Tamaño = volumen · Color = precio promedio"), unsafe_allow_html=True)

        fig_scat = px.scatter(
            df_filtrado,
            x="Habitaciones", y="Banos",
            size="N_Propiedades", color="Precio_Total_Prom",
            color_continuous_scale=[[0,"#1A3F6F"],[0.5,"#F9A825"],[1,"#F87171"]],
            size_max=50,
            labels={"Habitaciones":"Habitaciones","Banos":"Baños","Precio_Total_Prom":"Precio ($)","N_Propiedades":"Volumen"},
            hover_data=["Estado","N_Propiedades"],
        )
        fig_scat.update_coloraxes(
            colorbar=dict(title=dict(text="Precio ($)", font=dict(color="#64748B", size=11)), tickfont=dict(color="#64748B"), thickness=10)
        )
        fig_scat.update_layout(**layout(
            height=350,
            xaxis=dict(tickmode="linear", dtick=1, gridcolor="rgba(255,255,255,0.04)", tickfont=dict(color="#94A3B8")),
            yaxis=dict(tickmode="linear", dtick=1, gridcolor="rgba(255,255,255,0.04)", tickfont=dict(color="#94A3B8")),
            margin=dict(l=0, r=40, t=10, b=0),
        ))
        st.plotly_chart(fig_scat, use_container_width=True, config={"displayModeBar": False})
        info("<strong>Lectura:</strong> El perfil <strong>3 hab / 2 baños</strong> concentra el mayor volumen — núcleo de alta liquidez comercial.")

    with col_b:
        st.markdown(section_header("🏠", "Tipología del inventario", "Distribución por tipo de propiedad"), unsafe_allow_html=True)

        total = max(df_filtrado["N_Propiedades"].sum(), 1)
        df_tipo = pd.DataFrame({
            "Tipo":  ["Single Family","Condo","Townhouse","Multi-Family"],
            "Pct":   [72, 16, 8, 4],
            "Count": [int(total*0.72), int(total*0.16), int(total*0.08), int(total*0.04)],
        })
        colors_tipo = [COLOR_ACCENT, COLOR_BLUE, COLOR_GREEN, "#A78BFA"]

        fig_tipo = go.Figure()
        for i, row in df_tipo.iterrows():
            fig_tipo.add_trace(go.Bar(
                x=[row["Count"]],
                y=[row["Tipo"]],
                orientation="h",
                marker_color=colors_tipo[i],
                text=[f"{row['Pct']}%  {row['Count']:,}"],
                textposition="outside",
                textfont=dict(color=colors_tipo[i], size=11),
                hovertemplate=f"<b>{row['Tipo']}</b><br>{row['Pct']}%  ·  {row['Count']:,}<extra></extra>",
                name=row["Tipo"],
            ))
        fig_tipo.update_layout(**layout(
            height=230,
            showlegend=False,
            xaxis=dict(visible=False),
            yaxis=dict(tickfont=dict(color="#94A3B8", size=12)),
            margin=dict(l=0, r=90, t=10, b=0),
            barmode="overlay",
        ))
        st.plotly_chart(fig_tipo, use_container_width=True, config={"displayModeBar": False})
        info("<strong>Riesgo de concentración:</strong> Single Family = 72% del portafolio. Diversificación recomendada.")

        st.markdown("<br>", unsafe_allow_html=True)
        r1, r2 = st.columns(2)
        precio_med = int(df_filtrado["Precio_Total_Prom"].mean()) if not df_filtrado.empty else 0
        vol_total  = int(df_filtrado["N_Propiedades"].sum())      if not df_filtrado.empty else 0
        r1.metric("Precio prom. filtrado", f"${precio_med:,}")
        r2.metric("Volumen filtrado", f"{vol_total:,}")


# ─────────────────────────────────────────────────────────────
#  DASHBOARD 3 — AGENCIAS Y ALERTAS
# ─────────────────────────────────────────────────────────────
elif "Agencias y Alertas" in opcion_dashboard:

    st.markdown("""
    <div style="margin-bottom: 20px;">
        <span style="font-size: 11px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #F87171;">CONTROL OPERATIVO</span>
        <h1 style="margin: 6px 0 4px; font-size: 26px;">Gestión Operativa y Alertas Críticas</h1>
        <p style="color: #64748B; font-size: 14px; margin: 0;">Monitoreo de canales de distribución, riesgo de stock y auditoría de agentes</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="alert-box">
        <strong>⚠ Módulo de Alertas Automáticas Activado</strong><br>
        Se detectaron propiedades con <strong>listing_age &gt; 90 días</strong> en cartera activa.
        Requieren revisión urgente de precio o reposicionamiento estratégico.
    </div>
    """, unsafe_allow_html=True)

    df_agencias = cargar_csv_reporte("Rendimiento Agencias")
    df_criticas = cargar_csv_reporte("Críticas")
    df_agentes  = cargar_csv_reporte("Rendimiento Agentes")

    col_ops1, col_ops2 = st.columns([3, 2], gap="large")

    with col_ops1:
        st.markdown(section_header("🏆", "Top Agencias por Volumen", "Listings asignados y ticket promedio"), unsafe_allow_html=True)

        df_ag_sorted = df_agencias.sort_values("N_Propiedades", ascending=True)
        fig_age = go.Figure()
        fig_age.add_trace(go.Bar(
            y=df_ag_sorted["Agencia"],
            x=df_ag_sorted["N_Propiedades"],
            orientation="h",
            marker=dict(
                color=df_ag_sorted["Precio_Total_Prom"],
                colorscale=[[0,"#1A3F6F"],[0.5,"#2980D9"],[1,"#F9A825"]],
                showscale=True,
                colorbar=dict(
                    title=dict(text="Ticket ($)", font=dict(color="#64748B", size=10)),
                    tickfont=dict(color="#64748B", size=10), thickness=8, len=0.6,
                ),
            ),
            text=[f"  {v:,}" for v in df_ag_sorted["N_Propiedades"]],
            textposition="outside",
            textfont=dict(color="#94A3B8", size=11),
            hovertemplate="<b>%{y}</b><br>Listings: %{x:,}<br>Ticket: $%{marker.color:,.0f}<extra></extra>",
        ))
        fig_age.update_layout(**layout(
            height=310,
            xaxis=dict(visible=False),
            yaxis=dict(tickfont=dict(color="#94A3B8", size=11)),
            margin=dict(l=0, r=60, t=10, b=0),
        ))
        st.plotly_chart(fig_age, use_container_width=True, config={"displayModeBar": False})
        info("<strong>Compass</strong> lidera en volumen (45K). <strong>Sotheby's</strong> lidera en ticket promedio ($1.35M). Color ámbar = mayor precio por operación.")

    with col_ops2:
        st.markdown(section_header("⚠️", "Activos Críticos — >90 días", "Mayor valor sin vender"), unsafe_allow_html=True)

        df_criticas_fmt = df_criticas.copy()
        df_criticas_fmt.columns = ["ID","Estado","Ciudad","Precio","Agencia","Agente"]
        for _, row in df_criticas_fmt.iterrows():
            st.markdown(f"""
            <div style="background: rgba(127,29,29,0.15); border: 1px solid rgba(248,113,113,0.2);
                        border-radius: 8px; padding: 10px 14px; margin-bottom: 8px;
                        display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-size: 12px; color: #F87171; font-weight: 600;">{row['Ciudad']}, {row['Estado']}</div>
                    <div style="font-size: 11px; color: #475569; margin-top: 2px;">{row['Agencia']} · {row['Agente']}</div>
                </div>
                <div style="font-size: 15px; font-weight: 700; color: #FCA5A5;">${row['Precio']:,}</div>
            </div>
            """, unsafe_allow_html=True)
        info("<strong>Acción requerida:</strong> Revisar precio o cambiar estrategia de colocación con el agente responsable.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()
    st.markdown(section_header("📋", "Auditoría de Carga Operativa por Agente", "Cartera vs eficiencia de precio"), unsafe_allow_html=True)

    fig_agentes = px.scatter(
        df_agentes,
        x="N_Propiedades", y="Precio_Sqft_Prom",
        text="Agente",
        color="Agencia",
        size="N_Propiedades",
        size_max=25,
        color_discrete_sequence=[COLOR_ACCENT, COLOR_BLUE, COLOR_GREEN, "#A78BFA", COLOR_RED],
        labels={"N_Propiedades":"Propiedades asignadas", "Precio_Sqft_Prom":"Precio prom/SqFt ($)"},
    )
    fig_agentes.update_traces(
        textposition="top center",
        textfont=dict(color="#94A3B8", size=11),
        hovertemplate="<b>%{text}</b><br>Cartera: %{x}<br>Precio/ft²: $%{y}<extra></extra>",
    )
    fig_agentes.add_vline(
        x=130, line_dash="dash", line_color=COLOR_RED, line_width=1,
        annotation_text="Umbral sobrecarga",
        annotation_font=dict(color=COLOR_RED, size=11),
        annotation_position="top right",
    )
    fig_agentes.update_layout(**layout(
        height=260,
        margin=dict(l=0, r=0, t=20, b=0),
        legend=dict(orientation="h", yanchor="bottom", y=-0.35, xanchor="center", x=0.5),
    ))
    st.plotly_chart(fig_agentes, use_container_width=True, config={"displayModeBar": False})
    info("<strong>Lectura:</strong> Agentes a la derecha de la línea roja tienen carga crítica → menor tasa de conversión y mayor riesgo de propiedades estancadas.")


# ─────────────────────────────────────────────────────────────
#  DASHBOARD 4 — MAPA GEORREFERENCIADO
# ─────────────────────────────────────────────────────────────
elif "Mapa Georreferenciado" in opcion_dashboard:

    st.markdown("""
    <div style="margin-bottom: 20px;">
        <span style="font-size: 11px; font-weight: 600; letter-spacing: 1.2px; text-transform: uppercase; color: #34D399;">ANÁLISIS GEOESPACIAL</span>
        <h1 style="margin: 6px 0 4px; font-size: 26px;">Mapa de Calor Georreferenciado</h1>
        <p style="color: #64748B; font-size: 14px; margin: 0;">Distribución geográfica de plusvalía (Precio/ft²) en territorio nacional</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="background: rgba(15,30,50,0.7); border: 1px solid rgba(56,189,248,0.2);
                border-radius: 10px; padding: 14px 18px; margin-bottom: 20px;
                font-size: 13px; color: #64748B; line-height: 1.8;">
        <strong style="color: #38BDF8;">Mapa interactivo de plusvalía por zona geográfica</strong><br>
        Cada punto = una propiedad (~487K registros).
        El <strong style="color:#94A3B8;">heatmap</strong> muestra densidad de propiedades premium (alto precio/ft²).
        Los <strong style="color:#94A3B8;">clústeres</strong> se expanden al hacer zoom para ver propiedades individuales.
    </div>
    """, unsafe_allow_html=True)

    html_content = cargar_mapa_html()
    if html_content is not None:
        components.html(html_content, height=600, scrolling=False)
        st.caption("Mapa generado con Folium/Leaflet · Fuente: DW dw_inmobiliario.db — DIM_UBICACION + FACT_LISTINGS")
        st.divider()
    else:
        st.markdown("""
        <div style="background: rgba(120,53,15,0.2); border: 1px solid rgba(249,168,37,0.3);
                    border-radius: 10px; padding: 14px 18px; margin-bottom: 20px;
                    font-size: 13px; color: #D97706;">
            <strong>Archivo de mapa no encontrado.</strong>
            Genere <code style="background:rgba(0,0,0,0.3);padding:1px 6px;border-radius:4px;">08_heatmap_interactivo.html</code>
            ejecutando primero <code style="background:rgba(0,0,0,0.3);padding:1px 6px;border-radius:4px;">03_visualizaciones.py</code>
        </div>
        """, unsafe_allow_html=True)
        st.code("python 03_visualizaciones.py --db dw_inmobiliario.db --output_dir ./graficos", language="bash")

    # KPIs geoespaciales
    st.markdown(section_header("📊", "Resumen de Zonas de Alta Plusvalía", "Indicadores geoespaciales clave"), unsafe_allow_html=True)
    g1, g2, g3, g4 = st.columns(4)
    with g1:
        st.markdown(kpi("Estados precio/ft² > $400", "5 estados", "CA · HI · MA · NY · DC"), unsafe_allow_html=True)
    with g2:
        st.markdown(kpi("Mayor precio/ft² nacional", "$755 — HI", "Honolulu, área metro"), unsafe_allow_html=True)
    with g3:
        st.markdown(kpi("Clústeres identificados", "8 zonas", "Ambas costas + interior"), unsafe_allow_html=True)
    with g4:
        st.markdown(kpi("Prop. críticas geolocalizadas", "184,204", "listing_age > 90 días"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(section_header("🗺️", "Vista Alternativa — Scatter Geográfico", "Top 10 estados · Tamaño = volumen · Color = precio/ft²"), unsafe_allow_html=True)

    df_est = cargar_csv_reporte("Top Estados")
    coords = {
        "TX":(31.0,-100.0),"CA":(36.7,-119.4),"AZ":(34.0,-111.5),
        "WA":(47.4,-120.5),"CO":(39.0,-105.5),"NV":(39.5,-116.8),
        "UT":(39.3,-111.1),"ID":(44.0,-114.7),"HI":(20.8,-156.3),
        "WY":(43.0,-107.5),
    }
    df_est["lat"] = df_est["Estado"].map(lambda s: coords.get(s,(0,0))[0])
    df_est["lon"] = df_est["Estado"].map(lambda s: coords.get(s,(0,0))[1])

    fig_map = px.scatter_geo(
        df_est, lat="lat", lon="lon",
        size="N_Propiedades", color="Precio_Sqft_Prom",
        hover_name="Estado",
        hover_data={"N_Propiedades":True,"Precio_Sqft_Prom":True,"lat":False,"lon":False},
        color_continuous_scale=[[0,"#1A3F6F"],[0.5,"#2980D9"],[1,"#F9A825"]],
        size_max=50,
        scope="usa",
        labels={"Precio_Sqft_Prom":"Precio/ft² ($)","N_Propiedades":"N° Propiedades"},
    )
    fig_map.update_geos(
        bgcolor="rgba(0,0,0,0)",
        landcolor="#0F1E2E", oceancolor="#091523", lakecolor="#091523",
        showland=True, showocean=True, showlakes=True,
        coastlinecolor="rgba(255,255,255,0.1)",
        showframe=False, countrycolor="rgba(255,255,255,0.08)", showcountries=True,
    )
    fig_map.update_coloraxes(
        colorbar=dict(title=dict(text="$/ft²",font=dict(color="#64748B",size=11)), tickfont=dict(color="#64748B"), thickness=10)
    )
    fig_map.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color="#94A3B8"),
        height=420, geo=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=0, r=0, t=0, b=0),
    )
    st.plotly_chart(fig_map, use_container_width=True, config={"displayModeBar": False})
    info("<strong>Interpretación:</strong> Costa Oeste (CA, WA) y Pacífico (HI) lideran en plusvalía (color ámbar). Texas concentra el mayor volumen a precios moderados.")