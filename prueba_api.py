import os, json, time, requests
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

URL = "https://v3.football.api-sports.io"
HEADERS = {"x-apisports-key": os.environ["API_FOOTBALL_KEY"]}
CACHE = Path("cache/perfiles")
CACHE.mkdir(parents=True, exist_ok=True)
RESERVA = 5          # llamadas que dejamos sin gastar hoy
PAUSA = 7            # segundos entre llamadas (límite por minuto)

def pagina_en_cache(n):
    ruta = CACHE / f"pagina_{n:04d}.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None

def descargar(n):
    r = requests.get(f"{URL}/players/profiles", headers=HEADERS, params={"page": n})
    datos = r.json()
    restantes = r.headers.get("x-ratelimit-requests-remaining")
    return datos, restantes

pagina, total = 1, None
while total is None or pagina <= total:
    datos = pagina_en_cache(pagina)
    if datos is None:
        datos, restantes = descargar(pagina)
        errores = datos.get("errors")
        if errores:
            if "rateLimit" in errores:          # límite por minuto: esperar y reintentar
                print("Límite por minuto, espero 65 s"); time.sleep(65); continue
            print("Parada por error:", errores); break
        (CACHE / f"pagina_{pagina:04d}.json").write_text(
            json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        print(f"página {pagina} guardada | restantes hoy: {restantes}")
        if restantes is not None and int(restantes) <= RESERVA:
            print("Me paro para dejar reserva. Seguir mañana."); break
        time.sleep(PAUSA)
    if total is None:
        total = datos["paging"]["total"]
        print("PÁGINAS TOTALES:", total)
        print("EJEMPLO:", json.dumps(datos["response"][0], ensure_ascii=False)[:600])
    pagina += 1