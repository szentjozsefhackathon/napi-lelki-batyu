"""
split_prefaciok - a readings/*.json prefáció-tételeinek strukturált felbontása (T-4, #68).

Eddig egy prefáció egyetlen `text` volt, benne a fejléc (misekönyvi oldal,
cím, alcím, "mikor mondjuk"), az állandó párbeszéd és a törzs egybekeverve.
A szkript ezt mezőkre bontja:

    {"short_title": "prefáció",
     "title":    "I. adventi prefáció",          # cím, sorszámmal
     "subtitle": "Krisztus kettős eljövetele",   # téma-sor, ha van
     "page":     "428",                          # misekönyv oldala (szövegként)
     "usage":    "Advent első vasárnapjától ...", # mikor szokás mondani
     "text":     "(Mert) Valóban méltó ..."}     # a törzs, minimális HTML-lel

Az állandó párbeszéd ("Az Úr legyen veletek ... Méltó és igazságos.") NEM
kerül az adatba; a generátor (lib/part_processor.py) teszi vissza a kimenet
`text`-jének elejére.

Ami hivatkozás csak ("Évközi I-VIII. prefáció, Misekönyv 447-454. oldal"),
az `title` + `page` marad, `text` nélkül.

Használat (a repó gyökeréből):

    python3 split_prefaciok.py            # csak kiírja, mit csinálna
    python3 split_prefaciok.py --lista    # a különböző szövegek új alakja
    python3 split_prefaciok.py --apply    # átírja a readings/*.json fájlokat

Idempotens: amelyik prefációnak már van `title`, `page`, `usage` vagy
`subtitle` mezője, azt nem bántja. Amit nem tud biztosan szétvágni (és nincs
rá kézi felülírás az OVERRIDES táblában), azt NEM módosítja, hanem kilistázza.

Doctestek: python3 -m doctest split_prefaciok.py
"""

import argparse
import hashlib
import json
import re
import sys
from collections import OrderedDict

FILES = ["szentek", "vasA", "vasB", "vasC", "olvasmanyok"]
READINGS_DIR = "readings/"

# --- Állandó részek ---------------------------------------------------------

# Az állandó párbeszéd: az "Az Úr legyen veletek" (esetleg ℟. jellel) elejétől
# a "Méltó és igazságos" végéig. A HTML-je szövegenként más (<br> helye, tab,
# ℟/℣), a tartalma mindig ugyanaz - ezt ellenőrizzük is (_dialogue_ok).
DIALOGUE_RE = re.compile(
    r"(?:℟\.\s*)?Az Úr legyen veletek.*?Méltó és igazságos[.!]?(?:\s*<br>)?",
    re.DOTALL,
)

# Ha egy tételben több prefáció van egymás után, ezeknél a jelzéseknél vágjuk
# szét (a jelzés maga a második prefáció fejlécének elejére kerül, kivéve a
# "vagy:" feliratot, ami eldobandó).
SPLIT_RE = re.compile(
    r"<br><br>\s*(?=II\. PREFÁCIÓ)"
    r"|<br><br>\s*<i>vagy:<br>\s*",
)

# Elírások, amik a törzsben vagy a fejlécben tévesek. (régi, új)
TEXT_FIXES = [
    ("û", "ű"), ("Û", "Ű"), ("ô", "ő"), ("Ô", "Ő"),
    ("igazsákos", "igazságos"),
    ("megkeresztelkedéséröl", "megkeresztelkedéséről"),
    ("Ö megadja nekünk", "Ő megadja nekünk"),
    ("<>", "<br>"),
]

# A törzs végéről levágandó, nem a prefációhoz tartozó sorok.
BODY_TRAILERS = [
    re.compile(r"\s*<br>\s*Szent vagy, szent vagy, szent vagy, \.\.\.\s*$"),
]
# A törzs végén álló megjegyzés, ami valójában "mikor mondjuk" jellegű: a
# `usage` mezőbe kerül.
USAGE_TRAILER_RE = re.compile(r"\s*(?:<br>\s*)+<i>(Ha nem .*?)</i>\s*$", re.DOTALL)

# Oldalszám a fejlécben: "Misekönyv 440. oldal", "440-444. oldal",
# "430–432. o.", "2022-es Misekönyv 428. oldal"; az ünnepélyes dallam oldala
# a `page`-be kerül ("440; ünnepélyes dallammal 1066").
PAGE_RE = re.compile(
    r"(?:(?:\d{4}-es\s+)?Misekönyv\s+)?"
    r"(?P<page>\d+(?:\s*[–-]\s*\d+)?)\.\s*(?:oldal|o\.)"
    r"(?:\s*,?\s*[Üü]nnepélyes\s+dallammal,?\s*(?P<melody>\d+)\.\s*(?:oldal|o\.))?"
)

# A prefáció törzse mindig így kezdődik (a párbeszéd után).
BODY_START = ("(Mert) Valóban", "Valóban")

USAGE_RE = re.compile(r"^(?:\d+\.\s*)?A következő prefációt")
NOTE_RE = re.compile(r"^A misekönyv ")

# Kézi felülírások a szabálytalan esetekre. Kulcs: az EREDETI text sha1-ének
# első 8 jegye (lásd --lista); érték: prefációnként egy részleges szótár, ami
# az automatikus eredményre rákerül (None érték törli a mezőt).
OVERRIDES = {
    # 03-19 Szent József: elöl egy "(és téged Szent József ünnepén)" betoldás-
    # jelzés áll, az nem cím.
    "777b7b12": [{
        "title": "Szent Józsefről, a Boldogságos Szűz Mária jegyeséről",
        "subtitle": "Szent József küldetése",
    }],
    # 07-02, 09-08, 10-08: "I. vagy II. Mária-prefáció" hivatkozások; a
    # második oldalszám a címsorban maradt volna.
    "1d47bf3e": [{
        "title": "I. vagy II. prefáció a Boldogságos Szűz Máriáról "
                 "(Szűz Mária látogatásának ünnepén)",
        "page": "457 (I.); 458 (II.)",
    }],
    "5b12b2ab": [{
        "title": "I. vagy II. prefáció a Boldogságos Szűz Máriáról "
                 "(és a Boldogságos, mindenkor Szűz Mária születésének ünnepén)",
        "page": "457 (I.); 458 (II.)",
    }],
    "c80bd418": [{
        "title": "I. vagy II. prefáció a Boldogságos Szűz Máriáról "
                 "(és a Boldogságos, mindenkor Szűz Máriának ünnepén)",
        "page": "457 (I.); 458 (II.)",
    }],
    # 11-30 apostolok: az első fejlécében nincs cím, csak a téma-sor - a
    # cím a másodikkal azonos írásmódú ("PREFÁCIÓ AZ APOSTOLOKRÓL II.").
    "b443482c": [
        {"title": "Prefáció az apostolokról I.",
         "subtitle": "Az apostolok Isten népének pásztorai"},
        {"title": "Prefáció az apostolokról II."},
    ],
    # Karácsonyi II. és III.: az elöl álló "Karácsonyi prefációk, 430–432. o."
    # a három karácsonyi prefáció közös oldalszáma, nem cím.
    "19808f48": [{
        "title": "II. karácsonyi prefáció",
        "subtitle": "A világ helyreállítása a megtestesülésben",
    }],
    "43224049": [{
        "title": "III. prefáció Urunk születéséről",
        "subtitle": "Titokzatos csere az Ige megtestesülésében",
    }],
    # szentek.json 12-17..12-24 és 12-25..: a forrásban nincs kiírt sorszám,
    # a testvértételek (vasA ADV03, illetve a 12-25 másik példánya) alapján
    # a II. adventi, illetve az I. karácsonyi prefáció.
    "d7e9123a": [{
        "title": "II. adventi prefáció",
        "subtitle": "Krisztus kettős várása",
    }],
    "c311594a": [{
        "title": "I. prefáció Urunk születéséről",
        "subtitle": "Krisztus a fény",
    }],
}


# --- Segédfüggvények --------------------------------------------------------

def text_key(text):
    """Az eredeti szöveg rövid azonosítója az OVERRIDES táblához.

    >>> text_key("abc")
    'a9993e36'
    """
    return hashlib.sha1(text.encode("utf8")).hexdigest()[:8]


def fix_text(text):
    """Ismert elírások javítása (kódolási hibák, gépelési hibák).

    >>> fix_text("SZÛZ MÁRIA, igazsákos")
    'SZŰZ MÁRIA, igazságos'
    """
    for old, new in TEXT_FIXES:
        text = text.replace(old, new)
    return text


_PROPER = re.compile(
    r"\b(boldogságos|szűz|mári\w*|urunk\w*|józsef\w*|krisztus\w*|jézus\w*)\b"
)


def sentence_case(line):
    """Csupa nagybetűs sor mondatszerű írásmódra; a vegyes sorhoz nem nyúl.

    >>> sentence_case("I. PREFÁCIÓ A BOLDOGSÁGOS SZŰZ MÁRIÁRÓL")
    'I. prefáció a Boldogságos Szűz Máriáról'
    >>> sentence_case("KARÁCSONYI II. PREFÁCIÓ")
    'Karácsonyi II. prefáció'
    >>> sentence_case("Krisztus Királyról")
    'Krisztus Királyról'
    """
    if not any(c.isalpha() for c in line) or line != line.upper():
        return line
    low = line.lower()
    low = re.sub(r"\b[ivx]+\b", lambda m: m.group(0).upper(), low)
    low = _PROPER.sub(lambda m: m.group(0).capitalize(), low)
    # az első betű nagy, kivéve ha római szám áll elöl (az már nagy)
    return low[:1].upper() + low[1:]


def clean_header_line(line, keep_period=False):
    """Egy fejlécsor megtisztítása: HTML-tagek ki, elválasztók le, szóköz egy.

    A cím/alcím végi pontját levágjuk (egységesen), a "mikor mondjuk"
    mondatét megtartjuk (keep_period=True). A cím első betűje nagy lesz.

    >>> clean_header_line("<i>A vakon születettről</i> -")
    'A vakon születettről'
    >>> clean_header_line("<li>Krisztus, a népek világossága")
    'Krisztus, a népek világossága'
    >>> clean_header_line("<i>az Úr színeváltozásáról </i> - .")
    'Az Úr színeváltozásáról'
    >>> clean_header_line("A mondat.", keep_period=True)
    'A mondat.'
    """
    line = re.sub(r"</?(?:i|b|li)>", "", line)
    line = re.sub(r"\s+", " ", line).strip()
    if keep_period:
        return line.strip(" ,;:-–—")
    line = line.strip(" ,;:-–—.")
    return line[:1].upper() + line[1:]


def header_pieces(header):
    """A fejléc sorokra bontása (<br> mentén), üres sorok nélkül.

    >>> header_pieces("<i>Cím<br>\\nMisekönyv 1. o.<br>\\n\\n58. A következő</i>")
    ['<i>Cím', 'Misekönyv 1. o.', '58. A következő</i>']
    """
    pieces = re.split(r"<br>", header)
    out = []
    for p in pieces:
        p = re.sub(r"\s+", " ", p).strip()
        if re.sub(r"</?(?:i|b|li)>", "", p).strip():
            out.append(p)
    return out


def parse_header(header):
    """A fejléc mezőkre bontása: (mezők, problémák).

    >>> f, p = parse_header("Misekönyv 638. oldal<br>\\n<i>Az Előhírnök küldetése.</i><br>\\n")
    >>> dict(f), p
    ({'title': 'Az Előhírnök küldetése', 'page': '638'}, [])
    >>> f, p = parse_header("<i>I. Húsvéti prefáció</i> - Misekönyv 440. oldal, ünnepélyes dallammal, 1066. oldal<br>")
    >>> f['title'], f['page']
    ('I. Húsvéti prefáció', '440; ünnepélyes dallammal 1066')
    >>> f, p = parse_header("<i>A</i><br>B<br>C<br>D")
    >>> len(p)
    1
    """
    fields = OrderedDict()
    problems = []
    candidates = []
    usage_parts = []
    for piece in header_pieces(header):
        m = PAGE_RE.search(piece)
        if m:
            page = re.sub(r"\s*[–-]\s*", "–", m.group("page"))
            if m.group("melody"):
                page += f"; ünnepélyes dallammal {m.group('melody')}"
            if "page" in fields:
                problems.append(f"két oldalszám: {piece!r}")
            fields["page"] = page
            piece = piece[:m.start()] + piece[m.end():]
        line = clean_header_line(piece, keep_period=True)
        if not line:
            continue
        if USAGE_RE.match(line):
            usage_parts.append(re.sub(r"^\d+\.\s*", "", line))
        elif NOTE_RE.match(line):
            usage_parts.insert(0, line)
        else:
            candidates.append(sentence_case(clean_header_line(piece)))
    if len(candidates) > 2:
        problems.append(f"több mint két cím/alcím sor: {candidates!r}")
    else:
        if candidates:
            fields["title"] = candidates[0]
        if len(candidates) == 2:
            fields["subtitle"] = candidates[1]
    if usage_parts:
        fields["usage"] = " ".join(usage_parts)
    # a mezők rendezett sorrendben
    order = ["title", "subtitle", "page", "usage"]
    return OrderedDict((k, fields[k]) for k in order if k in fields), problems


def _dialogue_ok(dialogue):
    """Tényleg az állandó párbeszéd az, amit kivágtunk?

    >>> _dialogue_ok("Az Úr legyen veletek. H.: És a te lelkeddel.<br>Emeljük föl szívünket. H.: Fölemeltük az Úrhoz.<br>Adjunk hálát Urunknak, Istenünknek. H.: Méltó és igazságos.")
    True
    >>> _dialogue_ok("Az Úr legyen veletek. Méltó és igazságos.")
    False
    """
    plain = re.sub(r"\s+", " ", dialogue)
    return "Emeljük föl" in plain and "Adjunk hálát" in plain


def split_one(text):
    """Egyetlen prefáció-szöveg (több prefáció esetén: részek listája) bontása.

    Visszatér: (prefációk listája, problémák). Egy prefáció egy rendezett
    szótár: title/subtitle/page/usage/text.

    >>> r, p = split_one("Évközi I-VIII. prefáció, Misekönyv 447-454. oldal")
    >>> r, p
    ([OrderedDict({'title': 'Évközi I-VIII. prefáció', 'page': '447–454'})], [])
    >>> t = "<i>Cím</i><br>\\nAz Úr legyen veletek.<br>\\n  H.: És a te lelkeddel.<br>\\nEmeljük föl szívünket.<br>\\n  H.: Fölemeltük az Úrhoz.<br>\\nAdjunk hálát Urunknak, Istenünknek.<br>\\n  H.: Méltó és igazságos.<br>\\n\\n(Mert) Valóban méltó\\nés igazságos."
    >>> r, p = split_one(t)
    >>> r[0]['title'], r[0]['text'], p
    ('Cím', '(Mert) Valóban méltó\\nés igazságos.', [])
    """
    text = fix_text(text)
    results = []
    problems = []
    for chunk in SPLIT_RE.split(text):
        dm = DIALOGUE_RE.search(chunk)
        if dm:
            if not _dialogue_ok(dm.group(0)):
                problems.append("a párbeszéd nem a szokásos")
            header = chunk[:dm.start()]
            body = chunk[dm.end():]
        else:
            header, body = chunk, ""
        fields, header_problems = parse_header(header)
        problems.extend(header_problems)

        body = body.strip()
        body = re.sub(r"^(?:<br>\s*)+", "", body)
        for trailer in BODY_TRAILERS:
            body = trailer.sub("", body)
        um = USAGE_TRAILER_RE.search(body)
        if um:
            extra = re.sub(r"\s+", " ", um.group(1)).strip()
            fields["usage"] = (fields.get("usage", "") + " " + extra).strip()
            body = body[:um.start()]
        body = re.sub(r"(?:\s*<br>)+\s*$", "", body).strip()
        if body:
            if not body.startswith(BODY_START):
                problems.append(f"a törzs szokatlanul kezdődik: {body[:40]!r}")
            fields["text"] = body
        elif dm:
            problems.append("üres törzs")
        results.append(fields)
    return results, problems


def _plain(text):
    """Tagek és minden szóköz nélküli alak - összehasonlításhoz.

    >>> _plain("a <br>\\n b")
    'ab'
    """
    return re.sub(r"\s+", "", re.sub(r"</?[a-z]+>", "", text))


def apply_override(key, results):
    """A kézi felülírás (OVERRIDES) ráhúzása az automatikus eredményre."""
    override = OVERRIDES.get(key)
    if override is None:
        return results, False
    out = []
    for i, fields in enumerate(results):
        fields = OrderedDict(fields)
        for k, v in (override[i] if i < len(override) else {}).items():
            if v is None:
                fields.pop(k, None)
            else:
                fields[k] = v
        out.append(fields)
    return out, True


def build_parts(results):
    """Az eredmény-szótárakból part-szótárak (short_title elöl)."""
    parts = []
    for fields in results:
        part = OrderedDict([("short_title", "prefáció")])
        part.update(fields)
        parts.append(part)
    return parts


def already_structured(part):
    """Kész-e már a tétel? (Van fejléc-mező, vagy a text már a törzzsel indul -
    ez utóbbi a fejléc nélküli prefációk esete.)

    >>> already_structured({"short_title": "prefáció", "title": "X"})
    True
    >>> already_structured({"short_title": "prefáció", "text": "(Mert) Valóban méltó"})
    True
    >>> already_structured({"short_title": "prefáció", "text": "Misekönyv 1. oldal"})
    False
    """
    if any(k in part for k in ("title", "subtitle", "page", "usage")):
        return True
    return part.get("text", "").startswith(BODY_START)


# --- Bejárás ----------------------------------------------------------------

def convert_node(node, report, in_alternatives=False):
    """Rekurzívan átalakítja a fában a prefáció-tételeket (helyben).

    Egy lista elemeként álló, több prefációra bomló tétel alternatíva-listává
    válik (a meglévő mechanizmus: part-ok listája); egy alternatíva-listán
    belül a részek laposan beszúródnak.
    """
    if isinstance(node, list):
        new_items = []
        for item in node:
            if (isinstance(item, dict) and item.get("short_title") == "prefáció"
                    and "text" in item and not already_structured(item)):
                parts = convert_part(item, report)
                if parts is None:
                    new_items.append(item)
                elif len(parts) == 1 or in_alternatives:
                    new_items.extend(parts)
                else:
                    new_items.append(parts)
            elif isinstance(item, list):
                new_items.append(convert_node(item, report, True))
            else:
                convert_node(item, report, False)
                new_items.append(item)
        node[:] = new_items
        return node
    if isinstance(node, dict):
        for value in node.values():
            if isinstance(value, (list, dict)):
                convert_node(value, report, False)
    return node


def convert_part(part, report):
    original = part["text"]
    key = text_key(original)
    results, problems = split_one(original)
    # Biztonsági ellenőrzés: a kivágott törzs szó szerint az eredetiből való
    # (a javított elírásokat leszámítva) - ha nem, nem nyúlunk a tételhez.
    plain_original = _plain(fix_text(original))
    for fields in results:
        if "text" in fields and _plain(fields["text"]) not in plain_original:
            problems.append("a törzs nem szó szerinti része az eredetinek")
    results, overridden = apply_override(key, results)
    entry = report.setdefault(key, {"original": original, "count": 0,
                                    "results": results, "problems": problems,
                                    "overridden": overridden})
    entry["count"] += 1
    if problems and not overridden:
        return None
    return build_parts(results)


def load(name):
    with open(READINGS_DIR + name + ".json", encoding="utf8") as f:
        return json.load(f)


def dump(name, data):
    # a readings_cleaner.py formátuma: indent=4, nem-ASCII jelek megtartva
    with open(READINGS_DIR + name + ".json", "w", encoding="utf8") as f:
        f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--apply", action="store_true",
                    help="átírja a readings/*.json fájlokat (alapból csak kiír)")
    ap.add_argument("--lista", action="store_true",
                    help="kiírja a különböző szövegek új alakját")
    args = ap.parse_args(argv)

    report = OrderedDict()
    total_changed = 0
    for name in FILES:
        data = load(name)
        before = json.dumps(data, ensure_ascii=False)
        convert_node(data, report)
        changed = json.dumps(data, ensure_ascii=False) != before
        if changed:
            total_changed += 1
            if args.apply:
                dump(name, data)
                print(f"{name}.json átírva")

    items = sum(e["count"] for e in report.values())
    bad = [e for e in report.values() if e["problems"] and not e["overridden"]]
    print(f"{items} nem-strukturált prefáció-tétel, {len(report)} különböző szöveg, "
          f"{len(bad)} nem illeszkedik (az OVERRIDES táblába kell)")

    if args.lista or bad:
        for key, e in report.items():
            if not args.lista and key not in {text_key(b['original']) for b in bad}:
                continue
            flag = "PROBLÉMA" if e["problems"] and not e["overridden"] else "ok"
            print(f"\n=== {key} ×{e['count']} [{flag}]")
            for p in e["problems"]:
                print("  ! " + p)
            for r in e["results"]:
                short = OrderedDict(r)
                if "text" in short:
                    short["text"] = short["text"][:50].replace("\n", " ") + "…"
                print("  " + json.dumps(short, ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
