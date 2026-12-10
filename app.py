import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
import re

# ---------------------------------------------------------
# 1. CONFIGURACIÓN DE PÁGINA Y TEMA VERDE CAMPO DE FÚTBOL
# ---------------------------------------------------------
st.set_page_config(
    page_title="almeriaregional | Fútbol Provincial",
    layout="wide"
)

# Estilo corporativo con fondo verde césped y tarjetas blancas de alto contraste
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}

/* Cabecera Estilo Logotipo Premium */
.logo-container {
    display: flex;
    align-items: center;
    gap: 20px;
    background-color: #FFFFFF !important;
    padding: 22px 30px;
    border-radius: 16px;
    box-shadow: 0 10px 25px -5px rgba(0,0,0,0.3);
    border-left: 8px solid #DC2626 !important;
    margin-bottom: 24px;
}

.logo-badge {
    background: linear-gradient(135deg, #15803D 0%, #072617 100%);
    color: #FFFFFF !important;
    font-family: 'Montserrat', sans-serif !important;
    font-weight: 900;
    font-size: 24px;
    width: 58px;
    height: 58px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    letter-spacing: -1px;
    box-shadow: 0 6px 14px rgba(21, 128, 61, 0.4);
    border: 2px solid #22C55E;
    flex-shrink: 0;
}

.logo-text-group {
    display: flex;
    flex-direction: column;
}

.logo-title-row {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
}

.logo-title {
    font-family: 'Montserrat', sans-serif !important;
    font-size: 40px !important;
    font-weight: 900 !important;
    letter-spacing: -1.8px;
    color: #0F172A !important;
    line-height: 1;
    text-transform: lowercase;
}

.logo-title span {
    color: #DC2626 !important; /* Rojo Almería */
}

.logo-tag {
    background-color: #FEE2E2 !important;
    color: #991B1B !important;
    font-size: 10px !important;
    font-weight: 800 !important;
    padding: 4px 9px;
    border-radius: 6px;
    letter-spacing: 1px;
    text-transform: uppercase;
}

.logo-subtitle {
    font-size: 12px !important;
    font-weight: 700 !important;
    color: #16A34A !important;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    margin-top: 6px;
}

/* Fondo verde campo de fútbol */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #0B3B24 0%, #072617 100%) !important;
}

[data-testid="stHeader"] {
    background-color: rgba(0, 0, 0, 0) !important;
}

/* Cabecera Corporativa Grande */
.header-corporate {
    background-color: #FFFFFF !important;
    border-radius: 12px;
    padding: 24px 32px;
    margin-bottom: 24px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    border-left: 8px solid #DC2626;
}

.brand-title {
    font-size: 40px !important;
    font-weight: 900 !important;
    letter-spacing: -1.5px;
    color: #0F172A !important;
    margin: 0;
    line-height: 1;
    text-transform: lowercase;
}

.brand-title span {
    color: #DC2626 !important; /* Rojo Almería */
}

.brand-sub {
    font-size: 13px !important;
    font-weight: 700 !important;
    color: #15803D !important;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-top: 8px;
}

/* Tarjetas KPI blancas */
.kpi-card {
    background-color: #FFFFFF !important;
    border-radius: 10px;
    padding: 16px 20px;
    border-left: 5px solid #16A34A;
    box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    margin-bottom: 12px;
}

.kpi-title {
    font-size: 11px !important;
    font-weight: 700 !important;
    color: #64748B !important;
    text-transform: uppercase;
}

.kpi-value {
    font-size: 20px !important;
    font-weight: 900 !important;
    color: #0F172A !important;
    margin-top: 2px;
}

.kpi-sub {
    font-size: 12px !important;
    font-weight: 600 !important;
    color: #15803D !important;
}

/* Fondo blanco para las tablas */
.stDataFrame {
    background-color: #FFFFFF !important;
    border-radius: 10px;
    padding: 4px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.3);
}

/* Textos e instrucciones en blanco */
.stMarkdown h2, .stMarkdown h3, .stMarkdown p, label {
    color: #F8FAFC !important;
}

/* Pestañas */
button[data-baseweb="tab"] {
    font-size: 14px !important;
    font-weight: 700 !important;
    color: #CBD5E1 !important;
}

button[aria-selected="true"] {
    color: #4ADE80 !important;
    border-bottom-color: #4ADE80 !important;
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. MAPEO DE NOMBRES REALES DE CATEGORÍAS
# ---------------------------------------------------------
MAPEO_NOMBRES = {
    "1_cadete_gr2_m": "División Honor Cadete",
    "1_senior_m_alm": "Primera Andaluza Senior",
    "2_alevin_f_alm": "Segunda Andaluza Alevín Femenino",
    "2_cadete_m_alm": "Segunda Andaluza Cadete",
    "2_infantil_m_alm": "Segunda Andaluza Infantil",
    "2_juvenil_m_alm": "Primera Andaluza Juvenil",
    "2_senior_f_alm": "Segunda Andaluza Senior Femenino",
    "2_senior_m_alm": "Segunda Andaluza Senior",
    "3_cadete_gr1_m_alm": "Tercera Andaluza Cadete Grupo 1",
    "3_infantil_gr1_m_alm": "Tercera Andaluza Infantil Grupo 1",
    "3_infantil_gr2_m_alm": "Tercera Andaluza Infantil Grupo 2",
    "3_juvenil_gr1_m_alm": "Tercera Andaluza Juvenil Grupo 1",
    "3_juvenil_gr2_m_alm": "Tercera Andaluza Juvenil Grupo 2",
    "3_juvenil_gr3:m_alm": "Tercera Andaluza Juvenil Grupo 3",
    "3_rfef_f": "Tercera RFEF Femenina Grupo 9",
    "3_rfef_gr9_m_alm": "Tercera RFEF Grupo 9",
    "4_cadete_gr1_m_alm": "Cuarta Andaluza Cadete Grupo 1",
    "4_cadete_gr2_m_alm": "Cuarta Andaluza Cadete Grupo 2",
    "4_cadete_gr3_m_alm": "Cuarta Andaluza Cadete Grupo 3",
    "3_juvenil_gr3_m_alm": "Tercera Andaluza Juvenil Grupo 3",
    "4_infantil_gr1_m_alm": "Cuarta Andaluza Infantil Grupo 1",
    "4_infantil_gr2_m_alm": "Cuarta Andaluza Infantil Grupo 2",
    "4_infantil_gr3_m_alm": "Cuarta Andaluza Infantil Grupo 3",
    "dh_senior_gr2_m_alm": "División Honor Senior Grupo 2",
    "ln_juvenil_m": "Liga Nacional Juvenil Grupo 13",
    "4_infantil_gr4_m_alm": "Cuarta Andaluza Infantil Grupo 4"
}

def obtener_nombre_real(nombre_tecnico):
    clave = nombre_tecnico.replace("clasificacion_", "").replace("partidos_", "")
    if clave in MAPEO_NOMBRES:
        return MAPEO_NOMBRES[clave]
    return clave.replace("_", " ").title()

# Orden en el que aparecen las categorías de edad en el primer desplegable
ORDEN_CATEGORIAS = ["Senior", "Juvenil", "Cadete", "Infantil", "Alevín", "Benjamín", "Prebenjamín", "Otras"]

def obtener_categoria_edad(nombre_tecnico):
    """Deduce la categoría de edad (Senior, Juvenil, Cadete...) a partir del nombre técnico de la tabla."""
    clave = nombre_tecnico.replace("clasificacion_", "").replace("partidos_", "").lower()
    if "prebenjamin" in clave:
        return "Prebenjamín"
    if "benjamin" in clave:
        return "Benjamín"
    if "alevin" in clave:
        return "Alevín"
    if "infantil" in clave:
        return "Infantil"
    if "cadete" in clave:
        return "Cadete"
    if "juvenil" in clave:
        return "Juvenil"
    if "senior" in clave or "rfef" in clave:
        return "Senior"
    return "Otras"

# ---------------------------------------------------------
# 3. BASE DE DATOS Y CONEXIÓN
# ---------------------------------------------------------
# 1. Conexión a SQLite local: la ruta se calcula junto a este archivo,
#    así no depende de la carpeta desde la que ejecutes "streamlit run"
import os
RUTA_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "futbol.db")
DATABASE_URL = f"sqlite:///{RUTA_DB}"

@st.cache_resource
def obtener_motor():
    return create_engine(DATABASE_URL)

@st.cache_data(ttl=60)  # Ajustado a 60 seg para ver cambios rápidos al actualizar
def cargar_tablas():
    engine = obtener_motor()
    # Consulta adaptada a SQLite (sqlite_master en lugar de information_schema)
    df = pd.read_sql("SELECT name AS table_name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;", engine)
    return df['table_name'].tolist()

@st.cache_data(ttl=60)
def consultar_tabla(nombre_tabla):
    engine = obtener_motor()
    return pd.read_sql(f'SELECT * FROM "{nombre_tabla}";', engine)

def estandarizar_columnas(df):
    renombres = {}
    for c in df.columns:
        clow = c.lower().strip()
        if clow in ["jornada", "num_jornada", "jor"]:
            renombres[c] = "Jornada"
        elif clow in ["local", "equipo_local", "home"]:
            renombres[c] = "Local"
        elif clow in ["visitante", "equipo_visitante", "away"]:
            renombres[c] = "Visitante"
        elif clow in ["resultado", "marcador", "res"]:
            renombres[c] = "Resultado"
        elif clow in ["fecha", "date"]:
            renombres[c] = "Fecha"
        elif clow in ["pos", "posicion", "puesto"]:
            renombres[c] = "POS"
        elif clow in ["equipo", "nombre"]:
            renombres[c] = "EQUIPO"
        elif clow in ["puntos", "pts"]:
            renombres[c] = "PTS"
        elif clow in ["gf", "goles_favor", "goles_f"]:
            renombres[c] = "GF"
        elif clow in ["gc", "goles_contra", "goles_c"]:
            renombres[c] = "GC"
        elif clow in ["categoria", "competicion", "liga", "id_liga", "grupo"]:
            renombres[c] = "Categoria"
    df = df.rename(columns=renombres)

    if "Resultado" not in df.columns:
        gl = next((c for c in df.columns if c.lower() in ["goles_local", "gl", "g_local"]), None)
        gv = next((c for c in df.columns if c.lower() in ["goles_visitante", "gv", "g_visitante"]), None)
        if gl and gv:
            df["Resultado"] = df[gl].astype(str) + " - " + df[gv].astype(str)
    return df

# ---------------------------------------------------------
# 4. ESTRUCTURA PRINCIPAL DE LA APLICACIÓN
# ---------------------------------------------------------
# Cabecera Corporativa Grande
st.markdown("""
<div class="logo-container">
    <div class="logo-badge">AR</div>
    <div class="logo-text-group">
        <div class="logo-title-row">
            <div class="logo-title">Almeria<span> Regional</span></div>
        </div>
        <div class="logo-subtitle">Información Oficial y Rendimiento del Fútbol Provincial</div>
    </div>
</div>
""", unsafe_allow_html=True)

try:
    tablas = cargar_tablas()
    tablas_clasif = [t for t in tablas if t.startswith("clasificacion_")]

    mapa_categorias = {obtener_nombre_real(t): t for t in tablas_clasif}

    if mapa_categorias:
        # -----------------------------------------------------
        # SELECTORES: CATEGORÍA DE EDAD -> LIGA / GRUPO
        # -----------------------------------------------------
        # Agrupar las competiciones por categoría de edad
        grupos_edad = {}
        for nombre_real, tabla in mapa_categorias.items():
            cat_edad = obtener_categoria_edad(tabla)
            grupos_edad.setdefault(cat_edad, []).append(nombre_real)

        categorias_edad = [c for c in ORDEN_CATEGORIAS if c in grupos_edad]

        sel1, sel2 = st.columns(2)
        with sel1:
            categoria_edad_sel = st.selectbox(
                "**Categoría:**",
                options=categorias_edad,
                key="sel_categoria_edad"
            )
        with sel2:
            categoria_seleccionada = st.selectbox(
                "**Competición / Liga:**",
                options=sorted(grupos_edad[categoria_edad_sel]),
                key=f"sel_liga_{categoria_edad_sel}"
            )

        tabla_c = mapa_categorias[categoria_seleccionada]

        # 1. Cargar Clasificación
        df_c = consultar_tabla(tabla_c) if tabla_c in tablas else pd.DataFrame()
        if not df_c.empty:
            df_c = estandarizar_columnas(df_c)

        # 2. Cargar Partidos desde "partidos_historico" y filtrar
        df_p = consultar_tabla("partidos_historico") if "partidos_historico" in tablas else pd.DataFrame()
        if not df_p.empty:
            df_p = estandarizar_columnas(df_p)
            if "Categoria" in df_p.columns:
                df_p = df_p[
                    (df_p["Categoria"].astype(str).str.lower() == categoria_seleccionada.lower()) |
                    (df_p["Categoria"].astype(str).apply(obtener_nombre_real).str.lower() == categoria_seleccionada.lower()) |
                    (df_p["Categoria"].astype(str).str.contains(categoria_seleccionada, case=False, na=False, regex=False))
                ]

        # -----------------------------------------------------
        # TARJETAS DE MÉTRICAS RÁPIDAS (3 KPIs UNIFICADOS)
        # -----------------------------------------------------
        k1, k2, k3 = st.columns(3)

        with k1:
            if not df_c.empty:
                # 1. Detectar columna del equipo
                col_eq = next(
                    (c for c in df_c.columns if c.upper() in ["EQUIPO", "NOMBRE", "CLUB", "TEAM"]),
                    df_c.columns[1] if len(df_c.columns) > 1 and df_c.columns[0].upper() in ["POS", "POSICION", "PUESTO", "ID"] else df_c.columns[0]
                )

                # 2. Detectar cualquier columna de puntos (PTS, puntos, ptos, p, puntaje, etc.)
                col_pts = next(
                    (c for c in df_c.columns if c.upper() in ["PTS", "PUNTOS", "PTOS", "P"]),
                    next((c for c in df_c.columns if "pt" in c.lower() or "punt" in c.lower()), None)
                )

                # 3. Extraer el primer clasificado
                lider = str(df_c[col_eq].iloc[0])

                if col_pts is not None:
                    val_p = df_c[col_pts].iloc[0]
                    if pd.notnull(val_p):
                        try:
                            pts = str(int(float(val_p)))
                        except (ValueError, TypeError):
                            pts = str(val_p)
                    else:
                        pts = "-"
                else:
                    pts = "-"
            else:
                lider, pts = "N/D", "-"

            st.markdown(f'''
            <div class="kpi-card">
                <div class="kpi-title">Líder de la Liga</div>
                <div class="kpi-value">{lider}</div>
                <div class="kpi-sub">{pts} puntos acumulados</div>
            </div>
            ''', unsafe_allow_html=True)

        with k2:
            if "GF" in df_c.columns and not df_c.empty:
                df_c["GF_num"] = pd.to_numeric(df_c["GF"], errors="coerce")
                top_gf = df_c.sort_values(by="GF_num", ascending=False)

                if not top_gf.empty:
                    max_atq = str(top_gf["EQUIPO"].iloc[0]) if "EQUIPO" in top_gf.columns else "N/D"
                    gf_val = int(top_gf["GF_num"].iloc[0]) if pd.notnull(top_gf["GF_num"].iloc[0]) else "-"
                else:
                    max_atq, gf_val = "N/D", "-"
            else:
                max_atq, gf_val = "N/D", "-"

            st.markdown(f'''
            <div class="kpi-card">
                <div class="kpi-title">Más Goleador</div>
                <div class="kpi-value">{max_atq}</div>
                <div class="kpi-sub">{gf_val} goles a favor</div>
            </div>
            ''', unsafe_allow_html=True)

        with k3:
            if "GC" in df_c.columns and not df_c.empty:
                df_c["GC_num"] = pd.to_numeric(df_c["GC"], errors="coerce")
                top_gc = df_c.sort_values(by="GC_num", ascending=True)

                if not top_gc.empty:
                    max_def = str(top_gc["EQUIPO"].iloc[0]) if "EQUIPO" in top_gc.columns else "N/D"
                    gc_val = int(top_gc["GC_num"].iloc[0]) if pd.notnull(top_gc["GC_num"].iloc[0]) else "-"
                else:
                    max_def, gc_val = "N/D", "-"
            else:
                max_def, gc_val = "N/D", "-"

            st.markdown(f'''
            <div class="kpi-card">
                <div class="kpi-title">Mejor Defensa</div>
                <div class="kpi-value">{max_def}</div>
                <div class="kpi-sub">{gc_val} encajados</div>
            </div>
            ''', unsafe_allow_html=True)

        # -----------------------------------------------------
        # VISTA A DOS COLUMNAS
        # -----------------------------------------------------
        col_izq, col_der = st.columns(2)

        # -----------------------------------------------------
        # COLUMNA IZQUIERDA: CLASIFICACIÓN (LIMPIA SIN COLORES)
        # -----------------------------------------------------
        with col_izq:
            st.subheader("Clasificación General")
            if not df_c.empty:
                tab_g, tab_sc = st.tabs(["Tabla General", "Ataque vs Defensa"])

                with tab_g:
                    df_c_clean = df_c[[c for c in df_c.columns if not c.endswith("_num")]]
                    st.dataframe(df_c_clean, use_container_width=True, hide_index=True)

                with tab_sc:
                    st.caption("Distribución GF vs GC: Equipos arriba a la derecha destacan en ataque; abajo a la izquierda defensas sólidas.")
                    if "GF" in df_c.columns and "GC" in df_c.columns and "EQUIPO" in df_c.columns:
                        df_c["GF"] = pd.to_numeric(df_c["GF"], errors="coerce")
                        df_c["GC"] = pd.to_numeric(df_c["GC"], errors="coerce")
                        st.scatter_chart(df_c, x="GF", y="GC", color="EQUIPO")
                    else:
                        st.info("No hay columnas GF y GC suficientes en la tabla.")
            else:
                st.info("Clasificación no disponible para esta categoría.")

        # -----------------------------------------------------
        # COLUMNA DERECHA: RESULTADOS EN TABLA DIRECTA
        # -----------------------------------------------------
        with col_der:
            st.subheader("Partidos y Marcadores")
            if not df_p.empty:
                col_j = next((c for c in df_p.columns if c.lower() in ["jornada", "num_jornada", "jor"]), None)

                eq_loc = df_p["Local"].dropna().unique().tolist() if "Local" in df_p.columns else []
                eq_vis = df_p["Visitante"].dropna().unique().tolist() if "Visitante" in df_p.columns else []
                todos_equipos = sorted(list(set(eq_loc + eq_vis)))

                f1, f2 = st.columns(2)
                with f1:
                    if col_j:
                        df_p["jornada_num"] = df_p[col_j].astype(str).apply(
                            lambda x: int(re.search(r'\d+', x).group(0)) if re.search(r'\d+', x) else None
                        )
                        jornadas_validas = sorted([int(x) for x in df_p["jornada_num"].dropna().unique()])

                        j_sel = st.selectbox(
                            "Jornada:",
                            options=["Todas las jornadas"] + [f"Jornada {j}" for j in jornadas_validas],
                            index=0,  # "Todas las jornadas" por defecto (usa len(jornadas_validas) para abrir en la última)
                            key=f"j_{categoria_seleccionada}"
                        )
                    else:
                        j_sel = "Todas las jornadas"

                with f2:
                    eq_sel = st.selectbox(
                        "Filtrar por Equipo:",
                        options=["Todos los equipos"] + todos_equipos,
                        key=f"eq_{categoria_seleccionada}"
                    )

                df_res = df_p.copy()
                if j_sel != "Todas las jornadas" and col_j:
                    n_j = int(j_sel.replace("Jornada ", ""))
                    df_res = df_res[df_res["jornada_num"] == n_j]
                elif col_j:
                    df_res = df_res.sort_values(by="jornada_num")

                if eq_sel != "Todos los equipos":
                    df_res = df_res[(df_res["Local"] == eq_sel) | (df_res["Visitante"] == eq_sel)]

                if not df_res.empty:
                    cols_deseadas = ["Jornada", "Fecha", "Local", "Resultado", "Visitante"]
                    cols_finales = [c for c in cols_deseadas if c in df_res.columns]
                    if not cols_finales:
                        cols_finales = [c for c in df_res.columns if c not in ["jornada_num", "Categoria"]]
                    st.dataframe(df_res[cols_finales], use_container_width=True, hide_index=True)
                else:
                    st.warning("No hay partidos registrados para los filtros seleccionados.")
            else:
                st.info("No hay partidos históricos registrados para esta categoría.")

    else:
        # Diagnóstico: no se encontró ninguna tabla que empiece por "clasificacion_"
        st.warning("No se ha encontrado ninguna tabla que empiece por 'clasificacion_' en la base de datos.")
        st.write("**Base de datos que está leyendo la app:**", RUTA_DB)
        if os.path.exists(RUTA_DB):
            st.write("**Tamaño del archivo:**", f"{os.path.getsize(RUTA_DB) / 1024:.1f} KB")
        else:
            st.write("**El archivo no existe en esa ruta.**")
        st.write("**Tablas encontradas:**", tablas if tablas else "ninguna (la base de datos está vacía o no existe en esa ruta)")

except Exception as e:
    st.error(f"Error en almeriaregional: {e}")