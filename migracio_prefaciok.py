"""Prefációk közös katalógusba gyűjtése (T-5, #69).
Egyszeri migráció, a split_prefaciok.py (T-4, #68) UTÁN fut; idempotens.

A readings/ vasA/vasB/vasC/szentek/olvasmanyok.json teljes szövegű
"prefáció" tételeit a readings/prefaciok.json listába gyűjti (kulcs a
`title`), a helyükre {"short_title": "prefáció", "sharedRef": "<cím>"}
kerül. A csak hivatkozás tételeket (pl. "Évközi I-VIII. prefáció")
hivatkozások listájává bontja: minden választható prefáció egy külön
tétel. A katalógusban még nem létező hivatkozott prefáció NEM hiba
a migrációnak - a validátor jelzi, hogy még fel kell tölteni.

Ütköző címnél (több különböző változat) mezőnként az első nem üres érték
nyer; a szöveg a legtöbb éneklési hangsúly-jelölést (szón belüli
nagybetű) tartalmazó változat, döntetlennél a gyakoribb, majd a hosszabb.

Használat:
    python3 migracio_prefaciok.py            # csak kiírja, mit tenne
    python3 migracio_prefaciok.py --apply    # átírja a fájlokat
"""

import argparse
import json
import sys
from collections import OrderedDict

READINGS_DIR = "readings/"
FILES = ["olvasmanyok", "vasA", "vasB", "vasC", "szentek"]
CATALOG = "prefaciok"
SHORT_TITLE = "prefáció"
FIELDS = ("title", "subtitle", "page", "usage", "text")

# A címtelen prefációnak (03-25, Gyümölcsoltó Boldogasszony) ideiglenes cím.
TITLELESS = "Gyümölcsoltó Boldogasszony prefációja"

# A "Saját" cím helyőrző: az adott nap saját prefációja (NAB06, Virágvasárnap).
TITLE_RENAMES = {"Saját": "Virágvasárnap prefációja"}

_ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")
_EVKOZI = [f"Évközi {r}. prefáció" for r in _ROMAN]

# A csak hivatkozás tételek címe -> [(katalógus-cím, helyi oldalszám)].
# A Mária-tételek zárójeles "ünnepi betoldás" szövege `note` marad.
_MARIA = ("I. prefáció a Boldogságos Szűz Máriáról", "II. prefáció a Boldogságos Szűz Máriáról")
REFERENCES = {
    "Évközi I-VIII. prefáció": [(c, str(447 + i)) for i, c in enumerate(_EVKOZI)],
    "A szent szüzekről és szerzetesekről": [("A szent szüzekről és szerzetesekről", "468")],
    "I. prefáció az apostolokról": [("Prefáció az apostolokról I.", "461")],
    "II. prefáció az apostolokról": [("Prefáció az apostolokról II.", "462")],
    "I. vagy II. prefáció az apostolokról": [
        ("Prefáció az apostolokról I.", "461"), ("Prefáció az apostolokról II.", "462")],
    "I. vagy II. prefáció a szentekről": [
        ("I. prefáció a szentekről", "463"), ("II. prefáció a szentekről", "464")],
    "II. prefáció a szent vértanúkról": [("II. prefáció a szent vértanúkról", "466")],
    "A vértanúkról": [("A vértanúkról", "465")],
    "Az angyalokról": [("Az angyalokról", "459")],
}
_MARIA_PREFIX = "I. vagy II. prefáció a Boldogságos Szűz Máriáról ("


def stress_score(text):
    """Szón belüli nagybetűk száma (éneklési hangsúly-jelölés).

    >>> stress_score("Tisztelendő, FÉnyes Ünnep, szÉp")
    1
    >>> stress_score("Valóban méltó")
    0
    """
    return sum(1 for a, b in zip(text, text[1:]) if a.isalpha() and b.isupper() and not a.isupper())


def choose_text(texts):
    """Több változatból a kanonikus szöveg (lista, az előfordulások sorrendjében).

    >>> choose_text(["a", "a", "bB"])
    'bB'
    >>> choose_text(["xy", "x", "x"])
    'x'
    """
    count = {}
    for t in texts:
        count[t] = count.get(t, 0) + 1
    return max(count, key=lambda t: (stress_score(t), count[t], len(t)))


def merge_variants(variants):
    """Az azonos című változatokból egy katalógus-tétel (mezőnként első nem üres)."""
    merged = OrderedDict()
    for field in FIELDS:
        if field == "text":
            merged[field] = choose_text([v["text"] for v in variants])
            continue
        value = next((v[field] for v in variants if v.get(field)), None)
        if value:
            merged[field] = value
    return merged


def own_title(node):
    """A katalógus-cím: a saját cím (átnevezve), címtelennél az ideiglenes.

    >>> own_title({"title": "Saját"})
    'Virágvasárnap prefációja'
    >>> own_title({})
    'Gyümölcsoltó Boldogasszony prefációja'
    """
    title = node.get("title") or TITLELESS
    return TITLE_RENAMES.get(title, title)


def is_target(node):
    return isinstance(node, dict) and node.get("short_title") == SHORT_TITLE and "sharedRef" not in node


def walk_lists(node, visit):
    """Minden listán meghívja visit(lista)-t (mélységi bejárás, a listák elemei előbb)."""
    if isinstance(node, dict):
        for v in node.values():
            walk_lists(v, visit)
    elif isinstance(node, list):
        for v in node:
            walk_lists(v, visit)
        visit(node)


def collect(data, variants):
    def visit(lista):
        for node in lista:
            if is_target(node) and node.get("text"):
                title = own_title(node)
                variants.setdefault(title, []).append(node)
    walk_lists(data, visit)


def ref_entries(node):
    """Egy csak hivatkozás tétel -> [(katalógus-cím, helyi oldal, note)]; None, ha ismeretlen."""
    title = node.get("title")
    if title in REFERENCES:
        return [(c, p, None) for c, p in REFERENCES[title]]
    if title and title.startswith(_MARIA_PREFIX) and title.endswith(")"):
        note = title[len(_MARIA_PREFIX) - 1:]  # "(Szűz Mária látogatásának ünnepén)"
        return [(_MARIA[0], "457", note), (_MARIA[1], "458", note)]
    return None


def make_ref(title, page, note, catalog):
    """Hivatkozás-tétel; a helyi oldalszám csak ott marad, ahol a katalógusban még nincs a tétel."""
    ref = OrderedDict([("short_title", SHORT_TITLE), ("sharedRef", title)])
    if page and title not in catalog:
        ref["page"] = page
    if note:
        ref["note"] = note
    return ref


def transform(data, catalog, report):
    def visit(lista):
        out = []
        for node in lista:
            if not is_target(node):
                out.append(node)
            elif node.get("text"):
                out.append(OrderedDict([("short_title", SHORT_TITLE),
                                        ("sharedRef", own_title(node))]))
            else:
                entries = ref_entries(node)
                if entries is None:
                    report["ismeretlen"].append(node.get("title"))
                    out.append(node)
                    continue
                for title, page, note in entries:
                    out.append(make_ref(title, page, note, catalog))
        lista[:] = out
    walk_lists(data, visit)


def fill_catalog_pages(datas, catalog):
    """A hivatkozás-tételek oldalszáma a katalógus-tétel hiányzó oldalát pótolja."""
    def visit(lista):
        for node in lista:
            if is_target(node) and not node.get("text"):
                for title, page, _ in ref_entries(node) or []:
                    entry = catalog.get(title)
                    if page and entry is not None and not entry.get("page"):
                        entry["page"] = page
                        ordered = [(f, entry[f]) for f in FIELDS if f in entry]
                        entry.clear()
                        entry.update(ordered)
    for data in datas.values():
        walk_lists(data, visit)


def load(name):
    with open(READINGS_DIR + name + ".json", encoding="utf8") as f:
        return json.load(f, object_pairs_hook=OrderedDict)


def dump(name, data):
    # a readings_cleaner.py formátuma: indent=4, nem-ASCII jelek megtartva
    with open(READINGS_DIR + name + ".json", "w", encoding="utf8") as f:
        f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="átírja a fájlokat (alapból csak kiír)")
    args = ap.parse_args(argv)

    datas = OrderedDict((n, load(n)) for n in FILES)
    try:
        catalog_list = load(CATALOG)
    except FileNotFoundError:
        catalog_list = []
    catalog = OrderedDict((e["title"], e) for e in catalog_list)

    variants = OrderedDict()
    for data in datas.values():
        collect(data, variants)

    for title, nodes in variants.items():
        merged = merge_variants(nodes)
        merged["title"] = title
        merged = OrderedDict((f, merged[f]) for f in FIELDS if f in merged)
        distinct = {json.dumps(n_fields(n), ensure_ascii=False) for n in nodes}
        if len(distinct) > 1:
            print(f"EGYESÍTVE ({len(nodes)} tétel, {len(distinct)} változat): {title}")
        if title not in catalog:
            catalog[title] = merged

    fill_catalog_pages(datas, catalog)
    report = {"ismeretlen": []}
    for data in datas.values():
        transform(data, catalog, report)

    print(f"katalógus: {len(catalog)} prefáció")
    if report["ismeretlen"]:
        print("ISMERETLEN hivatkozás-tételek (REFERENCES táblába kell): "
              + json.dumps(report["ismeretlen"], ensure_ascii=False))

    if args.apply:
        for name, data in datas.items():
            dump(name, data)
        dump(CATALOG, list(catalog.values()))
        print("fájlok átírva")
    return 1 if report["ismeretlen"] else 0


def n_fields(node):
    return {f: node.get(f) for f in FIELDS}


if __name__ == "__main__":
    sys.exit(main())
