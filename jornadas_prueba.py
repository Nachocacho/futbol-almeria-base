import os
import re
import time
import random
import requests
import pandas as pd
from bs4 import BeautifulSoup
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# =====================================================
# 1. CATEGORÍAS: lo único que tienes que editar
#    "nombre": código_comp  (el número tras comp= en la URL)
#    No cambies un nombre una vez cargado, o duplicarás partidos.
# =====================================================
CATEGORIAS = {
    "3_rfef_gr9_m_alm": 26705,
    "dh_senior_gr2_m_alm": 26717,
    "1_senior_m_alm": 26743,
    "2_senior_m_alm": 26754,
    "ln_juvenil_m": 26742,   
    "2_juvenil_m_alm": 27121,
    "3_juvenil_gr1_m_alm": 28167,
    "3_juvenil_gr2_m_alm": 28168,
    "3_juvenil_gr3_m_alm": 28169,    
    "1_cadete_gr2_m": 26723,
    "2_cadete_m_alm": 27200,   
    "3_cadete_gr1_m_alm": 27874,
    "3_cadete_gr2_m_alm": 27875,
    "4_cadete_gr1_m_alm": 28411,
    "4_cadete_gr2_m_alm": 28412,
    "4_cadete_gr3_m_alm": 28413,
    "2_infantil_m_alm": 27462,
    "3_infantil_gr1_m_alm": 27958,   
    "3_infantil_gr2_m_alm": 27959,
    "4_infantil_gr1_m_alm": 28564, 
    "4_infantil_gr2_m_alm": 28565,
    "4_infantil_gr3_m_alm": 28566,
    "4_infantil_gr4_m_alm": 28567,   
    "3_rfef_f": 26775,
    "2_senior_f_alm": 28665,
    "2_cadete_f_alm": 27923,   
    "2_alevin_f_alm": 28740,   
}

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
sesion = requests.Session()
sesion.headers.update(headers)

# =====================================================
# 2. Conexión y tabla
# =====================================================
engine = create_engine(URL.create(
    "postgresql+psycopg",
    username="postgres",
    password=os.environ.get("PG_PASSWORD", "2005"),
    host="localhost", port=5432, database="futbol_db"))

with engine.begin() as con:
    con.execute(text("""
        CREATE TABLE IF NOT EXISTS partidos_historico (
            id SERIAL PRIMARY KEY,
            categoria VARCHAR(60),
            jornada INT,
            fecha DATE,
            local VARCHAR(100),
            goles_local INT,
            goles_visitante INT,
            visitante VARCHAR(100),
            UNIQUE (categoria, jornada, local, visitante)
        )"""))


# =====================================================
# 3. Funciones
# =====================================================
def pedir(comp, jor, intentos=3):
    url = f"https://www.lapreferente.com/index.php?comp={comp}&accion=&jor={jor}"
    for i in range(intentos):
        time.sleep(random.uniform(2, 4))
        r = sesion.get(url, timeout=15)
        if r.status_code in (403, 429):
            espera = 30 * (i + 1)
            print(f"  Posible bloqueo ({r.status_code}). Espero {espera}s...")
            time.sleep(espera)
            continue
        r.raise_for_status()
        return BeautifulSoup(r.content, "lxml", from_encoding="iso-8859-1")
    raise SystemExit("Bloqueado por la web. Para aquí y vuelve más tarde.")


def partidos_de(soup, jor):
    """Partidos con marcador de la jornada pedida."""
    out = []
    for tr in soup.select("tr#filaPartido"):
        marcador = tr.select_one("td.v11redb")
        spans = tr.select("span")
        if not (marcador and len(spans) >= 2) or " - " not in marcador.get_text():
            continue
        tabla = tr.find_parent("table")
        th = tabla.select_one("th") if tabla else None
        m = re.search(r"JORNADA (\d+) - (\d+)/(\d+)/(\d+)", th.get_text()) if th else None
        if not m or int(m.group(1)) != jor:
            continue  # descarta paneles de otras jornadas
        try:
            gl, gv = marcador.get_text(strip=True).split(" - ")
            out.append({
                "jornada": jor,
                "fecha": f"{m.group(4)}-{int(m.group(3)):02d}-{int(m.group(2)):02d}",
                "local": spans[0].get_text(strip=True),
                "goles_local": int(gl),
                "goles_visitante": int(gv),
                "visitante": spans[1].get_text(strip=True)})
        except ValueError:
            continue  # marcador raro (aplazado, etc.)
    return out


SQL_UPSERT = text("""
    INSERT INTO partidos_historico
        (categoria, jornada, fecha, local, goles_local, goles_visitante, visitante)
    VALUES (:c, :j, :f, :l, :gl, :gv, :v)
    ON CONFLICT (categoria, jornada, local, visitante) DO UPDATE
    SET goles_local = EXCLUDED.goles_local,
        goles_visitante = EXCLUDED.goles_visitante,
        fecha = EXCLUDED.fecha
    WHERE partidos_historico.goles_local IS DISTINCT FROM EXCLUDED.goles_local
       OR partidos_historico.goles_visitante IS DISTINCT FROM EXCLUDED.goles_visitante
       OR partidos_historico.fecha IS DISTINCT FROM EXCLUDED.fecha
""")

# =====================================================
# 4. Bucle principal
# =====================================================
resumen = {}
fallidas = []

for categoria, comp in CATEGORIAS.items():
    print(f"\n== {categoria} (comp={comp}) ==")
    try:
        # Última jornada ya guardada para esta categoría
        with engine.connect() as con:
            ultima = con.execute(text(
                "SELECT COALESCE(MAX(jornada), 0) FROM partidos_historico "
                "WHERE categoria = :c"), {"c": categoria}).scalar()
        desde = max(1, ultima - 1)  # repasa la anterior por aplazados/correcciones

        soup = pedir(comp, desde)
        total = len(soup.select("#comboJornadaFin option")) or 40
        print(f"Última guardada: {ultima} | reviso desde la {desde} hasta la {total}")

        cambios = 0
        vacias = 0
        for jor in range(desde, total + 1):
            datos = partidos_de(soup if jor == desde else pedir(comp, jor), jor)
            print(f"  Jornada {jor}: {len(datos)} partidos con marcador")

            if not datos:
                vacias += 1
                # Dos jornadas seguidas vacías pasada la última guardada:
                # las siguientes aún no se han jugado
                if vacias >= 2 and jor > ultima:
                    print("  Sin más marcadores, paro aquí")
                    break
                continue
            vacias = 0

            with engine.begin() as con:
                for p in datos:
                    res = con.execute(SQL_UPSERT, {
                        "c": categoria, "j": p["jornada"], "f": p["fecha"],
                        "l": p["local"], "gl": p["goles_local"],
                        "gv": p["goles_visitante"], "v": p["visitante"]})
                    cambios += res.rowcount

        resumen[categoria] = cambios
        print(f"Filas nuevas o actualizadas: {cambios}")

    except SystemExit:
        raise  # bloqueo: parar todo
    except Exception as e:
        print(f"❌ Error en {categoria}: {e}")
        fallidas.append(categoria)

# =====================================================
# 5. Resumen final
# =====================================================
print("\n=== RESUMEN ===")
for c, n in resumen.items():
    print(f"{c}: {n} filas nuevas o actualizadas")
if fallidas:
    print("Categorías con error:", fallidas)

print(pd.read_sql(
    "SELECT categoria, COUNT(*) AS partidos, MAX(jornada) AS ultima_jornada "
    "FROM partidos_historico GROUP BY categoria ORDER BY categoria", engine))