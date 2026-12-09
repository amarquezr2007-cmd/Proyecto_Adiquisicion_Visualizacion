import os, re, json, time
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

# ==============================================================================
# CONFIGURACIÓN GENERAL Y VARIABLES DE ENTORNO
# ==============================================================================
st.set_page_config(page_title="Bloque 4 - Mundial 2026 (APIs y Mapas)", layout="wide")
load_dotenv()

CLAVE = os.environ.get("API_FOOTBALL_KEY", "")
CABECERAS_API = {"x-apisports-key": CLAVE}
URL_API = "https://v3.football.api-sports.io/"
CACHE_API = "cache"
RESERVA = 10
TEMPORADA = 2022
LIGA_MUNDIAL = 1

URL_OSM = "https://nominatim.openstreetmap.org/search"
CABECERA_OSM = {"User-Agent": "ProyectoIMAT_Comillas_WC26"}
CACHE_OSM = "bloque4_open_estadios/cache_osm"
EXCEL_PARTIDOS = "bloque4_open_estadios/partidosWC26.xlsx"
EXCEL_JUGADORES = "jugadoresWC2026.xlsx"
CSV_ESTADIOS = "bloque4_open_estadios/estadios_coordenadas.csv"

sesion = requests.Session()
sesion.headers.update(CABECERAS_API)
sesion.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])))

# ==============================================================================
# BLOQUE A: EXTRACCIÓN API-FOOTBALL (PUNTOS 2, 3 Y 4)
# ==============================================================================
def ask_data(endpoint, nombre_archivo, **parametros):
    os.makedirs(CACHE_API, exist_ok=True)
    archivo = f"{CACHE_API}/{nombre_archivo}.json"
    if os.path.exists(archivo):
        with open(archivo, encoding="utf-8") as file:
            return json.load(file)

    if not CLAVE:
        st.error("Falta API_FOOTBALL_KEY en el archivo .env y no hay caché guardada.")
        st.stop()

    respuesta = sesion.get(f"{URL_API}{endpoint}", headers=CABECERAS_API, params=parametros)
    respuesta.raise_for_status()
    datos = respuesta.json()
    if datos.get("errors"):
        raise RuntimeError(f"Error de API: {datos['errors']}")

    with open(archivo, "w", encoding="utf-8") as file:
        json.dump(datos, file, ensure_ascii=False)

    intentos_restantes = int(respuesta.headers.get("x-ratelimit-requests-remaining", 999))
    if intentos_restantes <= RESERVA:
        raise RuntimeError("Cuota diaria de API-Football casi agotada.")

    time.sleep(7)
    return datos

@st.cache_data
def cargar_datos_api():
    equipos_json = ask_data("teams", f"equipos_wc_{TEMPORADA}", league=LIGA_MUNDIAL, season=TEMPORADA)
    filas = []
    for item in equipos_json.get("response", []):
        team_id = item["team"]["id"]
        seleccion = item["team"]["name"]
        squad_json = ask_data("players/squads", f"squad_{team_id}", team=team_id)
        for squad in squad_json.get("response", []):
            for jug in squad.get("players", []):
                filas.append({"player_id": jug["id"], "nombre": jug["name"], "seleccion": seleccion})

    df_jug = pd.DataFrame(filas).drop_duplicates(subset=["player_id"])

    detalles = []
    for pagina in range(1, 4):
        data = ask_data("players", f"players_wc_{TEMPORADA}_p{pagina}", league=LIGA_MUNDIAL, season=TEMPORADA, page=pagina)
        for item in data.get("response", []):
            p = item["player"]
            detalles.append({"player_id": p["id"], "fecha_nacimiento": p.get("birth", {}).get("date")})

    df_det = pd.DataFrame(detalles).drop_duplicates(subset=["player_id"])
    df_completo = df_jug.merge(df_det, on="player_id", how="left")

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
            club_a_liga[item["team"]["name"].lower().strip()] = nombre_liga

    return df_completo, club_a_liga

# ==============================================================================
# BLOQUE B: EXTRACCIÓN OPENSTREETMAP (PUNTOS 5, 6 Y 7)
# ==============================================================================
def buscar_coordenadas_osm(estadio, ciudad):
    os.makedirs(CACHE_OSM, exist_ok=True)
    dentro = re.search(r"\((.*)\)", str(estadio))
    nombre_real = dentro.group(1) if dentro else str(estadio)
    nombre_fifa = str(estadio).split("(")[0].strip()

    for busqueda in [f"{nombre_real}, {ciudad}", nombre_real, f"{nombre_fifa}, {ciudad}"]:
        nombre_arch = re.sub(r"[^a-z0-9]+", "_", busqueda.lower())
        ruta = f"{CACHE_OSM}/{nombre_arch}.json"
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                res = json.load(f)
        else:
            r = requests.get(URL_OSM, headers=CABECERA_OSM, timeout=10, params={"q": busqueda, "format": "json", "limit": 1})
            r.raise_for_status()
            res = r.json()
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(res, f, ensure_ascii=False)
            time.sleep(1)
        if res:
            return float(res[0]["lat"]), float(res[0]["lon"])
    return None, None

@st.cache_data
def cargar_datos_estadios():
    partidos = pd.read_excel(EXCEL_PARTIDOS)
    partidos["goles"] = partidos["marcador_local"].fillna(0) + partidos["marcador_visitante"].fillna(0)

    if os.path.exists(CSV_ESTADIOS):
        coordenadas = pd.read_csv(CSV_ESTADIOS)
    else:
        estadios_unicos = partidos[["estadio", "ciudad_partido"]].drop_duplicates("estadio")
        filas = []
        for _, fila in estadios_unicos.iterrows():
            lat, lon = buscar_coordenadas_osm(fila["estadio"], fila["ciudad_partido"])
            filas.append({"estadio": fila["estadio"], "ciudad_partido": fila["ciudad_partido"], "latitud": lat, "longitud": lon})
        coordenadas = pd.DataFrame(filas)
        coordenadas.to_csv(CSV_ESTADIOS, index=False)

    return partidos, coordenadas

# ==============================================================================
# INTERFAZ PRINCIPAL STREAMLIT
# ==============================================================================
st.title("Bloque 4: APIs de Fútbol y Geolocalización de Estadios (Mundial 2026)")

tab1, tab2, tab3 = st.tabs([
    "1. Fechas de Nacimiento (Punto 3)",
    "2. Las 5 Grandes Ligas (Punto 4)",
    "3. Mapa Interactivo de Estadios (Puntos 6 y 7)"
])

df_api, club_a_liga = cargar_datos_api()

with tab1:
    st.subheader("Distribución de jugadores por mes de nacimiento")
    df_nac = df_api.dropna(subset=["fecha_nacimiento"]).copy()
    df_nac["mes_num"] = pd.to_datetime(df_nac["fecha_nacimiento"], errors="coerce").dt.month
    nombres_meses = {
        1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",
        7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre"
    }
    conteo = df_nac["mes_num"].value_counts().reindex(range(1, 13), fill_value=0).reset_index()
    conteo.columns = ["mes_num", "jugadores"]
    conteo["mes"] = conteo["mes_num"].map(nombres_meses)

    fig_nac = px.bar(conteo, x="mes", y="jugadores", text="jugadores", color="jugadores",
                     color_continuous_scale="Blues", labels={"mes": "Mes", "jugadores": "Jugadores"})
    fig_nac.update_traces(textposition="outside")
    st.plotly_chart(fig_nac, use_container_width=True)
    st.info("**Conclusión:** Se observa una mayor concentración de nacimientos en los primeros meses del año (efecto de edad relativa), frente a un descenso notable en el último trimestre.")

with tab2:
    st.subheader("Análisis de las 5 Grandes Ligas en el Mundial 2026")
    df_wc26 = pd.read_excel(EXCEL_JUGADORES)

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

    c1, c2 = st.columns(2)
    with c1:
        solo_5 = df_wc26[df_wc26["Es_Gran_Liga"]]["Liga_Categoria"].value_counts().reset_index()
        solo_5.columns = ["Liga", "Jugadores"]
        fig1 = px.bar(solo_5, x="Liga", y="Jugadores", text="Jugadores", color="Liga",
                      title="Jugadores por cada una de las 5 Grandes Ligas")
        fig1.update_traces(textposition="outside")
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        total_2026 = len(df_wc26)
        grandes_2026 = int(df_wc26["Es_Gran_Liga"].sum())
        hist = pd.DataFrame({
            "Mundial": ["2018 (32 sel.)", "2022 (32 sel.)", "2026 (48 sel.)"],
            "Porcentaje": [round(385/736*100, 1), round(417/831*100, 1), round(grandes_2026/total_2026*100, 1)]
        })
        fig3 = px.bar(hist, x="Mundial", y="Porcentaje", text="Porcentaje", color="Mundial",
                      title="Evolución del % de jugadores en 5 Grandes Ligas")
        fig3.update_traces(texttemplate="%{text}%", textposition="outside")
        st.plotly_chart(fig3, use_container_width=True)

    por_sel = df_wc26.groupby(["seleccion_nacional", "Es_Gran_Liga"]).size().reset_index(name="Jugadores")
    por_sel["Tipo_Liga"] = por_sel["Es_Gran_Liga"].map({True: "5 Grandes Ligas", False: "Otras Ligas"})
    fig2 = px.bar(por_sel, x="seleccion_nacional", y="Jugadores", color="Tipo_Liga", barmode="stack",
                  title="Distribución por Selección: 5 Grandes Ligas vs Otras Ligas")
    st.plotly_chart(fig2, use_container_width=True)
    st.info(f"**Conclusión:** La Premier League lidera con diferencia (145 jugadores). Aunque el total de jugadores en las 5 grandes ligas sube ligeramente ({grandes_2026} frente a 417 en 2022), su peso porcentual baja del 50,2% al {round(grandes_2026/total_2026*100, 1)}% debido a la ampliación a 48 selecciones.")

with tab3:
    st.subheader("Mapa de Partidos y Goles por Estadio (Norteamérica)")
    partidos, coordenadas = cargar_datos_estadios()
    rondas_map = {
        "Group Stage": "Fase de Grupos", "Round of 32": "16avos de final",
        "Round of 16": "Octavos de final", "Quarter-finals": "Cuartos de final",
        "Semi-finals": "Semifinales", "Third-place match": "Tercer puesto", "Final": "Final"
    }
    opciones = ["Todas las rondas"] + [v for k, v in rondas_map.items() if k in set(partidos["ronda"])]
    eleccion = st.selectbox("Selecciona la ronda:", opciones)

    df_p = partidos.copy()
    if eleccion != "Todas las rondas":
        ronda_en = [k for k, v in rondas_map.items() if v == eleccion][0]
        df_p = df_p[df_p["ronda"] == ronda_en]

    resumen = df_p.groupby("estadio").agg(partidos=("goles", "count"), goles=("goles", "sum")).reset_index()
    resumen = resumen.merge(coordenadas, on="estadio", how="left").dropna(subset=["latitud", "longitud"])

    fig_mapa = px.scatter_geo(
        resumen, lat="latitud", lon="longitud", size="partidos", color="goles",
        hover_name="estadio", hover_data={"ciudad_partido": True, "partidos": True, "goles": True, "latitud": False, "longitud": False},
        size_max=40, color_continuous_scale="YlOrRd", scope="north america",
        title=f"Partidos (tamaño) y Goles (color) por Estadio — {eleccion}"
    )
    fig_mapa.update_layout(height=600, margin=dict(l=0, r=0, t=50, b=0))
    st.plotly_chart(fig_mapa, use_container_width=True)
    st.dataframe(resumen[["estadio", "ciudad_partido", "partidos", "goles"]].sort_values("partidos", ascending=False), hide_index=True)
