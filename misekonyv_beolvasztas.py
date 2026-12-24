#!/usr/bin/env python3
"""A misekonyv/*.json hianypotlo beolvasztasa a readings/*.json fajlokba.

    .venv/bin/python3 misekonyv_beolvasztas.py            # csak kiirja, mit tenne
    .venv/bin/python3 misekonyv_beolvasztas.py --apply    # atirja a readings/*.json fajlokat

A readings/ az ujabb kiadas: ami ott megvan, ahhoz nem nyul. Bejegyzesenkent es
resztipusonkent csak a hianyzo misetetelt (kezdoenek, konyorgesek, prefacio, aldozasi enek)
teszi be, a mise rendje szerinti helyre. Ujrafuttathato: masodszorra nincs mit tennie.

A szenteket NEV szerint parositja (a datum valtozhatott a ket kiadas kozott). Ami nem
parosithato, azt a vegen felsorolja, es nem irja be.
"""
import argparse
import json
import os
import re
import sys

import Levenshtein

from lib.data_transformer import sameSaint
from lib.reading_processor import MISE_TETELEK

GYOKER = os.path.dirname(os.path.abspath(__file__))
FAJLOK = ("vasA", "vasB", "vasC", "olvasmanyok", "szentek", "custom")

# A mise rendje; az itt nem szereplo tipus (info) helye kozombos
REND = {"kezdőének": 0, "könyörgés": 1, "egyetemes könyörgések": 3, "felajánló könyörgés": 4, "prefáció": 5,
        "áldozási ének": 6, "áldozás utáni könyörgés": 7, "könyörgés a népért": 8, "életrajz": 9,
        **dict.fromkeys(("olvasmány", "zsoltár", "szentlecke", "szekvencia", "alleluja",
                         "evangélium előtti vers", "evangélium", "passió"), 2)}

# Ugyanaz az unneples, de a nevegyezes nem ismeri fel: (misekonyvi kulcs, nev eleje) -> nalunk (kulcs, nev eleje)
KEZI_PAROK = {
    ("12-29", "Karácsony nyolcad"): ("12-29", "Karácsonyi idő"),
    ("12-30", "Karácsony nyolcad"): ("12-30", "Karácsonyi idő"),
    ("12-31", "Karácsony nyolcad"): ("12-31", "Karácsonyi idő"),
    ("01-06", "Vízkereszt"): ("01-06", "Urunk megjelenése"),
    ("05-22", "Szent Rita"): ("05-22", "Casciai Szent Rita"),
    ("05-23", "Boldog Vilmos"): ("05-23", "Boldog Apor Vilmos"),
    ("VIG06-29", "Szent Péter"): ("VIG06-29", "Vigília"),
}
# Uj bejegyzes: mindig megemlekezes (karacsony nyolcada, nagybojt), ezert olvasmany nelkul is teljes
UJ_BEJEGYZES = {("12-29", "Becket"), ("03-17", "A győri Könnyező")}
# Olvasmany nelkuli bejegyzesek: a generator (reading_processor.addWeekdayMass) csak a misejuket
# veszi at, mert ezeken a koznapokon az olvasmany mas kulcson van (karacsonyi idoben datum szerint)
CSAK_MISE = r"KAR0[12]\d\w+|EVK(01|34)hetkoznap"
# Az egyeb.json (votiv misek) darabjai, amelyek azota sajat napot kaptak
EGYEBBOL = {"VOTIV-8-B": "PUNK01", "VOTIV-4": "01-03"}


def lista(v):
    return v if isinstance(v, list) else [v]


def tipus(resz):
    return lista(resz)[0].get("short_title")


def tiszta_nev(nev):
    return re.sub(r"\s+", " ", re.sub(r"[*\u00ad]| – F?Ü$", "", nev)).strip()


def hasonlosag(a, b):
    return Levenshtein.ratio(tiszta_nev(a).lower(), tiszta_nev(b).lower())


def atvett(resz):
    """A misekonyvi resz a readings/ mezoivel; a prefacio szovege a mi katalogusunkbol jon."""
    if isinstance(resz, list):
        return [atvett(v) for v in resz]
    mezok = ["short_title", "cause", "ref", "text"]
    if resz["short_title"] == "prefáció":
        mezok = ["short_title", "cause", "sharedRef"] if "sharedRef" in resz else ["short_title", "cause", "title", "text"]
    uj = {k: resz[k] for k in mezok if resz.get(k)}
    if resz["short_title"] == "prefáció" and "text" in uj:   # a parbeszedet a generator teszi ele
        uj["title"] = uj["title"].rstrip(".")
        uj["text"] = re.split(r"H\.: Méltó és igazságos\.\n", uj["text"], maxsplit=1)[-1]
    return uj


def van_szovege(resz):
    return all(v.get("text") or v.get("sharedRef") for v in lista(resz))


def beilleszt(parts, resz):
    """A mise rendje szerinti helyre: az utolso nala nem kesobbi tetel moge."""
    hely = 0
    while hely < len(parts) and tipus(parts[hely]) == "info":
        hely += 1
    for i, p in enumerate(parts):
        if REND.get(tipus(p), 99) <= REND[tipus(resz)]:
            hely = i + 1
    parts.insert(hely, resz)


def potol(bej, forras):
    """A bej-bol hianyzo misetetelek atvetele; a beirt tipusok listajat adja vissza."""
    if any("parts" in p for p in bej["parts"] if isinstance(p, dict)):
        csoportok = [p["parts"] for p in bej["parts"]]       # "Vagy vehető ... az A évből"
    else:
        csoportok = [bej["parts"]]
    ki = []
    for parts in csoportok:
        megvan = {tipus(p) for p in parts}
        for resz in forras["parts"]:
            if tipus(resz) in MISE_TETELEK and tipus(resz) not in megvan and van_szovege(resz):
                beilleszt(parts, atvett(resz))
                ki.append(tipus(resz))
    return ki


def par_keresese(kulcs, nev, sajat):
    """A misekonyvi szent parja: [(fajl, kulcs, bejegyzes)] kozul a legjobb, vagy None."""
    for (k, eleje), (k2, eleje2) in KEZI_PAROK.items():
        if k == kulcs and nev.startswith(eleje):
            return next(x for x in sajat if x[1] == k2 and x[2]["name"].startswith(eleje2))
    aznap = [x for x in sajat if x[1] == kulcs
             and (hasonlosag(nev, x[2]["name"]) >= 0.65 or sameSaint(nev, x[2]["name"]))]
    # mas napra kerult: csak szinte azonos nevvel
    mashol = [x for x in sajat if hasonlosag(nev, x[2]["name"]) >= 0.9 and sameSaint(nev, x[2]["name"])]
    return max(aznap or mashol, key=lambda x: hasonlosag(nev, x[2]["name"]), default=None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="átírja a readings/*.json fájlokat (alapból csak kiír)")
    apply = ap.parse_args().apply

    nyers, readings = {}, {}
    for f in FAJLOK:
        with open(os.path.join(GYOKER, "readings", f + ".json"), encoding="utf-8") as fh:
            nyers[f] = fh.read()
        readings[f] = json.loads(nyers[f])
    forras = {}
    for f in ("vasarnapok", "hetkoznapok", "szentek", "egyeb"):
        with open(os.path.join(GYOKER, "misekonyv", f + ".json"), encoding="utf-8") as fh:
            forras[f] = json.load(fh)

    parok, kimaradt = [], []          # (forras, fajl, kulcs, bejegyzes)
    for f in ("vasarnapok", "hetkoznapok"):
        for kulcs, m in forras[f].items():
            if re.fullmatch(CSAK_MISE, kulcs) and kulcs not in readings["olvasmanyok"]:
                readings["olvasmanyok"][kulcs] = {"igenaptarId": kulcs, "name": m["name"], "parts": []}
            celok = [(m, fajl, k, bej) for fajl in FAJLOK for k in (kulcs, "A" + kulcs)
                     for bej in lista(readings[fajl].get(k, []))]
            parok += celok
            if not celok:
                kimaradt.append((kulcs, m))
    sajat = [(fajl, k, bej) for fajl in ("szentek", "custom") for k, v in readings[fajl].items() for bej in lista(v)]
    for kulcs, v in forras["szentek"].items():
        for m in lista(v):
            if any(kulcs == k and m["name"].startswith(eleje) for k, eleje in UJ_BEJEGYZES):
                if not any(k == kulcs and sameSaint(m["name"], b["name"]) for _, k, b in sajat):
                    uj = {"igenaptarId": kulcs, "name": m["name"], "parts": []}
                    readings["szentek"][kulcs] = lista(readings["szentek"][kulcs]) + [uj]
                    sajat.append(("szentek", kulcs, uj))
            par = par_keresese(kulcs, m["name"], sajat)
            if par:
                parok.append((m, *par))
            else:
                kimaradt.append((kulcs, m))
    parok += [(forras["egyeb"][k], "szentek", k2, readings["szentek"][k2]) for k, k2 in EGYEBBOL.items()]

    osszes = 0
    for m, fajl, kulcs, bej in parok:
        uj = potol(bej, m)
        osszes += len(uj)
        if m["igenaptarId"] != kulcs or hasonlosag(m["name"], bej["name"]) < 0.8 and fajl in ("szentek", "custom"):
            print(f"PÁR {m['igenaptarId']} {m['name']!r} -> {fajl}/{kulcs} {bej['name']!r}")
        if uj:
            print(f"+ {fajl}/{kulcs} {tiszta_nev(bej['name'])}: {', '.join(uj)}")
    print(f"\n{osszes} tétel")
    print("Nincs párja nálunk (nem került be):")
    for kulcs, m in kimaradt:
        van = [tipus(p) for p in m["parts"] if tipus(p) in MISE_TETELEK]
        print(f"  {kulcs} {m.get('hely', '')} {m['name']}: {', '.join(van) or 'csak utalás'}")

    for f in FAJLOK:
        uj = json.dumps(readings[f], ensure_ascii=False, indent=4)
        regi = json.dumps(json.loads(nyers[f]), ensure_ascii=False, indent=4)
        if regi.strip() != re.sub(r"[ \t]+$", "", nyers[f], flags=re.M).strip():
            sys.exit(f"readings/{f}.json formázása eltér a várttól, az átírás fölösleges különbségeket okozna")
        if apply and uj != regi:
            with open(os.path.join(GYOKER, "readings", f + ".json"), "w", encoding="utf-8") as fh:
                fh.write(uj + nyers[f][len(nyers[f].rstrip()):])
            print(f"readings/{f}.json átírva")


if __name__ == "__main__":
    main()
