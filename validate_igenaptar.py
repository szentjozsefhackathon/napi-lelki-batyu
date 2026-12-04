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

Emellett (tisztán informatív lépés) beolvassa a generate.py
hibanaplóját (readings/errors.txt), csoportosítva kiírja konzolra, és ha
GitHub Actions-ben fut (GITHUB_STEP_SUMMARY env var), a job summary-ba
is beleírja markdown-ban - ez sosem befolyásolja a validálás eredményét.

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

import json
import os
import re
import sys
import argparse
from pathlib import Path
from typing import Dict, List, Tuple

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


def _group_error_log_entries(entries: List[Tuple[str, str]]) -> List[Tuple[str, List[str]]]:
    """
    (kontextus, üzenet) páronkénti lista csoportosítása pontosan egyező
    üzenet szerint, darabszám szerint csökkenő sorrendben.

    Returns:
        List[Tuple[str, List[str]]]: (üzenet, kontextusok listája) páronként
    """
    groups: Dict[str, List[str]] = {}
    for context, message in entries:
        groups.setdefault(message, []).append(context)

    return sorted(groups.items(), key=lambda kv: -len(kv[1]))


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
    print(f"\n7. Generálási figyelmeztetések ({error_log_path})")

    path = Path(error_log_path)
    entries = _parse_error_log(path) if path.exists() else []

    if not entries:
        print("   ✓ Nincs naplózott figyelmeztetés a legutóbbi generate.py-futásból")
        return

    grouped = _group_error_log_entries(entries)

    print(f"   {len(entries)} figyelmeztetés, {len(grouped)} egyedi üzenet:")
    for message, contexts in grouped:
        dates = ", ".join(c for c in contexts if c) or "(nincs dátum-kontextus)"
        print(f"   - {len(contexts)}x: {message}")
        print(f"        {dates}")

    summary_path = os.environ.get('GITHUB_STEP_SUMMARY')
    if not summary_path:
        return

    lines = [
        "## ⚠️ Generálási figyelmeztetések",
        "",
        f"A legutóbbi `generate.py`-futás **{len(entries)}** figyelmeztetést "
        f"naplózott ({len(grouped)} egyedi üzenet). Ez tisztán informatív - "
        "nem buktatja el a validálást.",
        "",
    ]
    for message, contexts in grouped:
        dates = ", ".join(c for c in contexts if c) or "nincs dátum-kontextus"
        lines.append(f"- **{len(contexts)}×** {message} ({dates})")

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

    # 7. Legutóbbi generate.py-futás figyelmeztetéseinek összefoglalása
    # (tisztán informatív, nem befolyásolja az error_count-ot)
    print_error_log_summary(errors_log_path)

    # 8. Összefoglalás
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
