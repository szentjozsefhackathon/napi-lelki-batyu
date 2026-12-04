"""
parse_prayers.py - IDEIGLENES fejlesztő/kísérleti script: a
prayer_of_the_faithful parts nyers szövegének feldolgozása title/intro/
requests(lista)/outro szerkezetre, és jelentés arról, amit még nem
sikerült jól feldolgozni.

Jelenleg csak RIPORTOL, semmit nem ír vissza a JSON fájlokba - addig
finomítjuk, amíg minél kevesebb a sikertelen/gyanús eset.

Használat:
    python parse_prayers.py
"""

import json
import re

FILES = [
    "readings/szentek.json",
    "readings/vasA.json",
    "readings/vasB.json",
    "readings/vasC.json",
]

REFRAIN_PATTERN = re.compile(r'^Hívek:\s*Kérünk téged', re.IGNORECASE)
PAP_PATTERN = re.compile(r'^Pap:\s*(.*)$', re.DOTALL)
LEKTOR_PATTERN = re.compile(r'^Lektor:\s*(.*)$')
NUMBERED_PATTERN = re.compile(r'^\(?(\d+)\.?\s+(.*?)\)?$')


def split_logical_lines(text):
    """<br> a valódi tördelő; a beágyazott \\n csak sortörés-tördelés."""
    # OCR-hiba: néhány forrásban "Lektor: l." szerepel "Lektor: 1." helyett
    # (kis L az 1-es helyén).
    text = re.sub(r'(Lektor:\s*)[lI]\.', r'\g<1>1.', text)

    raw_chunks = text.split('<br>')
    lines = []
    for raw in raw_chunks:
        cleaned = re.sub(r'\s*\n\s*', ' ', raw).strip()
        if cleaned:
            lines.append(cleaned)

    # Önálló "Lektor:" jelző-sor (a tartalom csak a következő sorban van) -
    # egyesítjük a következővel, hogy a kérés-felismerés egységesen működjön.
    merged = []
    i = 0
    while i < len(lines):
        if lines[i].strip() == 'Lektor:' and i + 1 < len(lines):
            merged.append(f"Lektor: {lines[i + 1]}")
            i += 2
        else:
            merged.append(lines[i])
            i += 1
    return merged


_MARKER_ONLY = {'vagy:', 'vagy', '<i>vagy:</i>', '<i>vagy</i>'}


def looks_like_title(line):
    """
    Csupa nagybetűs (liturgikus kategória-) cím-sor felismerése, pl.
    "A VÉRTANÚKRÓL", "AZ EGYHÁZTANÍTÓKRÓL" - ez jelzi egy új alternatív
    blokk kezdetét, függetlenül attól, hogy van-e előtte "vagy" jelző.
    """
    letters = [c for c in line if c.isalpha()]
    if len(letters) < 4:
        return False
    upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
    return upper_ratio > 0.9


def split_alternative_blocks(lines):
    """
    Új alternatív blokkot nyit egy csupa nagybetűs cím-sor (lásd
    looks_like_title) - a "vagy:"/"vagy"/"<i>vagy:</i>" önálló jelző-
    sorokat egyszerűen elhagyjuk (a tényleges cím a következő sorban van).
    """
    blocks = []
    current = []
    for line in lines:
        if line.strip().lower() in _MARKER_ONLY:
            # önálló "vagy:" jelző - mindig új blokkot nyit, akár van külön
            # cím-sor utána, akár rögtön "Pap:" következik.
            if current:
                blocks.append(current)
            current = []
            continue

        stripped = re.sub(r'^vagy:?\s*', '', line, flags=re.IGNORECASE)
        starts_new = bool(current) and looks_like_title(stripped) and not PAP_PATTERN.match(line)
        if starts_new:
            blocks.append(current)
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append(current)
    return blocks


def parse_block(lines):
    """
    Egy blokk (egyetlen title/intro/requests/outro egység) feldolgozása.

    A kérések egyszerűen "ameddig számozott/Lektor: sor jön" - minden,
    ami utána következik, az outro, függetlenül attól, hogy van-e
    "Pap:" jelző előtte (néhány forrás-sor ezt elhagyja).

    Returns:
        (result_dict_or_None, hiba_szöveg_or_None)
    """
    pap_indices = [i for i, l in enumerate(lines) if PAP_PATTERN.match(l)]
    if not pap_indices:
        return None, "nincs 'Pap:' sor"

    first_pap = pap_indices[0]
    title = ' '.join(lines[:first_pap]).strip() or None
    if title:
        title = re.sub(r'^vagy:?\s*', '', title, flags=re.IGNORECASE).strip() or None

    request_start_indices = [
        i for i, l in enumerate(lines)
        if i > first_pap and (LEKTOR_PATTERN.match(l) or NUMBERED_PATTERN.match(l))
    ]
    if not request_start_indices:
        return None, "nincs Lektor:/számozott kérés"
    first_request = request_start_indices[0]

    intro_lines = lines[first_pap:first_request]
    intro = ' '.join(PAP_PATTERN.match(l).group(1) if PAP_PATTERN.match(l) else l for l in intro_lines).strip()

    idx = first_request
    requests = []
    while idx < len(lines):
        l = lines[idx]
        m = LEKTOR_PATTERN.match(l)
        if m:
            l = m.group(1)
        m2 = NUMBERED_PATTERN.match(l)
        if not m2:
            break
        requests.append(m2.group(2).strip())
        idx += 1

    if idx >= len(lines):
        return None, "nincs szöveg a kérések után (outro)"

    outro_lines = lines[idx:]
    outro = ' '.join(PAP_PATTERN.match(l).group(1) if PAP_PATTERN.match(l) else l for l in outro_lines).strip()

    # Védőháló: ha az outro-ba csúszott egy számmal kezdődő sor, az valószínűleg
    # egy kérés, amit a fenti ciklus (hibás/hiányzó tagolás miatt) nem vett fel.
    leaked = [l for l in outro_lines if re.match(r'^\(?\d+[.)]?\s', l) and not PAP_PATTERN.match(l)]

    result = {
        'title': title,
        'intro': intro,
        'requests': requests,
        'outro': outro,
    }
    warn = f"gyanúsan számmal kezdődő sor az outro-ban: {leaked!r}" if leaked else None
    return result, warn


def parse_prayer(text):
    lines = split_logical_lines(text)
    lines = [l for l in lines if not REFRAIN_PATTERN.match(l)]

    blocks = split_alternative_blocks(lines)

    results = []
    errors = []
    for block_lines in blocks:
        result, err = parse_block(block_lines)
        if result:
            results.append(result)
        if err:
            errors.append(err)

    if not results:
        return None, errors, len(blocks)

    if len(results) == 1:
        return results[0], errors, len(blocks)
    return results, errors, len(blocks)


def sanity_check(result):
    """
    Utólagos minőség-ellenőrzés egy sikeresen feldolgozott blokkon -
    olyan dolgokat keres, amik szerkezetileg "sikeresek" voltak, de
    gyanúsan néznek ki (maradék "Pap:"/"Lektor:"/"Hívek:" szöveg,
    üres mező, túl rövid kérés, le nem zárt HTML tag).

    Returns:
        List[str]: a talált gyanús jelenségek listája (üres, ha oké)
    """
    issues = []

    if not result['intro']:
        issues.append("üres intro")
    if not result['outro']:
        issues.append("üres outro")
    if not result['requests']:
        issues.append("nincs kérés")

    for field in ('title', 'intro', 'outro'):
        value = result.get(field) or ''
        if re.search(r'Pap:|Lektor:', value):
            issues.append(f"'{field}' mezőben maradék beszélő-jelölő")
        if re.search(r'Hívek:(?!\s*Ámen\b)', value):
            issues.append(f"'{field}' mezőben maradék beszélő-jelölő (Hívek:)")

    for req in result['requests']:
        if re.search(r'Pap:|Lektor:|Hívek:', req):
            issues.append(f"kérésben maradék beszélő-jelölő: {req[:50]!r}")
        if len(req) < 15:
            issues.append(f"gyanúsan rövid kérés: {req!r}")

    for field in ('title', 'intro', 'outro'):
        value = result.get(field) or ''
        open_tags = len(re.findall(r'<(?!br\b)(\w+)', value))
        close_tags = len(re.findall(r'</(\w+)>', value))
        if open_tags != close_tags:
            issues.append(f"'{field}' mezőben le nem zárt/pár nélküli HTML tag")

    return issues


def iter_entries(data):
    for key, val in data.items():
        items = val if isinstance(val, list) else [val]
        for item in items:
            if isinstance(item, dict):
                yield key, item


def main():
    total = 0
    ok_single = 0
    ok_multi = 0
    failed = 0
    warned = 0

    fail_examples = []
    warn_examples = []

    for fn in FILES:
        with open(fn, encoding="utf-8") as f:
            data = json.load(f)
        for key, entry in iter_entries(data):
            parts = entry.get("parts") or []
            for part in parts:
                if not (isinstance(part, dict) and part.get("short_title") == "prayer_of_the_faithful"):
                    continue
                total += 1
                text = part.get("text", "")
                result, errors, n_blocks = parse_prayer(text)

                label = f"{fn} :: {key} :: {entry.get('name','')}"

                if result is None:
                    failed += 1
                    fail_examples.append((label, errors, n_blocks))
                    continue

                if isinstance(result, list):
                    ok_multi += 1
                    sanity_issues = [i for r in result for i in sanity_check(r)]
                else:
                    ok_single += 1
                    sanity_issues = sanity_check(result)

                all_issues = list(errors) + sanity_issues
                if all_issues:
                    warned += 1
                    warn_examples.append((label, all_issues, result))

    print(f"Összesen: {total}")
    print(f"  Sikeres (1 blokk): {ok_single}")
    print(f"  Sikeres (több alternatív blokk): {ok_multi}")
    print(f"  Sikertelen: {failed}")
    print(f"  Sikeres, de figyelmeztetéssel: {warned}")

    if fail_examples:
        print(f"\n=== SIKERTELEN ESETEK ({len(fail_examples)}) ===")
        for label, errors, n_blocks in fail_examples:
            print(f"  {label}  [blokkok: {n_blocks}]  hibák: {errors}")

    if warn_examples:
        print(f"\n=== FIGYELMEZTETÉSSEL SIKERES ESETEK ({len(warn_examples)}, max 15 mutatva) ===")
        for label, errors, result in warn_examples[:15]:
            print(f"\n  {label}  hibák: {errors}")
            if isinstance(result, list):
                for i, r in enumerate(result):
                    print(f"    [{i}] title={r['title']!r}")
                    print(f"        requests={r['requests']}")
            else:
                print(f"    title={result['title']!r}")
                print(f"    requests={result['requests']}")


if __name__ == "__main__":
    main()
