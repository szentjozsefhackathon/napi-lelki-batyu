#!/usr/bin/env python3
"""
hianyzo_misereszek.py - Melyik generált miséből melyik miserész hiányzik.

    python hianyzo_misereszek.py          # összesítés, csoportonként pár példával
    python hianyzo_misereszek.py --mind   # minden érintett mise felsorolva

Tisztán informatív: sosem hibával lép ki. A validate_igenaptar.py is meghívja,
így a GitHub Actionben is lefut: ott a job summary-ba a teljes lista kerül, és
egy figyelmeztetés (annotáció) is megjelenik.

Mi számít hiánynak:
- A napi_batyuk/ minden ünneplése egy mise; a több évben is előforduló azonos
  nevű mise egynek számít. Ha bármelyik évben hiányos, hiányos.
- Emléknapon a mise a köznapi (parts) és a saját (parts2) részekből együtt áll
  össze, de könyörgésnek csak a szent saját könyörgése számít (megemlékezésnél is).
- Vasárnap és főünnepen két olvasmány kell az evangélium előtt.
- "könyörgés a népért" csak nagyböjt vasárnapjain kötelező.
- Nagypénteken és nagyszombaton nincs mise; a húsvéti vigíliának nincs kezdőéneke,
  a krizmaszentelési misének nincs egyetemes könyörgése (Misekönyv).
"""
import argparse
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from lib.reading_processor import COMMEMORATION_TYPE, MEMORIAL_TYPES

OLVASMANYOK = {"olvasmány", "szentlecke", "első olvasmány", "második olvasmány", "harmadik olvasmány",
               "negyedik olvasmány", "ötödik olvasmány", "hatodik olvasmány", "hetedik olvasmány"}
# Miserész -> az elfogadott short_title-ök, a mise rendje szerint
RESZEK = {
    "kezdőének": {"kezdőének"},
    "könyörgés": {"könyörgés"},
    "olvasmány": OLVASMANYOK,
    "zsoltár": {"zsoltár"},
    "második olvasmány": OLVASMANYOK,
    "alleluja / evangélium előtti vers": {"alleluja", "evangélium előtti vers"},
    "evangélium": {"evangélium", "passió"},
    "egyetemes könyörgések": {"egyetemes könyörgések"},
    "felajánló könyörgés": {"felajánló könyörgés"},
    "prefáció": {"prefáció"},
    "áldozási ének": {"áldozási ének"},
    "áldozás utáni könyörgés": {"áldozás utáni könyörgés"},
    "könyörgés a népért": {"könyörgés a népért"},
}
NINCS_MISE = ("Nagypéntek", "Nagyszombat")
SEMMI = ("semmi sincs meg",)
CSOPORTOK = ("vasárnap", "főünnep", "ünnep", "köznap", "emléknap", "tetszés szerinti emléknap",
             COMMEMORATION_TYPE, "helyi: terület", "helyi: templom", "helyi: közösség")
PELDAK_SZAMA = 6

Hianyok = Dict[str, Dict[Tuple[str, ...], Set[str]]]


def _valtozatok(resz: Any) -> List[Dict[str, Any]]:
    return resz if isinstance(resz, list) else [resz]


def _van_tartalma(resz: Any) -> bool:
    """Csak hivatkozás vagy cím nem elég: valamelyik változatnak legyen szövege."""
    return any(v.get("text") or v.get("verses") or v.get("prayers") for v in _valtozatok(resz))


def _darab(parts: Any, cimek: Set[str]) -> int:
    return sum(
        1 for resz in parts or []
        if _van_tartalma(resz) and any(v.get("short_title") in cimek for v in _valtozatok(resz))
    )


def hianyzo_reszek(cel: Dict[str, Any]) -> Tuple[str, ...]:
    """
    Egy ünneplés miséjéből hiányzó részek, a mise rendje szerint.

    >>> def r(*cimek): return [{"short_title": c, "text": "x"} for c in cimek]
    >>> alap = r("kezdőének", "olvasmány", "zsoltár", "alleluja", "evangélium", "egyetemes könyörgések",
    ...          "felajánló könyörgés", "prefáció", "áldozási ének", "áldozás utáni könyörgés", "könyörgés")
    >>> koznap = {"name": "X", "celebrationType": "köznap", "dayofWeek": 1, "parts": alap}
    >>> hianyzo_reszek(koznap)
    ()
    >>> hianyzo_reszek({**koznap, "dayofWeek": 0})
    ('második olvasmány',)
    >>> hianyzo_reszek({**koznap, "celebrationType": "emléknap", "parts2": r("olvasmány")})
    ('könyörgés',)
    >>> hianyzo_reszek({**koznap, "celebrationType": "emléknap", "parts2": r("könyörgés")})
    ()
    >>> hianyzo_reszek({**koznap, "parts": alap[1:] + [{"short_title": "kezdőének", "ref": "Zsolt 1"}]})
    ('kezdőének',)
    >>> hianyzo_reszek({**koznap, "parts": r("info")})
    ('semmi sincs meg',)
    """
    tipus = cel.get("celebrationType")
    vasarnap = cel.get("dayofWeek") == 0
    parts, sajat = cel.get("parts") or [], cel.get("parts2") or []
    mind = parts + sajat

    kellenek = set(RESZEK)
    if not (vasarnap or tipus == "főünnep"):
        kellenek.discard("második olvasmány")
    if not (vasarnap and cel.get("seasonText") == "nagyböjti idő"):
        kellenek.discard("könyörgés a népért")
    if "Húsvéti vigília" in cel.get("name", ""):
        kellenek.discard("kezdőének")
    if "krizmaszentelési" in cel.get("name", "").lower():
        kellenek.discard("egyetemes könyörgések")

    hianyzik = []
    for resz, cimek in RESZEK.items():
        if resz not in kellenek:
            continue
        if resz == "könyörgés" and tipus in MEMORIAL_TYPES:
            megvan = _darab(sajat, cimek) > 0
        elif resz == "könyörgés" and tipus == COMMEMORATION_TYPE:
            megvan = any((v.get("propria") or "").startswith("Megemlékezésül") for p in parts for v in _valtozatok(p))
        elif resz == "második olvasmány":
            megvan = max(_darab(parts, cimek), _darab(sajat, cimek)) >= 2
        else:
            megvan = _darab(mind, cimek) > 0
        if not megvan:
            hianyzik.append(resz)
    return SEMMI if len(hianyzik) == len(kellenek) else tuple(hianyzik)


def csoport(cel: Dict[str, Any]) -> str:
    if cel.get("local"):
        return f"helyi: {cel['local']['scope']}"
    if cel.get("dayofWeek") == 0:
        return "vasárnap"
    tipus = cel.get("celebrationType") or "?"
    return "köznap" if tipus == "saját szöveg" else tipus   # nagycsütörtök


def osszegyujt(mappa: str) -> Tuple[Hianyok, Counter]:
    """(csoport -> hiányzó részek -> misék, csoport -> misék száma) a napi fájlokból."""
    evenkent: Dict[Tuple[str, str], Set[str]] = defaultdict(set)
    for path in sorted(Path(mappa).glob("*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                nap = json.load(f)
        except json.JSONDecodeError:
            continue   # ezt a validate_igenaptar.py jelzi hibaként
        for cel in nap.get("celebration", []):
            nev = re.sub(r"\s+", " ", cel.get("name", "?")).strip()
            if nev in NINCS_MISE:
                continue
            if cel.get("local"):
                nev += f" ({', '.join(cel['local'].get('who') or [])})"
            evenkent[(csoport(cel), nev)].update(hianyzo_reszek(cel))

    hianyok: Hianyok = defaultdict(lambda: defaultdict(set))
    osszes: Counter = Counter()
    for (cs, nev), reszek in evenkent.items():
        osszes[cs] += 1
        if reszek:
            kulcs = SEMMI if SEMMI[0] in reszek else tuple(r for r in RESZEK if r in reszek)
            hianyok[cs][kulcs].add(nev)
    return hianyok, osszes


def _tartomanyok(szamok: Set[int]) -> str:
    """
    >>> _tartomanyok({2, 3, 4, 7, 9, 10})
    '2–4., 7., 9–10.'
    """
    ki: List[List[int]] = []
    for n in sorted(szamok):
        if ki and n == ki[-1][1] + 1:
            ki[-1][1] = n
        else:
            ki.append([n, n])
    return ", ".join(f"{a}." if a == b else f"{a}–{b}." for a, b in ki)


def nevek_osszevonva(nevek: Set[str]) -> List[str]:
    """
    A hetek szerint számozott köznapok és vasárnapok összevonva, a többi változatlanul.

    >>> nevek_osszevonva({"évközi idő 2. hét, hétfő", "évközi idő 2. hét, kedd", "évközi idő 3. hét, kedd", "X",
    ...                   "évközi 11. vasárnap", "évközi 12. vasárnap"})
    ['X', 'évközi 11–12. vasárnap', 'évközi idő 2–3. hét (3 nap)']
    """
    hetek: Dict[Tuple[str, str], List[int]] = defaultdict(list)
    ki = []
    for nev in nevek:
        m = re.match(r"^(.+?) (\d+)\. (hét|vasárnap)(, \S+)?$", nev)
        if m:
            hetek[m.group(1), m.group(3)].append(int(m.group(2)))
        else:
            ki.append(nev)
    for (idoszak, mi), h in hetek.items():
        ki.append(f"{idoszak} {_tartomanyok(set(h))} {mi}" + (f" ({len(h)} nap)" if mi == "hét" else ""))
    return sorted(ki)


def _sorrendben(hianyok: Hianyok, osszes: Counter):
    for cs in sorted(osszes, key=lambda c: (CSOPORTOK.index(c) if c in CSOPORTOK else 99, c)):
        keszletek = sorted(hianyok.get(cs, {}).items(), key=lambda t: (-len(t[1]), t[0]))
        yield cs, osszes[cs], keszletek


def _reszenkent(hianyok: Hianyok) -> List[Tuple[str, int]]:
    """Miserészenként hány miséből hiányzik (az üres misék külön sorban)."""
    db: Counter = Counter()
    for keszletek in hianyok.values():
        for reszek, nevek in keszletek.items():
            for resz in reszek:
                db[resz] += len(nevek)
    return db.most_common()


def kiir(mappa: str = "napi_batyuk", mind: bool = False) -> None:
    """A hiányok kiírása konzolra, GitHub Actionben a job summary-ba és annotációként is."""
    hianyok, osszes = osszegyujt(mappa)
    ossz = sum(osszes.values())
    hianyos = sum(len(n) for k in hianyok.values() for n in k.values())
    fejlec = f"{ossz} különböző miséből {ossz - hianyos} teljes, {hianyos} hiányos"
    print(f"   {'⚠' if hianyos else '✓'} {fejlec}")
    if not hianyos:
        return

    print("\n   Miserészenként (hány miséből hiányzik):")
    for resz, n in _reszenkent(hianyok):
        print(f"      {n:4d}  {resz}")

    md = ["## Hiányzó miserészek", "", f"**{fejlec}.** Informatív, nem buktatja el a validálást.", "",
          "| Miserész | Hány miséből hiányzik |", "|---|--:|"]
    md += [f"| {resz} | {n} |" for resz, n in _reszenkent(hianyok)]

    for cs, n, keszletek in _sorrendben(hianyok, osszes):
        rossz = sum(len(nevek) for _, nevek in keszletek)
        print(f"\n   {cs.upper()}: {n - rossz}/{n} teljes")
        md += ["", f"### {cs[0].upper()}{cs[1:]}: {n - rossz}/{n} teljes"]
        for reszek, nevek in keszletek:
            cim = ", ".join(reszek)
            sorok = nevek_osszevonva(nevek)
            print(f"      {len(nevek)}× {cim}")
            lathato = sorok if mind else sorok[:PELDAK_SZAMA]
            for sor in lathato:
                print(f"           {sor}")
            if len(sorok) > len(lathato):
                print(f"           … és még {len(sorok) - len(lathato)} (--mind mutatja)")
            md += ["", f"<details><summary><b>{len(nevek)}×</b> {cim}</summary>", "",
                   *(f"- {sor}" for sor in sorok), "", "</details>"]

    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning title=Hiányzó miserészek::{fejlec}. Részletek a job summary-ban.")
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("\n".join(md) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="A generált misékből hiányzó miserészek")
    parser.add_argument("--napi-batyuk", default="napi_batyuk", help="A napi fájlok mappája")
    parser.add_argument("--mind", action="store_true", help="Minden érintett mise felsorolása")
    args = parser.parse_args()
    print("Hiányzó miserészek")
    kiir(args.napi_batyuk, args.mind)


if __name__ == "__main__":
    main()
