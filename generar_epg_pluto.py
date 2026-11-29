from datetime import datetime, timedelta, timezone
import uuid
import xml.etree.ElementTree as ET
import requests

LOGO_BOB = "https://imgur.com/nmZ2nId.png"
LOGO_PPLUS = "https://wikimedia.org/wikipedia/commons/e/ea/Paramount%2B_logo.png"

CANALES_OBJETIVO = {
    "6254598f5083f800076d8563": {
        "nombre": "BOB ESPONJA 24/7",
        "logo": LOGO_BOB,
    },
    "5dcdde78f080d900098550e4": {
        "nombre": "PARAMOUNT+ - COMEDIA",
        "logo": LOGO_PPLUS,
    },
    "5dcb62e63d4d8f0009f36881": {
        "nombre": "PARAMOUNT+ - ACCIÓN",
        "logo": LOGO_PPLUS,
    },
    "5dcddf1ed95e740009fef7ab": {
        "nombre": "PARAMOUNT+ - TERROR",
        "logo": LOGO_PPLUS,
    },
    "624af40c004f8000079b784d": {
        "nombre": "PARAMOUNT+ - CRIMEN",
        "logo": LOGO_PPLUS,
    },
    "5dcddfcb229eff00091b6bdf": {
        "nombre": "PARAMOUNT+ - DRAMA",
        "logo": LOGO_PPLUS,
    },
}


def formatear_fecha_xmltv(iso_str):
  dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
  return dt.strftime("%Y%m%d%H%M%S +0000")


def generar_epg():
  tv_salida = ET.Element("tv", {"generator-info-name": "PlutoCustomEPG"})

  for ch_id, info in CANALES_OBJETIVO.items():
    channel_el = ET.SubElement(tv_salida, "channel", {"id": ch_id})
    ET.SubElement(channel_el, "display-name").text = info["nombre"]
    ET.SubElement(channel_el, "icon", {"src": info["logo"]})

  ahora = datetime.now(timezone.utc)
  inicio = (ahora - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
  fin = (ahora + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S.000Z")

  # Endpoint de sesión que devuelve el token y la guía regional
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
      "channelID": "6254598f5083f800076d8563",
      "serverSideAds": "false",
  }
  headers = {
      "User-Agent": "Mozilla/5.0",
      "X-Forwarded-For": "181.46.0.1",  # Fuerza región Argentina
  }

  programas_agregados = 0
  try:
    boot_resp = requests.get(
        boot_url, params=params, headers=headers, timeout=20
    )
    boot_resp.raise_for_status()
    token = boot_resp.json().get("sessionToken", "")

    epg_url = f"https://pluto.tv{inicio}&stop={fin}"
    epg_headers = {
        "User-Agent": "Mozilla/5.0",
        "Authorization": f"Bearer {token}",
        "X-Forwarded-For": "181.46.0.1",
    }
    resp = requests.get(epg_url, headers=epg_headers, timeout=30)
    resp.raise_for_status()
    datos = resp.json().get("data", [])

    for canal in datos:
      ch_id = canal.get("id")
      if ch_id in CANALES_OBJETIVO:
        for item in canal.get("timelines", []):
          start = item.get("start")
          stop = item.get("stop")
          titulo = item.get("title", "Sin título")
          desc = item.get("episode", {}).get("description", "")

          if start and stop:
            prog = ET.SubElement(
                tv_salida,
                "programme",
                {
                    "start": formatear_fecha_xmltv(start),
                    "stop": formatear_fecha_xmltv(stop),
                    "channel": ch_id,
                },
            )
            ET.SubElement(prog, "title", {"lang": "es"}).text = titulo
            if desc:
              ET.SubElement(prog, "desc", {"lang": "es"}).text = desc
            programas_agregados += 1

  except Exception as e:
    print(f"Error: {e}")

  tree = ET.ElementTree(tv_salida)
  ET.indent(tree, space="  ", level=0)
  tree.write("pluto_epg.xml", encoding="utf-8", xml_declaration=True)
  print(f"Programas agregados: {programas_agregados}")


if __name__ == "__main__":
  generar_epg()
