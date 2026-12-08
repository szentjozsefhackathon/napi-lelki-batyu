"""
data_loader - Adatok betöltése különféle forrásokból.

Ez a modul az alkalmazás adatforrásainak betöltésért felelős:
- Zsolozsma naptárának biztosítása (kézzel letöltött XML konvertálása JSON-ra)
- readings/ mappában tárolt JSON fájlok betöltése
- Az év-kódok (A, B, C) hozzáadása a readings adatokhoz
- Több forrásból azonos kulcs esetén az adatok összeolvasztása

A breviar.sk Cloudflare JS-challenge mögött van, HTTP klienssel (requests,
curl) nem tölthető le automatikusan. Ezért a letöltés kézi: a felhasználó
böngészőből menti el a nyers XML-t, ezt konvertálja ez a modul JSON-ra.

Tipikus használat:

    from lib import data_loader

    data_loader.ensureBreviarDataReady({2025, 2026, 2027})
    breviar = data_loader.loadBreviarData(2024)
    readings = data_loader.loadKatolikusData()
"""

import json
import os
import sys
from typing import Any, Dict, Iterable, List, Optional

import xmltodict
import Levenshtein

from .file_handler import writeDataFormattedJSONfile, isFileOldOrMissing
from .error_handler import error, exit_with_error
from .data_transformer import EXTRA_LOCAL_SOLEMNITIES


def breviarUrl(year: int) -> str:
    """
    A zsolozsma-naptár XML URL-je egy adott évre.

    Paraméterek a cgi-bin hívásban:
      qt=pxml - XML formátum
      d=* - minden dátum
      m=* - minden hónapot
      r={year} - az adott év
      j=hu - magyar nyelv
    """
    return f"https://breviar.sk/cgi-bin/l.cgi?qt=pxml&d=*&m=*&r={year}&j=hu"


def breviarRawXmlFilename(year: int) -> str:
    """A kézzel letöltött, még nyers XML célfájlneve egy adott évre."""
    return f"breviarRaw_{year}.xml"


def breviarJsonFilename(year: int) -> str:
    """A konvertált breviar-cache JSON célfájlneve egy adott évre."""
    return f"breviarData_{year}.json"


def convertBreviarXml(year: int) -> None:
    """
    Kézzel letöltött zsolozsma XML lokális konvertálása JSON cache-re.

    A felhasználó böngészőből menti le a nyers XML-t (lásd
    breviarRawXmlFilename), ezt a függvény alakítja át JSON-ra
    (breviarJsonFilename) - nincs hozzá hálózati hívás, csak lokális
    fájlművelet és XML feldolgozás.

    Args:
        year (int): Az év, amelyhez a nyers XML-t konvertáljuk

    Raises:
        SystemExit: Ha a nyers XML fájl nem olvasható vagy nem érvényes XML
    """
    xml_filename = breviarRawXmlFilename(year)
    json_filename = breviarJsonFilename(year)

    print(f"Converting {xml_filename}...", end='')
    sys.stdout.flush()

    try:
        with open(xml_filename, 'rb') as f:
            raw_xml = f.read()
    except IOError as e:
        exit_with_error(f"Nem sikerült megnyitni: {xml_filename} - {e}")

    try:
        breviar_data = xmltodict.parse(raw_xml)
    except Exception as e:
        exit_with_error(f"Hibás XML a {xml_filename} fájlban: {e}")

    print(" OK")

    writeDataFormattedJSONfile(breviar_data, json_filename, sort_keys=True)


def ensureBreviarDataReady(years: Iterable[int], ignore_xml_age: bool = False) -> None:
    """
    Biztosítja, hogy minden szükséges évhez friss breviar-cache (JSON) legyen,
    MIELŐTT bármilyen feldolgozás elindulna.

    A "szükséges évek" nem csak a kért évek: a loadLocalSolemnities a
    vasárnapra eső helyi főünnepek pótlásához minden feldolgozott évhez a
    szomszédos (±1) évet is betölti. Mivel a kért évek mindig összefüggő
    tartományt alkotnak, elég a [min(years)-1, max(years)+1] tartományt
    nézni (a tartomány belsejében a szomszédok már eleve benne vannak).

    Évente lefutó, kézi munkafolyamathoz illő 1 napos frissességi határ:
    ha egy év cache-je hiányzik vagy ennél régebbi, és nincs hozzá friss,
    kézzel mentett nyers XML sem (amit itt helyben konvertálnánk), akkor a
    program nem próbál HTTP-vel letölteni (az biztosan elhasalna a
    breviar.sk Cloudflare-védelme miatt) - helyette összegyűjti az összes
    hiányzó évet, legenerálja a breviar_letoltes.html segédfájlt, és leáll.

    Args:
        years (Iterable[int]): a generate.py által kért évek (összefüggő
            tartomány)
        ignore_xml_age (bool): ha igaz, egy meglévő breviarRaw_YYYY.xml-t
            akkor is elfogad (és abból konvertál), ha 1 napnál régebbi -
            csak a MEGLÉTÉT nézi, nem a korát. A generate.py
            --allow-stale-breviar-raw kapcsolója adja át, kézi, tudatos
            futtatáshoz ("tudom, hogy a nyers XML régi, mégis ezzel
            fussunk").
    """
    years = set(years)
    full_range = range(min(years) - 1, max(years) + 2)

    missing_years: List[int] = []

    for year in full_range:
        json_filename = breviarJsonFilename(year)

        if not isFileOldOrMissing(json_filename, max_age_seconds=86400):
            continue

        xml_filename = breviarRawXmlFilename(year)
        xml_usable = os.path.exists(xml_filename) and (
            ignore_xml_age or not isFileOldOrMissing(xml_filename, max_age_seconds=86400)
        )

        if xml_usable:
            convertBreviarXml(year)
            continue

        missing_years.append(year)

    if not missing_years:
        return

    _writeBreviarDownloadHelperHtml(missing_years)

    lines = [
        "Hiányzó vagy elavult zsolozsma-adat.",
        "A breviar.sk Cloudflare-védelme miatt ezt a program nem tudja",
        "automatikusan letölteni. Nyisd meg böngészőben a repo gyökerében",
        "most legenerált breviar_letoltes.html fájlt, és szerezd meg a",
        "hiányzó éveket (Letöltés gomb, vagy ha az nem megy, a linkre",
        "kattintva Ctrl+S-sel mentsd el a megadott névvel). Utána futtasd",
        "újra ezt a scriptet.",
        "",
        "Hiányzó évek:",
    ]
    for year in missing_years:
        lines.append(f"  {year}: {breviarUrl(year)}")
        lines.append(f"    -> mentsd ide: {breviarRawXmlFilename(year)}")

    exit_with_error("\n".join(lines))


def _writeBreviarDownloadHelperHtml(missing_years: List[int]) -> None:
    """
    Segédfájl generálása a hiányzó évek kézi letöltéséhez.

    A fájl a repo gyökerébe kerül (nem a batyuk/ alá, így sosem megy a
    GitHub Pages deploy-ba), és sima, verziókövetett fájl - nincs
    gitignore-olva.
    """
    rows = []
    for year in missing_years:
        url = breviarUrl(year)
        filename = breviarRawXmlFilename(year)
        rows.append(f"""
    <section class="year">
      <h2>{year}</h2>
      <p>URL: <a href="{url}" target="_blank" rel="noopener">{url}</a></p>
      <p>Mentendő néven: <code>{filename}</code></p>
      <button type="button" onclick="downloadYear('{url}', '{filename}', this)">Letöltés</button>
      <span class="status"></span>
    </section>""")

    html = f"""<!doctype html>
<html lang="hu">
<head>
<meta charset="utf-8">
<title>Breviar adat letöltés</title>
<style>
  body {{ font-family: sans-serif; max-width: 640px; margin: 2rem auto; line-height: 1.5; }}
  section.year {{ border: 1px solid #ccc; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; }}
  code {{ background: #f0f0f0; padding: 0.1rem 0.3rem; border-radius: 4px; }}
  .status {{ margin-left: 0.5rem; font-weight: bold; }}
</style>
</head>
<body>
<h1>Hiányzó breviar-adatok letöltése</h1>
<p>
  Évenként kattints a <strong>Letöltés</strong> gombra. Ha automatikusan
  lementi a fájlt a jelzett néven, kész is vagy azzal az évvel. Ha nem
  (pl. a böngésző blokkolja a cross-origin letöltést), kattints a linkre,
  és <strong>Ctrl+S</strong>-sel mentsd el pontosan a fent megadott névvel,
  a projekt gyökerébe.
</p>
{''.join(rows)}
<script>
async function downloadYear(url, filename, btn) {{
  const status = btn.nextElementSibling;
  status.textContent = '';
  try {{
    const response = await fetch(url);
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const blob = await response.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    status.textContent = 'Lementve: ' + filename;
  }} catch (e) {{
    status.textContent = 'Nem sikerült automatikusan (' + e.message + ') - kattints a linkre, és mentsd Ctrl+S-sel.';
  }}
}}
</script>
</body>
</html>
"""

    with open("breviar_letoltes.html", "w", encoding="utf8") as f:
        f.write(html)

    print("Elkészült: breviar_letoltes.html - nyisd meg böngészőben a hiányzó évek letöltéséhez.")


def loadBreviarData(year: int) -> Dict[str, Any]:
    """
    Zsolozsma naptárának betöltése a helyi JSON fájlból.
    
    Ez a függvény egy korábban letöltött és JSON-ba konvertált
    zsolozsma naptárat tölt be a memóriába Python dict objektumként.
    
    Args:
        year (int): Az év, amire az adatokat be szeretnénk tölteni
    
    Returns:
        Dict[str, Any]: A zsolozsma naptár adatai Python dict-ben
    
    Raises:
        FileNotFoundError: Ha a breviarData_yyyy.json fájl nem létezik
        json.JSONDecodeError: Ha a fájl nem érvényes JSON
    
    Examples:
        >>> data = loadBreviarData(2024)
        Loading breviarData_2024.json... OK
        >>> 'LHData' in data
        True
    """
    filename = f"breviarData_{year}.json"
    
    print(f"Loading {filename}...", end='')
    sys.stdout.flush()
    
    try:
        with open(filename, encoding='utf8') as f:
            data = json.load(f)
        print(" OK")
        return data
    except FileNotFoundError:
        exit_with_error(f"A fájl nem található: {filename}")
    except json.JSONDecodeError as e:
        exit_with_error(f"Hibás JSON a {filename} fájlban: {e}")


def loadLocalSolemnities(year: int) -> Dict[str, Dict[str, Any]]:
    """
    Vasárnapra eső helyi főünnepek összegyűjtése a szomszédos évekből.

    A breviar a vasárnapra eső helyi (egyházmegyei, székesegyházi) főünnepeket
    kihagyja, pl. Szent Mór (10-25) a Pécsi Egyházmegyében főünnep, de ha
    vasárnapra esik, nyoma sincs. A szomszédos években ugyanez a dátum nem
    vasárnap, így onnan kigyűjthetők azok az ünnepek, amelyek helyi
    megjegyzésében (LiturgicalCelebrationTypeLocal) szerepel a "főünnep".
    Az EXTRA_LOCAL_SOLEMNITIES-ben felsorolt ünnepek is ide kerülnek.

    A szomszédos (year-1, year+1) évek breviar-cache-ét az
    ensureBreviarDataReady már előzetesen, a feldolgozás legelején
    biztosította - itt már csak betöltjük.

    Args:
        year (int): Az év, amelyhez a helyi főünnepeket keressük

    Returns:
        Dict[str, Dict[str, Any]]: "hh-nn" -> ünnepnév -> breviar celebration
    """
    local_solemnities = {}

    for other_year in [year - 1, year + 1]:
        other_data = loadBreviarData(other_year)

        for calendar_day in other_data['LHData']['CalendarDay']:
            month_day = calendar_day['DateMonth'].zfill(2) + "-" + calendar_day['DateDay'].zfill(2)
            celebrations = (
                calendar_day['Celebration']
                if isinstance(calendar_day['Celebration'], list)
                else [calendar_day['Celebration']]
            )

            for celebration in celebrations:
                name = str(celebration['LiturgicalCelebrationName'])

                extra_type_local = EXTRA_LOCAL_SOLEMNITIES.get(month_day, {}).get(name)
                if extra_type_local:
                    celebration = celebration.copy()
                    celebration['LiturgicalCelebrationTypeLocal'] = extra_type_local

                type_local = celebration['LiturgicalCelebrationTypeLocal']
                if isinstance(type_local, dict):
                    type_local = type_local.get('#text')

                # Csak a helyi főünnepek kellenek, az általános főünnepeket a breviar nem hagyja ki
                if (not type_local or 'főünnep' not in type_local or
                        celebration['LiturgicalCelebrationType']['#text'] == 'főünnep'):
                    continue

                local_solemnities.setdefault(month_day, {}).setdefault(name, celebration)

    return local_solemnities


def loadKatolikusData() -> Dict[str, Any]:
    """
    Katolikus liturgiás adatok betöltése a readings/ mappából.
    
    Ez a függvény betölti az összes JSON fájlt a readings/ mappából,
    majd azokat feldolgozza:
    
    1. vasA, vasB, vasC fájlokhoz hozzáadja a év-betűt (A/B/C)
       az 'igenaptarId' mezőben
    2. Ha ugyanaz a kulcs több forrásból is jól van, azokat
       listába összefésüli
    3. A commentaries.json-t is betölti
    
    Returns:
        Dict[str, Any]: Egy nagy szótár, amiben az összes readings adat
    
    Raises:
        FileNotFoundError: Ha valamelyik readings/*.json fájl hiányzik
        json.JSONDecodeError: Ha valamelyik fájl hibás JSON
    
    Examples:
        >>> readings = loadKatolikusData()
        Loading katolikusData from jsons: .vasA..vasB..vasC..olvasmanyok..szentek..custom. OK
        >>> 'vasA01' in readings or 'A01' in readings
        True
    """
    print("Loading katolikusData from jsons: ", end='')
    sys.stdout.flush()
    
    katolikus_data = {}
    
    # A fájlok, amiket be kell tölteni
    sources = ["vasA", "vasB", "vasC", "olvasmanyok", "szentek", "custom"]
    
    for name in sources:
        # Státusz jelzés a konzolra
        print("." + name + ".", end='')
        sys.stdout.flush()
        
        # JSON fájl betöltése
        try:
            with open(f'readings/{name}.json', 'r', encoding="utf8") as file:
                data = json.load(file)
        except FileNotFoundError:
            exit_with_error(f"Hiányzik a readings/{name}.json fájl")
        except json.JSONDecodeError as e:
            exit_with_error(f"Hibás JSON a readings/{name}.json-ben: {e}")
        
        # vasA, vasB, vasC speciális kezelése: év-betű hozzáadása
        if name in ["vasA", "vasB", "vasC"]:
            year_letter = name[3]  # "vasA" -> "A", "vasB" -> "B", "vasC" -> "C"
            transformed_data = {}
            
            for key, value in data.items():
                # Új kulcs az év-betűvel: "01" -> "A01"
                year_letter_key = year_letter + key
                transformed_data[year_letter_key] = value
                
                # Az 'igenaptarId' mezőt is frissítjük
                transformed_data[year_letter_key]['igenaptarId'] = year_letter_key
            
            data = transformed_data
        
        # Az adatok egyesítése a nagy szótárba
        # Több forrásból ugyanaz a kulcs? Akkor lista lesz belőle
        for key, data_value in data.items():
            if key in katolikus_data:
                # Már létezik ez a kulcs
                existing = katolikus_data[key]
                
                # Ha mindkettő dict, listára konvertálás
                if isinstance(existing, dict) and isinstance(data_value, dict):
                    katolikus_data[key] = [existing, data_value]
                # Ha az egyik már lista
                elif isinstance(existing, dict) and isinstance(data_value, list):
                    # Az eredeti dict hozzáadása a listához
                    data_value.append(existing)
                    katolikus_data[key] = data_value
                elif isinstance(existing, list) and isinstance(data_value, dict):
                    # Lista + új dict
                    existing.append(data_value)
                    katolikus_data[key] = existing
                elif isinstance(existing, list) and isinstance(data_value, list):
                    # Két lista egyesítése
                    katolikus_data[key] = existing + data_value
            else:
                # Új kulcs, egyszerű hozzáadás
                katolikus_data[key] = data[key]
    
    # Commentaries betöltése (különálló kezelés)
    try:
        with open('readings/commentaries.json', 'r', encoding="utf8") as file:
            commentaries_data = json.load(file)
        katolikus_data['commentaries'] = commentaries_data
    except FileNotFoundError:
        exit_with_error("Hiányzik a readings/commentaries.json fájl")
    except json.JSONDecodeError as e:
        exit_with_error(f"Hibás JSON a readings/commentaries.json-ben: {e}")
    
    print(" OK")
    return katolikus_data
