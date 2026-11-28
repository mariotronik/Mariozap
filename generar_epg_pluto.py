import requests
import gzip
import xml.etree.ElementTree as ET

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

# Fuentes de guía EPG global y de Argentina/LATAM de Pluto TV (sin bloqueo de IP)
FUENTES_EPG = [
    "https://mjh.nz",
    "https://mjh.nz"
]

def generar_epg():
    tv_salida = ET.Element("tv", {"generator-info-name": "PlutoCustomEPG"})

    # 1. Crear las etiquetas <channel> con tus nombres y logos exactos
    for ch_id, info in CANALES_OBJETIVO.items():
        channel_el = ET.SubElement(tv_salida, "channel", {"id": ch_id})
        display_name = ET.SubElement(channel_el, "display-name")
        display_name.text = info["nombre"]
        icon = ET.SubElement(channel_el, "icon", {"src": info["logo"]})

    canales_encontrados = set()
    programas_agregados = 0

    for url in FUENTES_EPG:
        # Si ya encontramos los 6 canales en la primera fuente, no hace falta bajar la global
        if len(canales_encontrados) == len(CANALES_OBJETIVO):
            break

        print(f"Descargando guía desde: {url} ...")
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        resp.raise_for_status()

        xml_bytes = gzip.decompress(resp.content)
        raiz = ET.fromstring(xml_bytes)

        for prog in raiz.findall("programme"):
            ch_id = prog.get("channel")
            if ch_id in CANALES_OBJETIVO and ch_id not in canales_encontrados:
                tv_salida.append(prog)
                programas_agregados += 1

        # Registrar qué canales tuvieron programas en esta fuente
        for prog in tv_salida.findall("programme"):
            canales_encontrados.add(prog.get("channel"))

    # Guardar el archivo final limpio e indentado
    tree = ET.ElementTree(tv_salida)
    ET.indent(tree, space="  ", level=0)
    tree.write("pluto_epg.xml", encoding="utf-8", xml_declaration=True)
    print(f"¡Éxito! Se encontraron {len(canales_encontrados)}/6 canales con {programas_agregados} programas en total.")

if __name__ == "__main__":
    generar_epg()
