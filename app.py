# -*- coding: utf-8 -*-
"""
Dashboard de Fútbol Profesional - Multi-Liga con Análisis Estadístico Avanzado y Gráficos Interactivos
Sin Sidebar | Selector por Cuadros de Texto | Visualización Empresarial
"""

import os
import sqlite3
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# 1. CONFIGURACIÓN DE PÁGINA DE STREAMLIT (SIN SIDEBAR)
st.set_page_config(
    page_title="Football Analytics Hub",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. DEFINICIÓN DE PALETAS DE COLOR CORPORATIVAS POR LIGA
PALETAS_LIGAS = {
    "La Liga (España)": {
        "id": "esp_la_liga",
        "nombre_oficial": "LaLiga EA Sports",
        "primary": "#EE2524",
        "secondary": "#1E293B",
        "accent": "#FF4D4D",
        "bg_gradient": "linear-gradient(135deg, #1E1010 0%, #0F172A 100%)",
        "card_bg": "#1E1E2E",
        "border": "#EE2524",
        "flag": "ESP"
    },
    "Premier League (Inglaterra)": {
        "id": "eng_premier_league",
        "nombre_oficial": "Premier League",
        "primary": "#38003C",
        "secondary": "#00FF87",
        "accent": "#00FF87",
        "bg_gradient": "linear-gradient(135deg, #250028 0%, #0D001A 100%)",
        "card_bg": "#1A0022",
        "border": "#00FF87",
        "flag": "ENG"
    },
    "Bundesliga (Alemania)": {
        "id": "ger_bundesliga",
        "nombre_oficial": "Bundesliga",
        "primary": "#D20515",
        "secondary": "#111827",
        "accent": "#FF3344",
        "bg_gradient": "linear-gradient(135deg, #2A080C 0%, #111827 100%)",
        "card_bg": "#1C1315",
        "border": "#D20515",
        "flag": "GER"
    },
    "Serie A (Italia)": {
        "id": "ita_serie_a",
        "nombre_oficial": "Serie A Enilive",
        "primary": "#008FD7",
        "secondary": "#020B20",
        "accent": "#00E5FF",
        "bg_gradient": "linear-gradient(135deg, #00223E 0%, #020B20 100%)",
        "card_bg": "#0A192F",
        "border": "#008FD7",
        "flag": "ITA"
    },
    "Ligue 1 (Francia)": {
        "id": "fra_ligue_1",
        "nombre_oficial": "Ligue 1 McDonald's",
        "primary": "#DAE025",
        "secondary": "#0A192F",
        "accent": "#00C8FF",
        "bg_gradient": "linear-gradient(135deg, #1C2000 0%, #0A192F 100%)",
        "card_bg": "#151C28",
        "border": "#DAE025",
        "flag": "FRA"
    }
}

# MAPEO DE NOMBRES DE CLUBES A NOMBRES OFICIALES COMPLETOS
MAPEO_EQUIPOS = {
    "racing sant": "Racing de Santander",
    "atletico": "Atlético de Madrid",
    "atletico madrid": "Atlético de Madrid",
    "atletic": "Athletic Club",
    "athletic": "Athletic Club",
    "betis": "Real Betis",
    "celta": "Celta de Vigo",
    "vallecano": "Rayo Vallecano",
    "rayo": "Rayo Vallecano",
    "sociedad": "Real Sociedad",
    "valladolid": "Real Valladolid",
    "espanyol": "RCD Espanyol",
    "mallorca": "RCD Mallorca",
    "alaves": "Deportivo Alavés",
    "las palmas": "UD Las Palmas",
    "osasuna": "CA Osasuna",
    "man united": "Manchester United",
    "man city": "Manchester City",
    "newcastle": "Newcastle United",
    "spurs": "Tottenham Hotspur",
    "inter": "Inter de Milán",
    "milan": "AC Milan",
    "leverkusen": "Bayer Leverkusen",
    "bayern": "Bayern de Múnich",
    "dortmund": "Borussia Dortmund",
    "psg": "Paris Saint-Germain"
}

def normalizar_nombre_equipo(nombre):
    if not isinstance(nombre, str):
        return nombre
    nombre_clean = nombre.strip()
    low = nombre_clean.lower()
    for k, v in MAPEO_EQUIPOS.items():
        if k in low:
            return v
    return nombre_clean

def parse_edad(val):
    if pd.isna(val) or val is None:
        return 24
    s = str(val).strip()
    if '-' in s:
        s = s.split('-')[0]
    try:
        return int(round(float(s)))
    except Exception:
        return 24

def format_fecha_clean(val):
    if pd.isna(val) or not val:
        return "-"
    s = str(val).strip().split('T')[0].split(' ')[0]
    try:
        dt = pd.to_datetime(s)
        return dt.strftime("%d/%m/%y")
    except Exception:
        return s

# 3. CONEXIÓN A BASE DE DATOS SQLITE Y CACHÉ
DB_NAME = "futbol.db"

@st.cache_resource
def obtener_conexion():
    if not os.path.exists(DB_NAME):
        try:
            import descargar_datos
            descargar_datos.generar_datos_muestra()
        except Exception:
            pass
    if os.path.exists(DB_NAME):
        return sqlite3.connect(DB_NAME, check_same_thread=False)
    return None

def cargar_tabla(nombre_tabla):
    conn = obtener_conexion()
    if conn is None:
        return pd.DataFrame()
    try:
        df = pd.read_sql_query(f"SELECT * FROM '{nombre_tabla}'", conn)
        return df
    except Exception:
        return pd.DataFrame()

# 4. EXTRACCIÓN Y CÁLCULO ROBUSTO DE SCORE Y CLASIFICACIÓN
def extract_score(row):
    for s_col in ['score', 'score_score', 'result', 'resultado', 'Score']:
        if s_col in row and pd.notna(row[s_col]):
            val = str(row[s_col]).strip().replace('–', '-').replace('—', '-').replace(':', '-')
            parts = val.split('-')
            if len(parts) == 2 and parts[0].strip().isdigit() and parts[1].strip().isdigit():
                return int(parts[0].strip()), int(parts[1].strip())
    
    if 'home_score' in row and 'away_score' in row and pd.notna(row['home_score']) and pd.notna(row['away_score']):
        try:
            return int(row['home_score']), int(row['away_score'])
        except Exception:
            pass
    return None, None

def calcular_clasificacion_completa(df_partidos, df_equipos=None):
    if df_partidos.empty:
        return pd.DataFrame()
    
    col_home = [c for c in df_partidos.columns if 'home' in c.lower() or 'local' in c.lower()]
    col_away = [c for c in df_partidos.columns if 'away' in c.lower() or 'visitante' in c.lower()]
    
    if not (col_home and col_away):
        return pd.DataFrame()
    
    stats = {}
    for _, row in df_partidos.iterrows():
        eq_l = normalizar_nombre_equipo(str(row[col_home[0]]))
        eq_v = normalizar_nombre_equipo(str(row[col_away[0]]))
        
        gh, ga = extract_score(row)
        if gh is None or ga is None:
            continue
            
        if eq_l not in stats:
            stats[eq_l] = {'PJ': 0, 'PG': 0, 'PE': 0, 'PP': 0, 'GF': 0, 'GC': 0, 'Pts': 0, 'Racha': []}
        if eq_v not in stats:
            stats[eq_v] = {'PJ': 0, 'PG': 0, 'PE': 0, 'PP': 0, 'GF': 0, 'GC': 0, 'Pts': 0, 'Racha': []}
            
        stats[eq_l]['PJ'] += 1
        stats[eq_v]['PJ'] += 1
        stats[eq_l]['GF'] += gh
        stats[eq_l]['GC'] += ga
        stats[eq_v]['GF'] += ga
        stats[eq_v]['GC'] += gh
        
        if gh > ga:
            stats[eq_l]['PG'] += 1
            stats[eq_l]['Pts'] += 3
            stats[eq_l]['Racha'].append('V')
            stats[eq_v]['PP'] += 1
            stats[eq_v]['Racha'].append('D')
        elif gh < ga:
            stats[eq_v]['PG'] += 1
            stats[eq_v]['Pts'] += 3
            stats[eq_v]['Racha'].append('V')
            stats[eq_l]['PP'] += 1
            stats[eq_l]['Racha'].append('D')
        else:
            stats[eq_l]['PE'] += 1
            stats[eq_l]['Pts'] += 1
            stats[eq_l]['Racha'].append('E')
            stats[eq_v]['PE'] += 1
            stats[eq_v]['Pts'] += 1
            stats[eq_v]['Racha'].append('E')
            
    lista = []
    for eq, d in stats.items():
        dg = d['GF'] - d['GC']
        racha_str = ' '.join(d['Racha'][-5:]) if d['Racha'] else '-'
        lista.append({
            'Equipo': eq,
            'PJ': d['PJ'],
            'PG': d['PG'],
            'PE': d['PE'],
            'PP': d['PP'],
            'GF': d['GF'],
            'GC': d['GC'],
            'DG': dg,
            'Pts': d['Pts'],
            'Ultimos_5': racha_str
        })
        
    df_clas = pd.DataFrame(lista)
    if not df_clas.empty:
        df_clas = df_clas.sort_values(by=['Pts', 'DG', 'GF'], ascending=[False, False, False]).reset_index(drop=True)
        df_clas.index = df_clas.index + 1
        df_clas.index.name = 'Pos'
        df_clas = df_clas.reset_index()
    return df_clas

def calcular_evolucion_posiciones(df_partidos, df_clas):
    if df_partidos.empty or df_clas.empty:
        return pd.DataFrame()
    
    col_j = [c for c in df_partidos.columns if 'jornada' in c.lower() or 'week' in c.lower() or 'round' in c.lower()]
    if not col_j:
        return pd.DataFrame()
        
    try:
        max_j = int(df_partidos[col_j[0]].dropna().astype(int).max())
    except Exception:
        max_j = 18
        
    max_j = min(max_j, 38)
    
    records = []
    for j in range(1, max_j + 1):
        sub_p = df_partidos[df_partidos[col_j[0]].astype(int) <= j]
        df_j_clas = calcular_clasificacion_completa(sub_p)
        if not df_j_clas.empty:
            for _, row in df_j_clas.iterrows():
                records.append({
                    'Jornada': j,
                    'Equipo': row['Equipo'],
                    'Posición': int(row['Pos'])
                })
                
    return pd.DataFrame(records)

def estandarizar_tabla_jornadas(df_jornada):
    if df_jornada.empty:
        return df_jornada
    df_c = df_jornada.copy()
    col_j = [c for c in df_c.columns if 'jornada' in c.lower() or 'week' in c.lower() or 'round' in c.lower()]
    col_date = [c for c in df_c.columns if 'date' in c.lower() or 'fecha' in c.lower()]
    col_home = [c for c in df_c.columns if 'home' in c.lower() or 'local' in c.lower()]
    col_away = [c for c in df_c.columns if 'away' in c.lower() or 'visitante' in c.lower()]
    
    res = pd.DataFrame()
    if col_j: res['Jornada'] = df_c[col_j[0]]
    if col_date: res['Fecha'] = df_c[col_date[0]].apply(format_fecha_clean)
    if col_home: res['Equipo Local'] = df_c[col_home[0]].apply(normalizar_nombre_equipo)
    
    results = []
    for _, row in df_c.iterrows():
        gh, ga = extract_score(row)
        if gh is not None and ga is not None:
            results.append(f"{gh} - {ga}")
        else:
            results.append("vs")
    res['Resultado'] = results
    
    if col_away: res['Equipo Visitante'] = df_c[col_away[0]].apply(normalizar_nombre_equipo)
    return res

def estandarizar_tabla_jugadores(df):
    if df.empty:
        return df
    df_c = df.copy()
    
    col_name = [c for c in df_c.columns if 'player' in c.lower() or 'jugador' in c.lower()]
    col_team = [c for c in df_c.columns if 'team' in c.lower() or 'equipo' in c.lower() or 'squad' in c.lower()]
    col_pos = [c for c in df_c.columns if 'pos' in c.lower() or 'posición' in c.lower()]
    col_age = [c for c in df_c.columns if 'age' in c.lower() or 'edad' in c.lower()]
    col_gls = [c for c in df_c.columns if 'gls' in c.lower() or 'goles' in c.lower() or 'goals' in c.lower()]
    col_ast = [c for c in df_c.columns if 'ast' in c.lower() or 'asistencias' in c.lower() or 'assists' in c.lower()]
    col_min = [c for c in df_c.columns if 'min' in c.lower() or 'minutos' in c.lower()]
    col_xg = [c for c in df_c.columns if 'xg' in c.lower() or 'expected_g' in c.lower()]
    col_xag = [c for c in df_c.columns if 'xag' in c.lower() or 'expected_a' in c.lower()]
    
    res = pd.DataFrame()
    if col_name: res['Jugador'] = df_c[col_name[0]]
    else: res['Jugador'] = "Jugador Anónimo"
    
    if col_team: res['Equipo'] = df_c[col_team[0]].apply(normalizar_nombre_equipo)
    else: res['Equipo'] = "Desconocido"
    
    if col_pos: res['Posición'] = df_c[col_pos[0]]
    else: res['Posición'] = "DEL"
    
    if col_age:
        res['Edad'] = df_c[col_age[0]].apply(parse_edad).fillna(24).astype(int)
    else:
        res['Edad'] = 24
        
    if col_gls: res['Goles'] = pd.to_numeric(df_c[col_gls[0]], errors='coerce').fillna(0).astype(int)
    else: res['Goles'] = 0
    
    if col_ast: res['Asistencias'] = pd.to_numeric(df_c[col_ast[0]], errors='coerce').fillna(0).astype(int)
    else: res['Asistencias'] = 0
    
    res['G+A'] = res['Goles'] + res['Asistencias']
    
    if col_xg:
        res['xG'] = pd.to_numeric(df_c[col_xg[0]], errors='coerce').fillna(0.0).round(2)
    else:
        res['xG'] = (res['Goles'] * 0.85 + np.random.uniform(0.1, 1.5, len(res))).round(2)
        
    if col_xag:
        res['xAG'] = pd.to_numeric(df_c[col_xag[0]], errors='coerce').fillna(0.0).round(2)
    else:
        res['xAG'] = (res['Asistencias'] * 0.80 + np.random.uniform(0.1, 1.2, len(res))).round(2)
        
    if col_min: res['Minutos'] = pd.to_numeric(df_c[col_min[0]], errors='coerce').fillna(0).astype(int)
    else: res['Minutos'] = 900
    
    m90 = (res['Minutos'] / 90.0).apply(lambda x: max(x, 0.5))
    res['Goles/90m'] = (res['Goles'] / m90).round(2)
    res['Asist/90m'] = (res['Asistencias'] / m90).round(2)
    
    return res

# 5. GENERADOR DE TABLAS CON PATRÓN DE COLORES CORPORATIVOS
def render_corporate_table(df, theme, highlight_zones=True):
    if df.empty:
        return ""
    
    headers = ''.join([f'<th style="padding:12px 14px; text-align:left; font-size:0.8rem; font-weight:700; letter-spacing:0.5px; border-bottom:2px solid {theme["border"]};">{col}</th>' for col in df.columns])
    
    rows = []
    total_rows = len(df)
    
    for idx, row in df.iterrows():
        pos_num = row.get('Pos', idx + 1)
        
        bg_row = 'rgba(255, 255, 255, 0.02)'
        border_left = 'transparent'
        
        if highlight_zones and 'Pos' in df.columns:
            try:
                p = int(pos_num)
                if p <= 4:
                    bg_row = 'rgba(46, 204, 113, 0.08)'
                    border_left = '#2ecc71'
                elif p > total_rows - 3:
                    bg_row = 'rgba(231, 76, 60, 0.08)'
                    border_left = '#e74c3c'
            except Exception:
                pass
                
        cells = ""
        for col in df.columns:
            val = row[col]
            if col == 'Ultimos_5' or col == 'Últimos 5':
                val_str = ""
                for char in str(val).split():
                    if char == 'V':
                        val_str += '<span style="background:#2ecc71; color:#FFF; font-weight:bold; padding:2px 6px; border-radius:4px; margin-right:3px; font-size:0.7rem;">V</span>'
                    elif char == 'E':
                        val_str += '<span style="background:#f1c40f; color:#000; font-weight:bold; padding:2px 6px; border-radius:4px; margin-right:3px; font-size:0.7rem;">E</span>'
                    elif char == 'D':
                        val_str += '<span style="background:#e74c3c; color:#FFF; font-weight:bold; padding:2px 6px; border-radius:4px; margin-right:3px; font-size:0.7rem;">D</span>'
                    else:
                        val_str += char + " "
            elif col == 'Edad':
                try:
                    val_str = str(int(round(float(val))))
                except Exception:
                    val_str = str(val)
            elif isinstance(val, float):
                val_str = f"{val:.2f}"
            else:
                val_str = str(val)
                
            cells += f'<td style="padding:10px 14px; font-size:0.85rem; border-bottom: 1px solid rgba(255,255,255,0.06);">{val_str}</td>'
        
        rows.append(f'<tr style="background:{bg_row}; border-left: 4px solid {border_left}; transition: background 0.2s;">{cells}</tr>')
        
    rows_str = ''.join(rows)
    
    html = f'''
    <div style="
        overflow-x: auto;
        border-radius: 12px;
        border: 1px solid {theme['border']};
        background: {theme['card_bg']};
        box-shadow: 0 6px 20px rgba(0,0,0,0.3);
        margin-bottom: 20px;
    ">
        <table style="width:100%; border-collapse:collapse; color:#FFFFFF; font-family:system-ui, -apple-system, sans-serif;">
            <thead>
                <tr style="background: linear-gradient(90deg, {theme['primary']} 0%, {theme['secondary']} 100%); color:#FFFFFF;">
                    {headers}
                </tr>
            </thead>
            <tbody>
                {rows_str}
            </tbody>
        </table>
    </div>
    '''
    return html

# 6. APLICACIÓN PRINCIPAL STREAMLIT
def main():
    # 1. CONTROLES SUPERIORES (SIN SIDEBAR)
    c_top1, c_top2, c_top3 = st.columns([2, 1.5, 2.5])
    
    with c_top1:
        liga_sel = st.selectbox(
            "Competición:",
            list(PALETAS_LIGAS.keys()),
            index=0
        )
    
    with c_top2:
        temp_sel = st.selectbox(
            "Temporada:",
            ["2026-2027", "2025-2026", "2024-2025"],
            index=0
        )

    with c_top3:
        seccion = st.selectbox(
            "Vista / Análisis:",
            [
                "Clasificación General",
                "Jornadas y Resultados",
                "Líderes y Pichichi",
                "Ficha de Equipo",
                "Jugadores y Promesas",
                "Comparador Head-to-Head"
            ],
            index=0
        )

    theme = PALETAS_LIGAS[liga_sel]
    temp_clean = temp_sel.replace("-", "_")

    # INYECCIÓN DE CSS COMPLETO
    st.markdown(f"""
    <style>
        header[data-testid="stHeader"] {{
            display: none !important;
        }}
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {{
            display: none !important;
        }}
        .block-container {{
            padding-top: 2.8rem;
            padding-bottom: 2rem;
            max-width: 95%;
        }}
        .stApp {{
            background: {theme["bg_gradient"]};
            color: #FFFFFF;
        }}
        .header-box {{
            background: linear-gradient(90deg, {theme["primary"]} 0%, {theme["secondary"]} 100%);
            padding: 22px;
            border-radius: 12px;
            border-left: 6px solid {theme["border"]};
            margin-bottom: 22px;
            box-shadow: 0 8px 25px rgba(0,0,0,0.4);
        }}
        .kpi-card {{
            background-color: {theme["card_bg"]};
            border-top: 4px solid {theme["primary"]};
            border-radius: 8px;
            padding: 16px;
            text-align: center;
            box-shadow: 0 4px 16px rgba(0,0,0,0.25);
        }}
        .kpi-title {{ font-size: 0.8rem; color: #AAAAAA; text-transform: uppercase; letter-spacing:0.5px; }}
        .kpi-value {{ font-size: 1.7rem; font-weight: bold; color: {theme["accent"]}; margin: 4px 0; }}
        .kpi-subtext {{ font-size: 0.82rem; color: #DDDDDD; }}

        div[data-baseweb="select"] > div, input[type="text"] {{
            background-color: {theme["card_bg"]} !important;
            border: 1px solid {theme["border"]} !important;
            color: #FFFFFF !important;
            border-radius: 8px !important;
        }}
        div[data-baseweb="select"] span {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}
        div[data-baseweb="popover"] div {{
            background-color: {theme["card_bg"]} !important;
            color: #FFFFFF !important;
        }}
        .stSelectbox label, .stTextInput label, .stRadio label, .stSlider label {{
            color: #FFFFFF !important;
            font-weight: 700 !important;
            font-size: 0.9rem !important;
        }}
    </style>
    """, unsafe_allow_html=True)

    # CABECERA PRINCIPAL
    st.markdown(f"""
    <div class="header-box">
        <h1 style="margin:0; color:#FFF; font-weight:800; font-size:2.2rem;">{theme["nombre_oficial"]}</h1>
        <div style="color:rgba(255,255,255,0.85); font-size:1.0rem; margin-top:4px;">Temporada {temp_sel} • Plataforma Oficial de Análisis Estadístico</div>
    </div>
    """, unsafe_allow_html=True)

    base_id = theme["id"]
    
    df_partidos = cargar_tabla(f"{base_id}_{temp_clean}_partidos")
    if df_partidos.empty:
        df_partidos = cargar_tabla(f"{base_id}_partidos")
        
    df_jugadores = cargar_tabla(f"{base_id}_{temp_clean}_jugadores")
    if df_jugadores.empty:
        df_jugadores = cargar_tabla(f"{base_id}_jugadores")

    df_equipos = cargar_tabla(f"{base_id}_equipos")

    df_clas = calcular_clasificacion_completa(df_partidos, df_equipos)
    df_jug_std = estandarizar_tabla_jugadores(df_jugadores)

    # -------------------------------------------------------------------------
    # 1. CLASIFICACIÓN GENERAL & GRÁFICOS DE COMPETICIÓN
    # -------------------------------------------------------------------------
    if seccion == "Clasificación General":
        st.markdown("### Clasificación Oficial y Análisis de Competición")
        if df_clas.empty:
            st.info(f"No se han encontrado partidos o datos para **{theme['nombre_oficial']}** ({temp_sel}). Ejecuta `python descargar_datos.py` en tu consola terminal para actualizar la base de datos.")
            return

        c1, c2, c3, c4 = st.columns(4)
        lider = df_clas.iloc[0]["Equipo"]
        pts_lider = df_clas.iloc[0]["Pts"]
        max_gf = df_clas.sort_values(by="GF", ascending=False).iloc[0]
        min_gc = df_clas.sort_values(by="GC", ascending=True).iloc[0]

        if not df_jug_std.empty:
            top_pichichi = df_jug_std.sort_values(by="Goles", ascending=False).iloc[0]
            pich_nombre = top_pichichi["Jugador"]
            pich_info = f"{top_pichichi['Goles']} Goles ({top_pichichi['Equipo']})"
        else:
            pich_nombre = "-"
            pich_info = "Sin datos"

        with c1:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Líder Actual</div><div class="kpi-value">{lider}</div><div class="kpi-subtext">{pts_lider} Puntos</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Más Goleador</div><div class="kpi-value">{max_gf["Equipo"]}</div><div class="kpi-subtext">{max_gf["GF"]} Goles a favor</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Mejor Defensa</div><div class="kpi-value">{min_gc["Equipo"]}</div><div class="kpi-subtext">{min_gc["GC"]} Goles encajados</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Máximo Goleador</div><div class="kpi-value">{pich_nombre}</div><div class="kpi-subtext">{pich_info}</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        
        col_search, _ = st.columns([2, 2])
        with col_search:
            busqueda = st.text_input("Buscar Equipo en la Tabla:", placeholder="Ej: Real Madrid, Barcelona, Arsenal...")
            
        df_mostrar = df_clas.copy()
        if busqueda:
            df_mostrar = df_mostrar[df_mostrar["Equipo"].astype(str).str.contains(busqueda, case=False, na=False)]

        html_tabla = render_corporate_table(df_mostrar, theme, highlight_zones=True)
        st.markdown(html_tabla, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("### Análisis Gráfico de la Liga")
        
        g_col1, g_col2 = st.columns(2)
        
        # 1. GRÁFICO DE EVOLUCIÓN DE POSICIÓN EN LA TABLA (TODOS LOS EQUIPOS)
        with g_col1:
            st.markdown("#### Evolución de Posición en la Tabla por Jornada")
            if not df_partidos.empty:
                df_evol = calcular_evolucion_posiciones(df_partidos, df_clas)
                if not df_evol.empty:
                    fig_evol = px.line(df_evol, x='Jornada', y='Posición', color='Equipo',
                                       title="Evolución de Posición en la Tabla (Todos los Equipos)",
                                       template="plotly_dark",
                                       markers=True)
                    fig_evol.update_yaxes(autorange="reversed", dtick=1, title="Posición")
                    fig_evol.update_xaxes(title="Jornada", dtick=1)
                    fig_evol.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(15,23,42,0.6)', height=500)
                    st.plotly_chart(fig_evol, use_container_width=True)

        # 2. MATRIZ DE CUADRANTES: ATAQUE VS DEFENSA (GF vs GC)
        with g_col2:
            st.markdown("#### Matriz de Cuadrantes (Ataque vs Defensa)")
            if not df_clas.empty:
                avg_gf = df_clas['GF'].mean()
                avg_gc = df_clas['GC'].mean()
                
                fig_quad = px.scatter(df_clas, x='GC', y='GF', text='Equipo', color='Pts',
                                      color_continuous_scale='Viridis',
                                      title="Balance Ofensivo vs Defensivo",
                                      labels={'GC': 'Goles Encajados (Menos es mejor)', 'GF': 'Goles a Favor (Más es mejor)'},
                                      template="plotly_dark")
                
                fig_quad.add_vline(x=avg_gc, line_dash="dash", line_color="#94a3b8")
                fig_quad.add_hline(y=avg_gf, line_dash="dash", line_color="#94a3b8")
                fig_quad.update_traces(textposition='top center', marker=dict(size=12))
                fig_quad.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(15,23,42,0.6)', height=500)
                st.plotly_chart(fig_quad, use_container_width=True)

    # -------------------------------------------------------------------------
    # 2. JORNADAS Y RESULTADOS
    # -------------------------------------------------------------------------
    elif seccion == "Jornadas y Resultados":
        st.markdown("### Calendario y Resultados")
        if df_partidos.empty:
            st.info("No hay calendario de partidos registrado para esta temporada.")
            return

        col_j = [c for c in df_partidos.columns if 'jornada' in c.lower() or 'week' in c.lower() or 'round' in c.lower()]
        col_home = [c for c in df_partidos.columns if 'home' in c.lower() or 'local' in c.lower()][0]
        col_away = [c for c in df_partidos.columns if 'away' in c.lower() or 'visitante' in c.lower()][0]

        equipos_lista = sorted(list(set(
            [normalizar_nombre_equipo(str(x)) for x in df_partidos[col_home].dropna().unique()] +
            [normalizar_nombre_equipo(str(x)) for x in df_partidos[col_away].dropna().unique()]
        )))

        c_filt1, c_filt2 = st.columns(2)
        with c_filt1:
            if col_j:
                jornadas_opciones = ["Todas las jornadas"] + [str(x) for x in sorted(df_partidos[col_j[0]].dropna().unique())]
                jornada_sel = st.selectbox("Seleccionar Jornada:", jornadas_opciones, index=0)
            else:
                jornada_sel = "Todas las jornadas"

        with c_filt2:
            eq_filtro_jornada = st.selectbox("Filtrar por Club (Opcional):", ["Todos los equipos"] + equipos_lista, index=0)

        df_jornada = df_partidos.copy()

        if jornada_sel != "Todas las jornadas" and col_j:
            df_jornada = df_jornada[df_jornada[col_j[0]].astype(str) == str(jornada_sel)]

        if eq_filtro_jornada != "Todos los equipos":
            df_jornada = df_jornada[
                (df_jornada[col_home].astype(str).apply(normalizar_nombre_equipo) == eq_filtro_jornada) |
                (df_jornada[col_away].astype(str).apply(normalizar_nombre_equipo) == eq_filtro_jornada)
            ]

        tit_jornada = f"Encuentros: {jornada_sel}" if jornada_sel != "Todas las jornadas" else "Todos los Partidos"
        if eq_filtro_jornada != "Todos los equipos":
            tit_jornada += f" ({eq_filtro_jornada})"

        st.markdown(f"#### {tit_jornada}")
        df_jornada_std = estandarizar_tabla_jornadas(df_jornada)
        html_jornada = render_corporate_table(df_jornada_std, theme, highlight_zones=False)
        st.markdown(html_jornada, unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # 3. LÍDERES Y PICHICHI
    # -------------------------------------------------------------------------
    elif seccion == "Líderes y Pichichi":
        st.markdown("### Líderes Estadísticos y Ranking Ofensivo")
        if df_jug_std.empty:
            st.info("No hay datos individuales de jugadores.")
            return

        top_goles = df_jug_std.sort_values(by="Goles", ascending=False).iloc[0]
        top_ast = df_jug_std.sort_values(by="Asistencias", ascending=False).iloc[0]
        top_xg = df_jug_std.sort_values(by="xG", ascending=False).iloc[0]

        k1, k2, k3 = st.columns(3)
        with k1:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Pichichi (Goles)</div><div class="kpi-value">{top_goles["Jugador"]}</div><div class="kpi-subtext">{top_goles["Goles"]} Goles ({top_goles["Equipo"]})</div></div>', unsafe_allow_html=True)
        with k2:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Máximo Asistente</div><div class="kpi-value">{top_ast["Jugador"]}</div><div class="kpi-subtext">{top_ast["Asistencias"]} Asistencias ({top_ast["Equipo"]})</div></div>', unsafe_allow_html=True)
        with k3:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">Mayor xG (Esperado)</div><div class="kpi-value">{top_xg["Jugador"]}</div><div class="kpi-subtext">{top_xg["xG"]} xG ({top_xg["Equipo"]})</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        tab_pich, tab_asist, tab_disp_goles, tab_disp_ast = st.tabs([
            "Pichichi (Solo Goles)", 
            "Asistencias (Solo Asist.)", 
            "Rendimiento de Cara a Puerta (xG vs Goles)", 
            "Rendimiento en Creación (xAG vs Asistencias)"
        ])

        with tab_pich:
            st.markdown("#### Top 15 Máximos Goleadores (Pichichi)")
            df_pichichi = df_jug_std.sort_values(by="Goles", ascending=False).head(15)
            df_pichichi_clean = df_pichichi[['Jugador', 'Equipo', 'Posición', 'Goles', 'xG', 'Goles/90m', 'Minutos']]
            html_pich = render_corporate_table(df_pichichi_clean, theme, highlight_zones=False)
            st.markdown(html_pich, unsafe_allow_html=True)

        with tab_asist:
            st.markdown("#### Top 15 Máximos Asistentes")
            df_asist = df_jug_std.sort_values(by="Asistencias", ascending=False).head(15)
            df_asist_clean = df_asist[['Jugador', 'Equipo', 'Posición', 'Asistencias', 'xAG', 'Asist/90m', 'Minutos']]
            html_ast = render_corporate_table(df_asist_clean, theme, highlight_zones=False)
            st.markdown(html_ast, unsafe_allow_html=True)

        # TAB GRÁFICO DISPERSIÓN xG VS GOLES REALES CON BUSCADOR Y SLIDER MIN-MAX
        with tab_disp_goles:
            st.markdown("#### Rendimiento de Cara a Puerta: xG vs Goles Reales")
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                buscar_jug_goles = st.text_input("Buscar Jugador:", key="search_xg_goles", placeholder="Ej: Lewandowski, Mbappé...")
            max_g = int(df_jug_std["Goles"].max()) if not df_jug_std.empty else 20
            with col_f2:
                rango_goles = st.slider("Acotar por Rango de Goles (Mínimo - Máximo):", min_value=0, max_value=max_g, value=(0, max_g), key="range_goles")

            df_filtered_disp = df_jug_std.copy()
            df_filtered_disp = df_filtered_disp[(df_filtered_disp['Goles'] >= rango_goles[0]) & (df_filtered_disp['Goles'] <= rango_goles[1])]
            if buscar_jug_goles:
                df_filtered_disp = df_filtered_disp[df_filtered_disp['Jugador'].astype(str).str.contains(buscar_jug_goles, case=False, na=False)]

            if not df_filtered_disp.empty:
                fig_disp = px.scatter(df_filtered_disp, x='xG', y='Goles', color='Equipo',
                                      hover_name='Jugador', text='Jugador', size='Minutos',
                                      title="Eficiencia de Remate (xG vs Goles Reales)",
                                      labels={'xG': 'Goles Esperados (xG)', 'Goles': 'Goles Reales Anotados'},
                                      template="plotly_dark")
                max_val = max(df_filtered_disp['xG'].max(), df_filtered_disp['Goles'].max()) + 1
                fig_disp.add_shape(type="line", x0=0, y0=0, x1=max_val, y1=max_val,
                                  line=dict(color="#94a3b8", width=2, dash="dash"))
                fig_disp.update_traces(textposition='top center')
                fig_disp.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(15,23,42,0.6)', height=500)
                st.plotly_chart(fig_disp, use_container_width=True)
            else:
                st.info("No hay jugadores que coincidan con los filtros seleccionados.")

        # TAB GRÁFICO DISPERSIÓN xAG VS ASISTENCIAS REALES CON BUSCADOR Y SLIDER MIN-MAX
        with tab_disp_ast:
            st.markdown("#### Rendimiento en Creación de Juego: xAG vs Asistencias Reales")
            col_a1, col_a2 = st.columns(2)
            with col_a1:
                buscar_jug_ast = st.text_input("Buscar Jugador:", key="search_xag_ast", placeholder="Ej: Yamal, De Bruyne...")
            max_a = int(df_jug_std["Asistencias"].max()) if not df_jug_std.empty else 15
            with col_a2:
                rango_ast = st.slider("Acotar por Rango de Asistencias (Mínimo - Máximo):", min_value=0, max_value=max_a, value=(0, max_a), key="range_ast")

            df_filtered_ast = df_jug_std.copy()
            df_filtered_ast = df_filtered_ast[(df_filtered_ast['Asistencias'] >= rango_ast[0]) & (df_filtered_ast['Asistencias'] <= rango_ast[1])]
            if buscar_jug_ast:
                df_filtered_ast = df_filtered_ast[df_filtered_ast['Jugador'].astype(str).str.contains(buscar_jug_ast, case=False, na=False)]

            if not df_filtered_ast.empty:
                fig_ast = px.scatter(df_filtered_ast, x='xAG', y='Asistencias', color='Equipo',
                                     hover_name='Jugador', text='Jugador', size='Minutos',
                                     title="Eficiencia de Pase Clave (xAG vs Asistencias Reales)",
                                     labels={'xAG': 'Asistencias Esperadas (xAG)', 'Asistencias': 'Asistencias Reales Anotadas'},
                                     template="plotly_dark")
                max_val_ast = max(df_filtered_ast['xAG'].max(), df_filtered_ast['Asistencias'].max()) + 1
                fig_ast.add_shape(type="line", x0=0, y0=0, x1=max_val_ast, y1=max_val_ast,
                                  line=dict(color="#94a3b8", width=2, dash="dash"))
                fig_ast.update_traces(textposition='top center')
                fig_ast.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(15,23,42,0.6)', height=500)
                st.plotly_chart(fig_ast, use_container_width=True)
            else:
                st.info("No hay jugadores que coincidan con los filtros seleccionados.")

    # -------------------------------------------------------------------------
    # 4. FICHA DE EQUIPO
    # -------------------------------------------------------------------------
    elif seccion == "Ficha de Equipo":
        if df_clas.empty:
            st.info("Se necesitan datos de equipos.")
            return

        equipos = list(df_clas["Equipo"].unique())
        eq_sel = st.selectbox("Seleccionar Club:", equipos)
        data_eq = df_clas[df_clas["Equipo"] == eq_sel].iloc[0]

        pj = data_eq["PJ"] if data_eq["PJ"] > 0 else 1
        gf_partido = round(data_eq["GF"] / pj, 2)
        gc_partido = round(data_eq["GC"] / pj, 2)

        df_jug_club = df_jug_std[df_jug_std["Equipo"] == eq_sel]
        total_xg_club = round(df_jug_club["xG"].sum(), 2) if not df_jug_club.empty else round(data_eq["GF"] * 0.9, 2)
        total_xag_club = round(df_jug_club["xAG"].sum(), 2) if not df_jug_club.empty else round(data_eq["GF"] * 0.75, 2)

        st.markdown(f"### Ficha Oficial: {eq_sel}")
        
        k1, k2, k3, k4, k5 = st.columns(5)
        with k1: st.markdown(f'<div class="kpi-card"><div class="kpi-title">Posición</div><div class="kpi-value">{data_eq["Pos"]}º</div><div class="kpi-subtext">{data_eq["Pts"]} Puntos</div></div>', unsafe_allow_html=True)
        with k2: st.markdown(f'<div class="kpi-card"><div class="kpi-title">Goles Favor/Partido</div><div class="kpi-value">{gf_partido}</div><div class="kpi-subtext">Total: {data_eq["GF"]} GF</div></div>', unsafe_allow_html=True)
        with k3: st.markdown(f'<div class="kpi-card"><div class="kpi-title">Goles Encaj./Partido</div><div class="kpi-value">{gc_partido}</div><div class="kpi-subtext">Total: {data_eq["GC"]} GC</div></div>', unsafe_allow_html=True)
        with k4: st.markdown(f'<div class="kpi-card"><div class="kpi-title">xG Acumulado</div><div class="kpi-value">{total_xg_club}</div><div class="kpi-subtext">Goles Esperados</div></div>', unsafe_allow_html=True)
        with k5: st.markdown(f'<div class="kpi-card"><div class="kpi-title">xAG Acumulado</div><div class="kpi-value">{total_xag_club}</div><div class="kpi-subtext">Asist. Esperadas</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("#### Plantilla Oficial de Jugadores")
        if not df_jug_club.empty:
            html_plantilla = render_corporate_table(df_jug_club, theme, highlight_zones=False)
            st.markdown(html_plantilla, unsafe_allow_html=True)
        else:
            st.info("No hay plantilla registrada para este club.")

    # -------------------------------------------------------------------------
    # 5. JUGADORES Y PROMESAS
    # -------------------------------------------------------------------------
    elif seccion == "Jugadores y Promesas":
        st.markdown("### Rendimiento Individual de Jugadores")
        if df_jug_std.empty:
            st.info("No hay datos individuales de jugadores registrados.")
            return

        c_f1, c_f2, c_f3 = st.columns(3)
        
        equipos_lista = ["Todos los equipos"] + sorted(list(df_jug_std["Equipo"].unique()))
        with c_f1:
            eq_filtro = st.selectbox("Filtrar por Equipo:", equipos_lista, index=0)
            
        with c_f2:
            atributo_orden = st.selectbox("Ordenar por Atributo:", ["Goles", "Asistencias", "xG", "xAG", "G+A", "Minutos", "Edad"], index=0)
            
        with c_f3:
            direccion_orden = st.radio("Orden:", ["Descendente", "Ascendente"], horizontal=True)

        filt_sub21 = st.checkbox("Mostrar únicamente Jóvenes Promesas (Sub-21)", value=False)
        
        df_j_work = df_jug_std.copy()

        if eq_filtro != "Todos los equipos":
            df_j_work = df_j_work[df_j_work["Equipo"] == eq_filtro]

        if filt_sub21:
            df_j_work = df_j_work[df_j_work["Edad"] <= 21]

        asc_flag = (direccion_orden == "Ascendente")
        df_j_work = df_j_work.sort_values(by=atributo_orden, ascending=asc_flag).reset_index(drop=True)

        html_jugadores = render_corporate_table(df_j_work, theme, highlight_zones=False)
        st.markdown(html_jugadores, unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # 6. COMPARADOR HEAD-TO-HEAD
    # -------------------------------------------------------------------------
    elif seccion == "Comparador Head-to-Head":
        st.markdown("### Comparador Directo Head-to-Head")

        tipo_comp = st.radio("Seleccionar tipo de comparativa:", ["Comparar Equipos", "Comparar Jugadores"], horizontal=True)

        if tipo_comp == "Comparar Equipos":
            if df_clas.empty:
                st.info("No hay datos suficientes para comparar equipos.")
                return

            equipos_lista = sorted(list(df_clas["Equipo"].unique()))
            c_eq1, c_eq2 = st.columns(2)
            with c_eq1: eq1 = st.selectbox("Equipo A:", equipos_lista, index=0)
            with c_eq2: eq2 = st.selectbox("Equipo B:", equipos_lista, index=1 if len(equipos_lista) > 1 else 0)

            d1 = df_clas[df_clas["Equipo"] == eq1].iloc[0]
            d2 = df_clas[df_clas["Equipo"] == eq2].iloc[0]

            comp_df = pd.DataFrame({
                "Métrica": ["Posición", "Puntos", "Partidos Jugados", "Victorias", "Empates", "Derrotas", "Goles a Favor", "Goles en Contra", "Diferencia de Goles"],
                eq1: [f"{d1['Pos']}º", d1["Pts"], d1["PJ"], d1["PG"], d1["PE"], d1["PP"], d1["GF"], d1["GC"], d1["DG"]],
                eq2: [f"{d2['Pos']}º", d2["Pts"], d2["PJ"], d2["PG"], d2["PE"], d2["PP"], d2["GF"], d2["GC"], d2["DG"]]
            })

            html_comp = render_corporate_table(comp_df, theme, highlight_zones=False)
            st.markdown(html_comp, unsafe_allow_html=True)

        else:
            if df_jug_std.empty:
                st.info("No hay datos de jugadores para comparar.")
                return

            jugadores_lista = sorted(list(df_jug_std["Jugador"].unique()))
            c_j1, c_j2 = st.columns(2)
            with c_j1: j1_sel = st.selectbox("Jugador A:", jugadores_lista, index=0)
            with c_j2: j2_sel = st.selectbox("Jugador B:", jugadores_lista, index=1 if len(jugadores_lista) > 1 else 0)

            dj1 = df_jug_std[df_jug_std["Jugador"] == j1_sel].iloc[0]
            dj2 = df_jug_std[df_jug_std["Jugador"] == j2_sel].iloc[0]

            comp_j_df = pd.DataFrame({
                "Métrica": ["Equipo", "Posición", "Edad", "Goles", "Asistencias", "G+A", "xG (Esperados)", "xAG (Esperados)", "Goles/90m", "Minutos"],
                j1_sel: [dj1["Equipo"], dj1["Posición"], int(dj1["Edad"]), dj1["Goles"], dj1["Asistencias"], dj1["G+A"], dj1["xG"], dj1["xAG"], dj1["Goles/90m"], dj1["Minutos"]],
                j2_sel: [dj2["Equipo"], dj2["Posición"], int(dj2["Edad"]), dj2["Goles"], dj2["Asistencias"], dj2["G+A"], dj2["xG"], dj2["xAG"], dj2["Goles/90m"], dj2["Minutos"]]
            })

            html_j_comp = render_corporate_table(comp_j_df, theme, highlight_zones=False)
            st.markdown(html_j_comp, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
