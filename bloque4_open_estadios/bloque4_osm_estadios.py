import re, time, os, json
import pandas as pd
import requests

URL = "https://nominatim.openstreetmap.org/search"
EXCEL_PARTIDOS = "partidosWC26.xlsx"
CARPETA_CACHE = "cache_osm"
ARCHIVO_SALIDA = "estadios_coordenadas.csv"
CABECERA = {"User-Agent": "amarquezr2007@gmail.com"}

def lectura_estadios():
    # leemos el archivo
    partidos = pd.read_excel(EXCEL_PARTIDOS)
    # creamos el df archivos eliminando los posibles duplicados
    estadios = partidos[["estadio", "ciudad_partido"]].drop_duplicates("estadio")
    return estadios

def main():
    # creamos la carpeta si no existe 
    os.makedirs(CARPETA_CACHE, exist_ok=True)
    # leemos el excel de partidos y creamos estadios
    estadios = lectura_estadios()
    filas = []
    for indice, fila in estadios.iterrows():
        latitud, longitud, encontrado_como = buscar_estadio(fila["estadio"], fila["ciudad_partido"])
        filas.append({"estadio": fila["estadio"], 
                      "ciudad_partido": fila["ciudad_partido"],
                      "latitud": latitud, 
                      "longitud": longitud, 
                      "encontrado_como": encontrado_como})

    resultado = pd.DataFrame(filas)
    resultado.to_csv(ARCHIVO_SALIDA, index=False)
    print(f"\nEstadios con coordenadas: {resultado['latitud'].notna().sum()} de {len(resultado)}")
    print("Los que no se han encontrado (rellénalos a mano o cambia la búsqueda):")
    print(f"Guardado en {ARCHIVO_SALIDA}")

        
        
def lista_estadios(ciudad, estadio):
    # buscamos lo que hay dentro del paréntesis
    dentro = re.search(r"\((.*)\)", estadio)
    # si hay algo, lo utilizamos, si no hay nada, usamos el nombre principal
    if dentro:
        nombre_real = dentro.group(1)
    else: 
        nombre_real = estadio
    # buscamos el nommbre de delante del paréntesis
    nombre_fifa = estadio.split("(")[0].strip()
    # devolvemos las 3 opciones para poder asi comprobarlas
    return [f"{nombre_real}, {ciudad}", nombre_real, f"{nombre_fifa}, {ciudad}"]

def pedir_datos(busqueda:str):
    nombre_archivo = re.sub(r"[^a-z0-9]+", "_", busqueda.lower())
    archivo = f"{CARPETA_CACHE}/{nombre_archivo}.json"
    
    if os.path.exists(archivo):
        with open (archivo, encoding="utf-8") as file:
            return json.load(file)
        
    respuesta = requests.get(URL, headers = CABECERA, timeout=10, params={"q": busqueda, "format":"json", "limit":1})
    respuesta.raise_for_status()
    resultados = respuesta.json()
    
    with open(archivo, "w", encoding="utf-8") as file: 
        json.dump(resultados, file, ensure_ascii=False)
    
    print(f"Búsqueda de {busqueda}: {len(resultados)} resultado/s")
    return resultados
    
def buscar_estadio(estadio, ciudad):
    for busqueda in lista_estadios(ciudad, estadio):
        resultados = pedir_datos(busqueda)
        if resultados:
            return float(resultados[0]["lat"]), float(resultados[0]["lon"]), busqueda
    return None, None, "No encontrado"

if __name__ == "__main__":
    main()
    