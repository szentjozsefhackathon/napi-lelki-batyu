"""
import_prefaciok_pdf - a prefaciok.pdf (A mise rendje, az állandó prefációk)
beolvasása a readings/prefaciok.json katalógusba (T-5, #69).

A PDF oldalanként egy prefáció: fejléc (cím, alcím), "NN. A következő
prefációt ..." használati sor, az állandó párbeszéd, a törzs, a "Szent vagy"
és esetleg egy záró megjegyzés. A szkript ezt a katalógus mezőire bontja
(title / subtitle / usage / text), a törzs formázását a meglévő tételekéhez
igazítva ("– " gondolatjeles sor, két szóközzel behúzott folytatás, `<br>` a
bekezdések között).

Csak az ÚJ címeket írja be; ami már a katalógusban van, annak nem írja
felül a szövegét, hanem kilistázza az eltéréseket (a PDF az irányadó, de a
meglévő tételek kézzel javítottak - az átfedéseket ember dönti el).

Az oldalszám (`page`) a PDF fejlécében álló szám ("AZ EUKARISZTIKUS IMA 383"):
a katalógusban minden PDF-ből jövő tételnél az az irányadó (a weblapon nem
jelenik meg).

Csak ehhez az egyszeri importhoz kell a `pypdf` (pip install pypdf); a
projekt többi része nem függ tőle, ezért a requirements-be nem kerül.

Használat (a repó gyökeréből):

    python3 import_prefaciok_pdf.py            # csak kiírja, mit tenne
    python3 import_prefaciok_pdf.py --apply    # beírja az újakat a katalógusba

Doctestek: python3 -m doctest import_prefaciok_pdf.py
"""

import argparse
import json
import re
import sys
from collections import OrderedDict

import migracio_prefaciok as mig
from split_prefaciok import fix_text, sentence_case

PDF = "prefaciok.pdf"
FIELDS = mig.FIELDS

# A PDF fejlécének elírásai (a fejléc összefűzött, nagybetűs alakjában).
HEADER_FIXES = [
    ("BOLDGOSÁGOS", "BOLDOGSÁGOS"),
    ("AzEgyház", "Az Egyház"),
]

# PDF-fejléc (a nagybetűs sorok összefűzve) -> a katalógusban / a
# readings/*.json hivatkozásaiban eddig használt RÉGI kulcs. Az új kulcs a PDF
# fejlécéből képződik (title_from_header); ahol a kettő eltér, a katalógus-tétel
# és a hivatkozások átnevezésre kerülnek.
OLD_KEYS = {
    "ADVENTI I. PREFÁCIÓ": "I. adventi prefáció",
    "ADVENTI II. PREFÁCIÓ": "II. adventi prefáció",
    "KARÁCSONYI I. PREFÁCIÓ": "I. prefáció Urunk születéséről",
    "KARÁCSONYI II. PREFÁCIÓ": "II. karácsonyi prefáció",
    "KARÁCSONYI III. PREFÁCIÓ": "III. prefáció Urunk születéséről",
    "PREFÁCIÓ URUNK MEGJELENÉSÉRŐL (VÍZKERESZT)": "Krisztus, a népek világossága",
    "NAGYBÖJTI I. PREFÁCIÓ": "Nagyböjti I. prefáció",
    "NAGYBÖJTI II. PREFÁCIÓ": "Nagyböjti II. prefáció",
    "NAGYBÖJTI III. PREFÁCIÓ": "Nagyböjti III. prefáció",
    "NAGYBÖJTI IV. PREFÁCIÓ": "Nagyböjti IV. prefáció",
    "PREFÁCIÓ URUNK SZENVEDÉSÉRŐL I.": "Prefáció Urunk szenvedéséről I.",
    "PREFÁCIÓ URUNK SZENVEDÉSÉRŐL II.": "Prefáció Urunk szenvedéséről II.",
    "HÚSVÉTI PREFÁCIÓ I.": "I. Húsvéti prefáció",
    "HÚSVÉTI PREFÁCIÓ II.": "II. Húsvéti prefáció",
    "HÚSVÉTI PREFÁCIÓ III.": "III. Húsvéti prefáció",
    "HÚSVÉTI PREFÁCIÓ IV.": "IV. Húsvéti prefáció",
    "HÚSVÉTI PREFÁCIÓ V.": "V. Húsvéti prefáció",
    "PREFÁCIÓ URUNK MENNYBEMENETELÉRŐL I.": "I—II. prefáció Urunk mennybemeneteléről",
    "PREFÁCIÓ URUNK MENNYBEMENETELÉRŐL II.": "Prefáció Urunk mennybemeneteléről II.",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA I.": "Évközi I. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA II.": "Évközi II. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA III.": "Évközi III. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA IV.": "Évközi IV. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA V.": "Évközi V. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA VI.": "Évközi VI. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA VII.": "Évközi VII. prefáció",
    "PREFÁCIÓ ÉVKÖZI VASÁRNAPOKRA VIII.": "Évközi VIII. prefáció",
    "PREFÁCIÓ A LEGSZENTEBB OLTÁRISZENTSÉGRŐL I.":
        "II. (vagy I.) prefáció a Legméltóságosabb Oltáriszentségről",
    "PREFÁCIÓ A LEGSZENTEBB OLTÁRISZENTSÉGRŐL II.": "Prefáció a Legszentebb Oltáriszentségről II.",
    "PREFÁCIÓ A BOLDOGSÁGOS SZŰZ MÁRIÁRÓL I.": "I. prefáció a Boldogságos Szűz Máriáról",
    "PREFÁCIÓ A BOLDOGSÁGOS SZŰZ MÁRIÁRÓL II.": "II. prefáció a Boldogságos Szűz Máriáról",
    "PREFÁCIÓ AZ ANGYALOKRÓL": "Az angyalokról",
    "PREFÁCIÓ SZENT JÓZSEFRŐL, A BOLDOGSÁGOS SZŰZ MÁRIA JEGYESÉRŐL":
        "Szent Józsefről, a Boldogságos Szűz Mária jegyeséről",
    "PREFÁCIÓ AZ APOSTOLOKRÓL I.": "Prefáció az apostolokról I.",
    "PREFÁCIÓ AZ APOSTOLOKRÓL II.": "Prefáció az apostolokról II.",
    "PREFÁCIÓ A SZENTEKRŐL I.": "I. prefáció a szentekről",
    "PREFÁCIÓ A SZENTEKRŐL II.": "II. prefáció a szentekről",
    "PREFÁCIÓ A VÉRTANÚKRÓL": "A vértanúkról",
    "PREFÁCIÓ A LELKIPÁSZTOROKRÓL": "Prefáció a lelkipásztorokról",
    "PREFÁCIÓ A SZÜZEKRŐL ÉS A SZERZETESEKRŐL": "A szent szüzekről és szerzetesekről",
    "KÖZÖS PREFÁCIÓ I.": "Közös I. prefáció",
    "KÖZÖS PREFÁCIÓ II.": "Közös II. prefáció",
    "KÖZÖS PREFÁCIÓ III.": "Közös III. prefáció",
    "KÖZÖS PREFÁCIÓ IV.": "Közös IV. prefáció",
    "KÖZÖS PREFÁCIÓ V.": "Közös V. prefáció",
    "KÖZÖS PREFÁCIÓ VI.": "Közös VI. prefáció",
    "PREFÁCIÓ A MEGHOLTAKRÓL I.": "Krisztus a boldog feltámadás reménye",
    "PREFÁCIÓ A MEGHOLTAKRÓL II.": "Prefáció a megholtakról II.",
    "PREFÁCIÓ A MEGHOLTAKRÓL III.": "Prefáció a megholtakról III.",
    "PREFÁCIÓ A MEGHOLTAKRÓL IV.": "Prefáció a megholtakról IV.",
    "PREFÁCIÓ A MEGHOLTAKRÓL V.": "Prefáció a megholtakról V.",
}


# PDF-specifikus elírások a törzsben (a split_prefaciok.TEXT_FIXES-en felül).
PDF_FIXES = [
    ("szentsédes", "szentséges"),
]

USAGE_START = re.compile(r"^\d+\.\s*(A következő prefációt|Ezt a prefációt|[A-ZÁÉÍÓÖŐÚÜŰ])")
RUNNING_HEADER = re.compile(r"^(?:AZ EUKARISZTIKUS IMA\s+(\d+)|(\d+)\s+A MISE RENDJE)\s*$")
BODY_START = ("(Mert) Valóban", "Valóban")
SANCTUS = re.compile(r"^Szent vagy, szent vagy, szent vagy")


def clean_line(line):
    """Egy sor: jobb oldali szóköz le, belső többszörös szóköz eggyé (a sor eleji
    behúzás marad).

    >>> clean_line("december  16-ig   ")
    'december 16-ig'
    >>> clean_line("  vég nélkül")
    '  vég nélkül'
    """
    lead = len(line) - len(line.lstrip(" "))
    return " " * lead + re.sub(r" {2,}", " ", line.strip(" "))


def join_wrapped(lines):
    """Törött sorok egy bekezdéssé; a sor végi elválasztójel (köz-\\ngében) összeolvad.

    >>> join_wrapped(["A szentek közössé-", "gében saját,", "439."])
    'A szentek közösségében saját, 439.'
    """
    out = ""
    for line in (l.strip() for l in lines if l.strip()):
        if out.endswith("-") and line[:1].islower():
            out = out[:-1] + line
        else:
            out = (out + " " + line).strip()
    return out


def format_body(lines):
    """A törzs sorai -> katalógus-formátum.

    >>> format_body(["(Mert) Valóban méltó,", "–    és velük", "  vég nélkül:", "", "(És) Ezért"])
    '(Mert) Valóban méltó,\\n– és velük\\n  vég nélkül:\\n<br>\\n(És) Ezért'
    >>> format_body(["(Mert)Ő testét"])
    '(Mert) Ő testét'
    """
    paragraphs = [[]]
    for raw in lines:
        line = clean_line(raw)
        # a zárójel utáni szóköz nem tűnhet el: "(Mert)Ő" -> "(Mert) Ő"
        line = re.sub(r"\)(?=[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű])", ") ", line)
        if not line.strip():
            if paragraphs[-1]:
                paragraphs.append([])
            continue
        m = re.match(r"^\s*[–—-]\s+(.*)$", line)
        if m:
            line = "– " + m.group(1)
        paragraphs[-1].append(line)
    return "\n<br>\n".join("\n".join(p) for p in paragraphs if p)


def extract_pages(path):
    """A PDF oldalankénti szövege (pypdf-fel)."""
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("Ehhez az importhoz kell a pypdf: pip install pypdf")
    return [(p.extract_text() or "") for p in PdfReader(path).pages]


def parse_page(text):
    """Egy oldal -> (mezők, problémák). Mezők: raw_title (a fejléc sorai), usage, text.

    >>> t = ("AZ EUKARISZTIKUS IMA 383\\nADVENTI I. PREFÁCIÓ\\nKrisztus kettős eljövetele\\n\\n"
    ...      "29. A következő prefációt advent\\nvasárnapjától mondjuk.\\n\\n"
    ...      "Az Úr legyen veletek.\\n  H.: És a te lelkeddel.\\nEmeljük föl szívünket.\\n"
    ...      "  H.: Fölemeltük az Úrhoz.\\nAdjunk hálát Urunknak, Istenünknek.\\n"
    ...      "  H.: Méltó és igazságos.\\n\\n(Mert) Valóban méltó\\nés igazságos.\\n\\n"
    ...      "Szent vagy, szent vagy, szent vagy,...\\n")
    >>> f, p = parse_page(t)
    >>> f["header"], f["usage"], f["text"], p
    (['ADVENTI I. PREFÁCIÓ', 'Krisztus kettős eljövetele'], 'A következő prefációt advent vasárnapjától mondjuk.', '(Mert) Valóban méltó\\nés igazságos.', [])
    """
    problems = []
    lines = [l.rstrip() for l in text.splitlines()]
    page = None
    for l in lines:
        m = RUNNING_HEADER.match(l.strip())
        if m:
            page = m.group(1) or m.group(2)
    lines = [l for l in lines if not RUNNING_HEADER.match(l.strip())]

    # párbeszéd: "Az Úr legyen veletek" ... "Méltó és igazságos."
    try:
        d_start = next(i for i, l in enumerate(lines) if l.strip().startswith("Az Úr legyen veletek"))
        d_end = next(i for i in range(d_start, len(lines)) if "Méltó és igazságos" in lines[i])
    except StopIteration:
        return None, ["nincs párbeszéd"]
    before, after = lines[:d_start], lines[d_end + 1:]

    # fejléc és használati sor: a "NN. ..." sortól
    u = next((i for i, l in enumerate(before) if re.match(r"^\d+\.\s", l.strip())), None)
    if u is None:
        header_lines, usage_lines = before, []
        problems.append("nincs használati sor")
    else:
        header_lines, usage_lines = before[:u], before[u:]
    header = [l.strip() for l in header_lines if l.strip()]
    usage = join_wrapped(usage_lines)
    usage = re.sub(r"\s+", " ", re.sub(r"^\d+\.\s*", "", usage))

    # törzs: az első "(Mert) Valóban"-tól a "Szent vagy" sorig; utána a megjegyzés
    b_start = next((i for i, l in enumerate(after) if l.strip().startswith(BODY_START)), None)
    if b_start is None:
        return None, problems + ["nincs törzs"]
    s = next((i for i in range(b_start, len(after)) if SANCTUS.match(after[i].strip())), None)
    if s is None:
        body, trailer = after[b_start:], []
        problems.append("nincs 'Szent vagy' sor")
    else:
        body, trailer = after[b_start:s], after[s + 1:]
    note = join_wrapped(trailer)
    if note:
        usage = re.sub(r"\s+", " ", usage + " " + note).strip()
    return OrderedDict(header=header, page=page, usage=usage, text=format_body(body)), problems


def split_header(header):
    """A fejléc sorai -> (összefűzött nagybetűs cím, alcím vagy None).

    Az alcím az utolsó, nem csupa nagybetűs sor; ami előtte áll, az a cím.

    >>> split_header(["PREFÁCIÓ A SZÜZEKRŐL", "ÉS A SZERZETESEKRŐL", "Az Istennek szentelt élet jele"])
    ('PREFÁCIÓ A SZÜZEKRŐL ÉS A SZERZETESEKRŐL', 'Az Istennek szentelt élet jele')
    >>> split_header(["PREFÁCIÓ", "A BOLDGOSÁGOS SZŰZ MÁRIÁRÓL I.", "Szűz Mária"])
    ('PREFÁCIÓ A BOLDOGSÁGOS SZŰZ MÁRIÁRÓL I.', 'Szűz Mária')
    """
    header = [h for h in header]
    for old, new in HEADER_FIXES:
        header = [h.replace(old, new) for h in header]
    subtitle = None
    if header and header[-1] != header[-1].upper():
        subtitle = header.pop()
    return " ".join(header), subtitle


def fix(text):
    """Az ismert elírások javítása (split_prefaciok + PDF-specifikus).

    >>> fix("szentsédes Atyánk, igazsákos")
    'szentséges Atyánk, igazságos'
    """
    text = fix_text(text)
    for old, new in PDF_FIXES:
        text = text.replace(old, new)
    return text


def plain(text):
    """Összehasonlítható alak: kisbetű, tag/írásjel/szóköz nélkül.

    >>> plain("– és velük EGyütt,\\n<br>vég")
    'ésvelükegyüttvég'
    """
    return re.sub(r"[^\wáéíóöőúüű]", "", re.sub(r"</?[a-z]+>", "", text).lower())


def best_match(text, catalog):
    """A katalógus leghasonlóbb tétele: (cím, arány 0..1).

    >>> best_match("abcd", [{"title": "X", "text": "abcd"}, {"title": "Y", "text": "zzzz"}])
    ('X', 1.0)
    """
    import difflib
    a = plain(text)
    scored = [(difflib.SequenceMatcher(None, a, plain(e["text"]), autojunk=False).ratio(), e["title"])
              for e in catalog if e.get("text")]
    ratio, title = max(scored)
    return title, round(ratio, 3)


# A sentence_case által kisbetűsített tulajdonnevek kijavítása a címben.
TITLE_PROPER = [
    ("szent józsefről", "Szent Józsefről"),
    ("szent Józsefről", "Szent Józsefről"),
    ("legszentebb oltáriszentségről", "Legszentebb Oltáriszentségről"),
    ("(vízkereszt)", "(Vízkereszt)"),
]


def title_from_header(raw):
    """A katalógus-cím a PDF fejlécéből (mondatszerű írásmód).

    >>> title_from_header("ADVENTI I. PREFÁCIÓ")
    'Adventi I. prefáció'
    >>> title_from_header("PREFÁCIÓ A LEGSZENTEBB OLTÁRISZENTSÉGRŐL II.")
    'Prefáció a Legszentebb Oltáriszentségről II.'
    >>> title_from_header("PREFÁCIÓ URUNK MEGJELENÉSÉRŐL (VÍZKERESZT)")
    'Prefáció Urunk megjelenéséről (Vízkereszt)'
    """
    title = sentence_case(raw)
    for old, new in TITLE_PROPER:
        title = title.replace(old, new)
    return title


def build_entries(pages):
    """A PDF oldalaiból katalógus-tételek: [(régi kulcs, tétel)], és a problémák."""
    entries, problems = [], []
    for n, text in enumerate(pages, 1):
        fields, probs = parse_page(text)
        if fields is None:
            problems.append(f"{n}. oldal: {probs}")
            continue
        problems.extend(f"{n}. oldal: {p}" for p in probs)
        raw, subtitle = split_header(fields["header"])
        if raw not in OLD_KEYS:
            problems.append(f"{n}. oldal: ismeretlen fejléc {raw!r} (az OLD_KEYS táblába kell)")
            continue
        old_key = OLD_KEYS[raw]
        entry = OrderedDict(title=title_from_header(raw))
        if subtitle:
            entry["subtitle"] = fix(subtitle)
        # az oldalszám mindig a PDF fejlécében álló szám (felhasználói döntés)
        if fields["page"]:
            entry["page"] = fields["page"]
        if fields["usage"]:
            entry["usage"] = fix(fields["usage"])
        entry["text"] = fix(fields["text"])
        entries.append((old_key, entry))
    return entries, problems


def is_ref(node):
    """Prefáció-hivatkozás tétel?

    >>> is_ref({"short_title": "prefáció", "sharedRef": "X"})
    True
    >>> is_ref({"short_title": "prefáció", "text": "X"})
    False
    """
    return isinstance(node, dict) and node.get("short_title") == "prefáció" and "sharedRef" in node


# Az "I vagy II." hivatkozások a PDF szerinti I. és II. prefációra bomlanak
# (régi kulcs -> a PDF-fejlécek, a választás sorrendjében). Az Oltáriszentség
# eddigi "II. (vagy I.)" hivatkozásának az alapértelmezettje a II. (Úrnapja).
EXPANSIONS = {
    "I—II. prefáció Urunk mennybemeneteléről": [
        "PREFÁCIÓ URUNK MENNYBEMENETELÉRŐL I.", "PREFÁCIÓ URUNK MENNYBEMENETELÉRŐL II."],
    "II. (vagy I.) prefáció a Legméltóságosabb Oltáriszentségről": [
        "PREFÁCIÓ A LEGSZENTEBB OLTÁRISZENTSÉGRŐL II.", "PREFÁCIÓ A LEGSZENTEBB OLTÁRISZENTSÉGRŐL I."],
}

# Régi kulcs, ami egy másik tétellel összevonandó (a zárójeles változat nem kell).
ALIASES = {
    "I. Húsvéti prefáció (különösen ezen a szent napon)": "HÚSVÉTI PREFÁCIÓ I.",
}


def expand_refs(node):
    """Az EXPANSIONS régi kulcsaira mutató hivatkozások lecserélése a bontott
    hivatkozásokra (lapos; a nest_alternatives fogja alternatíva-listába).

    >>> n = [{"short_title": "prefáció", "sharedRef": "I—II. prefáció Urunk mennybemeneteléről"}]
    >>> expand_refs(n)
    1
    >>> [r["sharedRef"] for r in n]
    ['Prefáció Urunk mennybemeneteléről I.', 'Prefáció Urunk mennybemeneteléről II.']
    """
    count = 0

    def visit(lista):
        nonlocal count
        out = []
        for item in lista:
            if is_ref(item) and item["sharedRef"] in EXPANSIONS:
                count += 1
                out.extend(OrderedDict([("short_title", "prefáció"),
                                        ("sharedRef", title_from_header(raw))])
                           for raw in EXPANSIONS[item["sharedRef"]])
            else:
                out.append(item)
        lista[:] = out
    mig.walk_lists(node, visit)
    return count


def nest_alternatives(node):
    """A szomszédos prefáció-tételek (egy napon több választható prefáció) egy
    beágyazott listába: ez az alternatíva a formátumban. Idempotens.

    >>> n = [{"short_title": "olvasmány"}, {"short_title": "prefáció", "sharedRef": "A"},
    ...      {"short_title": "prefáció", "sharedRef": "B"}, {"short_title": "áldozási ének"}]
    >>> nest_alternatives(n)
    1
    >>> [type(x).__name__ for x in n]
    ['dict', 'list', 'dict']
    >>> nest_alternatives(n)
    0
    """
    count = 0

    def is_pref(x):
        return isinstance(x, dict) and x.get("short_title") == "prefáció"

    def visit(lista):
        nonlocal count
        if all(is_pref(x) for x in lista):
            return  # már egy alternatíva-lista
        out, run = [], []
        for item in lista + [None]:
            if is_pref(item):
                run.append(item)
                continue
            if len(run) > 1:
                out.append(run)
                count += 1
            else:
                out.extend(run)
            run = []
            if item is not None:
                out.append(item)
        lista[:] = out
    mig.walk_lists(node, visit)
    return count


def rename_refs(node, renames):
    """A readings-fában a sharedRef-ek átnevezése; visszaadja az átírtak számát."""
    count = 0

    def visit(lista):
        nonlocal count
        for item in lista:
            if is_ref(item) and item["sharedRef"] in renames:
                item["sharedRef"] = renames[item["sharedRef"]]
                count += 1
    mig.walk_lists(node, visit)
    return count


def strip_redundant_pages(node, catalog):
    """A hivatkozás helyi oldalszáma felesleges, ha a katalógus-tételnek van oldalszáma."""
    count = 0

    def visit(lista):
        nonlocal count
        for item in lista:
            if is_ref(item) and "page" in item:
                e = catalog.get(item["sharedRef"])
                if e is not None and e.get("page"):
                    del item["page"]
                    count += 1
    mig.walk_lists(node, visit)
    return count


_UP = "A-ZÁÉÍÓÖŐÚÜŰ"
_LOW = "a-záéíóöőúüű"
# éneklési hangsúly-jel: "SZÁmunkra", "EGyütt", "szÉp" (nem a mondat eleji nagybetű)
_STRESS = re.compile(rf"\b[{_UP}]{{2,}}[{_LOW}]+|[{_LOW}][{_UP}]")


def stress_marks(text):
    """Az éneklési hangsúly-jelek száma.

    >>> stress_marks("és megnyitotta SZÁmunkra, velük EGyütt, szÉp")
    3
    >>> stress_marks("Ő első eljövetelekor (Mert) Valóban")
    0
    """
    return len(_STRESS.findall(text))


def pick_text(current, pdf):
    """A kanonikus szöveg: amelyikben több az éneklési hangsúly-jel; döntetlennél a PDF-é.

    >>> pick_text("a számunkra", "a SZÁmunkra")
    'a SZÁmunkra'
    >>> pick_text("a SZÁmunkra", "a számunkra")
    'a SZÁmunkra'
    >>> pick_text("régi", "pdf")
    'pdf'
    """
    if stress_marks(current) > stress_marks(pdf):
        return current
    return pdf


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--apply", action="store_true", help="átírja a katalógust és a hivatkozásokat")
    args = ap.parse_args(argv)

    entries, problems = build_entries(extract_pages(PDF))
    catalog = OrderedDict((e["title"], e) for e in mig.load(mig.CATALOG))
    datas = OrderedDict((n, mig.load(n)) for n in mig.FILES)

    # 1. az "I vagy II." hivatkozások bontása (még a régi kulcsokkal)
    expanded = sum(expand_refs(d) for d in datas.values())

    # 2. átnevezés a PDF-fejlécből képzett címre; az aliasok összevonása
    new_title = {raw: title_from_header(raw) for raw in OLD_KEYS}
    renames = {old: e["title"] for old, e in entries if old != e["title"]}
    for alias, raw in ALIASES.items():
        renames[alias] = new_title[raw]
    renamed = OrderedDict()
    merged_aliases = []
    for title, e in catalog.items():
        new = renames.get(title, title)
        e["title"] = new
        if new in renamed:  # két régi tétel egybeesik: a hiányzó mezők pótlása
            for field in FIELDS:
                if field not in renamed[new] and field in e:
                    renamed[new][field] = e[field]
            merged_aliases.append(title)
        else:
            renamed[new] = e
    catalog = renamed
    refs_renamed = sum(rename_refs(d, renames) for d in datas.values())

    # 3. új tételek; a meglévőknél a hiányzó mezők pótlása és a szöveg-szabály
    added, text_from_pdf, text_kept = [], [], []
    for _, e in entries:
        cur = catalog.get(e["title"])
        if cur is None:
            catalog[e["title"]] = e
            added.append(e["title"])
            continue
        picked = pick_text(cur["text"], e["text"])
        if picked != cur["text"]:
            text_from_pdf.append(e["title"])
        elif cur["text"] != e["text"] and plain(cur["text"]) != plain(e["text"]):
            text_kept.append(e["title"])
        cur["text"] = picked
        if "page" in e:
            cur["page"] = e["page"]
        for field in FIELDS:
            if field not in cur and field in e:
                cur[field] = e[field]
        ordered = [(f, cur[f]) for f in FIELDS if f in cur]
        cur.clear()
        cur.update(ordered)

    # 4. felesleges helyi oldalszám, majd az alternatíva-listák
    stripped = sum(strip_redundant_pages(d, catalog) for d in datas.values())
    nested = sum(nest_alternatives(d) for d in datas.values())

    print(f"PDF: {len(entries)} prefáció; új: {len(added)}; már meglévő: {len(entries) - len(added)}")
    print(f"átnevezett kulcs: {len(renames)}; átírt hivatkozás: {refs_renamed}; "
          f"bontott hivatkozás: {expanded}; alternatíva-lista: {nested}; "
          f"felesleges helyi oldalszám törölve: {stripped}")
    print(f"összevont régi tétel: {merged_aliases}")
    print(f"szöveg a PDF-ből (hangsúly-jel szabály): {len(text_from_pdf)} tétel")
    for t in text_kept:
        print(f"  a meglévő szöveg maradt (több hangsúly-jel): {t}")
    for p in problems:
        print("  ! " + p)
    if args.apply:
        for name, data in datas.items():
            mig.dump(name, data)
        mig.dump(mig.CATALOG, list(catalog.values()))
        print("fájlok átírva")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
