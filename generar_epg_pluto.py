import requests
import gzip
import xml.etree.ElementTree as ET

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

# Armamos las URLs uniendo partes para que no se recorten al copiar/pegar
DOMINIO_MJH = "https://mjh.nz"
FUENTES_EPG = [
    DOMINIO_MJH + "/PlutoTV/ar.xml.gz",
    DOMINIO_MJH + "/PlutoTV/mx.xml.gz",
    DOMINIO_MJH + "/PlutoTV/all.xml.gz"
]

def generar_epg():
    tv_salida = ET.Element("tv", {"generator-info-name": "PlutoCustomEPG"})

    for ch_id, info in CANALES_OBJETIVO.items():
        channel_el = ET.SubElement(tv_salida, "channel", {"id": ch_id})
        display_name = ET.SubElement(channel_el, "display-name")
        display_name.text = info["nombre"]
        icon = ET.SubElement(channel_el, "icon", {"src": info["logo"]})

    canales_encontrados = set()
    programas_agregados = 0

    for url in FUENTES_EPG:
        if len(canales_encontrados) == len(CANALES_OBJETIVO):
            break

        print("Descargando:", url)
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
            resp.raise_for_status()

            if resp.content[:2] == b'\x1f\x8b':
                xml_bytes = gzip.decompress(resp.content)
            else:
                xml_bytes = resp.content

            raiz = ET.fromstring(xml_bytes)

            for prog in raiz.findall("programme"):
                ch_id = prog.get("channel")
                if ch_id in CANALES_OBJETIVO and ch_id not in canales_encontrados:
                    tv_salida.append(prog)
                    programas_agregados += 1

            for prog in tv_salida.findall("programme"):
                canales_encontrados.add(prog.get("channel"))

        except Exception as e:
            print(f"Aviso con {url}: {e}")

    tree = ET.ElementTree(tv_salida)
    ET.indent(tree, space="  ", level=0)
    tree.write("pluto_epg.xml", encoding="utf-8", xml_declaration=True)
    print(f"¡Listo! Canales con guía: {len(canales_encontrados)}/6 | Programas totales: {programas_agregados}")

if __name__ == "__main__":
    generar_epg()
