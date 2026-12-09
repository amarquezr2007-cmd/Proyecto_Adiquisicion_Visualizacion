import pandas as pd 
import plotly.express as px 
import streamlit


EXCEL_PARTIDOS = "partidosWC26.xlsx"
CSV_ESTADIOS = "estadios_coordenadas.csv"


RONDAS = {"Group Stage": "Fase de Grupos", "Round of 32": "16avos de final",
          "Round of 16": "Octavos de final", "Quarter-finals": "Cuartos de final",
          "Semi-finals": "Semifinales", "Third-place match": "Tercer puesto", "Final": "Final"}


def main():
    # Iniciamos la configuracion de la pagina
    streamlit.set_page_config(page_title="Estadios WC 2026", layout="wide")
    streamlit.title("Estadios del Mundial 2026")
    
    partidos, coordenadas = cargar_datos()
    
    opciones = ["Todas las rondas"] 
    rondas_actuales = set(partidos["ronda"])
    
    for ronda in RONDAS:
        if ronda in rondas_actuales:
            opciones.append(RONDAS[ronda])
    
    eleccion = streamlit.sidebar.selectbox("Ronda",opciones)
    resumen = cuenta_de_estadios(eleccion, partidos, coordenadas)
    if resumen.empty:
        streamlit.warning("No hay pertidos para esta ronda")
        return 
    
    streamlit.plotly_chart(crear_mapa(resumen, eleccion), use_container_width=True)
    streamlit.subheader("Datos")
    streamlit.dataframe(resumen[["estadio", "ciudad_partido", "partidos", "goles"]].sort_values("partidos", ascending=False), hide_index=True)
    
    
    
    
@streamlit.cache_data
def cargar_datos():
    # Leemos partidos
    partidos = pd.read_excel(EXCEL_PARTIDOS)
    # creamos una nueva variable que son lo goles totales por partido
    partidos["goles"] = partidos["marcador_local"].fillna(0) + partidos["marcador_visitante"].fillna(0)
    # leemos coordenadas
    coordenadas = pd.read_csv(CSV_ESTADIOS)
    return partidos, coordenadas


def cuenta_de_estadios(eleccion, partidos, coordenadas):
    # en caso de escoger una ronda en concreto
    if eleccion != "Todas las rondas":
        # buscamos en rondas hasta encontrar la ronda correspondiente
        for ronda, nombre in RONDAS.items():
            if nombre == eleccion:
                ronda_seleccionada = ronda
        # aplicamos la mascara para que solo muestre las rondas seleccionadas
        partidos = partidos[partidos["ronda"] == ronda_seleccionada]
    # agrupamos por numero de goles y por numero de partidos en dicho esatdio
    resumen = partidos.groupby("estadio").agg(partidos = ("goles", "count"), goles = ("goles", "sum")).reset_index()
    # metemos las coordenadas
    resumen = resumen.merge(coordenadas, on="estadio")
    # eliminamos los nulos y devolvemos
    return resumen.dropna(subset=["latitud", "longitud"])


def crear_mapa(resumen, eleccion):
    mapa = px.scatter_geo(resumen, lat="latitud", 
                          lon="longitud", 
                          size="partidos", 
                          color="goles", 
                          hover_name="estadio",
                          hover_data={"ciudad_partido": True, "partidos": True, "goles": True,
                                      "latitud": False, "longitud": False},
                          size_max=40, 
                          color_continuous_scale="YlOrRd",
                          scope="north america", 
                          title=f"Partidos y goles por estadio : {eleccion}")
    
    mapa.update_layout(height=650, margin=dict(l=0, r=0, t=50, b=0))
    return mapa


if __name__ == "__main__":
    main()