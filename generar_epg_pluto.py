import requests
import gzip
import xml.etree.ElementTree as ET

# Reconstruimos los logos por partes para que no se recorten al pegar
LOGO_BOB = "https://imgur.com" + "/nmZ2nId.png"
LOGO_PPLUS = "https://wikimedia.org" + "/wikipedia/commons/e/ea/Paramount%2B_logo.png"

CANALES_OBJETIVO = {
    "6254598f5083f800076d8563": {"nombre": "BOB ESPONJA 24/7", "logo": LOGO_BOB},
    "5dcdde78f080d900098550e4": {"nombre": "PARAMOUNT+ - COMEDIA", "logo": LOGO_PPLUS},
    "5dcb62e63d4d8f0009f36881": {"nombre": "PARAMOUNT+ - ACCIÓN", "logo": LOGO_PPLUS},
    "5dcddf1ed95e740009fef7ab": {"nombre": "PARAMOUNT+ - TERROR", "logo": LOGO_PPLUS},
    "624af40c004f8000079b784d": {"nombre": "PARAMOUNT+ - CRIMEN", "logo": LOGO_PPLUS},
    "5dcddfcb229eff00091b6bdf": {"nombre": "PARAMOUNT+ - DRAMA", "logo": LOGO_PPLUS}
}

DOMINIO_MJH = "https://mjh.nz"
FUENTES_EPG = [
    DOMINIO_MJH + "/PlutoTV/ar.xml.gz",
    DOMINIO_MJH + "/PlutoTV/mx.xml.gz",
    DOMINIO_MJH + "/PlutoTV/es.xml.gz",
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

        print("Revisando fuente:", url)
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
            resp.raise_for_status()

            xml_bytes = gzip.decompress(resp.content) if resp.content[:2] == b'\x1f\x8b' else resp.content
            raiz = ET.fromstring(xml_bytes)

            # Mostramos de ejemplo los primeros 3 IDs de la fuente para depurar si hace falta
            ids_muestra = [c.get("id") for c in raiz.findall("channel")[:3]]
            print("Muestra de IDs en fuente:", ids_muestra)

            for prog in raiz.findall("programme"):
                ch_attr = prog.get("channel", "")
                # Buscamos si alguno de nuestros 6 IDs está dentro del channel id del XML
                for mi_id in CANALES_OBJETIVO:
                    if mi_id in ch_attr and mi_id not in canales_encontrados:
                        # Normalizamos el atributo channel a tu ID exacto para que coincida con tu M3U
                        prog.set("channel", mi_id)
                        tv_salida.append(prog)
                        programas_agregados += 1

            for prog in tv_salida.findall("programme"):
                canales_encontrados.add(prog.get("channel"))

        except Exception as e:
            print(f"Error con {url}: {e}")

    tree = ET.ElementTree(tv_salida)
    ET.indent(tree, space="  ", level=0)
    tree.write("pluto_epg.xml", encoding="utf-8", xml_declaration=True)
    print(f"¡Terminado! Canales con programación: {len(canales_encontrados)}/6 | Programas totales: {programas_agregados}")

if __name__ == "__main__":
    generar_epg()
