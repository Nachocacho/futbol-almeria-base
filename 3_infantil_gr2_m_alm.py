import re
import requests
import pandas as pd
from bs4 import BeautifulSoup
from sqlalchemy import create_engine

# 1. URLs a probar (pon aquí la de tu competición; la segunda es la portada)
url = [
    "https://www.lapreferente.com/C27959-1/tercera-andaluza-almeria-gr2/estadisticas.html"
    
]
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

print("1. Obteniendo datos de LaPreferente...")
clasif = pd.DataFrame()
df_partidos = pd.DataFrame()

for url in url:
    print("Probando:", url)
    r = requests.get(url, headers=headers, timeout=15)
    soup = BeautifulSoup(r.content, "lxml", from_encoding="iso-8859-1")

    # Diagnóstico
    print("  status:", r.status_code,
          "| #tableClasif:", len(soup.select("#tableClasif")),
          "| filas efectoHover:", len(soup.select("#tableClasif tr.efectoHover")),
          "| filaPartido:", len(soup.select("tr#filaPartido")))

    # 2. Clasificación (tolerante)
    filas = []
    for tr in soup.select("#tableClasif tr.efectoHover"):
        td_pos = tr.find("td")
        nombre = tr.select_one("span.size12")
        pt = tr.select_one("td[title^='Puntos']")
        nums = [a.get_text(strip=True) for a in tr.select("a.v10190e7f")]
        if not (td_pos and nombre and pt) or len(nums) != 6:
            print("  Fila saltada:", tr.get_text(" ", strip=True)[:80])
            continue
        filas.append([td_pos.get_text(strip=True), nombre.get_text(strip=True),
                      pt.get_text(strip=True)] + nums)

    if filas:
        clasif = pd.DataFrame(filas, columns=["pos", "equipo", "pt", "pj", "pg", "pe", "pp", "gf", "gc"])
        cols = ["pos", "pt", "pj", "pg", "pe", "pp", "gf", "gc"]
        clasif[cols] = clasif[cols].apply(pd.to_numeric, errors="coerce")

    # 3. Partidos con marcador
    partidos = []
    for tr in soup.select("tr#filaPartido"):
        marcador = tr.select_one("td.v11redb")
        spans = tr.select("span")
        if not (marcador and len(spans) >= 2) or " - " not in marcador.get_text():
            continue
        tabla = tr.find_parent("table")
        th = tabla.select_one("th") if tabla else None
        m = re.search(r"JORNADA (\d+) - (\d+)/(\d+)/(\d+)", th.get_text()) if th else None
        if not m:
            continue
        gl, gv = marcador.get_text(strip=True).split(" - ")
        partidos.append({
            "jornada": int(m.group(1)),
            "fecha": f"{m.group(4)}-{int(m.group(3)):02d}-{int(m.group(2)):02d}",
            "local": spans[0].get_text(strip=True),
            "goles_local": int(gl),
            "goles_visitante": int(gv),
            "visitante": spans[1].get_text(strip=True)})

    if partidos:
        df_partidos = pd.DataFrame(partidos)
        df_partidos["fecha"] = pd.to_datetime(df_partidos["fecha"]).dt.date
    if not clasif.empty and not df_partidos.empty:
        break

print(clasif)
print(df_partidos)

if clasif.empty and df_partidos.empty:
    raise SystemExit("No se encontró nada. Pégame la salida del diagnóstico.")

# 4. Guardar en PostgreSQL
engine = create_engine("postgresql+psycopg://postgres:2005@localhost:5432/futbol_db")
if not clasif.empty:
    clasif.to_sql("clasificacion_3_infantil_gr2_m_alm", engine, if_exists="replace", index=False)
if not df_partidos.empty:
    df_partidos.to_sql("partidos_3_infantil_gr2_m_alm", engine, if_exists="replace", index=False)
print("✅ Guardado en PostgreSQL")