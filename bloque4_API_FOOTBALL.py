import os, json, time
from datetime import datetime
import pandas as pd 
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Importamos en entorno .env para porder conseguir la clave API
from dotenv import load_dotenv
# La función sirva para poder acceder a la clave API 
load_dotenv()
CLAVE = os.environ["API_FOOTBALL_KEY"]
CABECERAS = {"x-apisports-key": CLAVE}  
# URL de la api que solo puede ver el usuario y sirve para obtener los datos con json 
URL = " https://v3.football.api-sports.io/"
# Nombre donde guardaremos los datos obtenidos de la URL
CACHE = "cache/respuestas"
# Llamadas que se reservan para no agotar las llamadas del plan gratuito
RESERVA = 10
# máximo número de páginas que se admiten con el plan gratuito
MAX_PAGINAS = 3
# El plan gratuito solo deja la 22, 23, 24
TEMPORADA = 2024
# Excepción que se usara cuando se llegue a la reserva 
class CuotaAgotada(Exception):
    pass
# Mantiene la sesion abierta de tal forma que no hay que repetir la clave en requests.get
sesion = requests.Session()

# Añade las cabeceras que viajaran en todas la peticiones, en este caso, envia la clave para que la API pueda 
# identificar y cuántos intentos quedan. 
sesion.headers.update({"x-apisports-key": os.environ.get("API_FOOTBALL_KEY", "")})

# En todas las direcciones que empiecen por https://, si una llamada falla por un motivo temporal, reintenta sola
# Status_forcelist=[500, 502, 503, 504]: solo reintenta si el servidor responde con esos errores, que significan "estoy caído o saturado".
sesion.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1, status_forcelist=[500,502,503,504])))



# creamos las función para preguntar los datos
def ask_data(endpoint, nombre_archivo, **parametros):
    # buscamos el nombre del archivo
    archivo = f"cache/respuesta/{nombre_archivo}.json"
    # si el archivo ya existe, manda el existente
    if os.path.exists(archivo):
        with open(archivo, encoding="utf-8") as file:
            return json.load(file)
    
        
    respuesta = requests.get(f"{URL}/{endpoint}", headers=CABECERAS, params=parametros)
    respuesta.raise_for_status()
    datos = respuesta.json()
    if datos["errors"]:
        raise RuntimeError(f"La API ha dado un error {datos["errors"]}")

    with open(archivo, "w", encoding="utf-8") as file:
        json.dump(datos, file, ensure_ascii=False)

    intentos_restantes = int(respuesta.headers.get("x-ratelimit-requests-remaining", 999))
    print(f"Pedido: {nombre_archivo}, quedan {intentos_restantes}")
    if intentos_restantes <= RESERVA:
        raise CuotaAgotada("Se acaban las llamadas de hoy. Vuelve a ejecutar mañana.")

    time.sleep(7)                                
    return datos     

if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)