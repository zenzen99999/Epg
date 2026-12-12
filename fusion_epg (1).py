#!/usr/bin/env python3
"""Fusionne plusieurs guides XMLTV en un seul fichier epg.xml.gz."""
import gzip, shutil, sys, tempfile, urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta

# Ordre = priorité : en cas de doublon, le premier guide gagne.
SOURCES = [
    "https://xmltvfr.fr/xmltv/xmltv_fr.xml.gz",
    "https://xmltvfr.fr/xmltv/xmltv_tnt.xml.gz",
    "https://xmltvfr.fr/xmltv/xmltv.xml.gz",
    "https://xmltv.ch/xmltv/xmltv-complet.xml",
    "https://xmltv.ch/xmltv/xmltv-cplus.xml",
    "http://jerome0025.free.fr/xmltv-complet.xml",
    "https://epgshare01.online/epgshare01/epg_ripper_FI1.xml.gz",
    "https://epgshare01.online/epgshare01/epg_ripper_RAKUTEN_FR1.xml.gz",
    "https://i.mjh.nz/PlutoTV/fr.xml",
    "https://i.mjh.nz/SamsungTVPlus/fr.xml",
    "https://raw.githubusercontent.com/Fazzani/grab/master/programme-tv.xmltv",
    "https://agence-buzzle.github.io/epg/fr/xmltv.xml.gz",
    "https://epgx.net/epg.xml.gz",
    "https://github.com/matthuisman/i.mjh.nz/raw/master/Plex/fr.xml.gz",
    "https://github.com/matthuisman/i.mjh.nz/raw/master/PlutoTV/fr.xml.gz",
    "https://github.com/matthuisman/i.mjh.nz/raw/master/SamsungTVPlus/fr.xml.gz",
]
SORTIE = "epg.xml.gz"
JOURS = 3  # jours à venir conservés (moins = fichier plus léger)


def telecharger(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        shutil.copyfileobj(r, dest)
    dest.seek(0)
    gz = dest.read(2) == b"\x1f\x8b"
    dest.seek(0)
    return gzip.GzipFile(fileobj=dest) if gz else dest


def main(sources):
    debut = (date.today() - timedelta(days=1)).strftime("%Y%m%d")
    fin = (date.today() + timedelta(days=JOURS)).strftime("%Y%m%d")
    chaines, vus, reussis = {}, set(), 0

    with tempfile.TemporaryFile() as programmes:
        for url in sources:
            try:
                with tempfile.TemporaryFile() as brut:
                    contexte = ET.iterparse(telecharger(url, brut), events=("start", "end"))
                    _, racine = next(contexte)
                    for evenement, el in contexte:
                        if evenement != "end" or el.tag not in ("channel", "programme"):
                            continue
                        if el.tag == "channel":
                            chaines.setdefault(el.get("id"), ET.tostring(el))
                        else:
                            start = el.get("start", "")
                            cle = (el.get("channel"), start)
                            if debut <= start[:8] <= fin and cle not in vus:
                                vus.add(cle)
                                programmes.write(ET.tostring(el))
                        racine.clear()
                reussis += 1
                print("OK    ", url)
            except Exception as e:
                print("ECHEC ", url, "->", e)

        if not vus:
            sys.exit("Aucun programme récupéré : ancien fichier conservé.")

        programmes.seek(0)
        with gzip.open(SORTIE, "wb") as f:
            f.write(b'<?xml version="1.0" encoding="UTF-8"?>\n<tv>\n')
            f.writelines(chaines.values())
            shutil.copyfileobj(programmes, f)
            f.write(b"</tv>\n")

    print(f"{reussis}/{len(sources)} guides, {len(chaines)} chaînes, "
          f"{len(vus)} programmes -> {SORTIE}")


if __name__ == "__main__":
    main(sys.argv[1:] or SOURCES)
