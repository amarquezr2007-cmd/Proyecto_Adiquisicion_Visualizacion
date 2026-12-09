import pandas as pd 
import zipfile
from pathlib import Path
import numpy as np
import re
from sklearn.linear_model import LinearRegression
import plotly.express as px
import streamlit as st

# Descomprimrir el archivo zip que contienelo ficheros 
with zipfile.ZipFile("datasetsWC26.zip") as zip:
    zip.extractall("data")

# Para el paso 1, buscamos lo ficheros que esten dentro de la carpeta "data" y buscamos los ficheros que acaben en .csv con "glob"
for fichero in Path("data/datasetsWC26").glob("*.csv"):
    df = pd.read_csv(fichero, sep=None, encoding="utf-8", engine= "python")
    print(f"Nombre: {fichero.name}")
    print()
    print(f"Filas: {df.shape[0]}")
    print(f"Columnas: {df.shape[1]}")
    print(df.columns)
    print()
    print(f"Tipos de datos: {df.dtypes}")
    print()
    print(f"Nulos: {df.isna().sum()}")
    print()
    print(f"Duplicados: {df.duplicated().sum()}")
    print("="*100)
##########################################################################################################################################
##########################################################################################################################################
# Para el paso 2, se crean los dataframes de los ficheros csv para poder trabajar con ellos mas facilmente.
# Además, se eliminan nulos y duplicados en cada dataframe para evitar que en el merge de duplique filas de mas. 
selecciones_original = pd.read_csv("data/datasetsWC26/2026nationalteams.csv", sep=",", encoding="utf-8")
selecciones_original = selecciones_original.dropna(subset= ["team_id"])
selecciones_original["team_id"] = selecciones_original["team_id"].astype(int)
selecciones_original = selecciones_original.drop_duplicates(subset=["team_id"])

partidos_original = pd.read_csv("data/datasetsWC26/matches_mundial2026.csv", sep=";", encoding="utf-8")
eventos_original = pd.read_csv("data/datasetsWC26/2026match_register.csv", sep=";", encoding="utf-8")
eventos_original = eventos_original.drop_duplicates(subset=["event_id"])

jugadores_original = pd.read_csv("data/datasetsWC26/2026player_stats.csv", sep=";", encoding="utf-8")
jugadores_original = jugadores_original.drop_duplicates(subset=["player_id"])

clubs_original = pd.read_csv("data/datasetsWC26/2026squads_and_players.csv", sep=";", encoding="utf-8")
clubs_original = clubs_original.drop_duplicates(subset=["player_id"])

stages_original = pd.read_csv("data/datasetsWC26/tournament_stages.csv", sep=",", encoding="utf-8")
stages_original = stages_original.drop_duplicates(subset=["stage_id"])

venues_original = pd.read_csv("data/datasetsWC26/worldcup_venues.csv", sep=";", encoding="utf-8")
venues_original = venues_original.drop_duplicates(subset=["venue_id"])

ref_original = pd.read_csv("data/datasetsWC26/index_referees.csv", sep=";", encoding="utf-8")
ref_original = ref_original.drop_duplicates(subset=["referee_id"])

##########################################################################################################################################
##########################################################################################################################################

# PARTIDOS
# se realiza la limpieza correspondiente, eliminando duplicados.
partidos = partidos_original[['match_id','date','stage_id','venue_id','home_team_id','away_team_id','home_score','away_score','home_penalty_score','away_penalty_score','result_type','home_xg','away_xg','referee_id']].copy()
partidos = partidos.drop_duplicates(subset= ["match_id"])
# Se rellenan los nulos con 0 
partidos["home_penalty_score"] = partidos["home_penalty_score"].fillna(0).astype(int)
partidos["away_penalty_score"] = partidos["away_penalty_score"].fillna(0).astype(int)
# Se hace "merge" para identificar el nombre de la fase en la que se encuentra en equipo
partidos = partidos.merge(stages_original[["stage_id", "stage_name"]], on="stage_id", how="left")
# Para hacer la columna de "prorroga", se crea y se rellena con todo "NO"
partidos["prorroga"] = "NO"
# Luego, dependiendo de lo que haya en la columna "result_type", se rellenan todas las filas que contengan: "AET" o "Penalties" con un "SI"  
partidos.loc[partidos["result_type"].isin(["AET","Penalties"]), "prorroga"] = "SI"
# Se hacen los "merge" correspondientes y se renombran la columnas para que tengan el formato deseado
partidos = partidos.merge(venues_original[["venue_id", "stadium_name", "city", "country"]], on="venue_id", how="left")
partidos = partidos.merge(selecciones_original[["team_id", "team_name"]], left_on= "home_team_id", right_on="team_id",how="left")
partidos = partidos.merge(selecciones_original[["team_id", "team_name"]], left_on= "away_team_id", right_on="team_id",how="left")
partidos = partidos.merge(ref_original[["referee_id", "name"]], on="referee_id", how="left")
partidos = partidos.rename(columns={"match_id": "index_partido", 
                                    'date': "fecha_partido",
                                    "stage_name": "ronda",
                                    "stadium_name":"estadio",
                                    "city": "ciudad_partido",
                                    "country": "pais_partido", 
                                    'home_score': "marcador_local",
                                    'away_score': "marcador_visitante",
                                    'home_penalty_score': "penalty_local",
                                    'away_penalty_score': "penalty_visitante",
                                    "name": "arbitro_partido",
                                    "team_name_x": "seleccion_local",
                                    "team_name_y": "seleccion_visitante"})
# Reordenacion de columnas 
partidos = partidos[["index_partido", "fecha_partido", "ronda", "estadio",  "ciudad_partido", "pais_partido", "seleccion_local", "seleccion_visitante", "marcador_local", "marcador_visitante", "prorroga", "penalty_local","penalty_visitante","arbitro_partido"]]
# Reasigna el indice al "index_partido"
partidos = partidos.set_index("index_partido")

##########################################################################################################################################
##########################################################################################################################################

# EVENTOS
# Se crea el dataframe "eventos" de "eventos_original" y se hacen los "merge" correspondientes para satisfacer a lo que pide el ejercicio
eventos = eventos_original[['event_id', 'match_id', 'minute', 'event_type', 'team_id', 'player_id']].copy()
eventos = eventos.merge(jugadores_original[["player_id", "player_name"]], on="player_id", how="left")
eventos = eventos.merge(selecciones_original[["team_id", "team_name"]], on="team_id", how="left")
# Se renombran las columnas y se ordenan
eventos = eventos.rename(columns={'event_id':"index_evento", 
                                  'match_id':"index_partido", 
                                  'minute':"minuto_evento", 
                                  'event_type':"tipo_evento", 
                                  "player_name":"nombre_jugador", 
                                  "team_name": "seleccion_evento"})
eventos = eventos[["index_evento", "minuto_evento","index_partido",  "nombre_jugador","tipo_evento",  "seleccion_evento"]]
# Se reasigna el indice a "index_evento" y comprueba que son mayor que 0
eventos = eventos.set_index("index_evento")
eventos = eventos[eventos.index>= 0]

##########################################################################################################################################
##########################################################################################################################################

# JUGADORES
# Se crea el dataframe "jugadores" de "jugadores_original" y se hacen los merge correspondientes
jugadores = jugadores_original[['player_id','player_name', 'team_id', 'position', 'matches_played', 'minutes_played', 'goals', 'assists', 'shots', 'yellow_cards', 'red_cards', 'saves', 'goals_conceded','average_rating']]
jugadores = jugadores.merge(clubs_original[["player_id", "club_team", "market_value_eur", "caps"]], on="player_id", how="left")
jugadores = jugadores.merge(selecciones_original[["team_id", "team_name"]],on="team_id", how="left")
# se renombran las columnas y se ordenan
jugadores = jugadores.rename(columns={
    'player_name': "nombre_jugador",
    "team_name": "seleccion_nacional",
    "club_team": "club_jugador",
    "caps": "partidos_seleccion",
    'position':"posicion", 
    "market_value_eur":"valor_mercado",
    'matches_played':"partidos_jugados",
    'minutes_played':"minutos_jugados",
    'goals':"goles", 
    'assists':"asistencias", 
    'shots':"tiros", 
    'yellow_cards':"tarjetas_amarillas", 
    'red_cards':"tarjetas_rojas", 
    'saves':"paradas", 
    'goals_conceded':"goles_concedidos",
    'average_rating':"calificacion_media"})

jugadores = jugadores[["nombre_jugador","seleccion_nacional","club_jugador","partidos_seleccion","posicion", "valor_mercado","partidos_jugados","minutos_jugados","goles","asistencias", "tiros","tarjetas_amarillas","tarjetas_rojas", "paradas","goles_concedidos","calificacion_media"]]
# Si lo la calificación media no es coherente, se transforma en nulo
jugadores.loc[jugadores["calificacion_media"] == 0, "calificacion_media"] = pd.NA
# Se reasigna el indice a "nombre_jugador"
jugadores = jugadores.set_index("nombre_jugador")

##########################################################################################################################################
##########################################################################################################################################
# Deteccion de anómalos
# Se escogen las columnas que pueden tener valores anomalos 
cols_partidos = ["marcador_local", "marcador_visitante", "penalty_local", "penalty_visitante"]
# Se tranforman a numericos si no lo eran y en caso de que sean menores de 0, de tranforman a nulos
for col in cols_partidos:
    partidos[col] = pd.to_numeric(partidos[col], errors="coerce")
    partidos.loc[partidos[col] < 0, col] = pd.NA

# Se escogen las columnas que pueden tener valores anomalos 
cols_jugadores = ["partidos_seleccion", "valor_mercado", "partidos_jugados", "minutos_jugados","goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas","paradas", "goles_concedidos"]
# Se tranforman a numericos si no lo eran y en caso de que sean menores de 0, de tranforman a nulos
for col in cols_jugadores:
    jugadores[col] = pd.to_numeric(jugadores[col], errors="coerce")
    jugadores.loc[jugadores[col] < 0, col] = pd.NA

# Se transforma la columna "calificacion_media" a numerico y los valores que no sean coherentes se establecen como nulos
jugadores["calificacion_media"] = pd.to_numeric(jugadores["calificacion_media"], errors= "coerce")
jugadores.loc[jugadores["calificacion_media"] > 10, "calificacion_media"] = pd.NA
jugadores.loc[jugadores["calificacion_media"] < 0, "calificacion_media"] = pd.NA
jugadores.loc[jugadores["minutos_jugados"] > jugadores["partidos_jugados"] * 135, "minutos_jugados"] = pd.NA
jugadores.loc[jugadores["tarjetas_rojas"] > jugadores["partidos_jugados"], "tarjetas_rojas"] = pd.NA

# Eventos
# se eliminan los elementos dulicados
if eventos.index.duplicated().sum() > 0: 
    print(f"Elementos duplicados antes: {eventos.index.duplicated().sum()}")
    eventos = eventos.reset_index().drop_duplicates(subset=["index_evento"]).set_index("index_evento")
    print(f"Elementos duplicados despues: {eventos.index.duplicated().sum()}")

print()
# Se rellenan los nulos con "Desconocido"
if eventos.isna().sum().sum() > 0:
    eventos = eventos.fillna({"nombre_jugador": "Desconocido", 
            "seleccion_evento": "Desconocido",
            "tipo_evento": "Desconocido"})
# Partidos
# se eliminan los elementos dulicados
if partidos.index.duplicated().sum() > 0: 
    partidos = partidos.drop_duplicates()
# Se rellenan los nulos con "Desconocido"
if partidos.isna().sum().sum() > 0:    
    partidos = partidos.fillna({ 
            "fecha_partido":"Desconocido",
            "ronda":"Desconocido",
            "estadio":"Desconocido",
            "ciudad_partido":"Desconocido",
            "pais_partido":"Desconocido", 
            "penalty_local":0,
            "penalty_visitante":0,
            "arbitro_partido":"Desconocido",
            "seleccion_local":"Desconocido",
            "seleccion_visitante":"Desconocido"})
    
partidos = partidos.astype({"marcador_local":"Int64","marcador_visitante":"Int64","penalty_local":"Int64","penalty_visitante":"Int64"})
# El bucle recorre la columnas "penalty_local" y "penalty_visitante"
# Si la estadistica de penatly es inderior a 10, se deja como esta. Sin embargo, si el número de penaltis señalados es mayor 
# de 10, probablemente, ese dato sea erroneo (porque mas de 10 penatis en un mundial es bastante extraño) y se sustituye por su resto
for i in ["penalty_local", "penalty_visitante"]:
    partidos[i] = partidos[i].where(partidos[i] < 10, partidos[i] // 10)
# Se ponen los nombres de los paises en mayusculas
partidos["pais_partido"] = partidos["pais_partido"].str.upper()
partidos["ronda"] = partidos["ronda"].str.strip()

#Jugadores 
# se eliminan los elementos dulicados
if jugadores.index.duplicated().sum() > 0: 
    jugadores = jugadores.reset_index().drop_duplicates().set_index("nombre_jugador")    
# Se rellenan los nulos con "Desconocido"
if jugadores.isna().sum().sum() > 0:
    jugadores = jugadores.fillna({
            "seleccion_nacional":"Desconocido",
            "club_jugador":"Desconocido",
            "partidos_seleccion":0,
            "posicion":"Desconocido", 
            "goles":0, 
            "asistencias":0, 
            "tiros":0, 
            "tarjetas_amarillas":0, 
            "tarjetas_rojas":0, 
            "paradas":0, 
            "goles_concedidos":0,})
# Se transforma la columnas "valor_mercado" en numerico 
jugadores["valor_mercado"] = pd.to_numeric(jugadores["valor_mercado"], errors="coerce")

# Para los duplicados se eliminan por id antes de hacer los merge para que no multipliquen filas. 
# Para los anomalos, se pasan nulo los valores negativos, las notas fuera del rango 0-10, los minutos superiores a 135 minutos
# (he escogido este valor porque ningun partido dura mas de 135 minutos, lo normal) y mas tarjetas rojas que partidos jugados.
# Y para nulos, los textos los establecemos como "Desconocido"; contadores como 0, ya que si no hay registro, no ocurrió; y 
# marcadores, valor_mercado y calificaion_media se dejan nulos, ya que un nulo no equivale a 0 goles  

n_inicial = len(eventos)

#Se ve que VAR Review y Review Var existen ambos, uno debe ser sustituido
eventos["tipo_evento"] = eventos["tipo_evento"].replace({"Review VAR": "VAR Review"})
#existen algunos index repetidos asique se eliminna los repes
eventos = eventos[eventos["index_partido"].notna()]
eventos = eventos.drop_duplicates()
eventos["index_partido"] = eventos["index_partido"].astype("Int64")
#Si algo ocurre en el min 0 se guarda y se vuelve un NAN
cero_min = (eventos["minuto_evento"] == 0).sum()
eventos["minuto_evento"] = eventos["minuto_evento"].replace(0, np.nan)

#Hay eventos que ocurren en momentos imposibles como el min -90 asique se ponen como anomalos
mins_invalid = ~eventos["minuto_evento"].between(1, 125)
anomalo = mins_invalid.where(eventos["minuto_evento"].notna(), False)
eventos = eventos[~anomalo].copy()

#Se ha revisado las fechas con uniqe y eliminando un tipo de fecha cada vez y se han 
#encontrado todos estos tipos de fechas se han separado para normalizar cada tipo
forma1 = r"(\d{2})/(0[67])/(\d{4})"
forma2 = r"(0[67])/(\d{2})/(\d{4})"
forma3 = r"(\d{1,2}) ([A-Za-z]+) (\d{4})"
forma4 = r"([A-Za-z]+) (\d{2}), (\d{4})"
forma5 = r"(\d{2})-([A-Za-z]+)-(\d{2})"
forma6 = r"(\d{4})-(\d{2})-(\d{2})T\S+"
forma7 = r"(\d{2})\.(\d{2})\.(\d{4})"
forma8 = r"([A-Za-z]+) (\d{2}) (\d{4})"
forma9 = r"(\d{4})(\d{2})(\d{2})"
forma10 = r"(\d{1,2}) de ([A-Za-z]+) de (\d{4})"
forma11 = r"(\d{2})-(\d{2})-(\d{4})"
# Se ponen los meses como numeros para la normalizacion
meses = {"ene": "01", "jan": "01", "feb": "02", "mar": "03", "abr": "04", "apr": "04", "may": "05", "jun": "06",
         "jul": "07", "ago": "08", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dic": "12", "dec": "12"}
dia_bien = []
mes_bien = []
anio_bien = []
#Para cada fecha la pone en un sitio y encuentra su dia mes y año
for fecha in partidos["fecha_partido"]:
    fecha = str(fecha).strip()

    if re.fullmatch(forma1 , fecha):
        dia, mes, anio = re.fullmatch(forma1,fecha).groups()
    elif re.fullmatch(forma2 , fecha):
        mes, dia, anio = re.fullmatch(forma2, fecha).groups()
    elif re.fullmatch(forma3 , fecha):
            dia, mes, anio = re.fullmatch(forma3, fecha).groups()
            mes = mes.lower()
            mes = mes[:3]
            mes = meses[mes]
    elif re.fullmatch(forma4 , fecha):
            mes, dia, anio = re.fullmatch(forma4, fecha).groups()
            mes = mes.lower()
            mes = mes[:3]
            mes = meses[mes]
    elif re.fullmatch(forma5 , fecha):
            dia, mes, anio = re.fullmatch(forma5, fecha).groups()
            mes = mes.lower()
            mes = meses[mes]
            anio = f"20{anio}"
    elif re.fullmatch(forma6 , fecha):
            anio, mes, dia = re.fullmatch(forma6,fecha).groups()
    elif re.fullmatch(forma7 , fecha):
            dia, mes, anio = re.fullmatch(forma7,fecha).groups()
    elif re.fullmatch(forma8 , fecha):
            mes, dia, anio = re.fullmatch(forma8,fecha).groups()
            mes = mes.lower()
            mes = meses[mes]
    elif re.fullmatch(forma9 , fecha):
            anio, mes, dia = re.fullmatch(forma9,fecha).groups()
    elif re.fullmatch(forma10 , fecha):
            dia, mes, anio = re.fullmatch(forma10,fecha).groups()
            mes = mes.lower()
            mes = mes[:3]
            mes = meses[mes]
    elif re.fullmatch(forma11 , fecha):
            mes, dia, anio = re.fullmatch(forma11,fecha).groups()
    else:
        #Pra chequear si faltaba algun tipo de fecha se añadio este print
        print(fecha)

    dia_bien.append(int(dia))
    mes_bien.append(int(mes))
    anio_bien.append(int(anio))

#Se arrgela la columna con las fechas en el mismo formato
partidos["fecha_partido"] = pd.to_datetime(pd.DataFrame({"year": anio_bien, "month": mes_bien, "day": dia_bien}, index=partidos.index))

#Se encuentra la media de los valores de valor mercado segun su seleccion y se imputan 
media_sele = jugadores.groupby("seleccion_nacional")["valor_mercado"].transform("mean")
jugadores["valor_mercado"] = jugadores["valor_mercado"].fillna(media_sele)

#Se separan los porteros y los jugadores sin calificacion
porteros = jugadores["posicion"] == "GK"
sin_nota = jugadores["calificacion_media"].isna()

#Para los porteros se hace un linear regression con paradas y goles _concedidos en vez de goles y 
#asistencias y se imputan en los porteros sin nota
vars_porteros = ["paradas", "goles_concedidos", "tarjetas_amarillas", "tarjetas_rojas"]
con_nota = jugadores[porteros & ~sin_nota]
modelo = LinearRegression().fit(con_nota[vars_porteros], con_nota["calificacion_media"])
faltan = jugadores[porteros & sin_nota]
jugadores.loc[porteros & sin_nota, "calificacion_media"] = modelo.predict(faltan[vars_porteros])

#Se hace lo mismo pero para el resto de jugadores, solo contando goles asistencias y tarjetas, un 
#poco injusto para los defensas.
vars_campo = ["goles", "asistencias", "tarjetas_amarillas", "tarjetas_rojas"]
con_nota = jugadores[~porteros & ~sin_nota]
modelo = LinearRegression().fit(con_nota[vars_campo], con_nota["calificacion_media"])
faltan = jugadores[~porteros & sin_nota]
jugadores.loc[~porteros & sin_nota, "calificacion_media"] = modelo.predict(faltan[vars_campo])

#Usa el orden cronoglogico del partido ya que sabes entre que minutos ha pasado el evento
#Y imputa un minuto redondeado entre los eventos del mismo partido.
eventos = eventos.sort_index()
eventos["minuto_evento"] = eventos.groupby("index_partido")["minuto_evento"].transform(lambda s: s.interpolate().bfill().ffill())
eventos["minuto_evento"] = eventos["minuto_evento"].round().astype("Int64")

partidos.to_excel("partidosWC26.xlsx")
eventos.to_excel("eventosWC26.xlsx")
jugadores.to_excel("jugadoresWC2026.xlsx")


##########################################################################################################################################
##########################################################################################################################################
# BLOQUE 2 
 
# Configuración de la página: título de la pestaña del navegador y diseño a pantalla ancha
st.set_page_config(
    page_title="Mundial 2026",
    layout="wide"
)
 
# Título principal de la aplicación
st.title("Mundial 2026 - Análisis de datos")

##########################################################################################################################################
##########################################################################################################################################
# DATOS
# Esta linea hace que no se lea el fichero cada vez que se utliza un filtro
@st.cache_data
def datos():
    partidos = pd.read_excel("partidosWC26.xlsx", index_col=0)
    eventos = pd.read_excel("eventosWC26.xlsx", index_col=0)
    jugadores = pd.read_excel("jugadoresWC2026.xlsx", index_col=0).reset_index()
    return partidos, eventos, jugadores
# Se cargan los tres DataFrames desde los Excel que se generaron en el Bloque 1
partidos, eventos, jugadores = datos()

# Ponemos un nombre que sea mas manejable 
partidos["fecha_partido"] = pd.to_datetime(partidos["fecha_partido"])
partidos["nombre_partido"] = (partidos["seleccion_local"] + " vs " + partidos["seleccion_visitante"] + " (" + partidos["fecha_partido"].dt.strftime("%d/%m/%Y") + ")")

# Se le añade cada evento con su partido
eventos["ronda"] = eventos["index_partido"].map(partidos["ronda"])

# Asociamos colores a cada evento para que no se repita en cada caso 
# Lista ordenada de los tipos de evento que existen (Goal, Yellow Card...)
tipos = sorted(eventos["tipo_evento"].unique())
colores = {}
colrs = px.colors.qualitative.Plotly
for i, tipo in enumerate(tipos):
    colores[tipo] = colrs[i % len(colrs)]

#Cada una de las pestañas de la pagina 
selec1, selec2, selec3, selec4, selec5, selec6, selec7, selec8= st.tabs([
    "1. Eventos de un partido",
    "2. Mapa de calor",
    "3. Eventos por selección",
    "4. Valor de mercado vs calificación",
    "5. Top 15 por métrica",
    "6. Analisis rendimiento",
    "7. Tarjetas por partidos",
    "8. Analisis arbitral"
])
##########################################################################################################################################
##########################################################################################################################################
#Para programar dentro de la pestaña nº1: 
with selec1:
    st.subheader("Eventos en un partido")
    # Index de los partidos que tienen al menos un evento
    idex_con_eventos = eventos["index_partido"].dropna().unique()
    # Solo se ofrecen esos partidos en el selector, ordenados por fecha
    opciones = partidos[partidos.index.isin(idex_con_eventos)].sort_values("fecha_partido")["nombre_partido"]

    # Selector (desplegable) para escoger el partido
    nombre = st.selectbox("Elige un partido", opciones)
    # Se recupera el index del partido elegido a partir de su nombre
    index_partido = opciones[opciones == nombre].index[0]

    # Eventos del partido elegido, ordenados por minuto
    ev_partido = eventos[eventos["index_partido"] == index_partido].sort_values("minuto_evento")
    # Se crea una columna con un 1 por evento: cada evento es una barra de altura 1 (si coinciden varios en el mismo minuto, se apilan)
    ev_partido = ev_partido.assign(cantidad=1)
    
    # Gráfico de barras: minuto en el eje X, un color por tipo de evento (leyenda), y al pasar el ratón se ve el jugador y la selección
    fig1 = px.bar(ev_partido,
                x = "minuto_evento",
                y = "cantidad",
                color = "tipo_evento",
                color_discrete_map = colores,
                hover_data=["seleccion_evento", "minuto_evento"],
                hover_name="nombre_jugador",
                title= nombre, 
                labels = {"minuto_evento": "Minuto del partido",
                        "tipo_evento": "Tipo de evento",
                        "seleccion_evento": "Selección",
                        "cantidad": "Cantidad"})
    # Barras más finas para que se distingan los eventos
    fig1.update_traces(width=0.5)
    # El eje Y avanza de 1 en 1 porque solo cuenta eventos enteros
    fig1.update_yaxes(dtick=1)
    st.plotly_chart(fig1, use_container_width=True)


with selec2:
    st.subheader("Eventos a lo largo del partido")
    # Lista de rondas (fases) del Mundial para el filtro
    rondas = sorted(eventos["ronda"].dropna().unique())

    # Dos columnas para colocar los filtros uno al lado del otro
    c1,c2 = st.columns(2)
    # Filtro por tipo de evento (por defecto, todos marcados)
    tipos_selec = c1.multiselect("Tipos de evento", tipos, default=tipos)
    # Filtro por ronda (por defecto, todas marcadas)
    rondas_selec = c2.multiselect("Ronda", rondas, default=rondas)
    # Se quedan solo los eventos que cumplen los dos filtros
    filtro = eventos[eventos["tipo_evento"].isin(tipos_selec) & eventos["ronda"].isin(rondas_selec)]
    if filtro.empty:
        st.warning("No hay eventos para los filtros escogidos")
    else: 
        # Se divide el minuto del partido en tramos de 15 minutos (el último, 121-125, cubre el final de la prórroga)
        tramos = pd.cut(
            filtro["minuto_evento"],
            bins=[0, 15, 30, 45, 60, 75, 90, 105, 120, 125],
            labels=["1-15", "16-30", "31-45", "46-60", "61-75", "76-90", "91-105", "106-120", "121-125"])

        # Cuatro indicadores: eventos en la primera parte, en la segunda, en descuento/prórroga y el tramo con más eventos
        co1,co2,co3,co4 = st.columns(4)
        co1.metric("Primera parte",(filtro["minuto_evento"] <= 45).sum())
        co2.metric("Segunda parte",(filtro["minuto_evento"].between(46,90)).sum())
        co3.metric("Descuento y prórroga",(filtro["minuto_evento"] > 90).sum())
        co4.metric("Momento con mas eventos" ,tramos.value_counts().idxmax())

        # Mapa de calor: minuto en X, tipo de evento en Y, el color indica cuántos eventos hay en cada zona
        fig2 = px.density_heatmap(filtro,
                                x= "minuto_evento", 
                                y= "tipo_evento",
                                labels={"minuto_evento": "Minuto del partido", "tipo_evento": "Tipo de evento"},
                                nbinsx=25,
                                title="Eventos relevantes del partido",
                                color_continuous_scale="YlOrRd",)
                        
        st.plotly_chart(fig2, use_container_width=True)

with selec3:
    st.subheader("Eventos de una selección: a favor y en contra")
    selecciones = set(partidos["seleccion_local"]) | set(partidos["seleccion_visitante"])
    selecciones.discard("Desconocido")

    seleccion = st.selectbox("Elige una selección", sorted(selecciones))

    # Partidos en los que ha jugado la selección elegida (como local o como visitante)
    index_seleccion = partidos[(partidos["seleccion_local"] == seleccion) | (partidos["seleccion_visitante"] == seleccion)].index
    # Eventos que han ocurrido en esos partidos
    eventos_seleccion = eventos[eventos["index_partido"].isin(index_seleccion)]
    # A favor: eventos protagonizados por la propia selección
    ev_selec_favor = eventos_seleccion[eventos_seleccion["seleccion_evento"] == seleccion]
    # En contra: eventos protagonizados por el rival en esos partidos
    ev_selec_contra = eventos_seleccion[(eventos_seleccion["seleccion_evento"] != seleccion) & (eventos_seleccion["seleccion_evento"] !=  "Descnocido")]

    # Función que cuenta cuántos eventos hay de cada tipo y devuelve una tabla (tipo_evento, cantidad)
    def contar_df(df):
        return df["tipo_evento"].value_counts().rename_axis("tipo_evento").reset_index(name="cantidad")

    c1, c2 = st.columns(2)

    # Gráfico circular de los eventos a favor (se muestra el número de eventos, no el porcentaje)
    fig3a = px.pie(contar_df(ev_selec_favor),
                   names = "tipo_evento",
                   values = "cantidad",
                   color = "tipo_evento",
                   title=f"Eventos de {seleccion} a favor")
    fig3a.update_traces(textinfo="value")
    c1.plotly_chart(fig3a, use_container_width=True)

    # Gráfico circular de los eventos en contra
    fig3b = px.pie(contar_df(ev_selec_contra),
                   names = "tipo_evento",
                   values = "cantidad",
                   color = "tipo_evento",
                   title=f"Eventos de {seleccion} en contra")
    fig3b.update_traces(textinfo="value")
    c2.plotly_chart(fig3b, use_container_width=True)

with selec4:
    st.subheader("Valor de mercado vs calificación media")
    # Solo jugadores con 180 minutos o más, como pide el enunciado
    players = jugadores[jugadores["minutos_jugados"] >= 180].dropna(subset="partidos_jugados")

    c1, c2 ,c3 = st.columns(3)
    # Filtro por selección (si no se elige ninguna, se muestran todas)
    sel = c1.multiselect("Selección (vacio es todas)", sorted(players["seleccion_nacional"].unique()))
    # Filtro por posición
    pos = c1.multiselect("Selección (vacio es todas)", sorted(players["posicion"].unique()))

    # Slider para filtrar por rango de partidos jugados (de mínimo a máximo de los datos)
    partidos_min, partidos_max = c3.slider("Partidos jugados", 
                                           min_value=int(players["partidos_jugados"].min()),
                                           max_value=int(players["partidos_jugados"].max()),
                                           value=(int(players["partidos_jugados"].min()),
                                                int(players["partidos_jugados"].max())))
    
    # Casilla para pasar el valor de mercado a escala logarítmica (hay valores muy dispares)
    log_scale = st.checkbox("Escala logarítmica en el valor de mercado")
    # Primero se filtra por partidos jugados
    filter = players[players["partidos_jugados"].between(partidos_min, partidos_max)]
    # Después, por selección y posición solo si el usuario ha elegido algo
    if sel: 
        filter = filter[filter["seleccion_nacional"].isin(sel)]
    if pos:
        filter = filter[filter["posicion"].isin(pos)]

    # Para dibujar y correlacionar hacen falta las dos variables, se quitan los nulos
    filter = filter.dropna(subset=["valor_mercado", "calificacion_media"])

    if len(filter) < 2:
        st.warning("No hay suficientes jugadores con los filtros elegidos.")
    else:
        # Correlación de Pearson entre valor de mercado y calificación media
        correlacion = filter["valor_mercado"].corr(filter["calificacion_media"])

        s1,s2 = st.columns(2)
        s1.metric("Jugadores", len(filter))
        s2.metric("Correlación", f"{correlacion}")

        # Gráfico de dispersión: un punto por jugador, coloreado por posición
        fig4 = px.scatter(
            filter,
            x="valor_mercado",
            y="calificacion_media",
            color="posicion",
            log_x=log_scale,
            hover_name="nombre_jugador",
            hover_data=["seleccion_nacional", "partidos_jugados", "minutos_jugados"],
            title="Valor de mercado y calificación media",
            labels={
                "valor_mercado": "Valor de mercado (€)",
                "calificacion_media": "Calificación media",
                "posicion": "Posición"
            }
        )
        st.plotly_chart(fig4, use_container_width=True)

with selec5:
    st.subheader("Top 15 jugadores por métrica de rendimiento")

    #En la metricas True define si es una medida positiva o negativa 
    metricas = {"Goles / minuto": ("goles_min", True),
        "Goles + Asistencias / minuto": ("ga_min", True),
        "Asistencias / minuto": ("asist_min", True),
        "Goles concedidos / minuto": ("gc_min", False),
        "Tarjetas amarillas / minuto": ("amar_min", False),
        "Tarjetas rojas / minuto": ("rojas_min", False),
        "Métrica agregada": ("agregada", True)}

    # Tres columnas con los controles: métrica, minutos mínimos y posición
    c1, c2, c3 = st.columns(3)
    metrica = c1.selectbox("Métrica", list(metricas.keys()), index=len(metricas) - 1)
    min_minutos = c2.slider("Minutos mínimos jugados", 0, 500, 180, step=30)
    pos5 = c3.multiselect("Posición", sorted(jugadores["posicion"].unique()))

    #Pesos elegidos por mi ya que no habia pesos reales 
    with st.expander("Pesos de la métrica agregada"):
        p1, p2, p3, p4, p5 = st.columns(5)
        w_goles = p1.number_input("Goles", value=1.0, step=0.1)
        w_asist = p2.number_input("Asistencias", value=0.5, step=0.1)
        w_gc = p3.number_input("Goles concedidos (resta)", value=0.3, step=0.1)
        w_amar = p4.number_input("Amarillas (resta)", value=0.1, step=0.1)
        w_roja = p5.number_input("Rojas (resta)", value=0.5, step=0.1)

    # Nombre de la columna de la métrica elegida y si es 'más es mejor' (True) o 'menos es mejor' (False)
    columna, mas_es_mejor = metricas[metrica]

    # Copia para no modificar el DataFrame original
    rend = jugadores.copy()
    # Ranking de valor de mercado de todos los jugadores (1 = el más caro)
    rend["ranking_valor"] = rend["valor_mercado"].rank(ascending=False, method="min")
    total_jugadores = len(rend)

    # Se filtra por minutos mínimos y se descartan jugadores sin minutos (evita dividir entre 0)
    rend = rend[(rend["minutos_jugados"] >= min_minutos) & (rend["minutos_jugados"] > 0)]
    if pos5:
        rend = rend[rend["posicion"].isin(pos5)]
    # Los goles concedidos solo tienen sentido en porteros en el resto siempre es 0

    # Los goles concedidos solo se evalúan en porteros
    if columna == "gc_min":
        rend = rend[rend["posicion"] == "GK"]
 
    # Aviso si los filtros dejan la tabla vacía
    if rend.empty:
        st.warning("No hay jugadores con los filtros elegidos.")

    else:
        # Métricas por minuto, expresadas por 90 minutos para que sean legibles
        m = rend["minutos_jugados"]
        rend["goles_min"] = rend["goles"] / m * 90
        rend["ga_min"] = (rend["goles"] + rend["asistencias"]) / m * 90
        rend["asist_min"] = rend["asistencias"] / m * 90
        rend["gc_min"] = rend["goles_concedidos"] / m * 90
        rend["amar_min"] = rend["tarjetas_amarillas"] / m * 90
        rend["rojas_min"] = rend["tarjetas_rojas"] / m * 90
        rend["agregada"] = (w_goles * rend["goles_min"] + w_asist * rend["asist_min"]
                            - w_gc * rend["gc_min"] - w_amar * rend["amar_min"]
                            - w_roja * rend["rojas_min"])
 
        # Si "menos es mejor" el mejor es el valor más bajo. Hay muchos empates a 0,
        # así que se desempata por minutos jugados (más minutos sin tarjetas = más mérito).
        top = rend.sort_values([columna, "minutos_jugados"], ascending=[not mas_es_mejor, False]).head(15).copy()
        top["jugador"] = top["nombre_jugador"] + " (" + top["seleccion_nacional"] + ")"
        top["texto_ranking"] = top["ranking_valor"].astype(int).astype(str) + "º en valor"
 
        # Gráfico de barras horizontales con el top 15; el color y el texto indican el ranking de valor de mercado
        fig5 = px.bar(
            top,
            x=columna,
            y="jugador",
            orientation="h",
            color="ranking_valor",
            color_continuous_scale="Viridis_r",
            range_color=[1, total_jugadores],
            text="texto_ranking",
            hover_name="nombre_jugador",
            hover_data={"jugador": False, "ranking_valor": False, "texto_ranking": False,
                        columna: ":.3f", "posicion": True, "valor_mercado": ":.1f",
                        "minutos_jugados": True, "goles": True, "asistencias": True},
            title=f"Top 15 · {metrica} (por 90 minutos) · mínimo {min_minutos} min",
            labels={columna: f"{metrica} (por 90')", "jugador": "",
                    "ranking_valor": "Ranking valor de mercado"}
        )
        # El nº 1 arriba
        fig5.update_yaxes(autorange="reversed")      # el nº 1 arriba
        fig5.update_traces(textposition="outside")
        fig5.update_layout(height=650)
        st.plotly_chart(fig5, use_container_width=True)
 
        # ¿Coinciden los más valiosos con los que mejor rinden?
        # Suele haber gente del top en las mejores posiciones. Se expande en el powerpoint
        # Tres indicadores para responder si los más valiosos coinciden con los que mejor rinden
        s1, s2, s3 = st.columns(3)
        s1.metric("Del Top 15, en el Top 100 de valor", f"{(top['ranking_valor'] <= 100).sum()} / 15")
        s2.metric("Ranking de valor mediano del Top 15", f"{int(top['ranking_valor'].median())}º")
        # Signo para que la correlación sea positiva cuando 'más valor = mejor rendimiento', también en métricas donde menos es mejor
        signo = 1 if mas_es_mejor else -1
        s3.metric("Correlación rendimiento-valor (Spearman)",
                  f"{signo * rend[columna].corr(rend['valor_mercado'], method='spearman'):.2f}")

with selec6:
    st.subheader("Minutos jugados, calificación media y valor de mercado")

    # Solo jugadores con minutos, calificación y valor de mercado (los tres datos necesarios para el gráfico)
    burb = jugadores.dropna(subset=["minutos_jugados", "calificacion_media", "valor_mercado"]).copy()
    burb = burb[burb["minutos_jugados"] > 0]

    #Opciones para poner las columnas de los filtros
    c1, c2 = st.columns(2)
    sel6 = c1.multiselect("Selección (vacio es todas)", sorted(burb["seleccion_nacional"].unique()), key="sel6")
    pos6 = c2.multiselect("Posición (vacio es todas)", sorted(burb["posicion"].unique()), key="pos6")

    # Los filtros de posicion y selecion
    if sel6:   
        burb = burb[burb["seleccion_nacional"].isin(sel6)]
    if pos6:
        burb = burb[burb["posicion"].isin(pos6)]

    #Si con los filtros no hay nada:
    if burb.empty:
        st.warning("No hay jugadores con los filtros elegidos.")

    else:
        #Se crea una columna donde se ve si el jugadro a marcado o no
        # Columna para colorear según si el jugador ha marcado o no
        burb["marcado"] = burb["goles"].apply(lambda g: "Ha marcado" if g > 0 else "No ha marcado")
 
        # Gráfico de burbujas: minutos en X, calificación en Y, tamaño = valor de mercado, color = ha marcado o no
        fig6 = px.scatter(
            burb,
            x="minutos_jugados",
            y="calificacion_media",
            size="valor_mercado",
            size_max=45,
            color="marcado",
            color_discrete_map={"Ha marcado": "#E63947", "No ha marcado": "#A8B2BD"},
            category_orders={"marcado": ["Ha marcado", "No ha marcado"]},
            hover_name="nombre_jugador",
            hover_data={"seleccion_nacional": True, "posicion": True, "goles": True,
                        "valor_mercado": ":,.0f", "minutos_jugados": True,
                        "calificacion_media": ":.2f", "marcado": False},
            title="Minutos jugados vs calificación media, tamaño = valor de mercado",
            labels={"minutos_jugados": "Minutos jugados",
                    "calificacion_media": "Calificación media",
                    "valor_mercado": "Valor de mercado (€)",
                    "marcado": "Goleador",
                    "seleccion_nacional": "Selección",
                    "posicion": "Posición",
                    "goles": "Goles"}
        )
        fig6.update_layout(height=650)
        st.plotly_chart(fig6, use_container_width=True)

with selec7:
    st.subheader("Tarjetas por partido y ronda")
 
    # Se cuentan las tarjetas (amarillas y rojas) de cada partido
    # los partidos sin tarjetas cuentan como 0
    # Eventos que son tarjetas (amarillas y rojas)
    tarjetas = eventos[eventos["tipo_evento"].isin(["Yellow Card", "Red Card"])]
    # Número de tarjetas de cada partido
    num_tarjetas = tarjetas.groupby("index_partido").size()
    # Tabla con todos los partidos (los que no tienen tarjetas se quedarán con 0)
    box = partidos[["nombre_partido", "ronda"]].copy()
    box["tarjetas"] = num_tarjetas.reindex(box.index).fillna(0).astype(int)
 
    # Orden cronológico de las rondas del Mundial
    # Rondas del Mundial en orden cronológico
    orden_rondas = ["Group Stage", "Round of 32", "Round of 16", "Quarter-finals", "Semi-finals", "Third-place match", "Final"]
    # Solo se dejan las rondas que existen en los datos
    orden_rondas = [r for r in orden_rondas if r in box["ronda"].unique()]
 
    # Diagrama de cajas: una caja por ronda, cada punto es un partido (al pasar el ratón se ve cuál)
    fig7 = px.box(
        box,
        x="ronda",
        y="tarjetas",
        points="all",
        hover_name="nombre_partido",
        hover_data={"ronda": False, "tarjetas": True},
        category_orders={"ronda": orden_rondas},
        title="Distribución del número de tarjetas por partido según la ronda",
        labels={"ronda": "Ronda", "tarjetas": "Tarjetas por partido"}
    )
    fig7.update_layout(height=600)
    st.plotly_chart(fig7, use_container_width=True)

with selec8: 
    st.subheader("Índice de Intervención Arbitral")
 
    # Puntos por tipo de evento: amarilla=1, roja=3, VAR Review=1, gol=0.2
    puntos = {"Yellow Card": 1, "Red Card": 3, "VAR Review": 1, "Goal": 0.2}
    # Solo los eventos que puntúan en el índice
    ev_puntos = eventos[eventos["tipo_evento"].isin(puntos.keys())].copy()
    # Se asigna a cada evento sus puntos
    ev_puntos["puntos"] = ev_puntos["tipo_evento"].map(puntos)
 
    # Índice de cada partido (los partidos sin eventos puntuables valen 0), suma de puntos por partido = índice de intervención arbitral
    indice = ev_puntos.groupby("index_partido")["puntos"].sum()
    # Tabla con los datos de cada partido y su árbitro
    arb = partidos[["nombre_partido", "ronda", "arbitro_partido", "seleccion_local", "seleccion_visitante"]].copy()
    arb["indice"] = indice.reindex(arb.index).fillna(0)
 
    # Lista de rondas y de selecciones para los filtros
    rondas8 = sorted(arb["ronda"].dropna().unique())
    selecciones8 = set(arb["seleccion_local"]) | set(arb["seleccion_visitante"])
    selecciones8.discard("Desconocido")
 
    c1, c2 = st.columns(2)
    rondas_selec8 = c1.multiselect("Ronda (vacio es todas)", rondas8, key="ronda8")
    sel8 = c2.selectbox("Selección", ["Todas"] + sorted(selecciones8), key="sel8")

    #Filtros para filtrar y poder observar si algun arbitro es más severo con alguna seleccion o en alguna fase
    if rondas_selec8:
        arb = arb[arb["ronda"].isin(rondas_selec8)]
    if sel8 != "Todas":
        arb = arb[(arb["seleccion_local"] == sel8) | (arb["seleccion_visitante"] == sel8)]
 
    if arb.empty:
        st.warning("No hay partidos con los filtros elegidos.")
    else:
        # Media del índice de cada árbitro, para ordenar el eje Y de menor a mayor severidad
        media = arb.groupby("arbitro_partido")["indice"].mean().reset_index(name="media_indice").sort_values("media_indice")
        orden_arbitros = media["arbitro_partido"].tolist()
 
        # Un punto por partido arbitrado: índice en X y árbitro en Y (ordenados de menos a más severo)
        fig8 = px.scatter(
            arb,
            x="indice",
            y="arbitro_partido",
            hover_name="nombre_partido",
            hover_data={"ronda": True, "indice": ":.1f", "arbitro_partido": False},
            category_orders={"arbitro_partido": orden_arbitros},
            title="Índice de intervención arbitral por partido (rombos = media del árbitro)",
            labels={"indice": "Índice de intervención arbitral", "arbitro_partido": "Árbitro", "ronda": "Ronda"}
        )
        # Puntos más pequeños y algo transparentes para que se vean los solapados
        fig8.update_traces(marker=dict(size=9, opacity=0.6))
 
        # Se añade la media de cada árbitro como rombos rojos
        fig_media = px.scatter(media, x="media_indice", y="arbitro_partido",
                               hover_data={"media_indice": ":.2f"},
                               labels={"media_indice": "Media del índice", "arbitro_partido": "Árbitro"})
        fig_media.update_traces(marker=dict(size=14, symbol="diamond", color="red"), name="Media", showlegend=True)
        fig8.add_traces(fig_media.data)
 
        fig8.update_layout(height=max(500, 28 * len(orden_arbitros)))
        st.plotly_chart(fig8, use_container_width=True)