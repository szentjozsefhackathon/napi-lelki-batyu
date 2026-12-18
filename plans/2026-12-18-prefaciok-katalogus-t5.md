# Prefáció-katalógus: `readings/prefaciok.json` (T-5 prefáció-fele, #69; a #68 folytatása)

> Állapot: kész, commitra vár · 2026-12-18

## Cél

Az összes prefáció **egy helyre**, a `readings/prefaciok.json`-ba kerül (az `egyetemes_konyorgesek.json` mintájára), a mostani helyeken (`szentek.json`, `vasA/B/C.json`) csak `sharedRef` hivatkozás marad. A hivatkozás-tételek („Évközi I–VIII.”, „I. vagy II. az apostolokról”) **listává bomlanak**: minden választható prefáció egy külön hivatkozás.

Kész, ha:
- a `prefaciok.json` tartalmazza az összes teljes szövegű prefációt, **cím szerint egyedi**, az ütköző változatok egyesítve;
- a forrásokban minden prefáció `{short_title: "prefáció", sharedRef: "<cím>"}` (vagy ilyenek listája);
- a generált kimenet a feloldott prefációknál változatlan (az ütköző változatok egyesítéséből adódó apró eltéréseket leszámítva);
- a validátor **hibát** ad a nem létező (még fel nem töltött) hivatkozott prefációra, és **információt** a nem használt katalógus-tételről.

## Döntések

- **Kulcs a `title`** (mint az egyetemes könyörgéseknél). A címeket később egyesíti a felhasználó, ezért a fájlban látszanak egymás mellett.
- **Egyesítés ütköző címnél** (6 cím): a mezők közül az első nem üres (sorrend: vasA, vasB, vasC, szentek); a `text` a **legtöbb éneklési hangsúly-jelöléssel** (belső nagybetű) bíró változat, döntetlennél a gyakoribb. A `--lista` kiírja, mi lett egyesítve.
- **Feloldás** (`lib/data_loader.py`): a másolt mezők katalógusonként (`prefáció`: title, subtitle, page, usage, text); a hivatkozó tételben meglévő mező marad (a meglévő ütközés-szabály). Csak a katalógusban **létező** mező másolódik (nincs `null`).
- **Hiányzó hivatkozott prefáció**: `error()` (egyszer jelezve), és a tétel `title`-je a hivatkozás neve lesz, hogy a web ne üres „prefáció”-t mutasson (a címe látszik, törzs még nincs).
- **Hivatkozás-tételek listává**: „Évközi I-VIII.” → 8 hivatkozás („Évközi I. prefáció” … „Évközi VIII. prefáció”), „I. vagy II. az apostolokról/szentekről/Máriáról” → 2-2. A katalógusban ezek **még nincsenek** (kivéve ahol a teljes szöveg már megvan: apostolok I./II., Mária I./II.) → a validátor hibázik rájuk, ahogy kérted.
- **Oldalszám a hivatkozásokból**: ahol a katalógus-tételnek nincs `page`-e, de a hivatkozás-tételből ismert (pl. apostolok I. 461, II. 462; Mária I. 457, II. 458), a katalógusba kerül. Ahol a katalógus-tétel még nincs meg, a `page` a hivatkozás-tételen marad **helyi mezőként** (így nem vész el).
- **A Mária-ünnepek „(… ünnepén)” betoldás-jelzése** (3 tétel) helyi `note` mezőként marad a hivatkozáson.
- **A saját (címtelen) prefációknak mi adunk címet** „<Ünnep> prefációja” alakban (felhasználó): 03-25 → „Gyümölcsoltó Boldogasszony prefációja”; a „Saját” helyőrző (NAB06) → „Virágvasárnap prefációja”.
- **A szkript a repóban marad**: `migracio_prefaciok.py` (a `split_prefaciok.py` után fut, idempotens: ami már `sharedRef`, azt nem bántja; a katalógust nem írja felül, csak bővíti).
- **A „32.” bekezdésszám nem kell** (felhasználó).
- Új ág nincs, commit csak kérésre.

## Checklist

- [x] `migracio_prefaciok.py`: katalógus-építés + hivatkozássá alakítás + hivatkozás-tételek listává bontása, doctestekkel → kész, ha: `--lista` kiírja az egyesítéseket, `--apply` után `git diff --stat readings/` csak a várt fájlokat érinti, második futás nem változtat
- [x] `lib/data_loader.py`: `MEGOSZTOTT_KATALOGUS_FAJLOK` + katalógusonkénti mezőlista + hiányzó hivatkozás kezelése, doctestekkel → kész, ha: a doctestek zöldek
- [x] Validátor: azonos hiba egyszer, `×N` számmal → kész, ha: a feloldhatatlan prefáció-hivatkozás hibaként, az árva katalógus-tétel infóként jelenik meg
- [x] Generálás és összevetés a korábbi kimenettel → kész, ha: a feloldott prefációk szövege változatlan (a 6 egyesített cím eltéréseit leszámítva), a többi mező azonos
- [x] Web: a hiányzó törzsű (csak címes) prefáció szépen jelenik meg a választóban → kész, ha: `npm run check` 0/0/0 és az Évközi napon 8 cím látszik (felhasználói ellenőrzés)
- [x] Dokumentáció (`DEVELOPMENT.md`, `API.md`), todolist (T-5 prefáció-rész) → kész, ha: frissült
- [ ] Commit (két rész) — **csak ha kéred**

## Nyitott kérdések


## Eredmény (2026-12-18)

- Katalógus: 39 prefáció; 6 cím egyesítve (I. adventi, II. adventi, I. Húsvéti ×2, Krisztus mérhetetlen szeretetéről, I. prefáció Urunk születéséről).
- Generált kimenet: a nem-prefáció tartalom azonos; 681 szöveg nélküli (még feltöltendő) prefáció-tétel; apostolok I./II. és Mária I./II. a hivatkozásokból mostantól teljes szöveget kap.
- Validátor: 222 feloldhatatlan hivatkozás (30 különböző) = szándékos hiba, amíg nincs feltöltve; árva tétel nincs.

## PDF-import (2026-12-18)

- `prefaciok.pdf` (51 prefáció) → `import_prefaciok_pdf.py`: 36 új tétel, 15 már meglévő; a katalógus 74 tételes.
- **Kulcs = a PDF fejléce** (felhasználó): a meglévő tételek és 286 hivatkozás átnevezve.
- **I./II. szétbontás** (felhasználó): a mennybemenetel „I—II.” és az Oltáriszentség „II. (vagy I.)” hivatkozásai a PDF szerinti két prefációra bomlottak (az Oltáriszentségnél a II. az alapértelmezett).
- **Húsvéti „(különösen ezen a szent napon)”** (felhasználó): összevonva a „Húsvéti prefáció I.”-gyel.
- **Szöveg-szabály** (felhasználó): amelyikben több az éneklési hangsúly-jel, az marad; döntetlennél a PDF. A Húsvéti I. így a zárójeles betoldásos PDF-változat lett.
- **Oldalszám**: a hivatkozásokból ismert misekönyvi oldal az elsődleges, egyébként a PDF fejlécében álló szám. **Figyelem:** a két szám két különböző kiadásból való (pl. Adventi I. = 428, de a PDF-ben a 428. oldal a Közös VI. prefáció) - a mezőben keverednek.
- **Hiba javítva**: a korábbi migráció a választható prefációkat lapos részekként írta; most beágyazott alternatíva-listák (44 db).
- Feloldhatatlan hivatkozás: 222 → 1 (`II. prefáció a szent vértanúkról`; a PDF-ben csak egy vértanú-prefáció van). 21 új tétel árva (informatív).

## Teendők a felhasználónál

- A hiányzó prefációk szövegének feltöltése a `prefaciok.json`-ba (a validátor listázza, melyek hiányoznak).
- A címek egyesítése/átnevezése a `prefaciok.json`-ban (a `sharedRef`-eket a szkript/keresés-csere követi).
