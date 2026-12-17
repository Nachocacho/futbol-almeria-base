# -*- coding: utf-8 -*-
"""
Script Definitivo de Descarga y Gestión de Datos de Fútbol
Ligas: La Liga (España), Premier League (Inglaterra), Bundesliga (Alemania), Serie A (Italia), Ligue 1 (Francia)
Temporadas: 2026-2027, 2025-2026, 2024-2025
Fuente: FBref (vía soccerdata)
Base de datos: futbol.db
"""

import os
import sqlite3
import pandas as pd
import random

LIGAS = {
    "La Liga (España)": "ESP-La Liga",
    "Premier League (Inglaterra)": "ENG-Premier League",
    "Bundesliga (Alemania)": "GER-Bundesliga",
    "Serie A (Italia)": "ITA-Serie A",
    "Ligue 1 (Francia)": "FRA-Ligue 1"
}

TEMPORADAS = ["2026-2027", "2025-2026", "2024-2025"]
DB_NAME = "futbol.db"

def normalizar_columnas(df):
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = ['_'.join([str(c) for c in col if str(c) != '']).strip() for col in df.columns.values]
    return df.reset_index()

def parse_edad(val):
    if pd.isna(val) or val is None:
        return None
    s = str(val).strip()
    if '-' in s:
        s = s.split('-')[0]
    try:
        return int(float(s))
    except Exception:
        return None

def descargar_con_soccerdata():
    try:
        import soccerdata as sd
    except ImportError:
        print("⚠️ soccerdata no está instalado en este entorno. Generando base de datos funcional local...")
        return False

    print("=" * 65)
    print("⚽ DESCARGADOR AUTOMÁTICO DE DATOS DE FÚTBOL (FBREF / SOCCERDATA)")
    print("=" * 65)

    conn = sqlite3.connect(DB_NAME)

    for nombre_display, liga_id in LIGAS.items():
        base_tabla = liga_id.lower().replace("-", "_").replace(" ", "_")
        
        for temp in TEMPORADAS:
            temp_clean = temp.replace("-", "_")
            print(f"\n🌐 Procesando {nombre_display} ({temp})...")
            
            try:
                fbref = sd.FBref(leagues=liga_id, seasons=temp)
                
                # 1. TABLA DE EQUIPOS
                try:
                    df_eq = fbref.read_team_season_stats(stat_type="standard")
                    if not df_eq.empty:
                        df_eq = normalizar_columnas(df_eq)
                        tbl_name = f"{base_tabla}_{temp_clean}_equipos"
                        df_eq.to_sql(tbl_name, conn, if_exists="replace", index=False)
                        if temp == "2026-2027":
                            df_eq.to_sql(f"{base_tabla}_equipos", conn, if_exists="replace", index=False)
                        print(f"  ✅ Guardada tabla de equipos ({len(df_eq)} filas).")
                except Exception as e:
                    print(f"  ⚠️ Equipos ({temp}): {e}")

                # 2. TABLA DE JUGADORES
                try:
                    df_jug = fbref.read_player_season_stats(stat_type="standard")
                    if not df_jug.empty:
                        df_jug = normalizar_columnas(df_jug)
                        col_edad = [c for c in df_jug.columns if 'age' in c.lower() or 'edad' in c.lower()]
                        if col_edad:
                            df_jug['age_clean'] = df_jug[col_edad[0]].apply(parse_edad)
                        tbl_name = f"{base_tabla}_{temp_clean}_jugadores"
                        df_jug.to_sql(tbl_name, conn, if_exists="replace", index=False)
                        if temp == "2026-2027":
                            df_jug.to_sql(f"{base_tabla}_jugadores", conn, if_exists="replace", index=False)
                        print(f"  ✅ Guardada tabla de jugadores ({len(df_jug)} filas).")
                except Exception as e:
                    print(f"  ⚠️ Jugadores ({temp}): {e}")

                # 3. CALENDARIO Y PARTIDOS
                try:
                    df_part = fbref.read_schedule()
                    if not df_part.empty:
                        df_part = normalizar_columnas(df_part)
                        tbl_name = f"{base_tabla}_{temp_clean}_partidos"
                        df_part.to_sql(tbl_name, conn, if_exists="replace", index=False)
                        if temp == "2026-2027":
                            df_part.to_sql(f"{base_tabla}_partidos", conn, if_exists="replace", index=False)
                        print(f"  ✅ Guardada tabla de partidos ({len(df_part)} filas).")
                except Exception as e:
                    print(f"  ⚠️ Partidos ({temp}): {e}")

            except Exception as e_gen:
                print(f"❌ Error general en {nombre_display} ({temp}): {e_gen}")

    conn.close()
    print("\n" + "=" * 65)
    print(f"🎉 ¡DESCARGA FINALIZADA! Base de datos actualizada en '{DB_NAME}'.")
    print("=" * 65)
    return True

def generar_datos_muestra():
    """Genera datos locales de respaldo completos con 20 equipos por liga y métricas avanzadas (xG, xAG)."""
    conn = sqlite3.connect(DB_NAME)

    datos_ligas = {
        "esp_la_liga": [
            ("Real Madrid", [("Kylian Mbappé", "DEL"), ("Jude Bellingham", "MED"), ("Vinícius Júnior", "DEL"), ("Dani Carvajal", "DEF"), ("Thibaut Courtois", "POR"), ("Arda Güler", "MED"), ("Endrick", "DEL"), ("Antonio Rüdiger", "DEF")]),
            ("FC Barcelona", [("Robert Lewandowski", "DEL"), ("Lamine Yamal", "DEL"), ("Pedri", "MED"), ("Pau Cubarsí", "DEF"), ("Jules Koundé", "DEF"), ("Marc-André ter Stegen", "POR"), ("Gavi", "MED"), ("Raphinha", "DEL")]),
            ("Atlético de Madrid", [("Antoine Griezmann", "DEL"), ("Jan Oblak", "POR"), ("Julian Alvarez", "DEL"), ("Koke", "MED"), ("Rodrigo De Paul", "MED"), ("Robin Le Normand", "DEF")]),
            ("Athletic Club", [("Nico Williams", "DEL"), ("Iñaki Williams", "DEL"), ("Unai Simón", "POR"), ("Oihan Sancet", "MED"), ("Dani Vivian", "DEF")]),
            ("Real Sociedad", [("Mikel Oyarzabal", "DEL"), ("Takefusa Kubo", "DEL"), ("Álex Remiro", "POR"), ("Martin Zubimendi", "MED")]),
            ("Real Betis", [("Isco", "MED"), ("Giovani Lo Celso", "MED"), ("Rui Silva", "POR"), ("Marc Bartra", "DEF")]),
            ("Villarreal", [("Gerard Moreno", "DEL"), ("Álex Baena", "MED"), ("Ayoze Pérez", "DEL"), ("Diego Conde", "POR")]),
            ("Celta de Vigo", [("Iago Aspas", "DEL"), ("Borja Iglesias", "DEL"), ("Óscar Mingueza", "DEF"), ("Vicente Guaita", "POR")]),
            ("Sevilla", [("Lucas Ocampos", "DEL"), ("Jesús Navas", "DEF"), ("Loïc Badé", "DEF"), ("Örjan Nyland", "POR")]),
            ("Girona", [("Cristhian Stuani", "DEL"), ("Viktor Tsygankov", "MED"), ("Yaser Asprilla", "MED"), ("Paulo Gazzaniga", "POR")]),
            ("Rayo Vallecano", [("Isi Palazón", "MED"), ("Álvaro García", "DEL"), ("Augusto Batalla", "POR"), ("Florian Lejeune", "DEF")]),
            ("RCD Espanyol", [("Javi Puado", "DEL"), ("Joan García", "POR"), ("Omar El Hilali", "DEF"), ("Alex Král", "MED")]),
            ("RCD Mallorca", [("Vedat Muriqi", "DEL"), ("Sergi Darder", "MED"), ("Dominik Greif", "POR"), ("Pablo Maffeo", "DEF")]),
            ("Deportivo Alavés", [("Kike García", "DEL"), ("Carlos Vicente", "MED"), ("Antonio Sivera", "POR"), ("Abdel Abqar", "DEF")]),
            ("UD Las Palmas", [("Alberto Moleiro", "MED"), ("Kirian Rodríguez", "MED"), ("Jasper Cillessen", "POR"), ("Álex Suárez", "DEF")]),
            ("CA Osasuna", [("Ante Budimir", "DEL"), ("Aimar Oroz", "MED"), ("Sergio Herrera", "POR"), ("Alejandro Catena", "DEF")]),
            ("Real Valladolid", [("Raúl Moro", "MED"), ("Mamadou Sylla", "DEL"), ("Karl Hein", "POR"), ("Javi Sánchez", "DEF")]),
            ("Getafe", [("Borja Mayoral", "DEL"), ("Luis Milla", "MED"), ("David Soria", "POR"), ("Omar Alderete", "DEF")]),
            ("CD Leganés", [("Dani Raba", "DEL"), ("Juan Cruz", "MED"), ("Marko Dmitrović", "POR"), ("Renato Tapia", "MED")]),
            ("Valencia CF", [("Hugo Duro", "DEL"), ("Javi Guerra", "MED"), ("Giorgi Mamardashvili", "POR"), ("Cristhian Mosquera", "DEF")])
        ],
        "eng_premier_league": [
            ("Manchester City", [("Erling Haaland", "DEL"), ("Kevin De Bruyne", "MED"), ("Phil Foden", "MED"), ("Rodri", "MED"), ("Ederson", "POR")]),
            ("Arsenal", [("Bukayo Saka", "DEL"), ("Martin Ødegaard", "MED"), ("Declan Rice", "MED"), ("William Saliba", "DEF"), ("David Raya", "POR")]),
            ("Liverpool", [("Mohamed Salah", "DEL"), ("Virgil van Dijk", "DEF"), ("Trent Alexander-Arnold", "DEF"), ("Luis Díaz", "DEL"), ("Alisson", "POR")]),
            ("Chelsea", [("Cole Palmer", "MED"), ("Enzo Fernández", "MED"), ("Moises Caicedo", "MED"), ("Nicolas Jackson", "DEL"), ("Robert Sánchez", "POR")]),
            ("Manchester United", [("Bruno Fernandes", "MED"), ("Marcus Rashford", "DEL"), ("Alejandro Garnacho", "DEL"), ("Kobbie Mainoo", "MED"), ("André Onana", "POR")]),
            ("Tottenham Hotspur", [("Son Heung-min", "DEL"), ("James Maddison", "MED"), ("Cristian Romero", "DEF"), ("Guglielmo Vicario", "POR")]),
            ("Newcastle United", [("Alexander Isak", "DEL"), ("Bruno Guimarães", "MED"), ("Anthony Gordon", "DEL"), ("Nick Pope", "POR")]),
            ("Aston Villa", [("Ollie Watkins", "DEL"), ("Emiliano Martínez", "POR"), ("Morgan Rogers", "MED"), ("Youri Tielemans", "MED")]),
            ("Brighton", [("Kaoru Mitoma", "DEL"), ("Evan Ferguson", "DEL"), ("Bart Verbruggen", "POR"), ("Joao Pedro", "DEL")]),
            ("West Ham", [("Jarrod Bowen", "DEL"), ("Lucas Paquetá", "MED"), ("Mohammed Kudus", "DEL"), ("Alphonse Areola", "POR")]),
            ("Everton", [("Dominic Calvert-Lewin", "DEL"), ("Dwight McNeil", "MED"), ("Jordan Pickford", "POR"), ("Jarrad Branthwaite", "DEF")]),
            ("Fulham", [("Raúl Jiménez", "DEL"), ("Andreas Pereira", "MED"), ("Bernd Leno", "POR"), ("Alex Iwobi", "MED")]),
            ("Brentford", [("Bryan Mbeumo", "DEL"), ("Yoane Wissa", "DEL"), ("Mark Flekken", "POR"), ("Christian Nørgaard", "MED")]),
            ("Crystal Palace", [("Eberechi Eze", "MED"), ("Jean-Philippe Mateta", "DEL"), ("Dean Henderson", "POR"), ("Marc Guéhi", "DEF")]),
            ("Wolves", [("Matheus Cunha", "DEL"), ("Hwang Hee-chan", "DEL"), ("José Sá", "POR"), ("Mario Lemina", "MED")]),
            ("Bournemouth", [("Antoine Semenyo", "DEL"), ("Evanilson", "DEL"), ("Kepa Arrizabalaga", "POR"), ("Justin Kluivert", "DEL")]),
            ("Leicester City", [("Jamie Vardy", "DEL"), ("Abdul Fatawu", "DEL"), ("Mads Hermansen", "POR"), ("Harry Winks", "MED")]),
            ("Ipswich Town", [("Liam Delap", "DEL"), ("Omari Hutchinson", "MED"), ("Arijanet Muric", "POR"), ("Sam Morsy", "MED")]),
            ("Southampton", [("Tyler Dibling", "MED"), ("Cameron Archer", "DEL"), ("Aaron Ramsdale", "POR"), ("Taylor Harwood-Bellis", "DEF")]),
            ("Nottingham Forest", [("Chris Wood", "DEL"), ("Morgan Gibbs-White", "MED"), ("Matz Sels", "POR"), ("Murillo", "DEF")])
        ]
    }

    temporadas_list = ["2026_2027", "2025_2026", "2024_2025"]

    for league_key, club_tuples in datos_ligas.items():
        teams = [c[0] for c in club_tuples]
        
        for temp_code in temporadas_list:
            matches = []
            for j in range(1, 19):
                shuffled = teams.copy()
                random.seed((j * 42) + len(temp_code))
                random.shuffle(shuffled)
                for i in range(0, len(shuffled) - 1, 2):
                    h, a = shuffled[i], shuffled[i+1]
                    gh, ga = random.randint(0, 4), random.randint(0, 3)
                    day_str = f"{j:02d}" if j <= 28 else "28"
                    matches.append({
                        'jornada': j,
                        'date': f'2026-10-{day_str}',
                        'home_team': h,
                        'away_team': a,
                        'score': f'{gh}–{ga}',
                        'home_score': gh,
                        'away_score': ga
                    })

            df_p = pd.DataFrame(matches)
            df_p.to_sql(f"{league_key}_{temp_code}_partidos", conn, if_exists="replace", index=False)
            if temp_code == "2026_2027":
                df_p.to_sql(f"{league_key}_partidos", conn, if_exists="replace", index=False)

            players = []
            for team, p_list in club_tuples:
                for p_name, p_pos in p_list:
                    age = random.choice([18, 19, 20, 21, 22, 23, 25, 27, 29, 31, 33])
                    gls = random.randint(0, 14) if p_pos != 'POR' else 0
                    ast = random.randint(0, 10) if p_pos != 'POR' else 0
                    xg = round(max(0.1, gls + random.uniform(-2.5, 2.5)), 2) if p_pos != 'POR' else 0.0
                    xag = round(max(0.1, ast + random.uniform(-1.5, 1.5)), 2) if p_pos != 'POR' else 0.0
                    minutes = random.randint(400, 1500)
                    players.append({
                        'player': p_name,
                        'team': team,
                        'pos': p_pos,
                        'age': age,
                        'gls': gls,
                        'ast': ast,
                        'xg': xg,
                        'xag': xag,
                        'min': minutes
                    })
            df_j = pd.DataFrame(players)
            df_j.to_sql(f"{league_key}_{temp_code}_jugadores", conn, if_exists="replace", index=False)
            if temp_code == "2026_2027":
                df_j.to_sql(f"{league_key}_jugadores", conn, if_exists="replace", index=False)

    conn.close()
    print("✅ Base de datos local inicializada con las temporadas 26/27, 25/26 y 24/25 y métricas xG/xAG.")

def main():
    exito = descargar_con_soccerdata()
    if not exito:
        generar_datos_muestra()

if __name__ == "__main__":
    main()
