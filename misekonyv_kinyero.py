"""
misekonyv_kinyero - miseproprium-oldalak kinyerése egy misekönyv-PDF szövegrétegéből.

Három változatot tud (--valtozat):

  egyoldalas  csak azok az oldalak, amelyeken pontosan egy teljes mise van (egy
              könyörgés, felajánló könyörgés és áldozás utáni könyörgés, ebben a
              sorrendben); a többit kihagyja és felsorolja. Ez az alapértelmezés.
  folyamatos  minden mise: a több oldalra átnyúló, az egy oldalon lévő több és a
              hiányos is. "pdf_pages" az összes érintett oldal, "complete" jelzi,
              hogy megvan-e mindhárom könyörgés.
  teljes      {"masses": a folyamatos változat, "pages": MINDEN oldal nyers,
              sortörés- és szóközhű szövege}. Ebből semmi sem vész el.

A szövegek szó szerintiek: a szkript nem javít elírást, csak a sorokon belüli
ismételt szóközt vonja össze (a "pages" nyers szövegében azt sem).

    python3 misekonyv_kinyero.py misekonyv.pdf -o misekonyv.json
    python3 misekonyv_kinyero.py misekonyv.pdf --valtozat teljes -o misekonyv_teljes.json
    python3 misekonyv_kinyero.py misekonyv.pdf --lista     # csak jelentés
    python3 misekonyv_kinyero.py misekonyv.pdf --tol 105 --ig 120   # PDF-oldalak

Egy bejegyzés (a tételek mezőnevei a readings/*.json fájlokéi):

    {"page": "105",            # nyomtatott oldalszám szövegként, vagy null
     "pdf_page": 107,          # hányadik oldal a PDF-ben
     "header": "...",          # élőfej
     "date": "...",            # "December 24."-szerű sor, vagy ""
     "title": "...",           # cím; több címsor " – " jellel összefűzve
     "subtitle": "...",        # a cím utáni, tétel előtti első rövid sor
     "rubric": "...",          # minden egyéb szöveg az első tétel előtt
     "parts": [{"short_title": "kezdőének", "ref": "...", "text": "..."},
               [{...}, {...}]]}   # beágyazott lista: "Vagy:" változatok

A cím/alcím/rubrika szétválasztása csak szövegből becsült, ezt nézd át.
Ismeri a csupa nagybetűs címeket és a PPEK-féle kiadást is (ppek.hu, "PPEK /
Misekönyv 105" élőfej, kisbetűs címek).
Függőség: pdftotext (poppler-utils).
"""

import argparse
import json
import re
import subprocess
import sys

# A hosszabb címkék előbb: a "KÖNYÖRGÉS" a többinek is része.
CIMKEK = [
    ("ÁLDOZÁS UTÁNI KÖNYÖRGÉS", "áldozás utáni könyörgés"),
    ("FELAJÁNLÓ KÖNYÖRGÉS", "felajánló könyörgés"),
    ("ÁLDOZÁSI ÉNEK", "áldozási ének"),
    ("KEZDŐÉNEK", "kezdőének"),
    ("KÖNYÖRGÉS", "könyörgés"),
    ("PREFÁCIÓ", "prefáció"),
    ("HITVALLÁS", "hitvallás"),
    ("DICSŐSÉG", "dicsőség"),
]
KOTELEZO = ["könyörgés", "felajánló könyörgés", "áldozás utáni könyörgés"]
ENEKEK = {"kezdőének", "áldozási ének"}


def _minta(cimke):
    """A címke regexe; a szóköz elmaradhat vagy több is lehet."""
    return r"\s*".join(re.escape(szo) for szo in cimke.split())


CIMKE_RE = re.compile(
    r"^(?P<nincs>Nincs\s+)?(?P<cimke>"
    + "|".join(_minta(c) for c, _ in CIMKEK)
    + r")(?![A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű])[.:]?\s*(?P<maradek>.*)$"
)
VAGY_RE = re.compile(r"^vagy\s*:\s*(.*)$", re.IGNORECASE)
REF_RE = re.compile(
    r"^\(?((?:Vö\.?\s*)?(?:[1-4]\s?)?[A-ZÁÉÍÓÖŐÚÜŰ][a-záéíóöőúüű]{1,7}\.?\s*"
    r"\d+[\d\s,.;:abc–-]*)\)?$"
)


PREFACIO_RE = re.compile(r"^(?=.{,90}$)[A-ZÁÉÍÓÖŐÚÜŰ].*prefáció.*\d\.?$")
HONAPOK = ("Január|Február|Március|Április|Május|Június|Július|Augusztus|"
           "Szeptember|Október|November|December")
DATUM_RE = re.compile(rf"^(?:{HONAPOK})\s+\d{{1,2}}\.?$", re.IGNORECASE)
CIMSZO_RE = re.compile(
    r"vasárnap|hétfő|kedd|szerda|csütörtök|péntek|szombat|\bmise|\bidő\b|köznap|"
    r"ünnep|vigília|nagyböjt|húsvét|pünkösd|karácsony|advent|szent|boldog|szűz",
    re.IGNORECASE)


def _cimsor(sor, elozo=None):
    """Címnek látszik-e a sor? `elozo`: az előtte álló sor (None: oldal eleje).

    >>> _cimsor("Advent I. vasárnapja"), _cimsor("December 24.")
    (True, True)
    >>> _cimsor("Kitalált mondat vége, szombat.")
    False
    """
    if DATUM_RE.match(sor) or _nagybetus(sor):
        return True
    if elozo is not None and not elozo.endswith((".", "!", "?", ")")):
        return False
    return bool(len(sor) <= 70 and sor[0].isupper()
                and not sor.endswith((".", ",", ";", ":", "!", "?"))
                and CIMSZO_RE.search(sor))


def _short_title(cimke):
    tomor = re.sub(r"\s+", "", cimke)
    return next(nev for c, nev in CIMKEK if c.replace(" ", "") == tomor)


def _tetel(nev, sorok):
    """Egy tétel; az énekek első sora lehet szentírási hivatkozás.

    >>> _tetel("kezdőének", ["Vö. Zsolt 1,2-3", "Próbasor."])
    {'short_title': 'kezdőének', 'ref': 'Vö. Zsolt 1,2-3', 'text': 'Próbasor.'}
    """
    tetel = {"short_title": nev}
    if nev in ENEKEK and sorok:
        talalat = REF_RE.match(sorok[0])
        if talalat:
            tetel["ref"] = talalat.group(1).strip()
            sorok = sorok[1:]
    tetel["text"] = "\n".join(sorok)
    return tetel


def _elofej(sorok):
    """(oldalszám, élőfej, többi sor) - "268 CÍM", "CÍM 267" vagy puszta szám."""
    if not sorok:
        return None, "", sorok
    for minta in (r"^(?P<o>\d{1,4})(?:\s+(?P<c>\D.*))?$", r"^(?P<c>\D.*?)\s+(?P<o>\d{1,4})$"):
        talalat = re.match(minta, sorok[0])
        if talalat and (
            (talalat["c"] or "") == (talalat["c"] or "").upper()
            or "PPEK" in talalat["c"]
        ):
            return talalat["o"], talalat["c"] or "", sorok[1:]
    if re.fullmatch(r"\d{1,4}", sorok[-1]):
        return sorok[-1], "", sorok[:-1]
    return None, "", sorok


def _fejresz(sorok):
    """(dátum, cím, alcím, rubrika) az első tétel előtti sorokból."""
    datum, cim, tobbi = "", [], []
    for sor in sorok:
        if tobbi or not _cimsor(sor):
            tobbi.append(sor)
        elif DATUM_RE.match(sor) and not datum:
            datum = sor
        else:
            cim.append(sor)
    alcim = ""
    if cim and tobbi and len(tobbi[0]) <= 60 and not tobbi[0].endswith((".", ",", ":")):
        alcim = tobbi.pop(0)
    return datum, " – ".join(cim), alcim, "\n".join(tobbi)


def _sorok(szoveg):
    """Egy oldal (oldalszám, élőfej, nem üres sorok) hármasa."""
    sorok = [re.sub(r"\s+", " ", s).strip() for s in szoveg.splitlines()]
    return _elofej([s for s in sorok if s])


def _tagolas(sorok):
    """(fejrész sorai, blokkok); egy blokk: [short_title, változatok sorai]."""
    fej, blokkok = [], []
    for sor in sorok:
        cimke = CIMKE_RE.match(sor)
        vagy = VAGY_RE.match(sor)
        if cimke:
            nev = _short_title(cimke["cimke"])
            if cimke["nincs"]:
                blokkok.append([nev, [[sor]]])
            else:
                blokkok.append([nev, [[cimke["maradek"]] if cimke["maradek"] else []]])
        elif not blokkok:
            fej.append(sor)
        elif PREFACIO_RE.match(sor):
            blokkok.append(["prefáció", [[sor]]])
        elif vagy:
            blokkok[-1][1].append([vagy.group(1)] if vagy.group(1) else [])
        else:
            blokkok[-1][1][-1].append(sor)
    return fej, blokkok


def _parts(blokkok):
    """A blokkokból a readings/*.json-szerű tétellista."""
    parts = []
    for nev, valtozatok in blokkok:
        tetelek = [_tetel(nev, v) for v in valtozatok]
        parts.append(tetelek if len(tetelek) > 1 else tetelek[0])
    return parts


def oldal_feldolgozasa(szoveg, pdf_page):
    """(bejegyzés, None) vagy (None, a kihagyás oka)."""
    page, elofej, sorok = _sorok(szoveg)
    fej, blokkok = _tagolas(sorok)
    nevek = [nev for nev, _ in blokkok if nev in KOTELEZO]
    if not nevek:
        return None, "nincs rajta mise"
    if nevek != KOTELEZO:
        return None, "nem pontosan egy teljes mise: " + ", ".join(nevek)

    ures = [n for n, v in blokkok if n in KOTELEZO and not any(v)]
    if ures:
        return None, "üres tétel: " + ", ".join(ures)
    datum, cim, alcim, rubrika = _fejresz(fej)
    return {
        "page": page, "pdf_page": pdf_page, "header": elofej, "date": datum,
        "title": cim,
        "subtitle": alcim, "rubric": rubrika, "parts": _parts(blokkok),
    }, None


def oldalak(pdf, tol=None, ig=None):
    """A PDF oldalainak szövege, (sorszám, szöveg) párokban."""
    parancs = ["pdftotext", "-layout", "-enc", "UTF-8"]
    if tol:
        parancs += ["-f", str(tol)]
    if ig:
        parancs += ["-l", str(ig)]
    ki = subprocess.run(parancs + [pdf, "-"], check=True, capture_output=True)
    lapok = ki.stdout.decode("utf-8").split("\f")
    return list(enumerate(lapok[:-1], start=tol or 1))


def _nagybetus(sor):
    return sor == sor.upper() and re.search(r"[A-ZÁÉÍÓÖŐÚÜŰ]{2}", sor)


def _lecsuszott_cim(csoport):
    """Levágja és visszaadja az utolsó tétel utáni címet (és ami utána jön).

    Hiányos mise után a következő mise címe még az előzőhöz került.
    """
    kezdet = None
    for i in range(len(csoport) - 1, -1, -1):
        sor = csoport[i][3]
        if CIMKE_RE.match(sor):
            break
        elozo = csoport[i - 1] if i and csoport[i - 1][0] == csoport[i][0] else None
        if _cimsor(sor, elozo[3] if elozo else None):
            kezdet = i
    if kezdet is None:
        return []
    cim = csoport[kezdet:]
    del csoport[kezdet:]
    return cim


def folyamatos_misek(lapok):
    """Az összes mise, oldalhatároktól függetlenül.

    Új mise kezdődik az áldozás utáni könyörgés utáni csupa nagybetűs sornál,
    minden kezdőéneknél, és ha könyörgés jön, de abból a misében már volt.
    """
    csoportok, volt = [[]], set()
    for pdf_page, szoveg in lapok:
        page, elofej, sorok = _sorok(szoveg)
        for sor in sorok:
            cimke = CIMKE_RE.match(sor)
            nev = _short_title(cimke["cimke"]) if cimke and not cimke["nincs"] else None
            vege = KOTELEZO[-1] in volt
            if (vege and not cimke and _nagybetus(sor)) or (
                (nev == "kezdőének" and volt)
                or (nev == "könyörgés" and (vege or nev in volt))
            ):
                csoportok.append(_lecsuszott_cim(csoportok[-1]) if cimke else [])
                volt = set()
            if nev:
                volt.add(nev)
            csoportok[-1].append((pdf_page, page, elofej, sor))

    misek = []
    for csoport in csoportok:
        fej, blokkok = _tagolas([elem[3] for elem in csoport])
        if not blokkok:
            continue
        datum, cim, alcim, rubrika = _fejresz(fej)
        nevek = {nev for nev, valtozatok in blokkok if any(valtozatok)}
        misek.append({
            "page": csoport[0][1],
            "pdf_pages": sorted({elem[0] for elem in csoport}),
            "header": csoport[0][2], "date": datum, "title": cim, "subtitle": alcim,
            "rubric": rubrika, "complete": nevek.issuperset(KOTELEZO),
            "parts": _parts(blokkok),
        })
    return misek


def nyers_oldalak(lapok):
    """Minden oldal nyers szövege."""
    ki = []
    for pdf_page, szoveg in lapok:
        page, elofej, _ = _sorok(szoveg)
        ki.append({"pdf_page": pdf_page, "page": page, "header": elofej, "raw": szoveg})
    return ki


def egyoldalas_misek(lapok):
    """Az egy oldal = egy mise oldalak; a kihagyottakat kiírja."""
    misek = []
    for sorszam, szoveg in lapok:
        mise, ok = oldal_feldolgozasa(szoveg, sorszam)
        if mise:
            misek.append(mise)
        elif ok != "nincs rajta mise":
            print(f"PDF {sorszam}: KIHAGYVA - {ok}")
    return misek


def main():
    """Parancssori belépési pont."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", maxsplit=1)[0])
    parser.add_argument("pdf")
    parser.add_argument("-o", "--output", default="misekonyv.json")
    parser.add_argument("--lista", action="store_true", help="csak jelentés, nem ír fájlt")
    parser.add_argument("--valtozat", default="egyoldalas",
                        choices=["egyoldalas", "folyamatos", "teljes"])
    parser.add_argument("--tol", type=int)
    parser.add_argument("--ig", type=int)
    args = parser.parse_args()

    lapok = oldalak(args.pdf, args.tol, args.ig)
    if args.valtozat == "egyoldalas":
        misek = eredmeny = egyoldalas_misek(lapok)
    else:
        misek = eredmeny = folyamatos_misek(lapok)
        if args.valtozat == "teljes":
            eredmeny = {"masses": misek, "pages": nyers_oldalak(lapok)}
    for mise in misek:
        gond = [m for m in ("page", "title") if not mise[m]]
        if not mise.get("complete", True):
            gond.append("teljes mise")
        hely = mise.get("pdf_page") or ", ".join(map(str, mise["pdf_pages"]))
        print(f"PDF {hely}: {mise['title']}" + (f"  [HIÁNYZIK: {', '.join(gond)}]" if gond else ""))
    print(f"{len(misek)} mise", file=sys.stderr)
    if not args.lista:
        with open(args.output, "w", encoding="utf-8") as fajl:
            json.dump(eredmeny, fajl, ensure_ascii=False, indent=4)
            fajl.write("\n")


if __name__ == "__main__":
    main()
