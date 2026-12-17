"""
data_transformer - Adatok transzformációja és feldolgozása.

Ez a modul felelős a zsolozsma adatok Python objektummá alakításáért,
feldolgozásáért és értelmezéséért. Tartalmazza a celebration objektumok
transzformációját, a liturgikus év páritásának megállapítását, valamint
a napi índexek építéshez szükséges logikát.

Tipikus használat:

    from lib import data_transformer
    
    transformed = data_transformer.transformCelebration(xml_celebration, day)
    parity = data_transformer.yearIorII("C", 2024, "5")
    penance_level = data_transformer.dayOfPenance(celebration)
"""

import copy
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple

import Levenshtein


# Helyi főünnepek, amelyeket a breviar nem jelöl: "hh-nn" -> ünnepnév -> helyi megjegyzés
EXTRA_LOCAL_SOLEMNITIES = {
    "10-04": {"Assisi Szent Ferenc": "A ferences templomokban: a rendalapító ünnepe; főünnep"},
}


def yearIorII(abc: str, year: int, season: str, month: Optional[int] = None) -> str:
    """
    Liturgikus év páritásának megállapítása.
    
    A katolikus liturgiában van az I. és II. év koncepciója. Ez azt jelenti,
    hogy köznapokon az olvasmányok párosodnak - vannak I. évi és II. évi
    olvasmányok. Ez a függvény eldönti, hogy egy adott nap melyik év-típusba
    tartozik.
    
    Az év váltás Advent első vasárnapja előestén történik. Az év-betű (A, B, C)
    az első Vasárnapot jelöli, és ez határozza meg a páritást:
    - 2024-2025 (C) = I. év
    - 2025-2026 (A) = II. év
    - 2026-2027 (B) = I. év
    (és így tovább, felváltva)
    
    Args:
        abc (str): A liturgikus év betűje (A, B vagy C)
        year (int): A naptári év
        season (str): A liturgikus szezon ID (0=Advent I, 1=Advent II, stb.)
        month (Optional[int]): A hónap (1-12). Opcionális, de fontos a decemberi
                              dátumok helyes kezeléséhez.
    
    Returns:
        str: "I" vagy "II", attól függően, hogy melyik év-típus az adott nap
    
    Examples:
        >>> yearIorII("C", 2024, "5")
        'I'
        >>> yearIorII("A", 2025, "0")
        'II'
        >>> yearIorII("B", 2026, "2")
        'I'
    """
    # 1. Advent (szezon 0-1) azt jelzi, hogy az új liturgikus év kezdődik
    # Más szezonokban az előző év szeptemberétől számítunk
    if season in ('0', '1'):
        # Ez az Advent, tehát az új év már szeptemberben elkezdődött
        start_year = int(year)
    else:
        # Nem Advent. Általában az előző naptári év szeptemberében kezdődött az év
        if month is not None and int(month) == 12 and season in ('2', '3', '4'):
            # December alatt karácsony időszaka (szezón 2-4)
            # Ez az év még szeptemberben kezdődött
            start_year = int(year)
        else:
            # Máskor már az előző év szeptemberében kezdődött az év
            start_year = int(year) - 1
    
    # 2. Referencia: a 2024-2025 liturgikus év (szeptember 2024 - augusztus 2025)
    # az I. év (mert C betű van hozzárendelve)
    # Ez az év páritása: (2024 - 2024) % 2 = 0 -> I
    parity_index = (start_year - 2024) % 2
    
    return "I" if parity_index == 0 else "II"


def dayOfPenance(celebration: Dict[str, Any]) -> int:
    """
    Megállapítja, hogy bűnbánati nap-e az adott nap.
    
    A katolikus egyházban vannak speciális bűnbánati napok:
    - Közönséges péntek: 1 pont
    - Nagyböjti péntek: 2 pont
    - Nagypéntek és hamvazószerda: 3 pont

    A pénteki bűnbánat alól csak FŐÜNNEP (level 1-4) és ÜNNEP (level 5-8)
    old fel - emléknapon (9) és kötelező emléknapon (10-12) a hivatalos
    direktórium szerint a péntek bűnbánati jellege megmarad, még ha a nap
    rangja a köznapnál magasabb is (pl. az ádventi "kiemelt" péntekek
    december 17-24. között level 9-re emelkednek, mégis bűnbánati napok).

    Args:
        celebration (Dict[str, Any]): Az ünnep adatai (celebration objektum),
                                     amit transformCelebration() adott vissza

    Returns:
        int: A bűnbánati szint:
            0 = nem bűnbánati nap
            1 = közönséges péntek
            2 = nagyböjti péntek
            3 = nagypéntek vagy hamvazószerda

    Examples:
        >>> cel = {'dateISO': '2024-03-01', 'level': '12', 'season': '5', 'readingsId': 'EVK011Hetfo'}
        >>> dayOfPenance(cel)
        0
        >>> cel_good_friday = {'dateISO': '2024-03-29', 'readingsId': 'NAB065Pentek'}
        >>> dayOfPenance(cel_good_friday)
        3
    """
    penance_level = 0

    # A dátum naaaagy alakítása datetime objektummá
    try:
        date_obj = datetime.strptime(celebration['dateISO'], '%Y-%m-%d')
    except (KeyError, ValueError):
        return 0

    # 1. Péntek ellenőrzése (hétfő=0, ..., péntek=4, szombat=5, vasárnap=6)
    if date_obj.weekday() == 4:  # Péntek
        # Kivételek: nagyobb ünnepek és bizonyos naptári dátumok
        exceptions = ["02-02", "03-25", "05-01", "08-20", "09-08", "12-24", "12-31", "10-23"]
        month_day = date_obj.strftime('%m-%d')

        # A rang (level, lásd API.md "Ünnepek rangja" táblázatát) csak
        # FŐÜNNEPEN (1-4) és ÜNNEPEN (5-8) old fel a pénteki bűnbánat alól -
        # tehát a határ < 9, NEM < 10. Emléknapon (9) és kötelező
        # emléknapon (10-12) a hivatalos direktórium szerint IS megmarad a
        # bűnbánati jel, még ha a nap rangja a köznapnál magasabb is - ezt
        # egy konkrét, megfigyelt esetre javítottuk (adventi "kiemelt"
        # péntekek, pl. "adventi idő 3. hét, péntek" december 17-24.
        # között level 9-re emelkednek az ádventi utolsó hét miatt, mégis
        # bűnbánati péntekek maradnak - korábban a < 10 határ ezeket
        # tévesen nullázta).
        if month_day in exceptions or int(celebration.get('level', '13')) < 9:
            # Ezek a napok nem bűnbánati péntek
            penance_level = 0
        else:
            # Közönséges péntek
            penance_level = 1
        
        # 2. Nagyböjti péntek speciális kezelése (még erősebb bűnbánat) -
        # csak akkor, ha a péntek ELSŐ KÖRBEN bűnbánati nap maradt (azaz
        # nem oldotta fel főünnep/ünnep vagy a kivétel-lista) - különben
        # egy nagyböjti péntekre eső főünnep (pl. Szent József, márc. 19.)
        # a feloldás UTÁN visszakapná a nagyböjti szintet, holott nem
        # bűnbánati nap többé. Lásd a felhasználó visszajelzését
        # (2027-03-19 hibásan ††-t kapott).
        if penance_level and celebration.get('season') == "6":  # Nagyböjti idő
            penance_level = 2
    
    # 3. Nagypéntek és hamvazószerda speciális esete
    readings_id = celebration.get('readingsId', '')
    if readings_id == "NAB065Pentek" or readings_id == "NAB003Szerda":
        penance_level = 3

    return penance_level


# A magyarországi parancsolt ünnepek (hónap-nap, év-független) - a
# felhasználó által megadott, pontos lista. Lásd isProPopuloDay().
_PARANCSOLT_UNNEP_HONAP_NAP = {
    "12-25",  # Karácsony
    "01-01",  # Szűz Mária, Isten Anyja
    "01-06",  # Urunk megjelenése (Vízkereszt)
    "08-15",  # Szűz Mária mennybevétele (Nagyboldogasszony)
    "11-01",  # Mindenszentek
}


def isProPopuloDay(date_iso: str, dayofweek: str) -> bool:
    """
    Megállapítja, hogy az adott napon érvényes-e a "pro populo" (a népért
    bemutatandó) ill. "ad intentionem Ordinarii" mise-kötelezettség a
    plébánosokra nézve (CIC 534.) - ez vasárnap és a magyarországi
    parancsolt ünnepeken áll fenn.

    Ez egy NAPI (nem ünneplésenkénti) tulajdonság - a date objektumba
    kerül, nem az egyes celebration-ökbe, mert minden celebration
    ugyanazt az értéket adná vissza, és a frontendnek sem kell emiatt
    semmit kiszámolnia (lásd a felhasználó visszajelzését: "a frontend
    minél kevesebbet gondolkozzon").

    Args:
        date_iso (str): A nap ISO dátuma (ÉÉÉÉ-HH-NN)
        dayofweek (str): A hét napja zsolozsma-konvenció szerint
            ("0" = vasárnap, ..., "6" = szombat)

    Returns:
        bool: True, ha "pro populo" nap (vasárnap vagy parancsolt ünnep)

    Examples:
        >>> isProPopuloDay('2026-01-06', '2')  # Vízkereszt, kedd
        True
        >>> isProPopuloDay('2026-01-12', '1')  # sima hétfő
        False
    """
    if dayofweek == '0':
        return True
    return date_iso[5:] in _PARANCSOLT_UNNEP_HONAP_NAP


def determineAnticipatedMass(
    today_celebration: Dict[str, Any],
    tomorrow_celebration: Optional[Dict[str, Any]],
) -> Optional[str]:
    """
    Megállapítja, hogy a mai nap ESTI szentmiséjén már a holnapi ünneplést
    kell-e venni ("előeste") - lásd a terv "A szabály" szakaszát
    (`plans/2026-12-09-eloesti-misek-jelzese.md`, T-14).

    Előeste csak a főünnepeket és a vasárnapokat illeti (saját első esti
    dicséretük/vesperásuk van), és csak akkor, ha a holnapi ünneplés
    legalább olyan magas rangú, mint a mai (a `level` számozásában minél
    kisebb a szám, annál magasabb a rang - 1 a legmagasabb):

    - a `<=` (nem `<`) szándékos: ez hozza be Nagyszombat -> Húsvétvasárnap
      esetét (mindkettő level 1) külön szabály nélkül - ellenőrizve a teljes
      2025-2027-es generált adaton, a `<=` a `<`-hez képest pontosan ezt a
      három napot adja hozzá, semmi mást;
    - a `celebrationType != "saját szöveg"` zárja ki Nagypénteket,
      Nagyszombatot, Halottak napját a HOLNAPI oldalon (ezeknél a `level`
      félrevezetne: Nagypéntek level 1, Halottak napja level 3, egyik sem
      valódi "van előeste" nap);
    - a `dayofWeek == 0` ág magától, külön kivétel nélkül kezeli az "Úr
      ünnepei" vasárnapi alakját (Megkeresztelkedés, Gyertyaszentelő, Szent
      Kereszt felmagasztalása, lateráni bazilika, Szent Család): ezek
      `ünnep` rangúak (level 5), hétköznap nem volna előestéjük, de mivel
      vasárnapra esnek és a vasárnapot helyettesítik, első vesperásuk van.

    Args:
        today_celebration: a mai nap ELSŐ ünneplése (már `transformCelebration`-ön
            átesve - a `level`, `celebrationType` mezők kellenek)
        tomorrow_celebration: a holnapi nap ELSŐ ünneplése ugyanígy, vagy
            `None`, ha nem ismert (pl. a generálási tartomány utolsó napja)

    Returns:
        Optional[str]: `None`, ha nincs előeste; `"vigília"`, ha van, és a
            holnap első ünneplése saját vigília-mise (a neve "Vigília"-val
            kezdődik); `"másnapról"`, ha van, de a holnap saját szövegeit
            vesszük

    Examples:
        >>> ma = {'level': '13', 'celebrationType': 'köznap'}
        >>> holnap = {
        ...     'level': '3', 'celebrationType': 'főünnep', 'dayofWeek': 6,
        ...     'name': 'Vigília - Szűz Mária mennybevétele (Nagyboldogasszony)',
        ... }
        >>> determineAnticipatedMass(ma, holnap)
        'vigília'
        >>> nagyszombat = {'level': '1', 'celebrationType': 'saját szöveg'}
        >>> husvet = {
        ...     'level': '1', 'celebrationType': 'főünnep', 'dayofWeek': 0,
        ...     'name': 'Húsvétvasárnap, Urunk feltámadásának ünnepe - Húsvéti vigília',
        ... }
        >>> determineAnticipatedMass(nagyszombat, husvet)
        'vigília'
        >>> hamvazoelotte = {'level': '13', 'celebrationType': 'köznap'}
        >>> hamvazoszerda = {'level': '2', 'celebrationType': 'köznap', 'dayofWeek': 3, 'name': 'Hamvazószerda'}
        >>> determineAnticipatedMass(hamvazoelotte, hamvazoszerda) is None
        True
        >>> determineAnticipatedMass(ma, None) is None
        True
    """
    if tomorrow_celebration is None:
        return None

    tomorrow_type = tomorrow_celebration.get('celebrationType')
    if tomorrow_type == 'saját szöveg':
        return None

    tomorrow_dayofweek = tomorrow_celebration.get('dayofWeek')
    if tomorrow_dayofweek != 0 and tomorrow_type != 'főünnep':
        return None

    today_level = int(today_celebration.get('level'))
    tomorrow_level = int(tomorrow_celebration.get('level'))
    if tomorrow_level > today_level:
        return None

    tomorrow_name = str(tomorrow_celebration.get('name') or '')
    if 'igília' in tomorrow_name:
        return 'vigília'
    return 'másnapról'


def localAnticipatedMasses(days: Dict[str, Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    Helyi (egyházmegyei, rendi) főünnepek előestéje: ha egy helyi főünnep
    rangja nagyobb, mint az előző napé, akkor az előző nap estéjén náluk már a
    másnapot kell venni. Az eredmény a `date.anticipatedMass` lista helyi
    bejegyzései: `{"type": "vigília" | "másnapról", "name": …, "local": {…}}`.

    Az előző nap rangja: az általános ünneplései és ugyanannak a helyi
    közösségnek az ünneplései közül a legmagasabb (a legkisebb `level`). A
    rangok számítása az alap előestével egyezik (kisebb szám = magasabb rang),
    de itt szigorúan nagyobb rang kell (`<`), ahogy a szabály szól.

    Args:
        days: az év napjai (ISO -> napi adat), a `celebration` listával; a
            határnapok (év első/utolsó napja) szomszédja nincs benne, azt kihagyjuk

    Returns:
        ISO (az ELŐZŐ nap) -> helyi előeste-bejegyzések listája

    Examples:
        >>> def nap(*items):
        ...     return {'celebration': list(items)}
        >>> ferences = {'id': 'ofm', 'who': ['Ferencesek']}
        >>> altalanos = {'name': 'köznap', 'level': '10', 'celebrationType': 'köznap', 'local': None}
        >>> ferenc = {'name': 'Szent Ferenc', 'level': '4', 'celebrationType': 'főünnep', 'local': ferences}
        >>> days = {'2026-10-03': nap(altalanos), '2026-10-04': nap(altalanos, ferenc)}
        >>> localAnticipatedMasses(days)
        {'2026-10-03': [{'type': 'másnapról', 'name': 'Szent Ferenc', 'local': {'id': 'ofm', 'who': ['Ferencesek']}}]}
        >>> vigilia = dict(ferenc, name='Vigília - Szent Ferenc')
        >>> localAnticipatedMasses({'2026-10-03': nap(altalanos), '2026-10-04': nap(vigilia)})['2026-10-03'][0]['type']
        'vigília'
        >>> erosebb = dict(altalanos, level='3')
        >>> localAnticipatedMasses({'2026-10-03': nap(erosebb), '2026-10-04': nap(ferenc)})
        {}
        >>> emlek = dict(ferenc, celebrationType='emléknap', level='10')
        >>> localAnticipatedMasses({'2026-10-03': nap(altalanos), '2026-10-04': nap(emlek)})
        {}
    """
    out: Dict[str, List[Dict[str, Any]]] = {}
    for iso, day in days.items():
        previous_iso = (datetime.strptime(iso, '%Y-%m-%d') - timedelta(days=1)).strftime('%Y-%m-%d')
        previous_day = days.get(previous_iso)
        if previous_day is None:
            continue
        seen = set()
        for celebration in day['celebration']:
            local = celebration.get('local')
            if not local or celebration.get('celebrationType') != 'főünnep':
                continue
            previous_level = min(
                (int(c['level']) for c in previous_day['celebration']
                 if not c.get('local') or c['local'].get('id') == local.get('id')),
                default=None,
            )
            if previous_level is None or int(celebration['level']) >= previous_level:
                continue
            name = str(celebration.get('name') or '')
            if (local.get('id'), name) in seen:
                continue
            seen.add((local.get('id'), name))
            out.setdefault(previous_iso, []).append({
                'type': 'vigília' if 'igília' in name else 'másnapról',
                'name': name,
                'local': local,
            })
    return out


def anticipatedMassNotes(days: Dict[str, Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    A helyi előeste-bejegyzésekből (`date.anticipatedMass`, ahol a `local` nem
    üres) nap-szintű megjegyzések a megjelenítéshez („Ferencesek: este már a
    másnapról"). A `title` a rövid forma (a naptár nézet ezt mutatja), a
    `short` a nevet is tartalmazza (a direktórium-kártya ezt mutatja).

    >>> ferences = {'id': 'ofm', 'who': ['Ferencesek']}
    >>> days = {'2026-10-03': {'date': {'anticipatedMass': [
    ...     {'type': 'másnapról', 'name': 'Szent Ferenc', 'local': ferences}]}}}
    >>> n = anticipatedMassNotes(days)['2026-10-03'][0]
    >>> n['title'], n['short']
    ('Ferencesek: este már a másnapról', 'Ferencesek: este már a másnapról: Szent Ferenc')
    >>> szeged = {'id': 'sz', 'who': ['Szeged']}
    >>> days = {'2026-10-03': {'date': {'anticipatedMass': [
    ...     {'type': 'vigília', 'name': 'Szeged: A székesegyház felszentelése', 'local': szeged}]}}}
    >>> anticipatedMassNotes(days)['2026-10-03'][0]['short']
    'Szeged: este már vigília: A székesegyház felszentelése'
    """
    out: Dict[str, List[Dict[str, Any]]] = {}
    for iso, day in days.items():
        for entry in day['date']['anticipatedMass']:
            local = entry['local']
            if not local:
                continue
            who = ', '.join(local.get('who') or [])
            kind = 'vigília' if entry['type'] == 'vigília' else 'a másnapról'
            name = entry['name']
            # Sok helyi név már a közösség nevével kezdődik („Szombathely: A székesegyház…")
            shown_name = name[len(who) + 1:].lstrip() if who and name.startswith(f"{who}:") else name
            lead = f"{who}: este már {kind}" if who else f"Este már {kind}"
            out.setdefault(iso, []).append(
                {'id': f"eloeste-{iso}-{local.get('id')}-{name}", 'title': lead, 'short': f"{lead}: {shown_name}"}
            )
    return out


def transformCelebration(celebration: Dict[str, Any], day: Dict[str, Any]) -> Dict[str, Any]:
    """
    Zsolozsma XML celebration objektumát feldolgozza és strukturált JSON-á alakítja.
    
    Ez a függvény az XML-ből jövő celebration (ünnep) objektumokat feldolgozza,
    kinyeri a lényeges információkat, és egy "tiszta" JSON struktúrát hoz létre,
    amit később könnyebb feldolgozni.
    
    A feldolgozás során:
    - Az év-betű, páritás, heti infók kinyerése
    - A liturgikus szín azonosítása
    - Az ünnep neve generálása, ha szükséges
    - A breviárium kötet megállapítása
    
    Args:
        celebration (Dict[str, Any]): Az XML-ből xmltodict-tal konvertált celebration
        day (Dict[str, Any]): A nap adatai (DateISO, DayOfWeek, stb.)
    
    Returns:
        Dict[str, Any]: Strukturált celebration objektum:
            - dateISO, yearLetter, yearParity, week, dayofWeek, season, ...
            - name, title, celebrationType, colorText, ...
            - volumeOfBreviary, comunia, readingsBreviarId
    
    Examples:
        >>> cel = transformCelebration(xml_cel, day_data)
        >>> cel['dateISO']
        '2024-01-15'
        >>> cel['name']
        'évközi idő 2. hét, hétfő'
    """
    # Év páritása megállapítása
    year_parity = yearIorII(
        celebration['LiturgicalYearLetter'],
        int(day['DateYear']),
        celebration['LiturgicalSeason']['@Id'],
        int(day['DateMonth'])
    )
    
    # Alapinformációk átmásolása
    transformed = {
        'dateISO': day['DateISO'],
        'yearLetter': celebration['LiturgicalYearLetter'],
        'yearParity': year_parity,
        'week': celebration['LiturgicalWeek'],
        'dayofWeek': int(day["DayOfWeek"]['@Id']),
        'weekOfPsalter': celebration['LiturgicalWeekOfPsalter'],
        'season': celebration['LiturgicalSeason']['@Id'],
        'seasonText': celebration['LiturgicalSeason']['#text'],
        'typeLocal': celebration['LiturgicalCelebrationTypeLocal'],
        'level': celebration['LiturgicalCelebrationLevel'],
        'required': celebration['LiturgicalCelebrationRequired'],
        'name': celebration['LiturgicalCelebrationName'],
        'readingsBreviarId': celebration['LiturgicalReadingsId']
    }
    
    # typeLocal feldolgozása (lehet objektum is, nem csak string)
    if (isinstance(transformed['typeLocal'], dict) and
        "#text" in transformed['typeLocal']):
        transformed['typeLocal'] = transformed['typeLocal']['#text']
    
    # VolumeOfBreviary megállapítása (melyik kötetben van a szöveg)
    season_id = celebration['LiturgicalSeason']['@Id']
    week_num = int(celebration['LiturgicalWeek'])
    
    if season_id in ['0', '1', '2', '3', '4']:
        # Advent, karácsony, karácsony nyolcada
        transformed['volumeOfBreviary'] = "I"
    elif season_id in ['6', '7', '8', '9', '10', '11']:
        # Nagyböjti idő, húsvét, húsvét nyolcada
        transformed['volumeOfBreviary'] = "II"
    elif week_num > 17:
        # Évközi időből az utolsó rész
        transformed['volumeOfBreviary'] = "IV"
    else:
        # Évközi idő
        transformed['volumeOfBreviary'] = "III"
    
    # Név feldolgozása (lehet HTML is)
    if (isinstance(celebration['LiturgicalCelebrationName'], dict) and
        "#text" in celebration['LiturgicalCelebrationName']):
        transformed['name'] = celebration['LiturgicalCelebrationName']['#text']
    
    # Ha nincs név, generálunk
    if transformed['name'] is None:
        weekday_names = {
            0: "vasárnap", 1: "hétfő", 2: "kedd", 3: "szerda",
            4: "csütörtök", 5: "péntek", 6: "szombat"
        }
        season_text = celebration['LiturgicalSeason']['#text']
        day_of_week = int(day["DayOfWeek"]['@Id'])
        
        # Vasárnap speciális kezelése
        if day_of_week == 0:
            if season_text == "évközi idő":
                transformed['name'] = f"évközi {week_num}. vasárnap"
            else:
                transformed['name'] = f"{season_text[:-5]} {week_num}. vasárnapja"
        else:
            # Nagyböjti idő 0. hét speciális kezelése (hamvazószerda után)
            if season_text == "nagyböjti idő" and week_num == 0 and day_of_week >= 4:
                # csütörtök, péntek, szombat hamvazószerda után
                transformed['name'] = f"{weekday_names[day_of_week]} hamvazószerda után"
            else:
                transformed['name'] = (
                    f"{season_text} {week_num}. hét, "
                    f"{weekday_names[day_of_week]}"
                )
    
    # Ünnep típusa (féria -> köznap konverzió)
    celebration_type = celebration['LiturgicalCelebrationType']['#text']
    if celebration_type == "féria":
        celebration_type = "köznap"
    
    transformed['celebrationType'] = celebration_type
    
    # Title (name + parenthesized type)
    if transformed['name']:
        transformed['title'] = transformed['name']
    else:
        transformed['title'] = celebration_type
    
    # Szín feldolgozása
    transformed['colorId'] = celebration['LiturgicalCelebrationColor']['@Id']
    if "#text" in celebration['LiturgicalCelebrationColor']:
        transformed['colorText'] = celebration['LiturgicalCelebrationColor']['#text']
    
    # Communia (közös részek) feldolgozása
    if "LiturgicalCelebrationCommunia" in celebration:
        if isinstance(celebration['LiturgicalCelebrationCommunia'], dict):
            transformed['comunia'] = [celebration['LiturgicalCelebrationCommunia']]
        else:
            transformed['comunia'] = celebration['LiturgicalCelebrationCommunia']
    else:
        transformed['comunia'] = None
    
    return transformed


def addLocalSolemnities(
    calendar_day: Dict[str, Any],
    celebrations: List[Dict[str, Any]],
    local_solemnities: Dict[str, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Vasárnapra eső helyi főünnepek visszapótlása.

    A helyi főünnep (4. rang) megelőzi az évközi és karácsonyi idő vasárnapjait
    és az Úr ünnepeit, ezért ezeken a vasárnapokon második ünneplésként
    hozzáadjuk, "főünnep" típussal és 4-es ranggal. Advent, nagyböjt és húsvét
    vasárnapjain, illetve általános főünnepeken nem pótoljuk (ilyenkor át kellene
    helyezni). Az EXTRA_LOCAL_SOLEMNITIES helyi megjegyzéseit hétköznap is beírjuk.

    Args:
        calendar_day (Dict[str, Any]): A nap breviar adata
        celebrations (List[Dict[str, Any]]): A nap breviar ünneplései
        local_solemnities (Dict[str, Dict[str, Any]]): data_loader.loadLocalSolemnities eredménye

    Returns:
        List[Dict[str, Any]]: Az ünneplések, szükség esetén a helyi főünneppel bővítve
    """
    month_day = calendar_day['DateMonth'].zfill(2) + "-" + calendar_day['DateDay'].zfill(2)

    # Hétköznap is jelezzük a breviarból hiányzó helyi megjegyzést
    for celebration in celebrations:
        extra_type_local = EXTRA_LOCAL_SOLEMNITIES.get(month_day, {}).get(str(celebration['LiturgicalCelebrationName']))
        if extra_type_local and celebration['LiturgicalCelebrationTypeLocal'] is None:
            celebration['LiturgicalCelebrationTypeLocal'] = extra_type_local

    if calendar_day['DayOfWeek']['@Id'] != '0' or int(celebrations[0]['LiturgicalCelebrationLevel']) <= 4:
        return celebrations

    existing_names = [str(celebration['LiturgicalCelebrationName']) for celebration in celebrations]

    for name, local_solemnity in local_solemnities.get(month_day, {}).items():
        if name in existing_names:
            continue

        celebration = local_solemnity.copy()
        # A liturgikus idő adatai az adott évből kellenek
        for key in ['LiturgicalSeason', 'LiturgicalWeek', 'LiturgicalWeekOfPsalter', 'LiturgicalYearLetter']:
            celebration[key] = celebrations[0][key]
        celebration['LiturgicalCelebrationType'] = {'#text': 'főünnep', '@Id': '1'}
        celebration['LiturgicalCelebrationLevel'] = '4'
        celebrations = celebrations + [celebration]

    return celebrations


# Helyi ünnep rangja (breviar LiturgicalCelebrationLevel) -> (típus-id, típus neve).
# A rang a breviar skálájából jön: 4 helyi főünnep, 8 helyi ünnep, 11 helyi emléknap.
LOCAL_RANK_TYPES = {
    "4": ("1", "főünnep"),
    "8": ("2", "ünnep"),
    "11": ("3", "emléknap"),
    "12": ("4", "tetszés szerinti emléknap"),
    "13": ("0", "köznap"),  # rendnél elmaradó emléknap (RR-24)
}


def placeLabel(who: List[str]) -> str:
    """
    A helyek felsorolása emberi szövegként.

    >>> placeLabel(["Pécsi Egyházmegye"])
    'Pécsi Egyházmegye'
    >>> placeLabel(["Debrecen-Nyíregyháza", "Kaposvár", "Nagyvárad"])
    'Debrecen-Nyíregyháza, Kaposvár és Nagyvárad'
    """
    if len(who) <= 1:
        return ", ".join(who)
    return ", ".join(who[:-1]) + " és " + who[-1]


def resolveWho(who: List[str], celebration_name: str) -> List[str]:
    """
    A "@nev_elotag" jelölés helyére az ünneplés nevének a ':' előtti részét írja.

    >>> resolveWho(["@nev_elotag"], "Pozsony: a székesegyház felszentelése")
    ['Pozsony']
    >>> resolveWho(["Győri Egyházmegye"], "Bármi")
    ['Győri Egyházmegye']
    """
    prefix = celebration_name.split(":")[0].strip()
    return [prefix if w == "@nev_elotag" else w for w in who]


def localInfoText(name: str, who: List[str], note: Optional[str], rank_level: str) -> str:
    """
    A helyi ünneplés 'info' részének szövege. A szent neve az ünneplés nevéből jön,
    a rubrika (note) a mapping fájlból.

    >>> localInfoText("Szent Mór püspök", ["Pécsi Egyházmegye"], "az egyházmegye társvédőszentje", "4")
    'Pécsi Egyházmegye: Szent Mór püspök, az egyházmegye társvédőszentje; főünnep.'
    >>> localInfoText("Szent Ilona császárné", ["szlovákiai egyházmegyék"], None, "12")
    'Szlovákiai egyházmegyék: Szent Ilona császárné; tetszés szerinti emléknap.'
    >>> localInfoText("Pozsony: a székesegyház felszentelése", ["Pozsony"], None, "8")
    'Pozsony: A székesegyház felszentelése; ünnep.'
    """
    prefix = f"{who[0]}:" if who else ""
    if prefix and name.startswith(prefix):
        # A hely nevét az ünneplés neve elején nem ismételjük
        name = name[len(prefix):].strip()
        name = name[:1].upper() + name[1:]
    szoveg = f"{placeLabel(who)}: {name}"
    if note:
        szoveg += f", {note}"
    szoveg = szoveg[:1].upper() + szoveg[1:]
    return f"{szoveg}; {LOCAL_RANK_TYPES[rank_level][1]}."


def makeLocalCelebration(
    general: Dict[str, Any],
    name: str,
    who: List[str],
    scope: str,
    note: Optional[str],
    rank_level: str,
    order_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Helyi ünneplés a nap általános ünneplésének másolatából: a nevet, a rangot, a
    típust és a 'local' mezőt írja felül. Az olvasmány-kulcs (readingsId) öröklődik,
    mert a helyi ünneplés a nap kulcsát használja. Az eredeti dict nem módosul.

    >>> general = {"name": "Tours-i Szent Márton püspök", "level": "10", "celebrationType": "emléknap"}
    >>> helyi = makeLocalCelebration(general, "Tours-i Szent Márton püspök", ["Pécsi Egyházmegye"], "terület", "az egyházmegye társvédőszentje", "4")
    >>> (helyi["level"], helyi["celebrationType"], helyi["local"]["who"])
    ('4', 'főünnep', ['Pécsi Egyházmegye'])
    >>> general["level"]
    '10'
    """
    helyi = copy.deepcopy(general)
    helyi["name"] = name
    helyi["level"] = rank_level
    helyi["celebrationType"] = LOCAL_RANK_TYPES[rank_level][1]
    # A helyi ünneplést a 'local' mező írja le, a breviar szabad szövege
    # (és a rá épülő Hitvallás-következtetés) az általános elemen marad
    helyi["typeLocal"] = None
    helyi["local"] = {"scope": scope, "id": order_id, "who": who,
                      "note": localNote(note, rank_level)}
    return helyi


def localNote(note: Optional[str], rank_level: str) -> Optional[str]:
    """
    A rubrika (note) tisztítása: ha csak a rangot ismételné, nincs rá szükség.

    >>> localNote("tetszés szerinti emléknap", "12") is None
    True
    >>> localNote("az egyházmegye védőszentje", "4")
    'az egyházmegye védőszentje'
    """
    if note == LOCAL_RANK_TYPES.get(rank_level, ("", ""))[1]:
        return None
    return note


def localVariants(
    general: Dict[str, Any], mapping: Dict[str, Any]
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Egy átalakított ünneplés typeLocal szövegéből a helyi változatok leírása
    (a mapping a data_loader.loadLocalMapping eredménye).

    Egy változat: {"own": bool, "rank": szint, "hely": a mapping 'hely' bejegyzése}.
    - own=True: maga az elem a helyi ünneplés (a nyers szint 4/8/11, vagy 12 és
      a mapping nem ad rangot), csak a 'local' mezőt kell rátenni;
    - own=False: az általános elem másolataként jön létre, a mapping rangjával,
      de csak ha a típusa eltér az általánosétól (különben nem tér el semmiben).

    A második visszatérési érték a problémák listája (ismeretlen szöveg, rang nélküli
    szöveg általános elemen).

    >>> m = {"nem_helyi": set(), "helyi": {"Pécs": {"hely": [
    ...     {"scope": "terület", "who": ["Pécsi Egyházmegye"], "note": None, "rang": "4"}]}}}
    >>> v, p = localVariants({"name": "Szent Mór", "level": "10", "celebrationType": "emléknap", "typeLocal": "Pécs"}, m)
    >>> [(x["own"], x["rank"]) for x in v], p
    ([(False, '4')], [])
    >>> v, p = localVariants({"name": "Péter-Pál", "level": "3", "celebrationType": "főünnep", "typeLocal": "Pécs"}, m)
    >>> v, p
    ([], [])
    >>> v, p = localVariants({"name": "Szent Mór", "level": "4", "celebrationType": "főünnep", "typeLocal": "Pécs"}, m)
    >>> [(x["own"], x["rank"]) for x in v]
    [(True, '4')]
    >>> localVariants({"name": "X", "level": "10", "celebrationType": "emléknap", "typeLocal": "Ismeretlen"}, m)[1]
    ["Ismeretlen helyi szöveg (readings/helyi_unnepek.json): 'Ismeretlen' - X"]
    >>> m["nem_helyi"].add("Kiskarácsony")
    >>> localVariants({"name": "X", "level": "3", "celebrationType": "főünnep", "typeLocal": "Kiskarácsony"}, m)
    ([], [])
    """
    text = general.get("typeLocal")
    if not text or text in mapping["nem_helyi"]:
        return [], []
    bejegyzes = mapping["helyi"].get(text)
    if bejegyzes is None:
        return [], [f"Ismeretlen helyi szöveg (readings/helyi_unnepek.json): {text!r} - {general.get('name')}"]

    level = str(general["level"])
    variants: List[Dict[str, Any]] = []
    problems: List[str] = []
    for hely in bejegyzes["hely"]:
        rang = hely["rang"]
        if level in ("4", "8", "11") or (level == "12" and rang is None):
            if rang is not None and rang != level:
                continue  # a szöveg másik helyre vonatkozik, nem erre az elemre
            variants.append({"own": True, "rank": level, "hely": hely})
        elif rang is None:
            problems.append(f"Rang nélküli helyi szöveg általános elemen: {text!r} - {general.get('name')}")
        elif LOCAL_RANK_TYPES[rang][1] != general.get("celebrationType"):
            variants.append({"own": False, "rank": rang, "hely": hely})
    return variants, problems


def applyLocalCelebrations(
    celebrations: List[Dict[str, Any]], mapping: Dict[str, Any]
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Minden átalakított ünneplésre 'local' mezőt tesz (None, ha általános), a
    másolatként létrehozandó helyi ünnepléseket pedig hozzáadja. A sorrend: az
    általános ünneplések, a nyers adatban már helyi elemek, a létrehozott másolatok.
    Így a celebration[0] mindig általános (kivéve, ha a napon nincs általános elem).

    >>> m = {"nem_helyi": set(), "helyi": {"Pécs": {"hely": [
    ...     {"scope": "terület", "who": ["Pécsi Egyházmegye"], "note": "társvédő", "rang": "4"}]}}}
    >>> mor = {"name": "Szent Mór", "level": "10", "celebrationType": "emléknap", "typeLocal": "Pécs"}
    >>> lista, p = applyLocalCelebrations([mor], m)
    >>> [(c["name"], c["level"], c["local"] and c["local"]["who"]) for c in lista]
    [('Szent Mór', '10', None), ('Szent Mór', '4', ['Pécsi Egyházmegye'])]
    >>> p
    []
    """
    problems: List[str] = []
    general: List[Dict[str, Any]] = []
    own_items: List[Dict[str, Any]] = []
    copies: List[Dict[str, Any]] = []
    for cel in celebrations:
        variants, found = localVariants(cel, mapping)
        problems += found
        name = str(cel["name"])
        own = [v for v in variants if v["own"]]
        if own:
            hely = own[0]["hely"]
            cel["local"] = {"scope": hely["scope"], "id": hely.get("id"),
                            "who": resolveWho(hely["who"], name),
                            "note": localNote(hely["note"], own[0]["rank"])}
            own_items.append(cel)
        else:
            cel["local"] = None
            general.append(cel)
        for v in variants:
            if not v["own"]:
                hely = v["hely"]
                copies.append(makeLocalCelebration(
                    cel, name, resolveWho(hely["who"], name), hely["scope"],
                    hely["note"], v["rank"], hely.get("id")))
    if not general:
        problems.append(f"A napon nincs általános ünneplés, a sorrend változatlan: {celebrations[0].get('name')}")
        return celebrations + copies, problems
    return general + own_items + copies, problems


# --- Szerzetesrendi naptárak (RR-24, plans/2026-12-17-szerzetesrendi-naptarak.md) ---

# A nevek összevetésekor nem számító szavak (rang, hivatás, rendi toldalék)
_NAME_NOISE = re.compile(
    r"\b(szent|boldog|boldogságos|áldozópap(ok)?|pap|püspök|szűz|vértanúk?|szerzetes(nő)?|"
    r"egyháztanító|hitvalló|atyánk|atya|diakónus|király|apát|remete|pápa|"
    r"és|társai|vértanú|az?|i{1,3}\. rendből)\b", re.IGNORECASE)


def cleanName(raw: Any) -> Optional[str]:
    """
    Nyers breviar-név egyszerű szövegként (xmltodict-alak, HTML és sortörés nélkül).

    >>> cleanName({"#text": "De Brébeuf\\nSzent  János", "br": None})
    'De Brébeuf Szent János'
    >>> cleanName(None) is None
    True
    """
    if isinstance(raw, dict):
        raw = raw.get("#text")
    if raw is None:
        return None
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(raw))).strip()


def nameVariants(name: str) -> List[str]:
    """
    Egy ünneplés nevének összevethető magjai: a "Hely:" előtag és az első vessző
    utáni rész nélkül, illetve a zárójeles rész külön.

    >>> nameVariants("Szent Bonaventura, püspök és egyháztanító az I. Rendből")
    ['bonaventura']
    >>> nameVariants("Pasarét: a templom búcsúünnepe (Páduai Szent Antal)")
    ['templom búcsúünnepe', 'páduai antal']
    """
    name = re.sub(r"^[^:]+:", "", name)
    pieces = [re.sub(r"\([^)]*\)", " ", name).split(",")[0]] + re.findall(r"\(([^)]*)\)", name)
    cleaned = [re.sub(r"\s+", " ", _NAME_NOISE.sub(" ", p.lower())).strip(" .") for p in pieces]
    return [c for c in cleaned if c]


def sameSaint(a: str, b: str) -> bool:
    """
    Ugyanarról a szentről (ünnepről) szól-e a két név.

    >>> sameSaint("Szent Bonaventura, püspök és egyháztanító az I. Rendből", "Szent Bonaventura püspök és egyháztanító")
    True
    >>> sameSaint("Cortonai Szent Margit bűnbánó", "Nepomuki Szent János áldozópap és vértanú")
    False
    >>> sameSaint("Assisi Szent Ágnes, szűz A II. Rendből", "Skóciai Szent Margit")
    False
    >>> sameSaint("Loyolai Szent Ignác áldozópap és Jézus Társaságának alapítója", "Loyolai Szent Ignác áldozópap")
    True
    >>> sameSaint("Assisi Szent Klára, szűz a II. Rendből", "Szent Klára szűz")
    True
    >>> sameSaint("Szűz Mária, keresztények Segítsége", "Pazzi Szent Mária Magdolna szűz")
    False
    """
    for x in nameVariants(a):
        for y in nameVariants(b):
            words_x, words_y = set(x.split()), set(y.split())
            # Az egyik név szavai mind benne vannak a másikban, vagy nagyon hasonlítanak
            # (a puszta "Mária" túl általános: azzal csak a hasonlóság számít)
            shorter = min(words_x, words_y, key=len)
            contained = words_x <= words_y or words_y <= words_x
            if (contained and shorter != {"mária"}) or Levenshtein.ratio(x, y) > 0.65:
                return True
    return False


def sharesName(a: str, b: str) -> bool:
    """
    Van-e közös (legalább 4 betűs) tulajdonnév a két teljes névben.

    >>> sharesName("Keresztelő Szent Péter, Miki Pál és vértanú társai", "Miki Szent Pál és társai vértanúk")
    True
    >>> sharesName("Pirrotti Szent Pompilius, áldozópap", "Szent Bonaventura püspök és egyháztanító")
    False
    """
    words = [{w for w in re.findall(r"\w{4,}", _NAME_NOISE.sub(" ", n.lower()))} for n in (a, b)]
    return bool(words[0] & words[1])


def _rawKey(raw: Dict[str, Any]) -> Tuple[Optional[str], str]:
    return cleanName(raw['LiturgicalCelebrationName']), raw['LiturgicalCelebrationType']['#text']


def _sameKey(key: Tuple[Optional[str], str], keys: List[Tuple[Optional[str], str]]) -> bool:
    """Azonos név (írásjeltől és kis-nagybetűtől eltekintve) és típus van-e a listában."""
    def plain(k):
        return re.sub(r"\W+", " ", k[0] or "").strip().lower(), k[1]
    return plain(key) in [plain(k) for k in keys]


def compareOrderDay(
    base: List[Dict[str, Any]], order: List[Dict[str, Any]], order_id: str, decisions: Dict[Any, str]
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str]], bool]:
    """
    Egy nap nyers rendi ünnepléseinek összevetése az alap naptáréival.

    Returns:
        (új elemek, csak névben eltérők [(rendi név, alapnév)], csak hiány van-e).
        A csak névben eltérő valószínűleg hiba: nem új elem, hanem döntésre vár
        (decisions: (rend, név) -> "azonos" | "kulon").

    >>> def c(name, typ): return {"LiturgicalCelebrationName": name, "LiturgicalCelebrationType": {"#text": typ}}
    >>> names = lambda r: [x["LiturgicalCelebrationName"] for x in r[0]]
    >>> margit = [c("Cortonai Szent Margit", "emléknap")]
    >>> names(compareOrderDay([c(None, "féria"), c("Nepomuki Szent János", "tetszés szerinti emléknap")], margit, "ofm", {}))
    ['Cortonai Szent Margit']
    >>> names(compareOrderDay([c("Szent Antal", "emléknap")], [c("Szent Antal", "ünnep")], "ofm", {}))
    ['Szent Antal']
    >>> compareOrderDay([c("Kolbe", "emléknap")], [c("Kolbe", "emléknap")], "ofm", {})
    ([], [], False)
    >>> antal = [c("Antal", "emléknap")], [c("Antal az I. Rendből", "emléknap")]
    >>> compareOrderDay(*antal, "ofm", {})
    ([], [('Antal az I. Rendből', 'Antal')], False)
    >>> names(compareOrderDay(*antal, "ofm", {("ofm", "Antal az I. Rendből"): "kulon"}))
    ['Antal az I. Rendből']
    >>> names(compareOrderDay([c("Jolán", "emléknap")], [c(None, "féria"), c("Jolán", "tetszés szerinti emléknap")], "ofm", {}))
    [None, 'Jolán']
    >>> compareOrderDay([c(None, "féria"), c("X", "emléknap")], [c(None, "féria")], "ofm", {})
    ([], [], True)
    """
    base_keys = [_rawKey(b) for b in base]
    order_keys = [_rawKey(o) for o in order]
    missing = [k for k in base_keys if not _sameKey(k, order_keys)]
    new: List[Dict[str, Any]] = []
    name_only: List[Tuple[str, str]] = []
    decided = False
    for raw, (name, kind) in zip(order, order_keys):
        if _sameKey((name, kind), base_keys):
            continue
        twin = next(
            (b for b, b_kind in missing
             if name and b and b_kind == kind and
             (sameSaint if kind == "tetszés szerinti emléknap" else sharesName)(name, b)),
            None)
        if twin is not None:
            decision = decisions.get((order_id, name))
            if decision is None:
                name_only.append((name, twin))
            if decision != "kulon":
                decided = True
                continue
        new.append(raw)
    return new, name_only, bool(missing) and not new and not decided


def displacedChurchFeasts(
    calendar_day: Dict[str, Any],
    base: List[Dict[str, Any]],
    order: List[Dict[str, Any]],
    neighbours: List[Dict[str, List[Dict[str, Any]]]],
) -> List[Dict[str, Any]]:
    """
    Vasárnapra eső templomi főünnepek (szint 4) a rend szomszédos évi naptárából:
    a breviar ezeket vasárnap kihagyja. A szabály ugyanaz, mint az addLocalSolemnities-é.
    """
    if calendar_day['DayOfWeek']['@Id'] != '0' or int(base[0]['LiturgicalCelebrationLevel']) <= 4:
        return []
    seen = {cleanName(o['LiturgicalCelebrationName']) for o in order}
    year, month_day = int(calendar_day['DateISO'][:4]), calendar_day['DateISO'][4:]
    found = []
    for calendar in neighbours:
        for other_year in (year - 1, year + 1):
            for raw in calendar.get(f"{other_year}{month_day}", []):
                name = cleanName(raw['LiturgicalCelebrationName'])
                if raw['LiturgicalCelebrationLevel'] != '4' or name in seen:
                    continue
                seen.add(name)
                raw = raw.copy()
                for key in ['LiturgicalSeason', 'LiturgicalWeek', 'LiturgicalWeekOfPsalter', 'LiturgicalYearLetter']:
                    raw[key] = base[0][key]
                found.append(raw)
    return found


def makeOrderCelebration(
    raw: Dict[str, Any], calendar_day: Dict[str, Any], order: Dict[str, str], known_texts: Any
) -> Dict[str, Any]:
    """
    Nyers rendi elemből helyi ünneplés. A rang a típusból jön (a rendi fájl
    általános szinteket ír, pl. 7-es ünnepet, ez nálunk 8-as helyi ünnep). A "Hely: ..."
    nevű 4-es szintű elem egyetlen templomé, nem az egész rendé.
    """
    result = transformCelebration(raw, calendar_day)
    name = cleanName(raw['LiturgicalCelebrationName'])
    if name:
        result['name'] = result['title'] = name
    raw_level = str(result['level'])
    by_type = {kind: level for level, (_, kind) in LOCAL_RANK_TYPES.items()}
    result['level'] = by_type.get(result['celebrationType'], raw_level)

    # A már ismert egyházmegyei szöveg rendi elemen a forrás hibája
    text = cleanName(result['typeLocal'])
    note = None
    if text and text not in {cleanName(t) for t in known_texts}:
        note = text[:1].lower() + re.sub(r":\s*(\w)", lambda m: " " + m.group(1).lower(), text[1:])
    result['typeLocal'] = None

    if raw_level == "4" and name and ":" in name:
        result['local'] = {"scope": "templom", "id": order["id"], "who": [name.split(":")[0].strip()],
                           "note": f"{order['who'].lower()} temploma"}
    else:
        result['local'] = {"scope": "közösség", "id": order["id"], "who": [order["who"]], "note": note}
    return result


def addLocalInfoPart(celebration: Dict[str, Any]) -> None:
    """
    A helyi ünneplés 'parts' (és parts2) listájának elejére teszi az 'info' részt,
    ami megmondja, kié az ünneplés. Az olvasmányok keresése UTÁN kell hívni.
    Általános ünneplésen nem csinál semmit.

    >>> cel = {"name": "Szent Mór", "level": "4", "parts": [{"short_title": "evangélium"}],
    ...        "local": {"scope": "terület", "id": None, "who": ["Pécsi Egyházmegye"], "note": None}}
    >>> addLocalInfoPart(cel)
    >>> [p["short_title"] for p in cel["parts"]], cel["parts"][0]["text"]
    (['info', 'evangélium'], 'Pécsi Egyházmegye: Szent Mór; főünnep.')
    >>> altalanos = {"name": "X", "level": "10", "parts": [], "local": None}
    >>> addLocalInfoPart(altalanos)
    >>> altalanos["parts"]
    []
    """
    local = celebration.get("local")
    if not local:
        return
    text = localInfoText(str(celebration["name"]), local["who"], local["note"], str(celebration["level"]))
    info = {"short_title": "info", "title": "Helyi ünneplés", "text": text}
    for key in ("parts", "parts2"):
        value = celebration.get(key)
        if key == "parts" or isinstance(value, list):
            celebration[key] = [dict(info)] + (value if isinstance(value, list) else [])


def addCustomCelebrationstoBreviarData(lelki_batyu: Dict[str, Any]) -> None:
    """
    Speciális ünnepek szétbontása több részre.
    
    Vannak olyan nagy ünnepek, amelyeknek több ünneplése van.
    Például Karácsonynak van vigília mise, éjféli mise, pásztorok miséje
    és ünnepi mise. Ezeket egy ünnepből több ünneppé kell szétbontani.
    
    Ezzel a függvénnyel in-place módosítjuk a lelkiBatyu objektumot.
    
    Args:
        lelki_batyu (Dict[str, Any]): A napi lelki batyu adata (mit modify-olunk)
    
    Returns:
        None (az objektum in-place módosul)
    """
    # Az ünnepek, amelyeknek több ünneplésük van
    special_celebrations = {
        "Nagycsütörtök": [
            {"name": "Nagycsütörtök - Krizmaszentelési mise", "colorId": "2", "colorText": "fehér", "readingsId": "NAB064CsutortokKrizma"},
            {"name": "Nagycsütörtök, az utolsó vacsora emléknapja"}
        ],
        "Húsvétvasárnap, Krisztus feltámadása": [
            {"name": "Húsvétvasárnap, Urunk feltámadásának ünnepe - Húsvéti vigília", "readingsId": "HUS01v"},
            {"name": "Húsvétvasárnap, Urunk feltámadásának ünnepe"}
        ],
        "Urunk születése (Karácsony)": [
            {"name": "Urunk születése: Karácsony – Vigília mise"},
            {"name": "Karácsony – Éjféli mise"},
            {"name": "Urunk születése: Karácsony – Pásztorok miséje"},
            {"name": "Urunk születése: Karácsony – Ünnepi mise"}
        ],
        "Pünkösd": [
            {"name": "Pünkösd, vigília mise", "readingsId": "HUS083v"},
            {"name": "Pünkösdvasárnap"}
        ],
        "Szűz Mária az Egyház Anyja": [
            {"name": "Szűz Mária az Egyház Anyja"},
            {"name": "Votív mise a Szentlélekről", "title": "Votív mise a Szentlélekről"}
        ],
        "Keresztelő Szent János születése": [
            {"name": "Vigília - Keresztelő Szent János születése", "readingsId": "VIG06-24"},
            {"name": "Keresztelő Szent János születése"}
        ],
        "Szent Péter és Szent Pál apostolok": [
            {"name": "Vigília - Szent Péter és Szent Pál apostolok", "readingsId": "VIG06-29"},
            {"name": "Szent Péter és Szent Pál apostolok"}
        ],
        "Szűz Mária mennybevétele (Nagyboldogasszony)": [
            {"name": "Vigília - Szűz Mária mennybevétele (Nagyboldogasszony)", "readingsId": "VIG08-15"},
            {"name": "Szűz Mária mennybevétele (Nagyboldogasszony)"}
        ]
    }
    
    # Ünnepek feldolgozása
    celebrations = lelki_batyu.get('celebration', [])
    for celebration in celebrations:
        def sanitize(text) -> str:
            """
            Clean a celebration name: extract '#text' if xmltodict-style, remove HTML tags
            like <br/>, collapse whitespace and trim.
            """
            if isinstance(text, dict) and '#text' in text:
                text = text['#text']
            if text is None:
                return ''
            s = str(text)
            s = re.sub(r'<[^>]+>', ' ', s)          # strip HTML tags
            s = re.sub(r'\s+', ' ', s).strip()      # collapse whitespace
            return s

        # inside the loop in addCustomCelebrationstoBreviarData:
        celebration_name = sanitize(celebration.get('name', ''))
        celebration['name'] = celebration_name

        if celebration_name in special_celebrations:
            to_add = special_celebrations[celebration_name]
            
            # Új celebration-ök létrehozása az eredeti alapján
            new_celebrations = []
            for i in range(len(to_add)):
                new_celebration = celebrations[0].copy()
                
                # Az adott ünnep-variáció adatainak hozzáadása
                for key, value in to_add[i].items():
                    new_celebration[key] = value
                
                new_celebrations.append(new_celebration)
            
            # Az eredeti celebration listát helyettesítjük az új listával
            lelki_batyu['celebration'] = new_celebrations
            break


def clearYearIorII(celebration: Dict[str, Any]) -> None:
    """
    Év szerinti olvasmányok szűrése.
    
    A köznapokon az olvasmányok paritása szerint különböznek.
    Ez a függvény eldönti, hogy az aktuális nap I. vagy II. évi olvasmányokra
    szűkítsen, az I. évbelit vagy II. évbelit tartja meg, a másik eltávolítja.
    
    In-place módosítja a celebration objektumot.
    
    Args:
        celebration (Dict[str, Any]): Az ünnep adatai (már van benne yearParity)
    
    Returns:
        None (in-place módosítás)
    """
    if 'parts' not in celebration:
        return
    
    year_parity = celebration.get('yearParity')
    
    # Az olvasmányok feldolgozása
    for kid, part in enumerate(celebration['parts']):
        # Ha ez a rész egy lista (több opció közül egy)
        if not isinstance(part, dict):
            # Ez egy lista (pl. I. és II. év)
            to_remove = []
            
            for possibility in part:
                # Van-e "cause" (ok) mező, ami az éveket jelöli?
                if "cause" in possibility:
                    if (possibility["cause"] == "II. évben" and year_parity == "I"):
                        # II. évbeli, de I. év van - törlendő
                        to_remove.append(possibility)
                    elif (possibility["cause"] == "I. évben" and year_parity == "II"):
                        # I. évbeli, de II. év van - törlendő
                        to_remove.append(possibility)
            
            # Törlés
            for p in to_remove:
                part.remove(p)
            
            # Ha csak egy maradt, az már nem lista, hanem dict
            if len(part) == 1:
                celebration['parts'][kid] = part[0]
                # A "cause" mező már nem kell
                if "cause" in celebration['parts'][kid]:
                    celebration['parts'][kid].pop("cause")


def index_celebration_data(
    index_dayofweek: Dict[str, List[str]],
    index_readings_id: Dict[str, List[str]],
    index_name: Dict[str, List[str]],
    calendar_day: Dict[str, Any],
    lelki_batyu: Dict[str, Any]
) -> None:
    """
    Ünnepek indexelése gyors kereséshez.
    
    Ez a függvény indexeket épít az ünnepek keresésére:
    - nap/hét/szezon alapján
    - olvasmánykód alapján
    - ünnep neve alapján
    
    In-place módosítja az index szótárakat.
    
    Args:
        index_dayofweek: Index kereséshez season-week-dayofweek alapján
        index_readings_id: Index kereséshez readingsId alapján
        index_name: Index kereséshez ünnep neve alapján
        calendar_day: A nap adatai (DateISO)
        lelki_batyu: A napi lelki batyu adatai
    
    Returns:
        None (in-place módosítás)
    """
    date_iso = calendar_day.get('DateISO', '')
    
    celebrations = lelki_batyu.get('celebration', [])
    if not isinstance(celebrations, list):
        celebrations = [celebrations]
    
    for celebration in celebrations:
        # 1. Nap/hét/szezon index
        season = celebration.get("season")
        week = celebration.get('week')
        dayofweek = celebration.get('dayofWeek')
        
        if week is not None and dayofweek is not None:
            key = f"{season}-{week}-{dayofweek}"
            if key not in index_dayofweek:
                index_dayofweek[key] = []
            if date_iso not in index_dayofweek[key]:
                index_dayofweek[key].append(date_iso)
        
        # 2. Olvasmánykód index
        readings_id = celebration.get('readingsId')
        if readings_id:
            if readings_id not in index_readings_id:
                index_readings_id[readings_id] = []
            if date_iso not in index_readings_id[readings_id]:
                index_readings_id[readings_id].append(date_iso)
        
        # 3. Név index
        name = celebration.get('name')
        if name:
            if name not in index_name:
                index_name[name] = []
            if date_iso not in index_name[name]:
                index_name[name].append(date_iso)
