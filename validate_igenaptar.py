#!/usr/bin/env python3
"""
validate_igenaptar.py - Az igenaptar.json és a generált fájlok validálása.

Ez a script ellenőrzi, hogy az igenaptar.json fájl:
1. Megvan-e (létezik-e az fájl)
2. Érvényes JSON-e (helyes szintaxis)
3. Megfelel-e az igenaptar-schema.json sémának
4. Minden benne szereplő naphoz megvan-e a napi_batyuk/{date}.json napi fájl
5. Minden érintett évhez megvan-e a static/{year}.json, {year}_simple.json,
   {year}_index.json
6. A readings/*.json-ban minden `sharedRef` hivatkozás feloldható-e a
   megosztott katalógusokban (T-5) - EZ BUKTATÓ, mert egy feloldhatatlan
   hivatkozás hiányzó liturgikus szöveget jelentene a kimenetben.

Emellett (három tisztán informatív lépés, egyik sem befolyásolja a
validálás eredményét):
- összegyűjti, van-e a generált adatban olyan short_title, amit a
  frontend egyik nézete (web/src/lib/parts.ts fehérlistái) sem jelenít
  meg - ilyenkor az a rész csendben eltűnik a kimenetből (lásd RR-23);
- beolvassa a generate.py hibanaplóját (readings/errors.txt),
  csoportosítva;
- csoportosítva kiírja, melyik miséből melyik miserész hiányzik
  (hianyzo_misereszek.py).
Mindegyik kiírásra kerül konzolra, és ha GitHub Actions-ben fut
(GITHUB_STEP_SUMMARY env var), a job summary-ba is markdown-ban. A
sharedRef-ellenőrzés (6.) az árva (senki által nem hivatkozott)
katalógus-tételeket is jelzi, de csak informatívan.

Ezt a CI (validate-pr.yml, static.yml) a generate.py helyett futtatja: a
static/ és napi_batyuk/ generált tartalma kézzel, lokálisan generált és
commitolt build-eredmény, a CI csak a szerkezetét (van-e elég fájl,
érvényes-e, nem üres-e) nézi - azt NEM, hogy naprakész-e a readings/
vagy a feldolgozó kód legutóbbi módosításaihoz képest.

Típushibák vagy sémavégrehajtási hibák esetén a script exit code 1-gyel kilép.

Használat:
    python validate_igenaptar.py
    python validate_igenaptar.py --schema custom-schema.json
    python validate_igenaptar.py --igenaptar custom-igenaptar.json

Opciók:
    --igenaptar FILE   : Az ellenőrizendő JSON fájl (alapértelmezés: static/igenaptar.json)
    --schema FILE      : A JSON schema fájl (alapértelmezés: igenaptar-schema.json)
    --napi-batyuk DIR  : A napi fájlok mappája (alapértelmezés: napi_batyuk)
    --errors-log FILE  : A generate.py hibanaplója (alapértelmezés: readings/errors.txt)
"""

import datetime as dt
import glob
import json
import os
import re
import sys
import argparse
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

import hianyzo_misereszek
from lib import error_handler
from lib.calendar_shifts import MAX_SHIFT
from lib.data_loader import MEGOSZTOTT_KATALOGUS_FAJLOK, loadSharedCatalogs
from lib.reading_processor import (
    COMMEMORATION_TYPE,
    MEMORIAL_TYPES,
    isCommemorationPeriod,
    KOZNAPI_EVKOZI_EGYETEMES_KONYORGES_CIMEK,
    KOZNAPI_EVKOZI_PREFACIO_CIMEK,
    KOZNAPI_NAGYBOJTI_EGYETEMES_KONYORGES_CIMEK,
    KOZNAPI_HUSVETI_EGYETEMES_KONYORGES_CIMEK,
)

try:
    import jsonschema
except ImportError:
    print("HIBA: A jsonschema modul nincs telepítve.")
    print("Telepítse: pip install jsonschema")
    sys.exit(1)

# "{timestamp} -- {üzenet}" formátum, ahogy az error_handler.error() írja
_LOG_LINE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+ -- (.*)$")
# Az üzenet elején opcionális "{dátum}: " kontextus-prefix (set_context miatt)
_CONTEXT_PREFIX_PATTERN = re.compile(r"^(\d{4}-\d{2}-\d{2}): (.*)$")

# A frontend nézetei ezeket a short_title-eket jelenítik meg - lásd
# web/src/lib/parts.ts (MISE_TETELEK, OLVASMANYOK_TETELEK,
# HIVEK_KONYORGESE_CIM) és web/src/components/InfoResz.astro ("info", a
# napi címlapon). Ha ez a lista és a TS-oldali fehérlisták szétcsúsznak,
# ezt a listát is frissíteni kell. Az
# "életrajz" NEM kell ide: azt a generátor (part_processor.remove_biography)
# már a generálás során kiveszi, sosem kerül a napi_batyuk/ kimenetbe.
RENDERELT_SHORT_TITLEK = {
    "kezdőének", "könyörgés", "felajánló könyörgés", "prefáció",
    "áldozási ének", "áldozás utáni könyörgés", "könyörgés a népért",
    "olvasmány", "zsoltár", "szentlecke", "evangélium előtti vers",
    "alleluja", "szekvencia", "passió", "evangélium",
    "első olvasmány", "második olvasmány", "harmadik olvasmány",
    "negyedik olvasmány", "ötödik olvasmány", "hatodik olvasmány",
    "hetedik olvasmány",
    "egyetemes könyörgések",
    "szertartás",
    "info",
}


def _reszek_bejarasa(parts):
    """Rekurzívan bejárja a parts (és a beágyazott lista-alternatívák)
    minden dict-elemét - lásd a hasonló mintát part_processor.py-ban."""
    for resz in parts or []:
        if isinstance(resz, list):
            yield from _reszek_bejarasa(resz)
        elif isinstance(resz, dict):
            yield resz
            if isinstance(resz.get("parts"), list):
                yield from _reszek_bejarasa(resz["parts"])


def collect_uncovered_short_titles(napi_batyuk_dir: str) -> List[Tuple[str, int, str]]:
    """
    A generált napi_batyuk/*.json fájlokban előforduló, a frontend egyik
    fehérlistája (RENDERELT_SHORT_TITLEK) által sem lefedett short_title-ek
    összegyűjtése. A null
    short_title is idetartozik ("(nincs short_title)" címkével).

    Args:
        napi_batyuk_dir (str): A napi {date}.json fájlok mappája

    Returns:
        List[Tuple[str, int, str]]: (short_title címke, előfordulások
            száma, egy példa "fájlnév | ünnep neve" formában), gyakoriság
            szerint csökkenő sorrendben.
    """
    szamlalo: Dict[str, int] = {}
    peldak: Dict[str, str] = {}

    for path in sorted(Path(napi_batyuk_dir).glob("*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                nap = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue
        for cel in nap.get("celebration", []):
            for kulcs in ("parts", "parts2"):
                for resz in _reszek_bejarasa(cel.get(kulcs)):
                    cim = resz.get("short_title")
                    if cim in RENDERELT_SHORT_TITLEK:
                        continue
                    cimke = cim if cim is not None else "(nincs short_title)"
                    szamlalo[cimke] = szamlalo.get(cimke, 0) + 1
                    if cimke not in peldak:
                        peldak[cimke] = f"{path.name} | {cel.get('name', '?')}"

    return sorted(
        ((cimke, n, peldak[cimke]) for cimke, n in szamlalo.items()),
        key=lambda t: -t[1],
    )


def check_sharedref_resolvability(readings_dir: str = "readings") -> Tuple[List[str], List[str]]:
    """
    Minden readings/*.json fájlban (a megosztott katalógus-fájlokat
    kivéve) megkeresi a `sharedRef`-es tételeket, és ellenőrzi, hogy
    mindegyik feloldható-e a hozzá tartozó katalógusban (lásd
    lib.data_loader.loadSharedCatalogs/resolveSharedRefs és a terv
    "Feloldhatósági validálás" döntését, T-5).

    EZ A LÉPÉS BUKTATÓ (nem informatív, mint a 7-8. lépés): egy
    feloldhatatlan hivatkozás a generált kimenetben HIÁNYZÓ liturgikus
    szöveget jelentene - ez önmagában hibának számít, nem csak
    figyelmeztetésnek.

    Args:
        readings_dir (str): A readings/ mappa elérési útja

    Returns:
        Tuple[List[str], List[str]]: `(hibak, arva_cimek)` -
            `hibak`: minden feloldhatatlan hivatkozás emberi olvasható
            leírása (üres lista, ha minden feloldható);
            `arva_cimek`: a katalógusokban szereplő, de SENKI által nem
            hivatkozott címek - tisztán informatív, nem hiba. A
            "Köznapokra évközi időre I./II. (<nap>)", "Köznapokra
            nagyböjtre I./II." és "Köznapokra húsvétra I./II./III."
            tételek (lásd
            reading_processor.KOZNAPI_EVKOZI_EGYETEMES_KONYORGES_CIMEK,
            reading_processor.KOZNAPI_NAGYBOJTI_EGYETEMES_KONYORGES_CIMEK
            és reading_processor.KOZNAPI_HUSVETI_EGYETEMES_KONYORGES_CIMEK)
            kivételek: azokra a generátor hivatkozik futás közben, nem a
            readings/ forrás, ezért nem számítanak árvának.
    """
    katalogusok = loadSharedCatalogs()
    hasznalt = {short_title: set() for short_title in katalogusok}
    katalogus_fajlnevek = set(MEGOSZTOTT_KATALOGUS_FAJLOK.values())

    # A "Köznapokra évközi időre I./II. (<nap>)", "Köznapokra nagyböjtre
    # I./II." és "Köznapokra húsvétra I./II./III." tételekre nem a
    # readings/ forrás hivatkozik sharedRef-fel, hanem a generátor
    # illeszti be futás közben
    # (reading_processor.addFerialOrdinaryTimeUniversalPrayers/
    # addLentenFerialUniversalPrayers/addEasterFerialUniversalPrayers) -
    # ezért itt előre "használtnak" jelöljük, különben hamisan árvának
    # jelezné őket a lenti fájl-bejárás.
    if "egyetemes könyörgések" in hasznalt:
        hasznalt["egyetemes könyörgések"].update(KOZNAPI_EVKOZI_EGYETEMES_KONYORGES_CIMEK)
        hasznalt["egyetemes könyörgések"].update(KOZNAPI_NAGYBOJTI_EGYETEMES_KONYORGES_CIMEK)
        hasznalt["egyetemes könyörgések"].update(KOZNAPI_HUSVETI_EGYETEMES_KONYORGES_CIMEK)
    if "prefáció" in hasznalt:   # évközi köznapokon (reading_processor.addWeekdayMass)
        hasznalt["prefáció"].update(KOZNAPI_EVKOZI_PREFACIO_CIMEK)

    hibak: List[str] = []

    def bejar(obj, fajl):
        if isinstance(obj, dict):
            if "sharedRef" in obj:
                short_title = obj.get("short_title")
                katalogus = katalogusok.get(short_title)
                if katalogus is None:
                    hibak.append(
                        f"{fajl}: ismeretlen short_title ('{short_title}') "
                        f"egy sharedRef mellett ('{obj.get('sharedRef')}')"
                    )
                elif obj["sharedRef"] not in katalogus:
                    hibak.append(
                        f"{fajl}: feloldhatatlan sharedRef "
                        f"'{obj['sharedRef']}' (short_title: '{short_title}')"
                    )
                else:
                    hasznalt[short_title].add(obj["sharedRef"])
            else:
                for v in obj.values():
                    bejar(v, fajl)
        elif isinstance(obj, list):
            for v in obj:
                bejar(v, fajl)

    for fn in sorted(glob.glob(f"{readings_dir}/*.json")):
        if Path(fn).name in katalogus_fajlnevek:
            continue
        with open(fn, encoding="utf8") as f:
            adat = json.load(f)
        bejar(adat, fn)

    arva_cimek = [
        f"{short_title}: '{cim}'"
        for short_title, katalogus in katalogusok.items()
        for cim in katalogus
        if cim not in hasznalt.get(short_title, set())
    ]

    return hibak, arva_cimek


def check_propria_references(readings_dir: str = "readings") -> Tuple[List[str], List[str]]:
    """
    A bejegyzések `propria` hivatkozásai (közös misék, readings/kozos.json).

    Returns:
        Tuple[List[str], List[str]]: `(hibak, masolatok)` -
            `hibak`: nem létező kulcsra mutató vagy nem lista hivatkozás (BUKTATÓ,
            mert a szent miséje hiányos maradna);
            `masolatok`: a szentnél szó szerint a hivatkozott közös szövege áll
            (informatív: elég a hivatkozás, a tétel törölhető).
    """
    def szoveg(v):
        return " ".join(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", v.get("text") or "").lower()))

    def valtozatok(bej):
        for p in bej.get("parts", []):
            yield from p if isinstance(p, list) else [p]

    kulcsok: Dict[str, List[Dict[str, Any]]] = {}
    for nev in ("olvasmanyok", "szentek", "custom", "kozos"):
        with open(f"{readings_dir}/{nev}.json", encoding="utf8") as f:
            for kulcs, ertek in json.load(f).items():
                kulcsok.setdefault(kulcs, []).extend(ertek if isinstance(ertek, list) else [ertek])

    hibak, masolatok = [], []
    for kulcs, bejegyzesek in kulcsok.items():
        for bej in bejegyzesek:
            hivatkozasok = bej.get("propria", [])
            if not isinstance(hivatkozasok, list):
                hibak.append(f"{kulcs} ({bej.get('name')}): a propria nem lista")
                continue
            kozos = set()
            for h in hivatkozasok:
                if h not in kulcsok:
                    hibak.append(f"{kulcs} ({bej.get('name')}): feloldhatatlan propria hivatkozás '{h}'")
                for mise in kulcsok.get(h, []):
                    kozos |= {(v.get("short_title"), szoveg(v)) for v in valtozatok(mise) if v.get("text")}
            masolatok += [f"{kulcs} ({bej.get('name')}): {v['short_title']}"
                          for v in valtozatok(bej) if (v.get("short_title"), szoveg(v)) in kozos]
    return hibak, masolatok


def print_sharedref_resolvability_check(readings_dir: str = "readings") -> bool:
    """
    A check_sharedref_resolvability() eredményének kiírása konzolra (és
    GITHUB_STEP_SUMMARY esetén markdownba is, az árva címek listája
    csak oda, informatívan). Visszaadja, hogy a lépés SIKERES volt-e
    (nincs feloldhatatlan hivatkozás) - ez, a 7-8. lépéssel ellentétben,
    befolyásolja a validálás végeredményét.
    """
    print(f"\n7. sharedRef-hivatkozások feloldhatósága")

    hibak, arva_cimek = check_sharedref_resolvability(readings_dir)

    # Az ismétlődő hibák (ugyanaz a hivatkozás sok napon) összevonva, ×N-nel.
    csoportos = Counter(hibak)
    if hibak:
        print(f"   ✗ HIBA: {len(hibak)} feloldhatatlan sharedRef hivatkozás "
              f"({len(csoportos)} különböző):")
        for h, db in csoportos.items():
            print(f"      {h}" + (f" ×{db}" if db > 1 else ""))
    else:
        print("   ✓ Minden sharedRef hivatkozás feloldható")

    if arva_cimek:
        print(f"   ⚠ {len(arva_cimek)} katalógus-tételre senki nem hivatkozik (árva szöveg, informatív):")
        for cim in arva_cimek:
            print(f"      {cim}")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path and (hibak or arva_cimek):
        lines = ["## sharedRef-hivatkozások feloldhatósága", ""]
        if hibak:
            lines.append(f"**✗ {len(hibak)}** feloldhatatlan hivatkozás (ez hibának számít):")
            lines.extend(f"- {h}" + (f" ×{db}" if db > 1 else "") for h, db in csoportos.items())
            lines.append("")
        if arva_cimek:
            lines.append(
                f"**{len(arva_cimek)}** katalógus-tételre senki nem hivatkozik "
                "(informatív, nem hiba):"
            )
            lines.extend(f"- {cim}" for cim in arva_cimek)
        try:
            with open(summary_path, "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except (IOError, OSError) as e:
            print(f"   ⚠ Nem sikerült írni a GITHUB_STEP_SUMMARY fájlba: {e}")

    return not hibak


def print_short_title_coverage_summary(napi_batyuk_dir: str) -> None:
    """
    A short_title-fedettség (lásd collect_uncovered_short_titles)
    kiírása - konzolra mindig, és ha a GITHUB_STEP_SUMMARY környezeti
    változó be van állítva (GitHub Actions), markdown formában abba a
    fájlba is.

    Ez tisztán informatív lépés: sosem állítja a validálás
    eredményét/exit code-ját, csak láthatóvá teszi, ha a readings/
    forrásban olyan short_title jelenik meg (pl. elgépelés, vagy a
    cause mező helyett a short_title-be írt zárójeles megjegyzés),
    aminek a frontend egyik nézete sem adott kezelést - ilyenkor az a
    rész csendben eltűnik a megjelenítésből.

    Args:
        napi_batyuk_dir (str): A napi {date}.json fájlok mappája
    """
    print(f"\n8. short_title-fedettség ellenőrzése (web/src/lib/parts.ts fehérlistái)")

    talalatok = collect_uncovered_short_titles(napi_batyuk_dir)

    if not talalatok:
        print("   ✓ Minden generált short_title megjelenik valamelyik nézeten")
        return

    print(f"   ⚠ {len(talalatok)} olyan short_title, amit egyik nézet fehérlistája sem fed le:")
    for cimke, n, pelda in talalatok:
        print(f"      {n:4d}x  {cimke!r}  (pl. {pelda})")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return

    lines = [
        "## ⚠️ short_title-fedettség",
        "",
        f"**{len(talalatok)}** olyan `short_title` van a generált adatban, amit "
        "egyik nézet (`web/src/lib/parts.ts` fehérlistái) sem jelenít meg. Ez "
        "tisztán informatív - nem buktatja el a validálást.",
        "",
    ]
    for cimke, n, pelda in talalatok:
        lines.append(f"- **{n}×** `{cimke}` (pl. {pelda})")

    try:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except (IOError, OSError) as e:
        print(f"   ⚠ Nem sikerült írni a GITHUB_STEP_SUMMARY fájlba: {e}")


def _parse_error_log(path: Path) -> List[Tuple[str, str]]:
    """
    A generate.py által írt hibanapló (readings/errors.txt) beolvasása és
    sorokra bontása (kontextus, üzenet) páronként.

    A timestamp és az opcionális dátum-kontextus prefix levágásra kerül a
    sorból, hogy a csoportosítás a tiszta hibaszövegen történhessen.
    """
    entries: List[Tuple[str, str]] = []

    try:
        with open(path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except (IOError, OSError):
        return entries

    for line in lines:
        line = line.rstrip('\n')
        if not line:
            continue

        match = _LOG_LINE_PATTERN.match(line)
        message = match.group(1) if match else line

        context_match = _CONTEXT_PREFIX_PATTERN.match(message)
        if context_match:
            entries.append((context_match.group(1), context_match.group(2)))
        else:
            entries.append(('', message))

    return entries


def print_error_log_summary(error_log_path: str) -> None:
    """
    A readings/errors.txt (ha létezik és nem üres) csoportosított
    összefoglalójának kiírása - konzolra mindig, és ha a
    GITHUB_STEP_SUMMARY környezeti változó be van állítva (GitHub
    Actions), markdown formában abba a fájlba is.

    Ez tisztán informatív lépés: sosem állítja a validálás
    eredményét/exit code-ját, csak láthatóvá teszi a legutóbbi
    generate.py-futás figyelmeztetéseit.

    Args:
        error_log_path (str): A readings/errors.txt elérési útja
    """
    print(f"\n9. Generálási figyelmeztetések ({error_log_path})")

    path = Path(error_log_path)
    entries = _parse_error_log(path) if path.exists() else []

    if not entries:
        print("   ✓ Nincs naplózott figyelmeztetés a legutóbbi generate.py-futásból")
        return

    grouped = error_handler.summarize_errors(entries)

    print(f"   {len(entries)} figyelmeztetés, {len(grouped)} kategória:")
    for label, items in grouped:
        lines, has_detail = error_handler.format_error_group(items)
        print(f"   - {len(items)}x: {label}")
        if has_detail:
            for line in lines:
                print(f"        {line}")
        else:
            print(f"        {'; '.join(lines)}")

    summary_path = os.environ.get('GITHUB_STEP_SUMMARY')
    if not summary_path:
        return

    lines = [
        "## ⚠️ Generálási figyelmeztetések",
        "",
        f"A legutóbbi `generate.py`-futás **{len(entries)}** figyelmeztetést "
        f"naplózott ({len(grouped)} kategória). Ez tisztán informatív - "
        "nem buktatja el a validálást.",
        "",
    ]
    for label, items in grouped:
        item_lines, has_detail = error_handler.format_error_group(items)
        if has_detail:
            lines.append(f"- **{len(items)}×** {label}:")
            for line in item_lines:
                lines.append(f"  - {line}")
        else:
            lines.append(f"- **{len(items)}×** {label}: {'; '.join(item_lines)}")

    try:
        with open(summary_path, 'a', encoding='utf-8') as f:
            f.write("\n".join(lines) + "\n")
    except (IOError, OSError) as e:
        print(f"   ⚠ Nem sikerült írni a GITHUB_STEP_SUMMARY fájlba: {e}")


def _check_json_file(path: Path) -> Tuple[bool, str]:
    """
    Egy JSON fájl meglétének, nem-üres és érvényes JSON voltának ellenőrzése.

    Returns:
        Tuple[bool, str]: (ok, reason) - ok=True, ha minden rendben;
        reason='missing' ha nincs meg, 'invalid' ha hibás vagy üres JSON,
        '' ha ok.
    """
    if not path.exists():
        return False, 'missing'
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError:
        return False, 'invalid'
    if not data:
        return False, 'invalid'
    return True, ''


def validate_igenaptar(igenaptar_path: str, schema_path: str, napi_batyuk_dir: str, errors_log_path: str) -> bool:
    """
    Az igenaptar.json fájl teljes validálása.

    Elvégzi a következő ellenőrzéseket:
    1. A fájl léte
    2. Érvényes JSON-e
    3. Megfelel-e az adott JSON schema-nak

    Args:
        igenaptar_path (str): Az igenaptar.json fájl elérési útja
        schema_path (str): Az igenaptar-schema.json fájl elérési útja
        napi_batyuk_dir (str): A napi {date}.json fájlok mappája
        errors_log_path (str): A generate.py hibanaplója (csak informatív,
            nem befolyásolja a visszatérési értéket)

    Returns:
        bool: True, ha a validálás sikeres, False egyébként
    """
    print("=" * 60)
    print("NAPI LELKI BATYU - IGENAPTAR VALIDÁCIÓ")
    print("=" * 60 + "\n")
    
    # 1. Fájllétezés ellenőrzése
    print(f"1. Fájllétezés ellenőrzése: {igenaptar_path}")
    
    if not Path(igenaptar_path).exists():
        print(f"   ✗ HIBA: A fájl nem található: {igenaptar_path}")
        return False
    
    print(f"   ✓ A fájl létezik")
    
    # 2. JSON szintaxis ellenőrzése
    print(f"\n2. JSON szintaxis ellenőrzése")
    
    try:
        with open(igenaptar_path, 'r', encoding='utf-8') as f:
            igenaptar_data = json.load(f)
        print(f"   ✓ Érvényes JSON (cellan {len(igenaptar_data)} nap)")
    except json.JSONDecodeError as e:
        print(f"   ✗ HIBA: Hibás JSON szintaxis")
        print(f"      Hiba: {e}")
        print(f"      Sor: {e.lineno}, Oszlop: {e.colno}")
        return False
    except Exception as e:
        print(f"   ✗ HIBA: Fájl olvasási hiba")
        print(f"      {e}")
        return False
    
    # 3. Schema fájl betöltése
    print(f"\n3. Schema betöltése: {schema_path}")
    
    if not Path(schema_path).exists():
        print(f"   ✗ HIBA: A schema fájl nem található: {schema_path}")
        return False
    
    try:
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema_data = json.load(f)
        print(f"   ✓ Schema sikeresen betöltve")
    except json.JSONDecodeError as e:
        print(f"   ✗ HIBA: A schema JSON szintaxisa hibás")
        print(f"      {e}")
        return False
    except Exception as e:
        print(f"   ✗ HIBA: Schema fájl olvasási hiba")
        print(f"      {e}")
        return False
    
    # 4. Schema validálása
    print(f"\n4. Schema szerinti validálás")
    
    try:
        jsonschema.validate(instance=igenaptar_data, schema=schema_data)
        print(f"   ✓ A JSON megfelel a sémának")
    except jsonschema.ValidationError as e:
        print(f"   ✗ HIBA: Sémavégrehajtási hiba")
        print(f"      Üzenet: {e.message}")
        print(f"      Elérési út: {list(e.path)}")
        print(f"      Hiba típusa: {e.validator}")
        return False
    except jsonschema.SchemaError as e:
        print(f"   ✗ HIBA: A schema maga hibás")
        print(f"      {e}")
        return False
    except Exception as e:
        print(f"   ✗ HIBA: Ismeretlen validálási hiba")
        print(f"      {e}")
        return False
    
    # 5. Alapvető tartalom-ellenőrzések
    print(f"\n5. Tartalom-ellenőrzések")
    
    error_count = 0
    warning_count = 0
    
    # Napok ellenőrzése
    day_count = len(igenaptar_data)
    print(f"   - Napok száma: {day_count}")
    
    if day_count == 0:
        print(f"   ✗ HIBA: Nincsenek napok az igenaptárban")
        error_count += 1
    elif day_count < 300:
        print(f"   ✗ HIBA: Túl kevés nap ({day_count}, minimum 300 elvárt)")
        error_count += 1
    else:
        print(f"   ✓ Napok száma elfogadható")
    
    # Ünnepek ellenőrzése
    total_celebrations = 0
    days_without_celebrations = 0
    
    for date_str, day_data in igenaptar_data.items():
        if 'celebration' not in day_data:
            days_without_celebrations += 1
        else:
            total_celebrations += len(day_data['celebration'])
    
    print(f"   - Összes ünnep: {total_celebrations}")
    print(f"   - Napi átlag: {total_celebrations / day_count:.1f} ünnep/nap")
    
    if days_without_celebrations > 0:
        print(f"   ✗ HIBA: {days_without_celebrations} nap ünnep nélkül")
        error_count += 1
    else:
        print(f"   ✓ Minden nap ünneppel")
    
    # Olvasmányok ellenőrzése
    celebrations_with_readings = 0
    celebrations_without_readings = 0
    
    for date_str, day_data in igenaptar_data.items():
        for celebration in day_data.get('celebration', []):
            if 'parts' in celebration and celebration['parts']:
                celebrations_with_readings += 1
            else:
                celebrations_without_readings += 1
    
    print(f"   - Olvasmányokkal rendelkező ünnepek: {celebrations_with_readings}")
    print(f"   - Olvasmányok nélküli ünnepek: {celebrations_without_readings}")
    
    if celebrations_without_readings > 0:
        print(f"   ⚠ FIGYELMEZTETÉS: {celebrations_without_readings} ünnepnek nincs olvasmánya")
        warning_count += 1

    # 6. Generált fájlok teljesség-ellenőrzése: minden naphoz megvan-e a
    # napi fájl, és minden érintett évhez megvan-e a {year}.json / _simple / _index
    print(f"\n6. Generált fájlok teljesség-ellenőrzése")

    year_files_dir = Path(igenaptar_path).parent
    napi_batyuk_path = Path(napi_batyuk_dir)

    missing_daily = []
    invalid_daily = []
    years_seen = set()

    for date_str in igenaptar_data:
        years_seen.add(date_str[:4])
        ok, reason = _check_json_file(napi_batyuk_path / f"{date_str}.json")
        if reason == 'missing':
            missing_daily.append(date_str)
        elif reason == 'invalid':
            invalid_daily.append(date_str)

    if missing_daily:
        print(f"   ✗ HIBA: {len(missing_daily)} napi fájl hiányzik a {napi_batyuk_dir}/ mappából (pl. {missing_daily[0]}.json)")
        error_count += 1
    else:
        print(f"   ✓ Minden naphoz megvan a napi fájl a {napi_batyuk_dir}/ mappában ({len(igenaptar_data)} db)")

    if invalid_daily:
        print(f"   ✗ HIBA: {len(invalid_daily)} napi fájl üres vagy hibás JSON (pl. {invalid_daily[0]}.json)")
        error_count += 1

    missing_year_files = []
    invalid_year_files = []

    for year in sorted(years_seen):
        for suffix in ["", "_simple", "_index"]:
            year_path = year_files_dir / f"{year}{suffix}.json"
            ok, reason = _check_json_file(year_path)
            if reason == 'missing':
                missing_year_files.append(year_path.name)
            elif reason == 'invalid':
                invalid_year_files.append(year_path.name)

    if missing_year_files:
        print(f"   ✗ HIBA: hiányzó évi összesítő fájl(ok): {', '.join(missing_year_files)}")
        error_count += 1
    else:
        print(f"   ✓ Minden érintett évhez megvan a {{year}}.json / _simple / _index")

    if invalid_year_files:
        print(f"   ✗ HIBA: üres vagy hibás JSON évi összesítő fájl(ok)ban: {', '.join(invalid_year_files)}")
        error_count += 1

    # 6b. Helyi ünneplések szabályai (RR-8) - BUKTATÓ: a frontend az első
    # ünneplést általánosnak tekinti, és az info részre támaszkodik
    print(f"\n6b. Helyi ünneplések szabályai (RR-8)")
    local_problems = find_local_celebration_problems(igenaptar_data)
    local_count = sum(
        1 for day in igenaptar_data.values()
        for cel in day.get('celebration', []) if cel.get('local')
    )
    if local_problems:
        print(f"   ✗ HIBA: {len(local_problems)} szabálysértés (pl. {local_problems[0]})")
        error_count += 1
    else:
        print(f"   ✓ A {local_count} helyi ünneplés mindegyike megfelel a szabályoknak")

    # 6c. Áthelyezési jelzések (T-22): a célnap és a célnapi ünneplés léte
    print(f"\n6c. Elmaradó és áthelyezett ünneplések (T-11, T-22)")
    shift_problems = find_shift_problems(igenaptar_data)
    if shift_problems:
        print(f"   ✗ HIBA: {len(shift_problems)} hibás bejegyzés (pl. {shift_problems[0]})")
        error_count += 1
    else:
        print(f"   ✓ Az áthelyezések mind a célnapra mutatnak")

    # 6d. Megemlékezések (T-10): nagyböjtben, dec. 17-24-én és karácsony
    # nyolcadában nem marad emléknap-típus, máshol nincs megemlékezés
    print(f"\n6d. Megemlékezések (T-10)")
    commemoration_problems = find_commemoration_problems(igenaptar_data)
    if commemoration_problems:
        print(f"   ✗ HIBA: {len(commemoration_problems)} hibás megemlékezés (pl. {commemoration_problems[0]})")
        error_count += 1
    else:
        print(f"   ✓ A megemlékezések mind a megfelelő időszakban vannak, saját olvasmány nélkül")

    # 7. sharedRef-hivatkozások feloldhatósága (T-5) - EZ BUKTATÓ, nem
    # csak informatív: egy feloldhatatlan hivatkozás hiányzó liturgikus
    # szöveget jelentene a kimenetben.
    if not print_sharedref_resolvability_check():
        error_count += 1

    # 7b. A közös misékre mutató `propria` hivatkozások - BUKTATÓ
    print(f"\n7b. propria hivatkozások (közös misék)")
    propria_hibak, propria_masolatok = check_propria_references()
    if propria_hibak:
        print(f"   ✗ HIBA: {len(propria_hibak)} hibás hivatkozás:")
        for h in propria_hibak:
            print(f"      {h}")
        error_count += 1
    else:
        print("   ✓ Minden propria hivatkozás feloldható")
    if propria_masolatok:
        print(f"   ⚠ {len(propria_masolatok)} tétel a hivatkozott közös mise másolata (törölhető, informatív):")
        for m in propria_masolatok:
            print(f"      {m}")

    # 8. short_title-fedettség ellenőrzése (tisztán informatív, nem
    # befolyásolja az error_count-ot)
    print_short_title_coverage_summary(napi_batyuk_dir)

    # 9. Legutóbbi generate.py-futás figyelmeztetéseinek összefoglalása
    # (tisztán informatív, nem befolyásolja az error_count-ot)
    print_error_log_summary(errors_log_path)

    # 10. Hiányzó miserészek (tisztán informatív, nem befolyásolja az
    # error_count-ot; önállóan is futtatható: hianyzo_misereszek.py)
    print(f"\n10. Hiányzó miserészek")
    hianyzo_misereszek.kiir(napi_batyuk_dir)

    # 11. Összefoglalás
    print(f"\n" + "=" * 60)
    
    if error_count > 0:
        print(f"EREDMÉNY: SIKERTELEN ✗")
        print(f"Hibák: {error_count}, Figyelmeztetések: {warning_count}")
        print("=" * 60)
        return False
    else:
        print(f"EREDMÉNY: SIKERES ✓")
        if warning_count > 0:
            print(f"Figyelmeztetések: {warning_count}")
        print("=" * 60)
        return True


LOCAL_SCOPES = ("terület", "templom", "közösség")


def find_local_celebration_problems(igenaptar_data: Dict[str, Any]) -> List[str]:
    """
    A helyi ünneplések (RR-8) szabályai minden napra:
    - az első ünneplés általános (a `local` mezője null);
    - helyi ünneplés után nem jön általános;
    - a helyinél a `scope` a három érték egyike, a `who` nem üres, és a
      `parts[0]` "info" rész.

    Returns:
        List[str]: "dátum: leírás" alakú problémák (üres, ha minden rendben)

    >>> ok = {"2026-01-01": {"celebration": [{"local": None}, {"local": {"scope": "terület", "who": ["X"]}, "parts": [{"short_title": "info"}]}]}}
    >>> find_local_celebration_problems(ok)
    []
    >>> rossz = {"2026-01-01": {"celebration": [{"local": {"scope": "x", "who": []}, "parts": []}, {"local": None}]}}
    >>> len(find_local_celebration_problems(rossz))
    5
    """
    problems: List[str] = []
    for date_str, day in igenaptar_data.items():
        seen_local = False
        for i, cel in enumerate(day.get("celebration", [])):
            local = cel.get("local")
            if i == 0 and local is not None:
                problems.append(f"{date_str}: az első ünneplés nem lehet helyi")
            if local is None:
                if seen_local:
                    problems.append(f"{date_str}: általános ünneplés a helyi után ({cel.get('name')})")
                continue
            seen_local = True
            if local.get("scope") not in LOCAL_SCOPES:
                problems.append(f"{date_str}: ismeretlen local.scope ({local.get('scope')!r})")
            if not local.get("who"):
                problems.append(f"{date_str}: üres local.who ({cel.get('name')})")
            parts = cel.get("parts") or []
            if not parts or not isinstance(parts[0], dict) or parts[0].get("short_title") != "info":
                problems.append(f"{date_str}: a helyi ünneplés parts[0]-ja nem info ({cel.get('name')})")
    return problems


def find_shift_problems(igenaptar_data: Dict[str, Any]) -> List[str]:
    """
    Az elmaradó és áthelyezett ünneplések (`date.celebrationShifts`, T-11/T-22). Egy
    „áthelyezve” bejegyzés a törzsnapon áll, és:
    - a `movedTo` a törzsnaptól 1–MAX_SHIFT nappal később van;
    - a célnapon van ilyen nevű ünneplés.
    Az „elmarad” bejegyzésnek nincs `movedTo`-ja.

    Returns:
        List[str]: "dátum: leírás" alakú problémák (üres, ha minden rendben)

    >>> def sh(**k): return dict({"type": "áthelyezve", "name": "Gy", "movedTo": "2027-04-05"}, **k)
    >>> ok = {"2027-03-25": {"date": {"celebrationShifts": [sh()]}, "celebration": []},
    ...       "2027-04-05": {"date": {"celebrationShifts": []}, "celebration": [{"name": "Gy"}]}}
    >>> find_shift_problems(ok)
    []
    >>> nincs = {"2027-03-25": {"date": {"celebrationShifts": [sh()]}, "celebration": []},
    ...          "2027-04-05": {"date": {"celebrationShifts": []}, "celebration": [{"name": "Más"}]}}
    >>> len(find_shift_problems(nincs))
    1
    >>> messze = {"2027-03-25": {"date": {"celebrationShifts": [sh(movedTo="2027-10-01")]}, "celebration": []},
    ...           "2027-10-01": {"date": {"celebrationShifts": []}, "celebration": [{"name": "Gy"}]}}
    >>> len(find_shift_problems(messze))
    1
    >>> len(find_shift_problems({"2027-03-25": {"date": {"celebrationShifts": [
    ...     {"type": "elmarad", "name": "X", "movedTo": "2027-03-26"}]}, "celebration": []}}))
    1
    """
    problems: List[str] = []
    for date_str, day in igenaptar_data.items():
        for shift in day.get("date", {}).get("celebrationShifts", []):
            target = shift.get("movedTo")
            if shift.get("type") == "elmarad":
                if target is not None:
                    problems.append(f"{date_str}: az elmaradó ünneplésnek nem lehet célnapja ({shift.get('name')})")
                continue
            if target is None:
                problems.append(f"{date_str}: az áthelyezett ünneplésnek nincs célnapja ({shift.get('name')})")
                continue
            delta = (dt.date.fromisoformat(target) - dt.date.fromisoformat(date_str)).days
            if not 1 <= delta <= MAX_SHIFT:
                problems.append(f"{date_str}: a célnap nem a törzsnap utáni 1–{MAX_SHIFT}. napon ({target})")
            target_day = igenaptar_data.get(target)
            if target_day is None or not any(c.get("name") == shift["name"] for c in target_day.get("celebration", [])):
                problems.append(f"{date_str}: a célnapon ({target}) nincs ilyen ünneplés ({shift['name']})")
    return problems


def find_commemoration_problems(igenaptar_data: Dict[str, Any]) -> List[str]:
    """
    A megemlékezések szabályai (T-10):
    - nagyböjtben, dec. 17-24-én és karácsony nyolcadában nincs "emléknap" vagy
      "tetszés szerinti emléknap" típusú ünneplés (megemlékezésül van helyette);
    - "megemlékezésül" csak ezekben az időszakokban van;
    - a megemlékezésnek nincs saját (`parts2`) olvasmánya.

    Returns:
        List[str]: "dátum: leírás" alakú problémák (üres, ha minden rendben)

    >>> def nap(season, *types, extra=None):
    ...     cels = [{"name": "X", "celebrationType": t, "seasonText": season} for t in types]
    ...     if extra: cels[0].update(extra)
    ...     return {"celebration": cels}
    >>> find_commemoration_problems({"2027-03-04": nap("nagyböjti idő", "köznap", COMMEMORATION_TYPE)})
    []
    >>> len(find_commemoration_problems({"2027-03-04": nap("nagyböjti idő", "emléknap")}))
    1
    >>> len(find_commemoration_problems({"2027-08-14": nap("évközi idő", COMMEMORATION_TYPE)}))
    1
    >>> len(find_commemoration_problems({"2027-03-04": nap("nagyböjti idő", COMMEMORATION_TYPE, extra={"parts2": []})}))
    1
    """
    problems: List[str] = []
    for date_str, day in igenaptar_data.items():
        for cel in day.get("celebration", []):
            in_period = isCommemorationPeriod(date_str, cel.get("seasonText"))
            kind = cel.get("celebrationType")
            if in_period and kind in MEMORIAL_TYPES:
                problems.append(f"{date_str}: emléknap maradt megemlékezés helyett ({cel.get('name')})")
            if kind == COMMEMORATION_TYPE and not in_period:
                problems.append(f"{date_str}: megemlékezés a megengedett időszakon kívül ({cel.get('name')})")
            if kind == COMMEMORATION_TYPE and "parts2" in cel:
                problems.append(f"{date_str}: a megemlékezésnek nem lehet saját olvasmánya ({cel.get('name')})")
    return problems


def main():
    """
    Főprogram: parancssori argumentumok feldolgozása és validálás indítása.
    """
    parser = argparse.ArgumentParser(
        description='Az igenaptar.json fájl validálása'
    )
    parser.add_argument(
        '--igenaptar',
        default='static/igenaptar.json',
        help='Az igenaptar.json fájl elérési útja (alapértelmezés: static/igenaptar.json)'
    )
    parser.add_argument(
        '--schema',
        default='igenaptar-schema.json',
        help='Az igenaptar-schema.json fájl elérési útja (alapértelmezés: igenaptar-schema.json)'
    )
    parser.add_argument(
        '--napi-batyuk',
        default='napi_batyuk',
        dest='napi_batyuk',
        help='A napi {date}.json fájlok mappája (alapértelmezés: napi_batyuk)'
    )
    parser.add_argument(
        '--errors-log',
        default='readings/errors.txt',
        dest='errors_log',
        help='A generate.py hibanaplója, csak informatív összefoglalóhoz (alapértelmezés: readings/errors.txt)'
    )

    args = parser.parse_args()

    # Validálás futtatása
    success = validate_igenaptar(args.igenaptar, args.schema, args.napi_batyuk, args.errors_log)
    
    # Exit code beállítása
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
