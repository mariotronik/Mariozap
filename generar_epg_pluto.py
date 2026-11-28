import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
import uuid

# Tus 6 canales exactos con tus IDs y nombres personalizados
CANALES_OBJETIVO = {
    "6254598f5083f800076d8563": {
        "nombre": "BOB ESPONJA 24/7",
        "logo": "https://imgur.com"
    },
    "5dcdde78f080d900098550e4": {
        "nombre": "PARAMOUNT+ - COMEDIA",
        "logo": "https://wikimedia.org"
    },
    "5dcb62e63d4d8f0009f36881": {
        "nombre": "PARAMOUNT+ - ACCIÓN",
        "logo": "https://wikimedia.org"
    },
    "5dcddf1ed95e740009fef7ab": {
        "nombre": "PARAMOUNT+ - TERROR",
        "logo": "https://wikimedia.org"
    },
    "624af40c004f8000079b784d": {
        "nombre": "PARAMOUNT+ - CRIMEN",
        "logo": "https://wikimedia.org"
    },
    "5dcddfcb229eff00091b6bdf": {
        "nombre": "PARAMOUNT+ - DRAMA",
        "logo": "https://wikimedia.org"
    }
}

def formatear_fecha_xmltv(iso_str):
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return dt.strftime("%Y%m%d%H%M%S +0000")

def obtener_token_pluto():
    boot_url = "https://pluto.tv"
    params = {
        "appName": "web",
        "appVersion": "8.0.0",
        "deviceVersion": "120.0.0",
        "deviceModel": "web",
        "deviceMake": "chrome",
        "deviceType": "web",
        "clientID": str(uuid.uuid4()),
        "clientModelNumber": "1.0.0",
        "serverSideAds": "false"
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "X-Forwarded-For": "181.46.0.1"
    }
    r = requests.get(boot_url, params=params, headers=headers, timeout=20)
    r.raise_for_status()
    return r.json().get("sessionToken")

def generar_epg():
    ahora = datetime.now(timezone.utc)
    inicio = (ahora - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    fin = (ahora + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")

    print("Obteniendo sesión de Pluto TV...")
    token = obtener_token_pluto()

    url = "https://pluto.tv"
    params = {
        "channelIds": ",".join(CANALES_OBJETIVO.keys()),
        "start": inicio,
        "stop": fin
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "X-Forwarded-For": "181.46.0.1"
    }

    print("Descargando guía de tus 6 canales...")
    respuesta = requests.get(url, params=params, headers=headers, timeout=30)
    respuesta.raise_for_status()
    datos = respuesta.json()
    canales_api = datos.get("data", datos) if isinstance(datos, dict) else datos

    tv = ET.Element("tv", {"generator-info-name": "PlutoCustomEPG"})

    for ch_id, info in CANALES_OBJETIVO.items():
        channel_el = ET.SubElement(tv, "channel", {"id": ch_id})
        display_name = ET.SubElement(channel_el, "display-name")
        display_name.text = info["nombre"]
        icon = ET.SubElement(channel_el, "icon", {"src": info["logo"]})

    programas_agregados = 0
    for canal in canales_api:
        ch_id = canal.get("id") or canal.get("_id")
        if ch_id in CANALES_OBJETIVO:
            timelines = canal.get("timelines", [])
            for item in timelines:
                start_raw = item.get("start")
                stop_raw = item.get("stop")
                if not start_raw or not stop_raw:
                    continue

                prog_el = ET.SubElement(tv, "programme", {
                    "start": formatear_fecha_xmltv(start_raw),
                    "stop": formatear_fecha_xmltv(stop_raw),
                    "channel": ch_id
                })

                episodio = item.get("episode", {})
                serie = episodio.get("series", {})

                titulo_texto = item.get("title") or serie.get("name") or "Sin título"
                subtitulo_texto = episodio.get("name")
                desc_texto = episodio.get("description") or serie.get("description") or ""

                title_el = ET.SubElement(prog_el, "title", {"lang": "es"})
                title_el.text = titulo_texto

                if subtitulo_texto and subtitulo_texto != titulo_texto:
                    sub_el = ET.SubElement(prog_el, "sub-title", {"lang": "es"})
                    sub_el.text = subtitulo_texto

                if desc_texto:
                    desc_el = ET.SubElement(prog_el, "desc", {"lang": "es"})
                    desc_el.text = desc_texto

                temporada = episodio.get("season")
                num_ep = episodio.get("number")
                if temporada is not None and num_ep is not None:
                    ep_num_el = ET.SubElement(prog_el, "episode-num", {"system": "onscreen"})
                    ep_num_el.text = f"S{int(temporada):02d}E{int(num_ep):02d}"

                programas_agregados += 1

    tree = ET.ElementTree(tv)
    ET.indent(tree, space="  ", level=0)
    tree.write("pluto_epg.xml", encoding="utf-8", xml_declaration=True)
    print(f"¡Listo! Archivo 'pluto_epg.xml' generado con {programas_agregados} programas.")

if __name__ == "__main__":
    generar_epg()
