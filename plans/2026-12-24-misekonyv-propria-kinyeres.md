# A Misekönyv mise-propriumainak kinyerése és átalakítása a readings/ formátumára

> Állapot: 1. fázis (kinyerés) és 2. fázis (átalakítás), 3. fázis (beolvasztás) kész · 2026-12-24

## Cél
A gyökérbeli `Misekonyv_1.pdf`-ből (PPEK-kiadás, 895 oldal, szöveges réteggel)
kinyerünk **minden mise-proprium formulát** (kezdőének, könyörgés, felajánló
könyörgés, áldozási ének, áldozás utáni könyörgés, …) egyetlen, fa szerkezetű JSON-ba,
az oldalon lévő minden adattal: szöveg, hivatkozás (`ref`), rubrikák, oldalszám,
kiemelések. A végén igaz lesz: van egy `misekonyv/propria.json`, amiből később
azonosítót keresünk (igenaptár-azonosító, szentek stb.), és befűzzük az adatbázisba.
Az azonosítók keresése és a befűzés a 2–3. fázisban történt.

## Háttér (mért tények)
- A PDF szöveges (Word-ből készült), OCR nem kell. 346 elemes tartalomjegyzéke van.
- Formázásból felismerhető: a részek címkéi piros félkövér nagybetűs sorok (KEZDŐÉNEK,
  KÖNYÖRGÉS, FELAJÁNLÓ KÖNYÖRGÉS, ÁLDOZÁSI ÉNEK, ÁLDOZÁS UTÁNI KÖNYÖRGÉS), a rubrikák
  piros szövegek, a szentírási hivatkozás a címke sorában jobbra álló piros szöveg
  (`Zsolt 24, 1-3`, `Vö. Iz 40,5`). A prefáció-hivatkozás piros név + fekete
  könyvoldal (`Adventi I. prefáció, 383.`). A „Vagy:” változatjelzők piros sorok.
- Címszintek: 18 pt (L1), 16,1 pt (L2), 13,9 pt (L3/L4, Times vagy Arial); a napi és
  szentcímek középre igazított félkövér 12 pt sorok („December 17.”, „Hétfő”,
  „Január 17.” + „Szent Antal apát”).
- A PDF-oldalszám (a lap tetején is) = a PPEK oldalszáma. A könyvben hivatkozott
  oldalszámok 23-mal nagyobbak (pl. Adventi I. prefáció: PDF 360, szövegben „383.”).
- Már létezik `readings/prefaciok.json` (másik PDF-ből), a prefációk szövegét
  nem kell újra kinyerni.

## Döntések
- **Eszköz: PyMuPDF** (szöveg + betűstílus + szín + pozíció egyben). Izolált venv-ben
  fut a scratchpadben, nem kerül a `requirements.txt`-be (67 MB, a CI-ben felesleges,
  a kinyerés egyszeri). A futtatás a szkript docstringjében van leírva.
- **Hely:** szkript `misekonyv_kinyeres.py` a gyökérben (mint a `split_*.py`), kimenet
  `misekonyv/propria.json`. **Nem `readings/` alá**, mert a `validate_igenaptar.py`
  az ottani összes `*.json`-t beolvassa (sharedRef-ellenőrzés), és egy nyers dump zavarná.
- **Hatókör (PDF-oldalak):** 104–350 időszaki rész; 476–491 ünnepélyes áldások és
  zárókönyörgések a népért; 492–646 szentek saját miséi; 647–702 közös rész; 703–747
  rituális misék; 748–816 különféle szükségletekben; 817–835 votív; 836–871 gyászmisék.
  **Kimarad:** 1–103 (bevezetők, naptár), 351–475 (a mise rendje, prefációk,
  eukarisztikus imák; a formulákban lévő prefáció-hivatkozások megmaradnak),
  872–895 (énekelhető részek, mutatók). A tartományok a szkript elején állíthatók.
- **Fa szerkezet:** a tartalomjegyzék szintjei (szövegegyezéssel) és a lapon belüli
  középre igazított félkövér címek adják a csomópontokat. Egy csomópontnak vannak saját
  elemei (rubrikák, részek) és gyerekei. Az egymás után álló címsorok („Január 17.” +
  „Szent Antal apát”) egy csomópont `cim_sorok` listája.
- **Elemek:** `resz` (címkés rész: `cimke`, `ref`, `tartalom`), `rubrika` (piros
  szöveg), `sor` (címke nélküli szöveg). A `resz.tartalom` sorokból (`sor`) és
  rubrikákból áll, a „Vagy:”-szerű jelzők rubrikaként, az utánuk következő szöveg
  külön `valtozatok` listába is bekerül.
- **Sorok:** minden PDF-sor külön marad (`szoveg`, `behuzas`, `oldal`), a kiemelések
  (piros, félkövér, dőlt) `html`-ben, és a teljes oldalszélességű sor `hosszu`
  jelzővel (esetleges tördelés-folytatás). A tördelés kezelése későbbi lépés.
- **Veszteségmentesség:** semmit nem javítunk és nem találunk ki (nincs azonosító,
  nincs szövegjavítás). Ellenőrzés: a kinyert szövegek összege egyezik az oldalak
  szövegével (a fejléc és az oldalszám nélkül).
- **Oldalszám:** `oldal` a PDF/PPEK-oldalszám. A nyomtatott könyv oldalszámaira
  szóló hivatkozások (`…prefáció, 383.`) szövegben maradnak.

## Checklist
- [x] PyMuPDF izolált venv-ben telepítve → kész, ellenőrizve: `import pymupdf` működik,
      a PDF megnyílik (895 oldal, 346 tartalomjegyzék-elem, szöveges réteg).
- [x] Szkript váz: `misekonyv_kinyeres.py` (sorok, kiemelések, jobbra álló `ref`)
- [x] Címek és fa: 736 csomópont, a tartalomjegyzék szintjeit követi
- [x] Részek, `ref`, rubrikák, változatok („Vagy:”): a 750. oldalon az ÁLDOZÁSI ÉNEK
      két változata (Jn 19. 34 és Jel 7, 12) külön `ref`-fel jelenik meg
- [x] Kimenet: `misekonyv/propria.json`, 4,9 MB, érvényes JSON
- [x] Ellenőrzés 1, szövegveszteség: 0 eltérő oldal (a szkript minden futáskor
      összeveti az oldalankénti szavakat; a fejléc és az oldalszám kivételével)
- [x] Ellenőrzés 2, statisztika: részek címkénként a `meta.reszek_cimkenkent`-ben
- [~] Ellenőrzés 3, kézi minták — a JSON-t csak a 750. oldalon vetettem össze a PDF-fel
      (korábban tévesen a 121. is itt állt). A szószám-ellenőrzés a rossz helyre került
      sorokat nem veszi észre: ilyenek voltak is, a 2. fázisban javítva (lásd ott).
- [x] Ismert problémák: `meta.ismert_problemak` (22 db kép, lásd lent)
- [x] Összefoglaló a felhasználónak

## Ismert korlátok
- A 22 „kép” jelzés (képenként egy, a 224. oldalon kettő) oldalszámai: 128, 197, 224, 231, 233, 236–243 stb. (zenei
  jegyek, képek). A képek tartalma nincs a JSON-ban, csak a helyük (`meta.ismert_problemak`).
- A „Különféle szükségletek” és a szentek közös részei a tartalomjegyzék szerinti
  fában vannak; a formulacímek (pl. „B”, „C” változatjelzők) külön csomópontok.
- A `valtozatok` heurisztikus („Vagy:”, „… héten”); a nyers `tartalom` mindig megvan.
- A fix „Ünnepélyes áldások” (476–491) a tartalomjegyzék szerint az „Időszaki rész”
  alá kerül.

## 2. fázis: átalakítás a readings/*.json formátumára

Szkript: `misekonyv_atalakitas.py` (csak beépített Python-modulok). Kimenet a `misekonyv/`-ben:
`vasarnapok.json`, `hetkoznapok.json`, `szentek.json`, `egyeb.json`.

### Döntések
- **Ugyanaz a szerkezet:** `{kulcs: {igenaptarId, name, parts[]}}`, több mise esetén lista;
  „Vagy” változatok beágyazott listában, feltétel („A évben”) a `cause`-ban.
- **Kulcsok:** ahol van a `readings/`-ben megfelelő, ott az; ahol nincs, hasonló saját kulcs
  (`KOZOS-`, `RITUALIS-`, `SZUKSEG-`, `VOTIV-`, `GYASZ-`, `ALDAS-`, `NEPERT-`, `BEV-`).
- **Több hétre szóló köznapok** hetenként külön bejegyzésben, csak a hétre illő változattal.
- **Prefáció:** `sharedRef` a prefaciok.json címére, könyvoldal vagy (saját szövegnél)
  legalább 90%-os szóegyezés alapján; a könyv eredeti szövege megmarad (`rubric` / `text`).
- **Rubrikák:** `info` rész; szöveggel vegyesen `<i>`-ben. Új mezők: `rank`, `hely` (csak ott
  ünneplik), `helyi` (ugyanaz a mise ott más címmel/ranggal), `group`, `pdfPage`, `number`.

### Checklist
- [x] Kinyerő javítása: elcsúszott dátumsorok, egyházmegyei címek, fel nem ismert címkék
- [x] Négy kimeneti fájl, érvényes JSON: 60 + 115 + 224 + 277 kulcs
- [x] Szövegvesztés: „hianyzo szoveg: 0 helyen” (a szkript minden futáskor ellenőrzi)
- [x] Minden `sharedRef` létező cím a prefaciok.json-ban; nincs rész nélküli bejegyzés
- [~] Kézi átnézés — minták átnézve (pl. ADV01, NAB05, NAB065Pentek, 08-20, 11-02), nem mind

### Ismert korlátok
- 25 prefációnak nincs `sharedRef`-je: nincs a prefaciok.json-ban (házasság, krizmaszentelés,
  Szentlélek, egység, szerzetesek, templomszentelés…), vagy általános az utasítás.
- SZUKSEG-IV-40: a könyv „Évközi vasárnapokra II., 405.”-öt ír, de a 405. oldalon a IV. van.
- A közös misékre utaló rubrikák („Vértanúk miséje, 726.”) nincsenek kulcshoz kötve.
- `KAR021Hetfo`…: „Vízkereszt után”-nak vettem; ez feltevés.

## 3. fázis: beolvasztás a readings/ alá

Szkript: `misekonyv_beolvasztas.py` (`--apply` nélkül csak kiírja, mit tenne; újrafuttatható).

### Döntések
- **A readings/ az újabb kiadás:** meglévő részhez nem nyúlunk; bejegyzésenként és
  résztípusonként csak a hiányzó misetétel kerül be, a mise rendje szerinti helyre.
- **Szentek név szerint párosítva**, nem dátum szerint (pl. Chantal Szent Johanna 12-12 → 08-12).
- **Kimarad:** rubrikák (régi oldalszámokra utalnak), DICSŐSÉG/HITVALLÁS (a generátor számolja).
- **Két generátorhiba javítva,** mert az új adattal rossz szöveg jelent volna meg: helyi vasárnapi
  ünnep miséjét nem öröklik a köznapok (`generate.py`); székesegyház felszentelése nem kapja
  az aznapi szent szövegeit (`lib/reading_processor.py`).

### Checklist
- [x] 999 új tétel; a korábbi részek változatlanok (HEAD-del összevetve), ismételve 0 teendő
- [x] `generate.py` 2025–2027 a meglévő (decemberi) zsolozsma-adatból, `validate_igenaptar.py` sikeres
- [x] `npm --prefix web run build`: 2340 oldal, hiba nélkül
- [x] Karácsonyi köznapok, évközi 1. és 34. hét miséje bekötve (+82 tétel az olvasmanyok.json-ban;
      `reading_processor.addWeekdayMass`): 2025–2027-ben 47 köznap kapta meg, más nap nem változott.
      A 34. hét eddig tévesen Krisztus Király miséjét örökölte. Emléknapokra (`level` 10–12) nem
      kerül, ahogy a vasárnapi mise sem. Elírás javítva a readings/-ben: „végéi” → „végéig”

### Átnézendő szövegek
- 07-18 Hedvig, 07-24 Kinga, 10-25 Mór: a régi szöveg még „Boldog”-ot mond.
- 07-29: a szöveg csak Szent Mártáról szól, az ünnep ma Márta, Mária és Lázár.
- 08-18 Szent Ilona (szlovákiai egyházmegyék): Eudes Szent János szövegeit kapja (az
  olvasmányait korábban is), mert nincs saját bejegyzése.

## Nyitott kérdések
- Nincs döntésre váró kérdés. A hatókör (prefációk és eukarisztikus imák kimaradása)
  a szkript elején egyszerűen módosítható, ha mégis kellenek.

## Teendők a felhasználónál
- Az „Átnézendő szövegek” eldöntése.
- Commit/push csak kérésre.
