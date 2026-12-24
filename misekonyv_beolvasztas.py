#!/usr/bin/env python3
"""A misekonyv/*.json hianypotlo beolvasztasa a readings/*.json fajlokba.

    .venv/bin/python3 misekonyv_beolvasztas.py            # csak kiirja, mit tenne
    .venv/bin/python3 misekonyv_beolvasztas.py --apply    # atirja a readings/*.json fajlokat

A readings/ az ujabb kiadas: ami ott megvan, ahhoz nem nyul. Bejegyzesenkent es
resztipusonkent csak a hianyzo misetetelt (kezdoenek, konyorgesek, prefacio, aldozasi enek)
teszi be, a mise rendje szerinti helyre. Ujrafuttathato: masodszorra nincs mit tennie.

A kozos misekre utalo rubrikabol ("Lelkipásztorok miséje, 737.") `propria` hivatkozas lesz a
bejegyzesen, a kozos misek a readings/kozos.json-ba kerulnek (csak ha a fajl meg nincs meg).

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
from lib.reading_processor import MISE_TETELEK, insertByMassOrder, partType as tipus

GYOKER = os.path.dirname(os.path.abspath(__file__))
FAJLOK = ("vasA", "vasB", "vasC", "olvasmanyok", "szentek", "custom")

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

# A kozos misek csoportjai: kulcs -> (nev, az egyeb.json kulcsai); a "(idoszak)" a `season` lista
ADVENT, KARACSONY, HUSVET = ["0", "1"], ["2", "3", "4"], ["9", "10", "11"]
_T = "KOZOS-TemplomszentelesiMisek-TemplomszentelesEvfordulojan-"
_M, _V, _L = "KOZOS-SzuzMariaMisei-", "KOZOS-VertanukMisei-", "KOZOS-LelkipasztorokMisei-"
_E, _S, _A = "KOZOS-EgyhaztanitokMisei-", "KOZOS-SzuzekMisei-", "KOZOS-SzentekAltalanosMisei-"
KOZOS = {
    "KOZOS-Templomszenteles-A": ("Templomszentelés évfordulója, a felszentelt templomban", [_T + "A"]),
    "KOZOS-Templomszenteles-B": ("Templomszentelés évfordulója, a felszentelt templomon kívül", [_T + "B"]),
    "KOZOS-SzuzMaria": ("Szűz Mária miséje", [_M + "1", _M + "2", _M + "3", (_M + "4", ADVENT),
                                             (_M + "5", KARACSONY), (_M + "6", HUSVET)]),
    "KOZOS-TobbVertanu": ("Vértanúk miséje", [_V + "1", _V + "2", _V + "3", _V + "4", _V + "5",
                                             (_V + "8", HUSVET), (_V + "9", HUSVET)]),
    "KOZOS-EgyVertanu": ("Egy vértanú miséje", [_V + "6", _V + "7", (_V + "10", HUSVET)]),
    "KOZOS-Papak": ("Pápák vagy püspökök miséje", [_L + "1", _L + "2"]),
    "KOZOS-Puspokok": ("Püspökök miséje", [_L + "3", _L + "4"]),
    "KOZOS-Lelkipasztorok": ("Lelkipásztorok miséje", [_L + "5", _L + "6", _L + "7"]),
    "KOZOS-Egyhazszervezok": ("Egyházszervezők miséje", [_L + "8", _L + "9"]),
    "KOZOS-Hithirdetok": ("Hithirdetők miséje", [_L + "10", _L + "11", _L + "12"]),
    "KOZOS-Egyhaztanitok": ("Egyháztanítók miséje", [_E + "1", _E + "2"]),
    "KOZOS-Szuzek": ("Szüzek miséje", [_S + str(i) for i in range(1, 5)]),
    "KOZOS-Szentek": ("Szentek általános miséje", [_A + str(i) for i in range(1, 7)]),
    "KOZOS-Szerzetesek": ("Szerzetesek miséje", [_A + "7", _A + "8"]),
    "KOZOS-Jotekonykodok": ("Jótékonykodók miséje", [_A + "9"]),
    "KOZOS-Nevelok": ("Nevelők miséje", [_A + "10"]),
    "KOZOS-SzentAsszonyok": ("Szent asszonyok miséje", [_A + "11", _A + "12"]),
    "VOTIV-16": ("Az összes szentekről szóló votív mise", ["VOTIV-16"]),
}
# A rubrikak konyvoldalai -> hivatkozas (a hely idoszakat a generator valasztja: 721/728, 726/730)
OLDAL = {
    "709": "KOZOS-Templomszenteles-A", "711": "KOZOS-Templomszenteles-B", "713": "KOZOS-SzuzMaria",
    "721": "KOZOS-TobbVertanu", "728": "KOZOS-TobbVertanu", "726": "KOZOS-EgyVertanu", "730": "KOZOS-EgyVertanu",
    "733": "KOZOS-Papak", "735": "KOZOS-Puspokok", "737": "KOZOS-Lelkipasztorok", "740": "KOZOS-Egyhazszervezok",
    "742": "KOZOS-Hithirdetok", "746": "KOZOS-Egyhaztanitok", "748": "KOZOS-Szuzek", "753": "KOZOS-Szentek",
    "759": "KOZOS-Szerzetesek", "761": "KOZOS-Jotekonykodok", "762": "KOZOS-Nevelok", "763": "KOZOS-SzentAsszonyok",
    "684": "11-11", "908": "VOTIV-16",
}
# Kezi hivatkozas: (kulcs, nev eleje) -> propria. 05-29: a rola szolo dekretum mondja (l. az info reszt);
# 07-23: az ujabb kiadas a szerzetesek miseje szerint adja a konyorgeseit
KEZI_PROPRIA = {
    ("05-29", "Szent VI. Pál"): ["KOZOS-Papak"],
    ("07-23", "Svéd Szent Brigitta"): ["KOZOS-Szerzetesek", "KOZOS-SzentAsszonyok"],
}
# A kozosbol bemasolt, nem sajat tetelek: torlendok, mert a hivatkozasbol ugyanez jon vissza
_KONYORGESEK = ["felajánló könyörgés", "áldozás utáni könyörgés"]
_ENEKEK = ["kezdőének", "áldozási ének"]
BEMASOLT = {
    ("11-09", "A lateráni"): _ENEKEK + _KONYORGESEK + ["könyörgés"],
    ("01-18", "Árpád-házi Szent Margit"): _ENEKEK + _KONYORGESEK,
    ("11-19", "Árpád-házi Szent Erzsébet"): _ENEKEK + _KONYORGESEK,
    ("07-23", "Svéd Szent Brigitta"): _KONYORGESEK,
    ("09-24", "Szent Gellért"): _ENEKEK,
}


def lista(v):
    return v if isinstance(v, list) else [v]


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
                insertByMassOrder(parts, atvett(resz))
                ki.append(tipus(resz))
    return ki


def hivatkozasok(m):
    """A misekonyvi bejegyzes kozos misekre utalo rubrikai -> `propria` kulcsok, a konyv sorrendjeben."""
    ki = []
    for p in m["parts"]:
        if tipus(p) != "info" or isinstance(p, list) or len(p.get("text", "")) > 200:
            continue
        # 02-03 es 04-11: a konyv puspokoket ir, de a lelkipasztorok oldalszamat; a szoveget kovetjuk
        oldalak = re.findall(r"\b\d{3}\b", re.sub(r"(püspökök miséje, )737", r"\g<1>735", p.get("text", "")))
        if oldalak and all(o in OLDAL for o in oldalak):
            ki += [OLDAL[o] for o in oldalak]
    return list(dict.fromkeys(ki))


def hianyos(bej):
    """Hianyzik-e valamelyik allando misetetel (a prefacio nem szamit, annak nincs mindig sajatja)."""
    return "propria" not in bej and not any("parts" in p for p in bej["parts"] if isinstance(p, dict)) \
        and not set(_ENEKEK + _KONYORGESEK + ["könyörgés"]) <= {tipus(p) for p in bej["parts"]}


def propria_beirasa(bej, kulcsok):
    """A `propria` a `parts` ele kerul."""
    mezok = list(bej.items())
    bej.clear()
    for k, v in mezok:
        if k == "parts":
            bej["propria"] = kulcsok
        bej[k] = v


def kozos_misek(egyeb):
    """A readings/kozos.json tartalma."""
    ki = {}
    for kulcs, (nev, forrasok) in KOZOS.items():
        ki[kulcs] = []
        for f in forrasok:
            f, idoszak = f if isinstance(f, tuple) else (f, None)
            parts = [atvett(p) for p in egyeb[f]["parts"] if tipus(p) in MISE_TETELEK and van_szovege(p)]
            ki[kulcs].append({"igenaptarId": kulcs, "name": nev, **({"season": idoszak} if idoszak else {}),
                              "parts": parts})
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

    torolt, hivatkozo = 0, 0
    for fajl, kulcs, bej in sajat:
        for (k, eleje), tipusok in BEMASOLT.items():
            if k == kulcs and bej["name"].startswith(eleje) and "propria" not in bej:
                n = len(bej["parts"])
                bej["parts"] = [p for p in bej["parts"] if tipus(p) not in tipusok]
                torolt += n - len(bej["parts"])
    propriak = [(k, bej, ref) for m, _, k, bej in parok if (ref := hivatkozasok(m))]
    kezi = [(k, bej, ref) for (k, eleje), ref in KEZI_PROPRIA.items()
            for _, k2, bej in sajat if k2 == k and bej["name"].startswith(eleje)]
    for kulcs, bej, ref in kezi + propriak:
        if hianyos(bej):
            propria_beirasa(bej, ref)
            hivatkozo += 1
            print(f"PROPRIA {kulcs} {tiszta_nev(bej['name'])}: {', '.join(ref)}")
    print(f"{hivatkozo} új propria hivatkozás, {torolt} bemásolt tétel törölve")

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
    ut = os.path.join(GYOKER, "readings", "kozos.json")
    if apply and not os.path.exists(ut):
        with open(ut, "w", encoding="utf-8") as fh:
            json.dump(kozos_misek(forras["egyeb"]), fh, ensure_ascii=False, indent=4)
        print("readings/kozos.json megírva")


if __name__ == "__main__":
    main()
