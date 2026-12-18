# Prefációk strukturált felbontása (T-4, #68)

> Állapot: kész, commitra és emberi átnézésre vár · 2026-12-18

## Cél

A `readings/szentek.json`, `vasA.json`, `vasB.json`, `vasC.json` összes `prefáció` tétele (162 db, 56 különböző szöveg; az `olvasmanyok.json`-ban nincs) egyetlen `text` helyett **mezőkre bontva** szerepel, és a bontást egy **a repóban maradó, újrafuttatható szkript** végzi, így a változás git-diffben követhető.

Kész, ha: a forrás-JSON-okban minden prefáció a lenti szerkezetű, a szkript doctestjei és a validátor zöldek, a generált kimenet és a web a prefációkat ugyanúgy mutatja, mint eddig (a cím most már a `title`-ből).

## Mit mutat a felmérés (162 tétel, 56 különböző szöveg)

- **Csak hivatkozás, nincs szöveg** (kb. 40 tétel): pl. „Évközi I-VIII. prefáció, Misekönyv 447-454. oldal” (27×), „I. vagy II. prefáció az apostolokról…”, „A vértanúkról, Misekönyv 465. oldal”. → cím + oldal, `text` nincs.
- **Teljes szöveg** (a többi): fejléc (oldal / cím / alcím / mikor mondjuk) + az állandó párbeszéd + a prefáció törzse („(Mert) Valóban méltó és igazságos…” egészen a „mondjuk (zengjük):” végéig).
- **Több prefáció egy tételben**: szentek 01-01 (I. és II. Mária), 11-30 (apostolok I. + „vagy:” II.). → alternatíva-lista (a meglévő mechanizmus: part-ok listája).
- **Elírások/szemetek**: `<li>` nyitó tag lezáratlanul (01-06), `<>` (HUS10), `℟/℣` jelölés a 07-22-nél, `Szent vagy, szent vagy…` sor a Krisztus Király végén (EVK34), „Ha nem a Lázárról szóló evangéliumot olvastuk…” megjegyzés a végén (NAB05), `2022-es Misekönyv 428. oldal`, `Misekönyv 460. oldal` ismétlődő előtag, nagybetűs hangsúly-jelölések (`ATyánk`, `EGyütt` – ezek **a szöveg részei, énekhez**, maradnak).
- A párbeszéd („Az Úr legyen veletek … Méltó és igazságos.”) HTML-ben többféle (`<br>` helye, tab, `℟/℣`); mindig ugyanaz a tartalma.

## Döntések

- **Célszerkezet** (a forrás-JSON-ban, `short_title: "prefáció"` mellett) — a felhasználó listája szerint, minden mező elhagyható, ha nincs:
  - `title` — a cím sorszámmal együtt („I. adventi prefáció”, „Krisztus Királyról”, „Évközi I–VIII. prefáció”);
  - `subtitle` — a téma-sor, ha van („Krisztus kettős eljövetele”). *Ez a felhasználó listáján nem szerepelt; a „kevesebb mező” elve ellen megy, de nélküle adat vész el. Javaslat: marad, szólj, ha törölnénk.*
  - `page` — a misekönyv oldala szövegként („428”, „447–454”; ünnepélyes dallam oldala külön nem, bekerül az `usage`-ba vagy kimarad – lásd nyitott kérdés);
  - `usage` — mikor szokás mondani („A következő prefációt advent első vasárnapjától…”, a „30.” sorszám nélkül);
  - `text` — a törzs egyetlen szövegként, minimális HTML-lel (`<br>`, `<i>`), a hangsúly-jelölések megtartva.
  - Miért: egy `text` helyett ez adja a „cím + törzs” bontást, amit a T-4 kér; a többi mezőnév a meglévő adatmodellhez igazodik (`title`, `text`, `short_title`).
- **A párbeszédet nem mentjük** — a szkript kiveszi, és ellenőrzi, hogy tényleg az állandó párbeszéd volt-e (ha eltérő a tartalom, megáll és jelez, nem dob el vakon).
- **A szkript a repóban marad**: `split_prefaciok.py` a gyökérben (mint `readings_cleaner.py`), doctestekkel, és **idempotens** (amelyik tételnek már van `title`/`page`/`usage` mezője, azt nem bántja). Nyelve a projektét követi (magyar kommentek, ahogy a `lib/` is).
- **Kétlépcsős módszer**: (1) automatikus szétvágás, ahol a minta egyértelmű; (2) a szkriptben egy **kézi felülírási tábla** (szöveg-azonosító → mezők) a szabálytalan esetekre. Ami se nem illeszkedik, se nincs a táblában, azt a szkript **kilistázza és nem módosítja**. Miért: a 2026-12-05-i terv szerint a vak regex rosszabb a jelenlegi állapotnál.
- **Ugyanaz a szöveg ugyanúgy bontódik**: a 56 különböző szöveget egyszer kell kezelni (szöveg alapján), a 162 előfordulásra a szkript ugyanazt alkalmazza. Ez egyben előkészíti a T-5-öt (prefáció-katalógus), de a deduplikálás **nem része** ennek a feladatnak.
- **Kimenet (generate)**: a `title` már most tölti a weben az összecsukott sort (`Tetel.astro`). A régi fogyasztókhoz (KAPP) a kimenet `text`-je a **párbeszéddel együtt** áll össze újra (az állandó párbeszéd a generátorban, egy helyen), mellette az új mezők — ahogy az egyetemes könyörgéseknél is megtartottuk a régi `text`-et az új mezők mellett.
- Új ág nincs; commit csak kérésre (a #68-ra hivatkozva, két rész: szkript+adat, generált).

## Checklist

- [x] A felmérés mentése a repóba: a szkript `--lista` módja kiírja az 56 különböző szöveget előfordulás-számmal → kész, ha: a kimenet egyezik a fenti számokkal (162 / 56)
- [x] `split_prefaciok.py` váz: betöltés, bejárás (parts, parts2, beágyazott listák), idempotencia, `--dry-run`, mentés a `readings_cleaner.py` formátumában (`indent=4`, `ensure_ascii=False`) → kész, ha: módosítás nélküli futásnál `git diff readings/` üres
- [x] Szétvágó függvények doctestekkel: párbeszéd felismerése/kivétele, fejléc (oldal, cím, alcím, usage), törzs; „csak hivatkozás” eset → kész, ha: `python3 -m doctest split_prefaciok.py` zöld, mind a 6+ mintázatra van példa
- [x] Több-prefációs tételek (szentek 01-01, 11-30, 12-25) kezelése alternatíva-listaként → kész, ha: a három tétel a várt számú elemre bomlik
- [x] Kézi felülírási tábla a szabálytalan esetekre (elírások, `<li>`, `<>`, `℟/℣`, EVK34 záró sor, NAB05 záró megjegyzés) → kész, ha: a „nem illeszkedik” lista üres
- [x] Futtatás élesben a négy fájlon → kész, ha: mind a 162 tétel új szerkezetű; a törzs-szövegek eltérése az eredetihez képest csak a kivett fejléc és párbeszéd (ellenőrző szkript: eredeti szöveg == fejléc + párbeszéd + törzs, szóköz-/`<br>`-normalizálás után)
- [ ] Emberi átnézés: a felhasználó végignézi az 56 különböző szöveg új alakját (a szkript egy áttekinthető listát ír ki) → kész, ha: a felhasználó jóváhagyta vagy javította
- [x] Generátor: az új mezők átmennek a kimenetbe, a régi `text` a párbeszéddel együtt összeáll (`lib/part_processor.py`, a lánc elejére, doctestekkel) → kész, ha: `python3 generate.py …` lefut, és egy adventi, egy évközi (csak hivatkozás) és egy szentnapi nap kimenete helyes
- [~] Validátor (`validate_igenaptar.py`) + `igenaptar-schema.json` a prefáció mezőkkel → a séma frissült (`subtitle`, `page`, `usage`), a validátor hiba nélkül fut. A „hiányzó `title` jelez” ellenőrzés **kimaradt**: csak egyetlen prefációnak nincs címe (03-25, Gyümölcsoltó: a forrásban sincs), egy külön ellenőrzés zaj lenne
- [x] Web (képernyős ellenőrzés még a felhasználónál): `Tetel.astro` a `title`/`subtitle`/`page`/`usage` megjelenítése → kész, ha: `npm run check` 0/0/0, és egy adventi nap + 2027 évközi nap prefációja képernyőn jó (felhasználói ellenőrzés)
- [x] Dokumentáció: `API.md` (a „Prefáció-cím kibontása” hiányjegyzet törlése, új mezők), `DEVELOPMENT.md` (szkript használata) → kész, ha: a két szakasz frissült
- [x] Todolist: T-4 a 4. szakaszba, a P-listából ki → kész, ha: a 2.2 szakaszból és a priorizált listából eltűnt
- [ ] Commit (két rész), #68 hivatkozással — **csak ha kéred**

## Menet közben hozott döntések (átnézendő)

- **Hozzáadott sorszámok**: a szentek.json 12-17..24 prefációja („Krisztus kettős várása”) a testvértétel alapján **„II. adventi prefáció”** címet kapott, a 12-25 prefációja **„I. prefáció Urunk születéséről”** (alcím: „Krisztus a fény”). A forrásban nem volt kiírva a sorszám.
- **Elírás-javítások** (`TEXT_FIXES`, a törzsben és a fejlécben): `û`/`ô` → `ű`/`ő`, `igazsákos` → `igazságos`, `Ö megadja` → `Ő megadja`, `megkeresztelkedéséröl` → `…ről`, `<>` → `<br>` (Úrnapja).
- **Eldobva**: a „30.”, „58.” stb. sorszám a „mikor mondjuk” mondat elől (a misekönyv bekezdésszáma); az EVK34 végi „Szent vagy, szent vagy…” sor; a 03-19 „(és téged Szent József ünnepén)” betoldás-jelzés; a „Karácsonyi prefációk” közös oldal-címke (a `page` megmaradt).
- **Átfogalmazva**: három „I. vagy II. prefáció a Boldogságos Szűz Máriáról (…)” hivatkozás címe és oldala (`"457 (I.); 458 (II.)"`).
- **Megjegyzés az `usage`-ba**: a NAB05 végi „Ha nem a Lázárról szóló evangéliumot olvastuk…” és a 11-02 / 12-25 „A misekönyv … prefációt tartalmaz…” sor.
- **Címtelen** marad a 03-25 (Gyümölcsoltó) prefációja: a forrásban sincs cím.
- **Web**: a prefáció-ág most minden változatot kirajzol (eddig csak az elsőt), mert a kétprefációs napok alternatíva-listává váltak.
- **Ellenőrzés**: 345 változott napi fájl, 402 prefáció-előfordulás összevetve a korábbi kimenettel: a prefációkon kívül semmi nem változott, a párbeszéd mindenütt ott van, a törzsek szó szerint az eredetiből valók (a fenti javításokat leszámítva).

## Nyitott kérdések

Eldöntve (felhasználó, 2026-12-18):

- `subtitle` marad.
- Az ünnepélyes dallam oldala a `page` szövegébe kerül („440; ünnepélyes dallammal 1066”).
- A kimenet `text`-je elejére a generátor visszateszi az állandó párbeszédet (a KAPP és a saját olvasmány-oldalunk is így várja).
- A szkript a gyökérben marad, nincs `tools/` mappa (később úgyis törlendő).
- A hivatkozás-tételek egyelőre maradnak hivatkozásnak (`title` + `page`, `text` nélkül). Később ezekből **választható lista** lesz (pl. az „Évközi I–VIII.” nyolc közüli választást jelent), de az a T-5/T-7 munka.

A szkript a `--dry-run` helyett fordítva működik: alapból csak kiír, az `--apply` kapcsoló ír a fájlokba (biztonságosabb).

## Teendők a felhasználónál

- A fenti öt kérdés eldöntése (az alapértelmezés mehet).
- Az 56 különböző szöveg új alakjának átnézése, ideális esetben a misekönyvvel összevetve (a hivatkozás-tételek oldalszámai is).
- Képernyős ellenőrzés a weben.
