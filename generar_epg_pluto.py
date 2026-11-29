import gzip
import unicodedata
import xml.etree.ElementTree as ET
import requests

LOGO_BOB = "https://imgur.com/nmZ2nId.png"
LOGO_PPLUS = "https://wikimedia.org/wikipedia/commons/e/ea/Paramount%2B_logo.png"

CANALES_OBJETIVO = {
    "6254598f5083f800076d8563": {
        "nombre": "BOB ESPONJA 24/7",
        "logo": LOGO_BOB,
        "claves": ["bob esponja", "spongebob"],
    },
    "5dcdde78f080d900098550e4": {
        "nombre": "PARAMOUNT+ - COMEDIA",
        "logo": LOGO_PPLUS,
        "claves": [
            "paramount+ comedia",
            "paramount+ - comedia",
            "paramount comedia",
        ],
    },
    "5dcb62e63d4d8f0009f36881": {
        "nombre": "PARAMOUNT+ - ACCIÓN",
        "logo": LOGO_PPLUS,
        "claves": [
            "paramount+ accion",
            "paramount+ - accion",
            "paramount accion",
        ],
    },
    "5dcddf1ed95e740009fef7ab": {
        "nombre": "PARAMOUNT+ - TERROR",
        "logo": LOGO_PPLUS,
        "claves": [
            "paramount+ terror",
            "paramount+ - terror",
            "paramount terror",
        ],
    },
    "624af40c004f8000079b784d": {
        "nombre": "PARAMOUNT+ - CRIMEN",
        "logo": LOGO_PPLUS,
        "claves": [
            "paramount+ crimen",
            "paramount+ - crimen",
            "paramount crimen",
        ],
    },
    "5dcddfcb229eff00091b6bdf": {
        "nombre": "PARAMOUNT+ - DRAMA",
        "logo": LOGO_PPLUS,
        "claves": [
            "paramount+ drama",
            "paramount+ - drama",
            "paramount drama",
        ],
    },
}

FUENTES_EPG = [
    "https://githubusercontent.com",
    "https://githubusercontent.com",
    "https://githubusercontent.com",
]


def limpiar_texto(texto):
  if not texto:
    return ""
  texto = texto.lower().strip()
  return "".join(
      c
      for c in unicodedata.normalize("NFD", texto)
      if unicodedata.category(c) != "Mn"
  )


def generar_epg():
  tv_salida = ET.Element("tv", {"generator-info-name": "PlutoCustomEPG"})

  for ch_id, info in CANALES_OBJETIVO.items():
    channel_el = ET.SubElement(tv_salida, "channel", {"id": ch_id})
    display_name = ET.SubElement(channel_el, "display-name")
    display_name.text = info["nombre"]
    ET.SubElement(channel_el, "icon", {"src": info["logo"]})

  canales_resueltos = set()
  programas_agregados = 0

  for url in FUENTES_EPG:
    if len(canales_resueltos) == len(CANALES_OBJETIVO):
      break

    print("Analizando:", url)
    try:
      resp = requests.get(
          url, headers={"User-Agent": "Mozilla/5.0"}, timeout=60
      )
      resp.raise_for_status()

      xml_bytes = (
          gzip.decompress(resp.content)
          if resp.content[:2] == b"\x1f\x8b"
          else resp.content
      )
      raiz = ET.fromstring(xml_bytes)

      mapa_ids = {}
      ids_asignados_en_esta_fuente = set()

      for ch in raiz.findall("channel"):
        id_fuente = ch.get("id", "")
        nombre_fuente = limpiar_texto(ch.findtext("display-name", ""))

        for mi_id, info in CANALES_OBJETIVO.items():
          if (
              mi_id in canales_resueltos
              or mi_id in ids_asignados_en_esta_fuente
          ):
            continue
          if mi_id in id_fuente or any(
              clave in nombre_fuente for clave in info["claves"]
          ):
            mapa_ids[id_fuente] = mi_id
            ids_asignados_en_esta_fuente.add(mi_id)
            print(
                f"¡Emparejado! '{ch.findtext('display-name')}' ({id_fuente}) ->"
                f" {info['nombre']}"
            )
            break

      for prog in raiz.findall("programme"):
        id_fuente = prog.get("channel", "")
        if id_fuente in mapa_ids:
          prog.set("channel", mapa_ids[id_fuente])
          tv_salida.append(prog)
          programas_agregados += 1

      canales_resueltos.update(ids_asignados_en_esta_fuente)

    except Exception as e:
      print(f"Error en {url}: {e}")

  tree = ET.ElementTree(tv_salida)
  ET.indent(tree, space="  ", level=0)
  tree.write("pluto_epg.xml", encoding="utf-8", xml_declaration=True)
  print(
      f"¡Listo! Canales encontrados: {len(canales_resueltos)}/6 | Programas"
      f" totales: {programas_agregados}"
  )


if __name__ == "__main__":
  generar_epg()
