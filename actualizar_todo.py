"""
actualizar_todo.py
Sube las tablas de la base de datos local (futbol_local.db) a la base de datos
en la nube (Neon / PostgreSQL), de la que lee la aplicación de Streamlit.

Uso:
    python actualizar_todo.py          # pide confirmación antes de subir
    python actualizar_todo.py --yes    # sube sin preguntar

La dirección de la base de datos en la nube NO está escrita en el código.
Se lee, por este orden, de:
    1. La variable de entorno DATABASE_URL
    2. El archivo .streamlit/secrets.toml (clave DATABASE_URL)
"""

import os
import sys
import pandas as pd
from sqlalchemy import create_engine

# ---------------------------------------------------------
# CONFIGURACIÓN
# ---------------------------------------------------------
DB_LOCAL = "futbol.db"

# None = subir todas las tablas. O una tupla de prefijos, por ejemplo:
# PREFIJOS_SUBIR = ("clasificacion_", "partidos_", "jugadores_", "jornadas_historico_")
PREFIJOS_SUBIR = None

# La app lee los partidos de una única tabla "partidos_historico", filtrando por
# la columna "categoria". Si está activado, se construye juntando todas las
# tablas "partidos_<competicion>" y añadiendo esa columna.
CONSTRUIR_HISTORICO = True


# ---------------------------------------------------------
# FUNCIONES
# ---------------------------------------------------------
def obtener_url_nube():
    """Devuelve la URL de la base de datos en la nube (sin escribirla en el código)."""
    url = os.environ.get("DATABASE_URL")

    if not url:
        ruta = os.path.join(".streamlit", "secrets.toml")
        if os.path.exists(ruta):
            try:
                import tomllib
            except ImportError:
                import tomli as tomllib  # pip install tomli (Python < 3.11)
            with open(ruta, "rb") as f:
                url = tomllib.load(f).get("DATABASE_URL")

    if url and url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def listar_tablas_locales(engine_local):
    df = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;",
        engine_local,
    )
    return df["name"].tolist()


def construir_partidos_historico(engine_local, tablas):
    """Junta todas las tablas partidos_<competicion> en una sola, con columna 'categoria'."""
    trozos = []
    for t in tablas:
        if t.startswith("partidos_") and t != "partidos_historico":
            df = pd.read_sql(f'SELECT * FROM "{t}";', engine_local)
            if df.empty:
                continue
            df["categoria"] = t[len("partidos_"):]
            trozos.append(df)
    if not trozos:
        return None
    return pd.concat(trozos, ignore_index=True)


# ---------------------------------------------------------
# PROGRAMA PRINCIPAL
# ---------------------------------------------------------
def main():
    if not os.path.exists(DB_LOCAL):
        sys.exit(f"❌ No se encuentra '{DB_LOCAL}' en esta carpeta ({os.getcwd()}).")

    url_nube = obtener_url_nube()
    if not url_nube:
        sys.exit(
            "❌ No se encontró DATABASE_URL.\n"
            "   Defínela como variable de entorno o en .streamlit/secrets.toml"
        )

    engine_local = create_engine(f"sqlite:///{DB_LOCAL}")
    engine_nube = create_engine(url_nube)

    # 1. Preparar la lista de tablas a subir
    tablas = listar_tablas_locales(engine_local)
    if PREFIJOS_SUBIR:
        tablas = [t for t in tablas if t.startswith(PREFIJOS_SUBIR)]

    a_subir = {}
    for t in tablas:
        if CONSTRUIR_HISTORICO and t == "partidos_historico":
            continue  # se reconstruye abajo
        a_subir[t] = pd.read_sql(f'SELECT * FROM "{t}";', engine_local)

    if CONSTRUIR_HISTORICO:
        df_hist = construir_partidos_historico(engine_local, tablas)
        if df_hist is not None:
            a_subir["partidos_historico"] = df_hist

    if not a_subir:
        sys.exit("⚠️ No hay tablas que subir.")

    # 2. Resumen y confirmación
    print(f"📦 Base local: {DB_LOCAL}")
    print(f"☁️  Destino:    {engine_nube.url.host} / {engine_nube.url.database}")
    print(f"\nTablas a subir ({len(a_subir)}):")
    for nombre, df in a_subir.items():
        print(f"   • {nombre}  ({len(df)} filas)")

    print("\n⚠️  Las tablas con el mismo nombre en la nube se REEMPLAZARÁN por completo.")
    if "--yes" not in sys.argv:
        if input("¿Continuar? (s/n): ").strip().lower() not in ("s", "si", "sí", "y", "yes"):
            sys.exit("Cancelado.")

    # 3. Subir tabla por tabla
    print("\n🚀 Subiendo datos a la nube...")
    correctas, fallidas = 0, []
    for nombre, df in a_subir.items():
        try:
            df.to_sql(
                nombre,
                engine_nube,
                if_exists="replace",
                index=False,
                chunksize=500,
                method="multi",
            )
            print(f"   ✅ {nombre} ({len(df)} filas)")
            correctas += 1
        except Exception as e:
            print(f"   ❌ {nombre}: {e}")
            fallidas.append(nombre)

    # 4. Resultado
    print(f"\n--- RESULTADO: {correctas} tablas subidas, {len(fallidas)} con error ---")
    if fallidas:
        print("Con error:", ", ".join(fallidas))
        sys.exit(1)
    print("✅ Nube actualizada. La app mostrará los datos nuevos en unos minutos (caché de Streamlit).")


if __name__ == "__main__":
    main()