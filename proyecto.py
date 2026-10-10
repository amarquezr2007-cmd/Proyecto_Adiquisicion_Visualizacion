import pandas as pd 
import zipfile
from pathlib import Path

with zipfile.ZipFile("datasetsWC26.zip") as zip:
    zip.extractall("data")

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

partidos = partidos_original[['match_id','date','stage_id','venue_id','home_team_id','away_team_id','home_score','away_score','home_penalty_score','away_penalty_score','result_type','home_xg','away_xg','referee_id']].copy()
partidos = partidos.drop_duplicates(subset= ["match_id"])
partidos["home_penalty_score"] = partidos["home_penalty_score"].fillna(0).astype(int)
partidos["away_penalty_score"] = partidos["away_penalty_score"].fillna(0).astype(int)
partidos = partidos.merge(stages_original[["stage_id", "stage_name"]], on="stage_id", how="left")
partidos["prorroga"] = "NO"
partidos.loc[partidos["result_type"].isin(["AET","Penalties"]), "prorroga"] = "SI"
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

partidos = partidos[["index_partido", "fecha_partido", "ronda", "estadio",  "ciudad_partido", "pais_partido", "seleccion_local", "seleccion_visitante", "marcador_local", "marcador_visitante", "prorroga", "penalty_local","penalty_visitante","arbitro_partido"]]
partidos = partidos.set_index("index_partido")

##########################################################################################################################################
##########################################################################################################################################

eventos = eventos_original[['event_id', 'match_id', 'minute', 'event_type', 'team_id', 'player_id']].copy()
eventos = eventos.merge(jugadores_original[["player_id", "player_name"]], on="player_id", how="left")
eventos = eventos.merge(selecciones_original[["team_id", "team_name"]], on="team_id", how="left")
eventos = eventos.rename(columns={'event_id':"index_evento", 
                                  'match_id':"index_partido", 
                                  'minute':"minuto_evento", 
                                  'event_type':"tipo_evento", 
                                  "player_name":"nombre_jugador", 
                                  "team_name": "seleccion_evento"})
eventos = eventos[["index_evento", "minuto_evento","index_partido",  "nombre_jugador","tipo_evento",  "seleccion_evento"]]
eventos = eventos.set_index("index_evento")
eventos = eventos[eventos.index>= 0]

##########################################################################################################################################
##########################################################################################################################################

jugadores = jugadores_original[['player_id','player_name', 'team_id', 'position', 'matches_played', 'minutes_played', 'goals', 'assists', 'shots', 'yellow_cards', 'red_cards', 'saves', 'goals_conceded','average_rating']]
jugadores = jugadores.merge(clubs_original[["player_id", "club_team", "market_value_eur", "caps"]], on="player_id", how="left")
jugadores = jugadores.merge(selecciones_original[["team_id", "team_name"]],on="team_id", how="left")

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
jugadores.loc[jugadores["calificacion_media"] == 0, "calificacion_media"] = pd.NA
jugadores = jugadores.set_index("nombre_jugador")

##########################################################################################################################################
##########################################################################################################################################
# Deteccion de anómalos
cols_partidos = ["marcador_local", "marcador_visitante", "penalty_local", "penalty_visitante"]
for col in cols_partidos:
    partidos[col] = pd.to_numeric(partidos[col], errors="coerce")
    partidos.loc[partidos[col] < 0, col] = pd.NA


cols_jugadores = ["partidos_seleccion", "valor_mercado", "partidos_jugados", "minutos_jugados","goles", "asistencias", "tiros", "tarjetas_amarillas", "tarjetas_rojas","paradas", "goles_concedidos"]
for col in cols_jugadores:
    jugadores[col] = pd.to_numeric(jugadores[col], errors="coerce")
    jugadores.loc[jugadores[col] < 0, col] = pd.NA

jugadores["calificacion_media"] = pd.to_numeric(jugadores["calificacion_media"], errors= "coerce")
jugadores.loc[jugadores["calificacion_media"] > 10, "calificacion_media"] = pd.NA
jugadores.loc[jugadores["calificacion_media"] < 0, "calificacion_media"] = pd.NA
jugadores.loc[jugadores["minutos_jugados"] > jugadores["partidos_jugados"] * 135, "minutos_jugados"] = pd.NA
jugadores.loc[jugadores["tarjetas_rojas"] > jugadores["partidos_jugados"], "tarjetas_rojas"] = pd.NA

# Eventos
if eventos.index.duplicated().sum() > 0: 
    print(f"Elementos duplicados antes: {eventos.index.duplicated().sum()}")
    eventos = eventos.reset_index().drop_duplicates(subset=["index_evento"]).set_index("index_evento")
    print(f"Elementos duplicados despues: {eventos.index.duplicated().sum()}")

print()
if eventos.isna().sum().sum() > 0:
    print(f"Elementos nulos antes:")
    print("-----------------------------")
    print(eventos.isna().sum())    
    eventos = eventos.fillna({"nombre_jugador": "Desconocido", 
            "seleccion_evento": "Desconocido",
            "tipo_evento": "Desconocido"})
    print(f"Elementos nulos despues:")
    print("-----------------------------")
    print(eventos.isna().sum())
print()

# Partidos
if partidos.index.duplicated().sum() > 0: 
    print(f"Elementos duplicados antes: {partidos.duplicated().sum()}")
    partidos = partidos.drop_duplicates()
    print(f"Elementos duplicados despues: {partidos.duplicated().sum()}")
print()
if partidos.isna().sum().sum() > 0:
    print(f"Elementos nulos antes:")
    print("-----------------------------")
    print(partidos.isna().sum())    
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
    print(f"Elementos nulos despues:")
    print("-----------------------------")
    print(partidos.isna().sum())
print()
partidos = partidos.astype({"marcador_local":"Int64","marcador_visitante":"Int64","penalty_local":"Int64","penalty_visitante":"Int64"})


#Jugadores 
if jugadores.index.duplicated().sum() > 0: 
    print(f"Elementos duplicados antes: {jugadores.duplicated().sum()}")
    jugadores = jugadores.reset_index().drop_duplicates().set_index("nombre_jugador")    
    print(f"Elementos duplicados despues: {jugadores.duplicated().sum()}")
    print()
if jugadores.isna().sum().sum() > 0:
    print(f"Elementos nulos antes:")
    print("-----------------------------")
    print(jugadores.isna().sum())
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
    print(f"Elementos nulos despues:")
    print("-----------------------------")
    print(jugadores.isna().sum())
print()
jugadores["valor_mercado"] = pd.to_numeric(jugadores["valor_mercado"], errors="coerce")

# Para los duplicados se eliminan por id antes de hacer los merge para que no multipliquen filas. 
# Para los anomalos, se pasan nulo los valores negativos, las notas fuera del rango 0-10, los minutos superiores a 135 minutos
# (he escogido este valor porque ningun partido dura mas de 135 minutos, lo normal) y mas tarjetas rojas que partidos jugados.
# Y para nulos, los textos los establecemos como "Desconocido"; contadores como 0, ya que si no hay registro, no ocurrió; y 
# marcadores, valor_mercado y calificaion_media se dejan nulos, ya que un nulo no equivale a 0 goles  
