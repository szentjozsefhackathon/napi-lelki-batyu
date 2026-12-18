"""
part_processor - Olvasmányrészek feldolgozása.

Ez a modul az egyes olvasmány- és zsoltárrészek feldolgozásáért
felelős. A HTML formátumú szövegeket "part" objektumokká alakítja,
amelyek tartalmazzák a címet, referenciát, teasert és magát a szöveget.

Tipikus használat:

    from lib.part_processor import partFromReading, partFromPsalm
    
    part = partFromReading(html_reading_text)
    psalm = partFromPsalm(html_psalm_text)
"""

import re
from typing import Dict, Optional, Any, List

from .error_handler import error


def partFromReading(text: str, reading_id: str = "") -> Dict[str, Optional[str]]:
    """
    HTML olvasmány szövegét feldolgozza és part objektummá konvertálja.
    
    Ez a függvény egy zsolozsma-ből származó olvasmányt (evangélium, szentlecke, etc.)
    feldolgozza, kinyeri a lényeges részeket és egy strukturált objektummá alakítja.
    
    A feldolgozás During során:
    - Felismeri a teaser-t (szögletes zárójelben lévő szöveg)
    - Kinyeri a szöveg típusát (evangélium, szentlecke, olvasmány, passió)
    - Eltávolítja az HTML tageket (pl. <br>, <i>)
    - Elkülöníti a szöveg végén lévő záró formulát ("Ezek az evangélium igéi." stb.)
    
    Args:
        text (str): A feldolgozandó HTML formátumú olvasmány szöveg
        reading_id (str): Az olvasmány azonosítója (hibakezeléshez).
                         Alapértelmezés: "" (nincs ID)
    
    Returns:
        Dict[str, Optional[str]]: Part objektum a következő mezőkkel:
            - short_title (str): "evangélium", "olvasmány", "szentlecke", "passió", vagy None
            - ref (Optional[str]): Az olvasmány bibliográfiai referenciája
            - teaser (Optional[str]): Az olvasmány elején lévő bevezető szöveg
            - title (str): Az olvasmány címe
            - text (str): Az olvasmány fő szövege
            - ending (Optional[str]): A záró formula ("Ezek az evangélium igéi." stb.)
    
    Examples:
        >>> text = "EVANGÉLIUM\\nMáté 5:1-12\\n<i>Ekkor Jézus...</i>\\nEzek az evangélium igéi."
        >>> part = partFromReading(text)
        >>> part['short_title']
        'evangélium'
        >>> part['ending']
        'Ezek az evangélium igéi.'
    """
    # Speciális esetek (ezek kézzel kezelendők)
    if reading_id == "08-06":
        error("YYY Urunk színeváltozása 08-06-ra van berakva hibásan. Ez kézzel kezelendő.")
        return {
            "short_title": None,
            "ref": None,
            "teaser": None,
            "title": None,
            "text": text,
            "ending": None
        }
    
    if reading_id == "11-02":
        error("YYY Halottak napján 11-02-re az evangélium mindenféle és bármi. Ez kézzel kezelendő.")
        return {
            "short_title": None,
            "ref": None,
            "teaser": None,
            "title": None,
            "text": text,
            "ending": None
        }
    
    # Ha túl rövid a szöveg és nem látszik információ, raw szöveget adunk vissza
    if len(text) < 300:
        return {
            "short_title": None,
            "ref": None,
            "teaser": None,
            "title": None,
            "text": text,
            "ending": None
        }
    
    # 1. Hosszabb/rövidebb forma kezelése
    first_line = text.split('\n', 1)[0]
    
    if first_line == "<i>Hosszabb forma:</i>":
        text = text.split('\n', 2)[2]
    elif first_line == "<i>Hosszabb forma:</i><br>":
        text = text.split('\n', 1)[1]
    
    # Az "Vagy:" többféle lehetőséget jelent
    if first_line == "<i>Vagy:</i><br>" or first_line == "<i>vagy</i><br>":
        error("!!! Itt többféle lehetőség van, ezért fontos lenne majd kézzel megcsinálni: " + reading_id)
        text = text.split('\n', 1)[1]
    
    # 2. Cím kinyerése (első sor után)
    title = text.split('\n', 1)[0]
    
    # 3. Típus megállapítása a cím alapján
    title_upper = title.upper()
    if title_upper.startswith("SZENTLECKE"):
        short_title = "szentlecke"
    elif title_upper.startswith("OLVASMÁNY"):
        short_title = "olvasmány"
    elif "EVANGÉLIUM" in title_upper:
        short_title = "evangélium"
    elif title.startswith("A MI URUNK JÉZUS KRISZTUS KÍNSZENVEDÉSE"):
        short_title = "passió"
    else:
        error("!!! Ez vajon mi lehet? " + title)
        short_title = None
    
    # 4. Teaser kinyerése (szögletes zárójelben vagy dőlt szöveg)
    teaser = None
    delete_lines = 1
    
    lines = text.split('\n')
    if len(lines) > 2:
        potential_teaser = lines[2]
        
        if potential_teaser.startswith('<i>'):
            # Dőlt szöveg a teaser
            if re.match(r'(.*)</i>(<br>|)$', potential_teaser):
                teaser = potential_teaser
                delete_lines = 2
            elif len(lines) > 3 and re.match(r'(.*)</i>(<br>|)$', lines[3]):
                teaser = lines[2] + '\n' + lines[3]
                delete_lines = 3
            elif len(lines) > 4 and re.match(r'(.*)</i>(<br>|)$', lines[4]):
                teaser = lines[2] + '\n' + lines[3] + '\n' + lines[4]
                delete_lines = 4
            
            # Dőlt tagek eltávolítása
            if teaser:
                pattern = r'^<i>(.*)</i>(<br>|)$'
                teaser = re.sub(pattern, r'\1', teaser.strip())
        else:
            delete_lines = 1
    
    # 5. Szöveg feldolgozása (teaser eltávolítása után)
    lines = text.split('\n', delete_lines + 1)
    if len(lines) > delete_lines:
        text = lines[delete_lines]
    
    # 6. Passió speciális kezelése (nincs ending)
    if short_title == "passió":
        ending = None
    else:
        # Utolsó sor = záró formula
        if '\n' in text:
            ending = text[text.rfind('\n') + 1:].strip()
        else:
            ending = text.strip()
        
        # Ellenőrzés az ending helyességéről
        if short_title == "evangélium" and ending != "Ezek az evangélium igéi.":
            error("!!! Az evangéliumot kézzel át kell nézni! " + ending)
        elif (short_title in ["szentlecke", "olvasmány"]) and ending != "Ez az Isten igéje.":
            error("!!! Az olvasmányt/szentleckét kézzel át kell nézni! " + ending)
        else:
            # Végén levő formula eltávolítása
            text = text[:text.rfind('\n')].strip()
    
    # 7. HTML tagek eltávolítása (start és vég)
    text = re.sub(r'^<br>', '', text)
    text = re.sub(r'^<br>', '', text)
    text = re.sub(r'<br>$', '', text)
    text = re.sub(r'<br>$', '', text)
    
    return {
        "short_title": short_title,
        "ref": None,
        "teaser": teaser,
        "title": title,
        "text": text,
        "ending": ending
    }


def partFromPsalm(text: str) -> Dict[str, Optional[str]]:
    """
    HTML zsoltár szövegét feldolgozza és part objektummá konvertálja.
    
    Zsoltárok feldolgozása sokkal egyszerűbb, mint az olvasmányoké.
    Praktikusan csak az első sort használjuk teaserként, a többi pedig
    a szöveg.
    
    Args:
        text (str): A feldolgozandó zsoltár szöveg
    
    Returns:
        Dict[str, Optional[str]]: Part objektum:
            - short_title: "zsoltár"
            - ref: None
            - teaser: Az első sor
            - text: A teljes szöveg
            - title: (opcionális, itt nem használjuk)
    
    Examples:
        >>> psalm = "ZSOLTÁR 23\\nAz Úr az én pásztorom..."
        >>> part = partFromPsalm(psalm)
        >>> part['short_title']
        'zsoltár'
        >>> part['teaser']
        'ZSOLTÁR 23'
    """
    # Első sor = teaser
    first_line = text.split('\n')[0]
    
    return {
        "short_title": "zsoltár",
        "ref": None,
        "teaser": first_line,
        "text": text
    }


def generate_psalm_text(part: Dict[str, Any]) -> Dict[str, Any]:
    """
    Zsoltár szövegét generálja response/responseRef/tone/verses/
    alleluiaValasz mezőkből.

    Ha egy zsoltár part rendelkezik 'verses' tömbvel és 'response'
    mezővel, ez a függvény automatikusan generálja a formázott 'text'
    mezőt, a readings/*.json-ban valóban használt jelölésekkel:

    Válasz: <b>response</b> (responseRef - tone. tónus.)<br>
    [Vagy: <b>Alleluja.</b> N. szám.<br>]      (ha alleluiaValasz)
    Előénekes: verses[0]<br>
    Hívek: <b>response</b><br>
    [Vagy: Alleluja.<br>]
    E: verses[1]<br>
    H: <b>response</b><br>
    [Vagy: Alleluja.<br>]
    ... (verses tömb végéig)

    A split_zsoltar.py tudatosan nem tárolja az "Alleluja. N. szám."
    sorban lévő számot (redundáns - mindig a tone szám-része), ezért azt
    itt a tone mezőből vezetjük vissza.

    Args:
        part (Dict[str, Any]): Zsoltár part objektum response/verses
            mezőkkel

    Returns:
        Dict[str, Any]: Az eredeti part, a generált 'text' mezővel (ha
            verses és response van)

    Examples:
        >>> part = {
        ...     'short_title': 'zsoltár',
        ...     'response': 'Válasz szövege',
        ...     'verses': ['Első vers', 'Második vers', 'Harmadik vers']
        ... }
        >>> result = generate_psalm_text(part)
        >>> 'Hívek: <b>Válasz szövege</b><br>' in result['text']
        True
    """
    if part.get('short_title') != 'zsoltár':
        return part

    verses = part.get('verses')
    response = part.get('response')

    if not verses or not response or not isinstance(verses, list):
        return part

    response_ref = part.get('responseRef')
    tone = part.get('tone')
    alleluia = bool(part.get('alleluiaValasz'))

    extra_bits = []
    if response_ref:
        extra_bits.append(response_ref if response_ref.endswith('.') else response_ref + '.')
    if tone:
        extra_bits.append(f"{tone}. tónus.")
    extra = ' - '.join(extra_bits)

    header = f"Válasz: <b>{response}</b>"
    if extra:
        header += f" ({extra})"

    alleluia_number = None
    if alleluia and tone:
        num_match = re.match(r'\d+', tone)
        if num_match:
            alleluia_number = num_match.group(0)

    def vagy_line(first: bool) -> Optional[str]:
        if not alleluia:
            return None
        if first:
            return (f"Vagy: <b>Alleluja.</b> {alleluia_number}. szám."
                     if alleluia_number else "Vagy: <b>Alleluja.</b>")
        return "Vagy: Alleluja."

    lines = [header]
    first_vagy = vagy_line(first=True)
    if first_vagy:
        lines.append(first_vagy)

    lines.append(f"Előénekes: {verses[0]}")
    lines.append(f"Hívek: <b>{response}</b>")
    v = vagy_line(first=False)
    if v:
        lines.append(v)

    for i in range(1, len(verses)):
        lines.append(f"E: {verses[i]}")
        lines.append(f"H: <b>{response}</b>")
        v = vagy_line(first=False)
        if v:
            lines.append(v)

    part['text'] = '<br>\n'.join(lines)

    return part


def process_psalm_texts(parts: List[Any]) -> List[Any]:
    """
    Psalm text generation alkalmazása parts tömbökre.
    
    Ez a függvény egy parts tömbön iterál és minden zsoltár partra,
    amely verses és answer mezőkkel rendelkezik, alkalmazza a
    generate_psalm_text() függvényt.
    
    Rekurzívan kezeli a beágyazott parts tömböket is, valamint
    kezel olyan eseteket is, ahol a parts tömb elemei lehetnek
    listák vagy szótárak.
    
    Args:
        parts (List[Any]): Parts tömb feldolgozásra
    
    Returns:
        List[Any]: Az eredeti parts tömb, generált psalm szövegekkel
    
    Examples:
        >>> parts = [
        ...     {
        ...         'short_title': 'zsoltár',
        ...         'answer': 'Válasz',
        ...         'verses': ['Vers 1', 'Vers 2']
        ...     }
        ... ]
        >>> result = process_psalm_texts(parts)
        >>> 'V: <b>Válasz</b><br>' in result[0]['text']
        True
    """
    for i, part in enumerate(parts):
        # Ha a part maga egy lista, rekurzívan feldolgozzuk
        if isinstance(part, list):
            parts[i] = process_psalm_texts(part)
        # Ha a part egy szótár
        elif isinstance(part, dict):
            # Ha beágyazott parts van, rekurzívan feldolgozzuk
            if 'parts' in part and isinstance(part['parts'], list):
                part['parts'] = process_psalm_texts(part['parts'])
            
            # Generáljuk a psalm szöveget, ha szükséges
            parts[i] = generate_psalm_text(part)
    
    return parts


def remove_biography(parts: List[Any]) -> List[Any]:
    """
    "életrajz" part-ok kiszűrése a kimenetből.

    A readings/*.json-ban a szentek életrajza "életrajz" short_title-lel
    szerepel a parts között, de a frontend ezt még nem tudja megjeleníteni -
    ezért a generálás kimenetéből (még) kimarad. Rekurzívan kezeli a
    beágyazott parts/lista struktúrákat is.

    Args:
        parts (List[Any]): Parts tömb feldolgozásra

    Returns:
        List[Any]: Az "életrajz" part-ok nélküli parts tömb
    """
    result = []
    for part in parts:
        if isinstance(part, list):
            result.append(remove_biography(part))
        elif isinstance(part, dict):
            if part.get('short_title') == 'életrajz':
                continue
            if 'parts' in part and isinstance(part['parts'], list):
                part['parts'] = remove_biography(part['parts'])
            result.append(part)
        else:
            result.append(part)
    return result


_TRAILING_AMEN_PATTERN = re.compile(r'\s*Hívek:\s*Ámen\.?\s*$')

# A "közös könyörgéskatalógus" számozott tételei (pl. "31. A VÉRTANÚKRÓL",
# "32. A PÁPÁKRÓL VAGY LELKIPÁSZTOROKRÓL") - ezek nem egy adott ünnepre
# írt, egyedi könyörgések, hanem egy újrafelhasznált, közös gyűjteményből
# valók. A readings/*.json-ban ellenőrizve (2025-2028-as generálás forrása):
# az egyetemes könyörgések címeinek 94%-a ("261/262"... pontosabban 246/262
# minta) illeszkedik erre a mintára, a maradék egyedi, ünnepre írt cím.
_KOZOS_KONYORGES_CIM_MINTA = re.compile(r'^\d+\.\s')


def _egyetemes_konyorges_propria(title: Optional[str]) -> Optional[str]:
    """A "propria" emberi címke egy egyetemes könyörgéshez, ha a közös
    könyörgéskatalógusból való (lásd _KOZOS_KONYORGES_CIM_MINTA) - különben
    None (ünnepre írt, egyedi könyörgés)."""
    if title and _KOZOS_KONYORGES_CIM_MINTA.match(title):
        return "szentek könyörgéseiből"
    return None


def _format_prayer_of_the_faithful_block(block: Dict[str, Any]) -> str:
    """Egy "egyetemes könyörgések" blokk (title/intro/prayers/outro) visszaalakítása
    a korábbi nyers szöveges formára ("Pap:", "Lektor:", számozott kérések).

    A blokk saját title-jét nem írja a text elejére - azt a hívó külön
    "title" mezőbe teszi, nem kell duplikálni.
    """
    # (sor, utána hány sortörés) - a refrén és az intro után dupla sortörés
    # kell a jobb olvashatóságért.
    lines = []

    lines.append((f"Pap: {block.get('intro') or ''}", 2))

    for i, request in enumerate(block.get('prayers') or [], start=1):
        label = f"Lektor: {i}. {request}" if i == 1 else f"{i}. {request}"
        lines.append((label, 1))
        lines.append(("Hívek: <i>Kérünk téged, hallgass meg minket!</i>", 2))

    # A "Hívek: Ámen." záradék mindig ugyanaz - nem a forrásból jön (lásd
    # strip_outro_amen.py), hanem itt tesszük hozzá mindig; a leszedés csak
    # védőháló, ha mégis bekerülne a forrásba.
    outro = _TRAILING_AMEN_PATTERN.sub('', block.get('outro') or '').strip()
    lines.append((f"Pap: {outro}", 1))
    lines.append(("Hívek: Ámen.", 0))

    result = []
    for i, (text, breaks) in enumerate(lines):
        result.append(text)
        if i < len(lines) - 1:
            result.append('<br>\n' * breaks)
    return ''.join(result)


def flatten_prayer_of_the_faithful(parts: List[Any]) -> List[Any]:
    """
    "egyetemes könyörgések" part-ok visszaalakítása egyszerű
    short_title/title/text szerkezetre.

    A readings/*.json-ban az "egyetemes könyörgések" title/intro/prayers/outro
    mezőkre bontva (több alternatíva esetén listaként) szerepel - a
    régebbi fogyasztók (KAPP, lásd API.md) a korábbi, nyers szöveges
    megjelenítést várják, ezért a generálás kimenetében ezt is előállítjuk
    egyetlen "text" mezőként (benne "Pap:"/"Lektor:" jelzőkkel, úgy, ahogy
    korábban volt) - az eredeti title/intro/prayers/outro mezőket viszont
    MEGTARTJUK a text mellett, hogy az új (Astro) frontend a szerkezetes
    formát használhassa a laposan összefűzött text helyett. "propria"
    címkét is kap a part, ha a cím a közös könyörgéskatalógusból való
    (lásd _egyetemes_konyorges_propria). Rekurzívan kezeli a beágyazott
    parts/lista struktúrákat is.

    Args:
        parts (List[Any]): Parts tömb feldolgozásra

    Returns:
        List[Any]: A parts tömb, "egyetemes könyörgések" part-okkal flattelve
    """
    result = []
    for part in parts:
        if isinstance(part, list) and part and isinstance(part[0], dict) and 'prayers' in part[0]:
            # Több alternatíva - lista marad, de minden elem önálló,
            # szépen formázott short_title/title/text part.
            result.append([
                {
                    "short_title": "egyetemes könyörgések",
                    "title": block.get('title'),
                    "text": _format_prayer_of_the_faithful_block(block),
                    "intro": block.get('intro'),
                    "prayers": block.get('prayers'),
                    "outro": block.get('outro'),
                    "propria": _egyetemes_konyorges_propria(block.get('title')),
                }
                for block in part
            ])
        elif isinstance(part, list):
            result.append(flatten_prayer_of_the_faithful(part))
        elif isinstance(part, dict):
            if part.get('short_title') == 'egyetemes könyörgések' and 'prayers' in part:
                result.append({
                    "short_title": "egyetemes könyörgések",
                    "title": part.get('title'),
                    "text": _format_prayer_of_the_faithful_block(part),
                    "intro": part.get('intro'),
                    "prayers": part.get('prayers'),
                    "outro": part.get('outro'),
                    "propria": _egyetemes_konyorges_propria(part.get('title')),
                })
            else:
                if 'parts' in part and isinstance(part['parts'], list):
                    part['parts'] = flatten_prayer_of_the_faithful(part['parts'])
                result.append(part)
        else:
            result.append(part)
    return result


# A prefáció állandó bevezető párbeszéde. A readings/*.json-ban NEM szerepel
# (lásd split_prefaciok.py), a generálás kimenetében viszont a `text` elejére
# kerül, mert a KAPP és az olvasmányok oldal így várja.
PREFACE_DIALOGUE = (
    "Az Úr legyen veletek.<br>\n"
    "  H.: És a te lelkeddel.<br>\n"
    "Emeljük föl szívünket.<br>\n"
    "  H.: Fölemeltük az Úrhoz.<br>\n"
    "Adjunk hálát Urunknak, Istenünknek.<br>\n"
    "  H.: Méltó és igazságos.<br>\n"
    "\n"
)


def restore_preface_dialogue(parts: List[Any]) -> List[Any]:
    """
    A prefáció `text`-je elé teszi az állandó párbeszédet.

    A readings/*.json-ban a prefáció törzse a párbeszéd NÉLKÜL van tárolva
    (title/subtitle/page/usage mezők mellett), a generálás kimenetében viszont
    a régi, teljes alak kell a `text`-ben. A csak hivatkozás-tételek (nincs
    `text`) érintetlenek maradnak. Idempotens: a `parts`/`parts2` néha ugyanaz
    a lista, ezért kétszeri lefutás nem szúrhatja be kétszer. Rekurzívan
    kezeli a beágyazott parts/lista (alternatíva) struktúrákat is.

    Args:
        parts (List[Any]): Parts tömb feldolgozásra

    Returns:
        List[Any]: A parts tömb, a prefációk `text`-je a párbeszéddel kezdődik

    Examples:
        >>> parts = [{'short_title': 'prefáció', 'text': '(Mert) Valóban...'},
        ...          {'short_title': 'prefáció', 'title': 'Évközi I-VIII.'}]
        >>> result = restore_preface_dialogue(parts)
        >>> result[0]['text'].startswith('Az Úr legyen veletek.')
        True
        >>> result[0]['text'].endswith('(Mert) Valóban...')
        True
        >>> 'text' in result[1]
        False
        >>> restore_preface_dialogue(result)[0]['text'].count('Az Úr legyen')
        1
    """
    for i, part in enumerate(parts):
        if isinstance(part, list):
            parts[i] = restore_preface_dialogue(part)
        elif isinstance(part, dict):
            if 'parts' in part and isinstance(part['parts'], list):
                part['parts'] = restore_preface_dialogue(part['parts'])
            if (part.get('short_title') == 'prefáció' and part.get('text')
                    and not part['text'].startswith('Az Úr legyen veletek')):
                part['text'] = PREFACE_DIALOGUE + part['text']

    return parts


_ALLELUJA_TITLES = {"alleluja", "evangélium előtti vers"}


def restore_alleluja_tone_ref(parts: List[Any]) -> List[Any]:
    """
    "alleluja"/"evangélium előtti vers" part-ok "ref" és "tone" mezőjének
    visszaillesztése a "text" végére.

    A readings/*.json-ban ezek a part-ok szét vannak szedve (lásd
    split_alleluja_tonus.py): "text" csak a tiszta idézet, a bibliai hely
    "ref"-ben, a gregorián tónus "tone"-ban van. A generálás kimenetében
    viszont a korábbi, egybeírt formát várja a frontend ("<ref> – <tone>.
    tónus."), ezért itt tesszük vissza - a hozzáfűzés előtti tiszta
    szöveget pedig "teaser"-ként állítjuk be. Rekurzívan kezeli a
    beágyazott parts/lista struktúrákat is.

    Args:
        parts (List[Any]): Parts tömb feldolgozásra

    Returns:
        List[Any]: A parts tömb, a "text" mezőkbe visszaillesztett
            ref/tone résszel, és a tiszta szöveggel feltöltött "teaser"
            mezővel
    """
    for i, part in enumerate(parts):
        if isinstance(part, list):
            parts[i] = restore_alleluja_tone_ref(part)
        elif isinstance(part, dict):
            if 'parts' in part and isinstance(part['parts'], list):
                part['parts'] = restore_alleluja_tone_ref(part['parts'])

            # A "tone" kulcs MEGLÉTE (akár null értékkel) jelzi, hogy a
            # split_alleluja_tonus.py valódi "– <tónus>. tónus."
            # lezárást szedett szét ezen a part-on - csak ilyenkor van mit
            # visszaillesztni. Van olyan kivétel (pl. OrokFopap), ahol a
            # "ref" korábbról kézzel ki van töltve, de a szövegben
            # SOHA nem is volt tónus-jelölés - azoknak nincs "tone"
            # kulcsuk, ezeket nem szabad hozzáfűzéssel elrontani.
            if part.get('short_title') in _ALLELUJA_TITLES and 'tone' in part:
                ref = part.get('ref')
                tone = part.get('tone')
                tonus_clause = f"{tone}. tónus." if tone else "tónus."
                tail = f"{ref} – {tonus_clause}" if ref else f"– {tonus_clause}"
                # Idempotencia: a celebration['parts']/['parts2'] néhol
                # ugyanazt a listát referenciázza (lásd reading_processor.py
                # "celebration['parts2'] = celebration['parts']"), ezért ez
                # a függvény többször is lefuthat ugyanazon a part-on -
                # kétszeri hozzáfűzés ellen védünk.
                if not part['text'].rstrip().endswith(tail):
                    # A "teaser" a tiszta idézet (ref/tone nélkül) - a
                    # hozzáfűzés ELŐTTI "text" értéke. A feltétel ágán
                    # belül állítjuk be, hogy egy esetleges második
                    # (idempotens) lefutás ne írja felül a már helyesen
                    # beállított teaser-t a már kiegészített text-tel.
                    part['teaser'] = part['text']
                    part['text'] = f"{part['text']} {tail}".strip()

    return parts


def suppress_lenten_alleluja(parts: Optional[List[Any]], season: Any) -> Optional[List[Any]]:
    """
    "alleluja" short_title átnevezése "evangélium előtti vers"-re nagyböjti
    időben (season == "6").

    Nagyböjtben nem mondunk alleluját - rangtól függetlenül, tehát még egy
    nagyböjti köznapra eső főünnepen is (pl. márc. 19. Szent József), lásd
    a felhasználó visszajelzését. A forrás (readings/*.json) viszont ilyen
    napokra is "alleluja" short_title-t ad, ezért a generálás során itt
    írjuk át - egyébiránt (ref, title, text, tone stb.) a part változatlan
    marad.

    Args:
        parts: Parts tömb feldolgozásra (None esetén változatlanul
            visszaadva)
        season: A celebration évszaka (pl. celebration['season']) - csak
            season == "6" esetén nevez át

    Returns:
        List[Any]: A parts tömb, nagyböjtben az "alleluja" short_title-ek
            "evangélium előtti vers"-re átírva (más season esetén
            változatlan)

    Examples:
        >>> parts = [{'short_title': 'alleluja', 'ref': 'Zsolt 1,1'}]
        >>> suppress_lenten_alleluja(parts, "6")[0]['short_title']
        'evangélium előtti vers'
        >>> parts = [{'short_title': 'alleluja', 'ref': 'Zsolt 1,1'}]
        >>> suppress_lenten_alleluja(parts, "5")[0]['short_title']
        'alleluja'
    """
    if parts is None or season != "6":
        return parts

    for i, part in enumerate(parts):
        if isinstance(part, list):
            parts[i] = suppress_lenten_alleluja(part, season)
        elif isinstance(part, dict):
            if 'parts' in part and isinstance(part['parts'], list):
                part['parts'] = suppress_lenten_alleluja(part['parts'], season)
            if part.get('short_title') == 'alleluja':
                part['short_title'] = 'evangélium előtti vers'

    return parts


def process_missing_endings(parts: List[Any]) -> List[Any]:
    """
    Hiányzó "ending" mezők kitöltése.
    
    Ha egy part short_title-je "olvasmány" vagy "szentlecke" és nincs "ending" mező,
    akkor beállítja az ending-et "Ez az Isten igéje"-re.
    Ha a short_title "evangélium" és nincs "ending" mező, akkor "Ezek az evangélium igéi."-re.
    
    Rekurzívan kezeli a beágyazott parts tömböket is.
    
    Args:
        parts (List[Any]): Parts tömb feldolgozásra
    
    Returns:
        List[Any]: Az eredeti parts tömb, kitöltött ending mezőkkel
    
    Examples:
        >>> parts = [
        ...     {
        ...         'short_title': 'olvasmány',
        ...         'text': 'Valami szöveg',
        ...         'ending': None
        ...     }
        ... ]
        >>> result = process_missing_endings(parts)
        >>> result[0]['ending']
        'Ez az Isten igéje'
        
        >>> parts = [
        ...     {
        ...         'short_title': 'evangélium',
        ...         'text': 'Valami szöveg',
        ...         'ending': None
        ...     }
        ... ]
        >>> result = process_missing_endings(parts)
        >>> result[0]['ending']
        'Ezek az evangélium igéi.'
    """
    for i, part in enumerate(parts):
        # Ha a part maga egy lista, rekurzívan feldolgozzuk
        if isinstance(part, list):
            parts[i] = process_missing_endings(part)
        # Ha a part egy szótár
        elif isinstance(part, dict):
            # Ha beágyazott parts van, rekurzívan feldolgozzuk
            if 'parts' in part and isinstance(part['parts'], list):
                part['parts'] = process_missing_endings(part['parts'])
            
            # Ha short_title evangélium ÉS nincs ending
            if part.get('short_title') == 'evangélium' and not part.get('ending'):
                part['ending'] = 'Ezek az evangélium igéi.'
            # Ha short_title olvasmány vagy szentlecke ÉS nincs ending
            elif part.get('short_title') in ['olvasmány', 'szentlecke'] and not part.get('ending'):
                part['ending'] = 'Ez az Isten igéje'

    return parts


_OLVASMANY_SORSZAMOK = [
    "első", "második", "harmadik", "negyedik", "ötödik", "hatodik", "hetedik",
    "nyolcadik", "kilencedik", "tizedik",
]


def label_vigil_readings(parts: Optional[List[Any]]) -> Optional[List[Any]]:
    """
    Sorszámozott short_title ("első olvasmány", "második olvasmány", stb.)
    azokon a napokon, ahol több "olvasmány" HELY is szerepel a parts
    tömbben - a mai adatban kizárólag a húsvéti vigília érinti (hét
    ótestamentumi olvasmány: az első kettő szabadon választható teljes/
    rövidebb forma alternatíva-pár, a maradék öt önálló). Lásd a
    felhasználó kérését (RR-20).

    A sorszám a TELJES hely-sorrendet követi - egy alternatíva-lista (LIST,
    szabadon választható teljes/rövidebb forma pár) egyetlen helynek számít,
    és MINDEGYIK változata (mindkét/összes alternatíva) ugyanazt a sorszámot
    kapja - ezért a vigílián az első hely "első olvasmány" (mindkét teljes/
    rövidebb forma alternatíván), a 3-7. hely pedig önálló dict-ként
    "harmadik olvasmány"-tól "hetedik olvasmány"-ig számozódik.

    Az alternatíva-listáknál a rádiógombos választó (`radiosValasztoKell`,
    `lib/parts.ts`) a sorszámozott short_title-eket is fel kell, hogy
    ismerje - ezért az `OLVASMANY_JELLEGU` halmaz ott bővült az "első
    olvasmány".."hetedik olvasmány" értékekkel.

    Ha 2-nél kevesebb "olvasmány" HELY van összesen, a tömb változatlanul
    visszatér - ez NEM fut le a köznapi egy-olvasmányos napokon.

    Args:
        parts: Parts tömb feldolgozásra (None esetén változatlanul visszaadva)

    Returns:
        List[Any]: A sorszámozott parts tömb (1 vagy 0 "olvasmány" hely
            esetén az eredeti, változatlan tömb)

    Examples:
        >>> parts = [
        ...     [
        ...         {'short_title': 'olvasmány', 'title': 'OLVASMÁNY Mózes első könyvéből'},
        ...         {'short_title': 'olvasmány', 'title': 'OLVASMÁNY Mózes első könyvéből', 'cause': 'rövidebb forma'},
        ...     ],
        ...     {'short_title': 'zsoltár'},
        ...     {'short_title': 'olvasmány', 'title': 'OLVASMÁNY Mózes második könyvéből'},
        ...     {'short_title': 'zsoltár'},
        ...     {'short_title': 'olvasmány', 'title': 'OLVASMÁNY Izajás próféta könyvéből'},
        ... ]
        >>> result = label_vigil_readings(parts)
        >>> [v['short_title'] for v in result[0]]
        ['első olvasmány', 'első olvasmány']
        >>> [v.get('short_title') for v in result if isinstance(v, dict)]
        ['zsoltár', 'második olvasmány', 'zsoltár', 'harmadik olvasmány']
    """
    if not parts:
        return parts

    # Minden "olvasmány" HELY indexe - önálló dict VAGY alternatíva-lista
    # (az alternatíva első eleme alapján felismerve), a teljes pozíció-
    # sorrend miatt (lásd a docstring "TELJES hely-sorrendet követi" részét).
    olvasmany_hely_indexek = []
    for i, resz in enumerate(parts):
        if isinstance(resz, dict) and resz.get('short_title') == 'olvasmány':
            olvasmany_hely_indexek.append(i)
        elif (
            isinstance(resz, list) and resz
            and isinstance(resz[0], dict) and resz[0].get('short_title') == 'olvasmány'
        ):
            olvasmany_hely_indexek.append(i)

    if len(olvasmany_hely_indexek) < 2:
        return parts

    for sorszam, i in enumerate(olvasmany_hely_indexek):
        if sorszam >= len(_OLVASMANY_SORSZAMOK):
            break
        sorszo = _OLVASMANY_SORSZAMOK[sorszam]
        resz = parts[i]
        valtozatok = resz if isinstance(resz, list) else [resz]
        for valtozat in valtozatok:
            if isinstance(valtozat, dict) and valtozat.get('short_title') == 'olvasmány':
                valtozat['short_title'] = f"{sorszo} olvasmány"

    return parts


def merge_weekday_choice_reading(parts: Optional[List[Any]], level: Any, dayofweek: Any) -> Optional[List[Any]]:
    """
    Önálló "olvasmány" + "szentlecke" pár szabadon választható listává
    vonása köznapon, a level==5 ("Úr ünnepei") rangú napokon.

    A `level` tábla (API.md) szerint 1-4 a főünnep, 5-8 az ünnep - ezen
    belül a level ÉRTÉKE (nem csak a tartománya) finomabb megkülönböztetést
    hordoz: a generált adat (2025-2027) szerint a level==5 pontosan a
    Krisztus-ünnepek (az "Úr ünnepei") zárt, állandó listáját jelöli -
    Urunk megkeresztelkedése, Urunk bemutatása (Gyertyaszentelő
    Boldogasszony, február 2.), Urunk színeváltozása (augusztus 6.), A
    Szent Kereszt felmagasztalása (szeptember 14.), A lateráni bazilika
    felszentelése (november 9.), A Szent Család, és Urunk, Jézus
    Krisztus, az Örök Főpap. Ezek közül azoknak, amik ténylegesen
    eshetnek köznapra IS (nem csak vasárnapra kötöttek, mint a
    Megkeresztelkedés vagy a Szent Család vasárnapi változata, és nem is
    mindig csütörtökre eső, olvasmány/szentlecke nélküli Örökfőpap), a
    forrásban két önálló olvasmánya van ("olvasmány" és "szentlecke", a
    kettő között a zsoltárral - a vasárnapi, 3 olvasmányos mise-rend
    szerint): vasárnap mindhárom elhangzik változatlanul, köznapon az
    "olvasmány" és a "szentlecke" közül csak az egyik, szabadon
    választva (2 olvasmányos köznapi mise-rend) - lásd a felhasználó
    kérését (2027-02-02).

    level==6/7/8 (vasárnapok, szentek emléknapjai, székesegyház-
    felszentelések) és level 1-4 (a többi főünnep: újév, Vízkereszt,
    Szeplőtelen Fogantatás, Nagyboldogasszony stb.) szándékosan NEM
    tartoznak ide - azoknál köznapon is mindkét olvasmány elhangzik,
    nincs választás, hiába néz ki szerkezetileg ugyanúgy a forrásuk
    (pontosan egy "olvasmány" + egy "szentlecke").

    Args:
        parts: Parts tömb feldolgozásra (None esetén változatlanul visszaadva)
        level: A celebration rangja (pl. celebration['level']) - csak
            level==5 esetén fut a függvény
        dayofweek: A nap hétköznapja, 0 = vasárnap (pl. celebration['dayofWeek'])

    Returns:
        List[Any]: Az összevont parts tömb (vasárnap, nem level==5, vagy
            nem megfelelő szerkezet esetén az eredeti, változatlan tömb)

    Examples:
        >>> parts = [
        ...     {'short_title': 'olvasmány', 'ref': 'Mal 3,1-4'},
        ...     {'short_title': 'zsoltár'},
        ...     {'short_title': 'szentlecke', 'ref': 'Zsid 2,14-18'},
        ...     {'short_title': 'alleluja'},
        ... ]
        >>> result = merge_weekday_choice_reading(parts, level='5', dayofweek=2)
        >>> isinstance(result[0], list)
        True
        >>> [v['ref'] for v in result[0]]
        ['Mal 3,1-4', 'Zsid 2,14-18']
        >>> result[1]['short_title']
        'zsoltár'
        >>> result = merge_weekday_choice_reading(parts, level='5', dayofweek=0)
        >>> isinstance(result[0], list)
        False
        >>> result = merge_weekday_choice_reading(parts, level='7', dayofweek=2)
        >>> isinstance(result[0], list)
        False
    """
    if not parts:
        return parts
    try:
        szint = int(level)
    except (TypeError, ValueError):
        return parts
    if szint != 5:
        return parts
    try:
        het_nap = int(dayofweek)
    except (TypeError, ValueError):
        return parts
    if het_nap == 0:
        return parts

    olvasmany_indexek = [
        i for i, resz in enumerate(parts)
        if isinstance(resz, dict) and resz.get('short_title') == 'olvasmány'
    ]
    szentlecke_indexek = [
        i for i, resz in enumerate(parts)
        if isinstance(resz, dict) and resz.get('short_title') == 'szentlecke'
    ]
    if len(olvasmany_indexek) != 1 or len(szentlecke_indexek) != 1:
        return parts

    olvasmany_idx = olvasmany_indexek[0]
    szentlecke_idx = szentlecke_indexek[0]
    uj_parts = list(parts)
    szentlecke_resz = uj_parts.pop(szentlecke_idx)
    if szentlecke_idx < olvasmany_idx:
        olvasmany_idx -= 1
    uj_parts[olvasmany_idx] = [uj_parts[olvasmany_idx], szentlecke_resz]
    return uj_parts


def ensure_title_field(parts: List[Any]) -> List[Any]:
    """
    Biztosítja, hogy minden part-nak legyen "title" kulcsa (akár null
    értékkel is).

    A KAPP alkalmazás (és esetleg más fogyasztók) nem kezelik jól a
    hiányzó "title" kulcsot, ezért a short_title mellett ezt is mindig
    ki kell tenni - ha egy part-nak eddig nem volt saját title-je (pl.
    alleluja, zsoltár, egyetemes könyörgések), akkor null lesz az
    értéke. Rekurzívan kezeli a beágyazott parts/lista struktúrákat is.
    Ez a lánc utolsó lépése legyen, hogy minden korábbi feldolgozás
    (flatten, restore, stb.) után, a végleges part-okon fusson.

    Args:
        parts (List[Any]): Parts tömb feldolgozásra

    Returns:
        List[Any]: A parts tömb, minden part-on garantált "title" kulccsal
    """
    for part in parts:
        if isinstance(part, list):
            ensure_title_field(part)
        elif isinstance(part, dict):
            if 'parts' in part and isinstance(part['parts'], list):
                ensure_title_field(part['parts'])
            if 'short_title' in part:
                part.setdefault('title', None)

    return parts
