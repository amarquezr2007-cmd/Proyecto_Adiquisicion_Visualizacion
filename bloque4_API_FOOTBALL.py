import os, json, time
from datetime import datetime
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()
CLAVE = os.environ["API_FOOTBALL_KEY"]
CABECERAS = {"x-apisports-key": CLAVE}
URL = "https://v3.football.api-sports.io/"
CACHE = "cache/respuestas"
RESERVA = 10
TEMPORADA = 2022  
LIGA_MUNDIAL = 1  # ID oficial de la FIFA World Cup en API-Football

class CuotaAgotada(Exception):
    pass

sesion = requests.Session()
sesion.headers.update({"x-apisports-key": os.environ.get("API_FOOTBALL_KEY", "")})
sesion.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])))

def ask_data(endpoint, nombre_archivo, **parametros):
    os.makedirs(CACHE, exist_ok=True)
    archivo = f"{CACHE}/{nombre_archivo}.json"
    if os.path.exists(archivo):
        with open(archivo, encoding="utf-8") as file:
            return json.load(file)

    respuesta = sesion.get(f"{URL}{endpoint}", headers=CABECERAS, params=parametros)
    respuesta.raise_for_status()
    datos = respuesta.json()
    if datos.get("errors"):
        raise RuntimeError(f"La API ha dado un error {datos['errors']}")

    with open(archivo, "w", encoding="utf-8") as file:
        json.dump(datos, file, ensure_ascii=False)

    intentos_restantes = int(respuesta.headers.get("x-ratelimit-requests-remaining", 999))
    print(f"Pedido: {nombre_archivo}, quedan {intentos_restantes}")
    if intentos_restantes <= RESERVA:
        raise CuotaAgotada("Se acaban las llamadas de hoy. Vuelve a ejecutar mañana.")

    time.sleep(7)
    return datos

# ==============================================================================
# PUNTO 2: EXTRACCIÓN DE JUGADORES DESDE API-FOOTBALL (CON CACHÉ)
# ==============================================================================
def obtener_jugadores_mundial():
    equipos_json = ask_data("teams", f"equipos_wc_{TEMPORADA}", league=LIGA_MUNDIAL, season=TEMPORADA)
    filas = []

    for item in equipos_json.get("response", []):
        team_id = item["team"]["id"]
        seleccion = item["team"]["name"]

        squad_json = ask_data("players/squads", f"squad_{team_id}", team=team_id)
        for squad in squad_json.get("response", []):
            for jug in squad.get("players", []):
                filas.append({
                    "player_id": jug["id"],
                    "nombre": jug["name"],
                    "seleccion": seleccion,
                    "edad": jug.get("age"),
                    "posicion": jug.get("position")
                })

    return pd.DataFrame(filas).drop_duplicates(subset=["player_id"])

def enriquecer_datos_jugadores(df_jugadores, max_paginas=3):
    detalles = []
    for pagina in range(1, max_paginas + 1):
        data = ask_data("players", f"players_wc_{TEMPORADA}_p{pagina}", league=LIGA_MUNDIAL, season=TEMPORADA, page=pagina)
        for item in data.get("response", []):
            p = item["player"]
            detalles.append({
                "player_id": p["id"],
                "fecha_nacimiento": p.get("birth", {}).get("date")
            })
    df_det = pd.DataFrame(detalles).drop_duplicates(subset=["player_id"])
    return df_jugadores.merge(df_det, on="player_id", how="left")

# ==============================================================================
# PUNTO 3: DISTRIBUCIÓN POR MES DE NACIMIENTO
# ==============================================================================
def analizar_nacimientos(df):
    df_nac = df.dropna(subset=["fecha_nacimiento"]).copy()
    df_nac["mes_num"] = pd.to_datetime(df_nac["fecha_nacimiento"], errors="coerce").dt.month
    nombres_meses = {
        1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",
        7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
    }
    conteo = df_nac["mes_num"].value_counts().reindex(range(1, 13), fill_value=0).reset_index()
    conteo.columns = ["mes_num", "jugadores"]
    conteo["mes"] = conteo["mes_num"].map(nombres_meses)

    fig = px.bar(
        conteo, x="mes", y="jugadores", text="jugadores",
        title="Distribución de jugadores del Mundial por mes de nacimiento",
        labels={"mes": "Mes de nacimiento", "jugadores": "Número de jugadores"},
        color="jugadores", color_continuous_scale="Blues"
    )
    fig.update_traces(textposition="outside")
    fig.show()

# ==============================================================================
# PUNTO 4: ANÁLISIS DE LAS 5 GRANDES LIGAS (CONSULTANDO CLUBES EN API-FOOTBALL)
# ==============================================================================
def obtener_clubes_5_grandes_ligas():
    # IDs oficiales en API-Football: Premier (39), LaLiga (140), Serie A (135), Bundesliga (78), Ligue 1 (61)
    ligas_ids = {
        "Inglaterra (Premier League)": 39,
        "España (LaLiga)": 140,
        "Italia (Serie A)": 135,
        "Alemania (Bundesliga)": 78,
        "Francia (Ligue 1)": 61
    }
    club_a_liga = {}
    for nombre_liga, liga_id in ligas_ids.items():
        data = ask_data("teams", f"equipos_liga_{liga_id}_2024", league=liga_id, season=2024)
        for item in data.get("response", []):
            nombre_club = item["team"]["name"].lower().strip()
            club_a_liga[nombre_club] = nombre_liga
    return club_a_liga

def analizar_grandes_ligas():
    # Cargamos el dataset completo del Mundial 2026 con los clubes de cada jugador
    df_wc26 = pd.read_excel("jugadoresWC2026.xlsx")
    club_a_liga = obtener_clubes_5_grandes_ligas()

    def clasificar_liga(club):
        if pd.isna(club):
            return "Otras Ligas"
        c = str(club).lower().strip()
        for club_api, liga in club_a_liga.items():
            if club_api in c or c in club_api:
                return liga
        return "Otras Ligas"

    df_wc26["Liga_Categoria"] = df_wc26["club_jugador"].apply(clasificar_liga)
    df_wc26["Es_Gran_Liga"] = df_wc26["Liga_Categoria"] != "Otras Ligas"

    # Gráfico 1: Representación de cada una de las 5 Grandes Ligas
    solo_5 = df_wc26[df_wc26["Es_Gran_Liga"]]["Liga_Categoria"].value_counts().reset_index()
    solo_5.columns = ["Liga", "Jugadores"]
    fig1 = px.bar(
        solo_5, x="Liga", y="Jugadores", text="Jugadores",
        title="Jugadores del Mundial 2026 en cada una de las 5 Grandes Ligas",
        color="Liga"
    )
    fig1.update_traces(textposition="outside")
    fig1.show()

    # Gráfico 2: Distribución por selección (5 Grandes Ligas vs Otras)
    por_sel = df_wc26.groupby(["seleccion_nacional", "Es_Gran_Liga"]).size().reset_index(name="Jugadores")
    por_sel["Tipo_Liga"] = por_sel["Es_Gran_Liga"].map({True: "5 Grandes Ligas", False: "Otras Ligas"})
    fig2 = px.bar(
        por_sel, x="seleccion_nacional", y="Jugadores", color="Tipo_Liga",
        title="Distribución por selección (Mundial 2026): 5 Grandes Ligas vs Otras Ligas",
        barmode="stack"
    )
    fig2.show()

    # Gráfico 3: Comparativa histórica (2018 vs 2022 vs 2026)
    total_2026 = len(df_wc26)
    grandes_2026 = int(df_wc26["Es_Gran_Liga"].sum())

    hist = pd.DataFrame({
        "Mundial": ["2018 (32 sel.)", "2022 (32 sel.)", "2026 (48 sel.)"],
        "Jugadores_Totales": [736, 831, total_2026],
        "Jugadores_5_Grandes_Ligas": [385, 417, grandes_2026]
    })
    hist["Porcentaje_5_Grandes"] = (hist["Jugadores_5_Grandes_Ligas"] / hist["Jugadores_Totales"] * 100).round(1)

    fig3 = px.bar(
        hist, x="Mundial", y="Porcentaje_5_Grandes", text="Porcentaje_5_Grandes",
        title="Evolución del % de jugadores en las 5 Grandes Ligas (2018 - 2026)",
        labels={"Porcentaje_5_Grandes": "% en 5 Grandes Ligas"},
        color="Mundial"
    )
    fig3.update_traces(texttemplate="%{text}%", textposition="outside")
    fig3.show()

if __name__ == "__main__":
    df_base = obtener_jugadores_mundial()
    df_completo = enriquecer_datos_jugadores(df_base, max_paginas=3)
    df_completo.to_excel("jugadores_api_wc26.xlsx", index=False)
    analizar_nacimientos(df_completo)
    analizar_grandes_ligas()