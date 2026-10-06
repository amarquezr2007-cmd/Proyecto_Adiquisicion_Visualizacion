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


partidos_original = pd.read_csv("data/datasetsWC26/matches_mundial2026.csv", sep=";", encoding="utf-8")
eventos_original = pd.read_csv("data/datasetsWC26/2026match_register.csv", sep=";", encoding="utf-8")
jugadores_original = pd.read_csv("data/datasetsWC26/2026player_stats.csv", sep=";", encoding="utf-8")
selecciones_original = pd.read_csv("data/datasetsWC26/2026nationalteams.csv", sep=",", encoding="utf-8")
stages_original = pd.read_csv("data/datasetsWC26/tournament_stages.csv", sep=",", encoding="utf-8")
venues_original = pd.read_csv("data/datasetsWC26/worldcup_venues.csv", sep=";", encoding="utf-8")
ref_original = pd.read_csv("data/datasetsWC26/index_referees.csv", sep=";", encoding="utf-8")


partidos = partidos_original[['match_id','date','stage_id','venue_id','home_team_id','away_team_id','home_score','away_score','home_penalty_score','away_penalty_score','result_type','home_xg','away_xg','referee_id']].copy()
partidos["home_penalty_score"] = partidos["home_penalty_score"].fillna(0).astype(int)
partidos["away_penalty_score"] = partidos["away_penalty_score"].fillna(0).astype(int)
partidos = partidos.merge(stages_original[["stage_id", "stage_name"]], on="stage_id", how="left")
partidos["prorroga"] = "NO"
partidos.loc[partidos["result_type"] =="AET", "prorroga"] = "SI"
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
                                    "team_name_y": "selecion_visitante"})

partidos = partidos[["index_partido", "fecha_partido", "ronda", "estadio",  "ciudad_partido", "pais_partido", "seleccion_local", "selecion_visitante", "marcador_local", "marcador_visitante", "prorroga", "penalty_local","penalty_visitante","arbitro_partido"]]
partidos = partidos.set_index("index_partido")


##########################################################
eventos = eventos_original[['event_id', 'match_id', 'minute', 'event_type', 'team_id', 'player_id']].copy()
eventos = eventos.merge(jugadores_original[["player_id", "player_name"]], on="player_id", how="left")
eventos = eventos.merge(selecciones_original[["team_id", "team_name"]], on="team_id", how="left")
eventos = eventos.rename(columns={'event_id':"index_evento", 'match_id':"index_partido", 'minute':"minuto_evento", 'event_type':"tipo_evento", "player_name":"nombre_jugador", "team_name": "seleccion_evento"})
eventos = eventos[["index_evento", "minuto_evento","index_partido",  "nombre_jugador","tipo_evento",  "seleccion_evento"]]
eventos = eventos.set_index("index_evento")
clubs_original = pd.read_csv("data/datasetsWC26/2026squads_and_players.csv", sep=";", encoding="utf-8")
##########################################################

# Me falta terminar este
jugadores = jugadores_original[['player_id','player_name', 'team_id', 'position', 'matches_played', 'minutes_played', 'goals', 'assists', 'shots', 'yellow_cards', 'red_cards', 'saves', 'goals_conceded','average_rating']]
jugadores = jugadores.merge(clubs_original[["player_id", "club_team", "market_value_eur"]], on="player_id", how="left")
jugadores = jugadores.merge(selecciones_original[["team_id", "team_name"]],on="team_id", how="left")

jugadores = jugadores.rename(columns={
    'player_name': "nombre_jugador",
    "team_name": "seleccion_nacional",
    "club_team": "club_jugador",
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
    'average_rating':"calificacion_media"

})
jugadores = jugadores.set_index("nombre_jugador")
