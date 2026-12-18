"""
split_enekek - a readings/*.json kezdőének és áldozási ének tételeinek
strukturált felbontása.

Eddig egy ének egyetlen `text` volt, benne a "Misekönyv N. oldal" előtag, a
záró bibliai hivatkozás és - ha több ének közül lehet választani - a "vagy"
elválasztó. A szkript ezt mezőkre bontja:

    {"short_title": "kezdőének",
     "ref":  "Vö. Zsolt 22,5",                 # a záró zárójeles hivatkozás
     "cause": "A évben",                       # (csak ha dőlt feltétel-címke előzte meg)
     "text": "Asztalt terítettél nekem, ..."}  # a szöveg, a hivatkozás nélkül

- a "Misekönyv N. oldal" előtag eldobásra kerül (nem mentjük);
- a hivatkozás a `ref`-be kerül, "Vö." előtaggal együtt, ha volt;
- ahol "vagy"-gyal több ének áll, ott beágyazott lista (alternatíva) lesz,
  mint a prefációknál.

Használat (a repó gyökeréből):

    python3 split_enekek.py            # csak kiírja, mit csinálna
    python3 split_enekek.py --lista    # minden átalakított tétel új alakja
    python3 split_enekek.py --apply    # átírja a readings/*.json fájlokat

Idempotens. Amit nem tud biztosan szétvágni, azt NEM módosítja, hanem
kilistázza (kézi felülírás: az OVERRIDES táblában).

Doctestek: python3 -m doctest split_enekek.py
"""

import argparse
import json
import re
import sys
from collections import OrderedDict

from split_prefaciok import fix_text, text_key

FILES = ["szentek", "vasA", "vasB", "vasC", "olvasmanyok"]
READINGS_DIR = "readings/"
KINDS = ("kezdőének", "áldozási ének")

# "Misekönyv 368. oldal<br>" (esetleg "2022-es", oldaltartomány, elírt
# "Miskeönyv"), a szöveg vagy egy "vagy" utáni rész elején.
PAGE_PREFIX = re.compile(
    r"^\s*(?:<i>\s*)?(?:\d{4}-es\s+)?Mis\w{2,6}nyv\s+\d+(?:\s*[–-]\s*\d+)?\s*\.?\s*oldal\s*"
    r"(?:</i>)?\s*(?:<br>)?\s*"
)

# Dőlt feltétel-címke az ének előtt: "<i>A évben</i><br>", "<i>Reggeli misén</i><br>".
# A `cause` mezőbe kerül (mint a többi alternatívánál); a végi oldalszám ("..., 761.") nem kell.
LABEL_PREFIX = re.compile(r"^\s*<i>\s*(?P<label>[^<]{1,160}?)\s*</i>\s*(?:<br>\s*)*")

# A "vagy" elválasztó: <i>Vagy:</i>, <i>vagy</i>, "<i>Vagy </i>", előtte-utána <br>.
VAGY = re.compile(
    r"(?:\s*<br>)*\s*<i>\s*[Vv]{1,2}agy\s*:?\s*</i>\s*:?\s*(?:<br>\s*)*"
)

# Két ének közötti határ, ha a következőt dőlt címke vezeti be ("vagy" nélkül).
LABEL_BOUNDARY = re.compile(
    r"(?:\s*<br>)+\s*(?=<i>(?![^<]*[Mm]is\w{2,6}nyv)(?![^<]*[Vv]agy)[^<]{1,160}</i>\s*<br>)"
)

# Záró zárójeles bibliai hivatkozás: "(Zsolt 65,4)", "(Vö. Mal 3,1; 1Krón 19,12)",
# "(Vö. Jn 6,51[52])". A belseje: [Vö.] könyvrövidítés + fejezet, majd számok/jelek.
REF_AT_END = re.compile(
    r"\(\s*(?P<ref>(?:[Vv]ö\.?\s*)?\d?\s?[A-ZÁÉÍÓÖŐÚÜŰ][A-Za-záéíóöőúüűÁÉÍÓÖŐÚÜŰ]{1,9}\s+\d[\w,.;:\-–\[\]\s]*?)\s*\)\s*$"
)

# Kézi felülírások a szabálytalan esetekre. Kulcs: az EREDETI text sha1-ének
# első 8 jegye (lásd --lista); érték: énekenként egy részleges szótár
# ({"ref": ..., "text": ...}), ami az automatikus eredményre rákerül
# (None érték törli a mezőt).
OVERRIDES = {}


def clean_text(text):
    """Egy ének szövegének tisztítása: sor végi szóköz le, szélső <br>/üres sor le.

    >>> clean_text("<br>\\nAz Úr  pásztorom. \\nNem szűkölködöm.  <br>\\n")
    'Az Úr  pásztorom.\\nNem szűkölködöm.'
    """
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"[ \t]+$", "", text, flags=re.M)
    text = re.sub(r"^(?:\s*<br>)+", "", text.strip())
    text = re.sub(r"(?:<br>\s*)+$", "", text.strip())
    return text.strip()


def split_ref(text):
    """A záró hivatkozás leválasztása: (szöveg, ref vagy None).

    >>> split_ref("Asztalt terítettél nekem.\\n(Vö. Zsolt 22,5) ")
    ('Asztalt terítettél nekem.', 'Vö. Zsolt 22,5')
    >>> split_ref("Jézus Krisztus ugyanaz. (Zsid 13,8)\\n")
    ('Jézus Krisztus ugyanaz.', 'Zsid 13,8')
    >>> split_ref("Senki sem szeret jobban (az Úr).")
    ('Senki sem szeret jobban (az Úr).', None)
    >>> split_ref("Míg kövezték. (ApCsel 7,58)")
    ('Míg kövezték.', 'ApCsel 7,58')
    >>> split_ref("(vö. 1Kor 11,26)")
    ('', 'Vö. 1Kor 11,26')
    """
    text = clean_text(text)
    m = REF_AT_END.search(text)
    if not m:
        return text, None
    ref = re.sub(r"\s+", " ", m.group("ref")).strip()
    ref = re.sub(r"^[Vv]ö\.?\s*", "Vö. ", ref)
    return clean_text(text[:m.start()]), ref


def split_one(text):
    """Egy ének-szöveg bontása: énekek listája [{"text":..., "ref":...?}].

    >>> split_one("Misekönyv 368. oldal<br>\\nAz egész föld imádjon téged. (Zsolt 65,4)")
    [OrderedDict({'text': 'Az egész föld imádjon téged.', 'ref': 'Zsolt 65,4'})]
    >>> r = split_one("A (Zsolt 22,5)\\n<br>\\n<i>Vagy</i><br>\\nB (1Jn 4,16)")
    >>> [(p['text'], p['ref']) for p in r]
    [('A', 'Zsolt 22,5'), ('B', '1Jn 4,16')]
    >>> split_one("Egyszerű szöveg.")
    [OrderedDict({'text': 'Egyszerű szöveg.'})]
    >>> r = split_one("<i>A évben</i><br>\\nX (Lk 1,1)\\n<br>\\n<i>B évben</i><br>\\nY (Lk 2,2)")
    >>> [(p['cause'], p['text'], p['ref']) for p in r]
    [('A évben', 'X', 'Lk 1,1'), ('B évben', 'Y', 'Lk 2,2')]
    >>> split_one("<i>Misekönyv 402. oldal</i><br\\n>Szöveg.")
    [OrderedDict({'text': 'Szöveg.'})]
    """
    text = fix_text(text)
    text = re.sub(r"<br\s*/?\s*>", "<br>", text)
    chunks = [c for vagy in VAGY.split(text) for c in LABEL_BOUNDARY.split(vagy)]
    out = []
    for chunk in chunks:
        if not chunk.strip():
            continue
        chunk = PAGE_PREFIX.sub("", chunk)
        label = None
        m = LABEL_PREFIX.match(chunk)
        if m:
            label = re.sub(r"[,\s]*\d+\.\s*$", "", m.group("label")).strip()
            chunk = chunk[m.end():]
        body, ref = split_ref(chunk)
        item = OrderedDict([("text", body)])
        if label:
            item["cause"] = label
        if ref:
            item["ref"] = ref
        out.append(item)
    return out


def problems_of(original, parts):
    """Gyanús maradványok és a szó szerinti-rész ellenőrzés.

    >>> problems_of("a b", [{"text": "a b"}])
    []
    >>> problems_of("a Misekönyv 1. oldal b", [{"text": "a Misekönyv 1. oldal b"}])
    ['maradvány a szövegben: Misekönyv']
    """
    problems = []
    plain_original = re.sub(r"\s+", "", re.sub(r"</?[a-z]+>", "", fix_text(original)))
    for p in parts:
        t = p["text"]
        if not t:
            problems.append("üres szöveg")
        for marker in ("Misekönyv", "oldal<br>", "<i>", "</i>"):
            if marker in t:
                problems.append(f"maradvány a szövegben: {marker}")
                break
        if re.search(r"(?m)^\s*[Vv]agy\s*:?\s*$", t):
            problems.append("maradvány a szövegben: vagy")
        plain_t = re.sub(r"\s+", "", re.sub(r"</?[a-z]+>", "", t))
        if plain_t and plain_t not in plain_original:
            problems.append("a szöveg nem szó szerinti része az eredetinek")
    return problems


def build_parts(kind, parts):
    out = []
    for p in parts:
        part = OrderedDict([("short_title", kind)])
        if "cause" in p:
            part["cause"] = p["cause"]
        if "ref" in p:
            part["ref"] = p["ref"]
        part["text"] = p["text"]
        out.append(part)
    return out


def apply_override(key, parts):
    override = OVERRIDES.get(key)
    if override is None:
        return parts, False
    out = []
    for i, p in enumerate(parts):
        p = OrderedDict(p)
        for k, v in (override[i] if i < len(override) else {}).items():
            if v is None:
                p.pop(k, None)
            else:
                p[k] = v
        out.append(p)
    return out, True


def convert_node(node, report, in_alternatives=False):
    """Rekurzívan átalakítja a fában az éneket (helyben). Egy lista elemeként
    álló, több énekre bomló tétel beágyazott listává válik; egy már alternatíva-
    listán belül a részek laposan beszúródnak."""
    if isinstance(node, list):
        new_items = []
        for item in node:
            if isinstance(item, dict) and item.get("short_title") in KINDS and "text" in item:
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
    """Egy ének-tétel -> új tételek listája; None, ha nem nyúlunk hozzá."""
    original = part["text"]
    if "ref" in part:  # már szerkezetes
        return [part]
    key = text_key(original)
    parts = split_one(original)
    problems = problems_of(original, parts)
    parts, overridden = apply_override(key, parts)
    entry = report.setdefault(key, {"kind": part["short_title"], "original": original,
                                    "count": 0, "parts": parts, "problems": problems,
                                    "overridden": overridden})
    entry["count"] += 1
    if problems and not overridden:
        return None
    return build_parts(part["short_title"], parts)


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
    ap.add_argument("--lista", action="store_true", help="az átalakított tételek új alakja")
    args = ap.parse_args(argv)

    report = OrderedDict()
    changed_files = 0
    for name in FILES:
        data = load(name)
        before = json.dumps(data, ensure_ascii=False)
        convert_node(data, report)
        if json.dumps(data, ensure_ascii=False) != before:
            changed_files += 1
            if args.apply:
                dump(name, data)
                print(f"{name}.json átírva")

    items = sum(e["count"] for e in report.values())
    bad = {k: e for k, e in report.items() if e["problems"] and not e["overridden"]}
    multi = sum(e["count"] for e in report.values() if len(e["parts"]) > 1)
    with_ref = sum(e["count"] * sum(1 for p in e["parts"] if "ref" in p) for e in report.values())
    print(f"{items} feldolgozott tétel ({len(report)} különböző szöveg), ebből "
          f"{multi} több énekes, {with_ref} hivatkozást kapott; "
          f"{len(bad)} nem illeszkedik (az OVERRIDES táblába kell)")

    for key, e in report.items():
        if not args.lista and key not in bad:
            continue
        flag = "PROBLÉMA" if key in bad else "ok"
        print(f"\n=== {key} {e['kind']} ×{e['count']} [{flag}]")
        for pr in e["problems"]:
            print("  ! " + pr)
        if key in bad:
            print("  eredeti:", json.dumps(e["original"][:300], ensure_ascii=False))
        for p in e["parts"]:
            short = OrderedDict(p)
            short["text"] = short["text"][:60].replace("\n", " ") + "…"
            print("  " + json.dumps(short, ensure_ascii=False))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
