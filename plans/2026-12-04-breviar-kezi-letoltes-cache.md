# Breviar adatforrás: kézi letöltéses cache + batyuk commitolás + CI átalakítás

> Állapot: kész · 2026-12-04

## Cél

A zsolozsma-naptár forrása (`breviar.kbs.sk`) megszűnt, az utódja (`breviar.sk`)
Cloudflare JS-challenge mögé van zárva — sem `curl`, sem Python `requests` nem
jut át rajta, csak egy valódi böngésző. Emellett a `static.yml` cron deploy is
le van állítva nyár óta (GitHub automatikusan kikapcsolja inaktivitás után),
úgyhogy az éles oldal jelenleg egyáltalán nem frissül automatikusan.

Megoldás, amíg nincs jobb automata hozzáférés a forráshoz:
- a script felismeri, ha nincs elég friss letöltött breviar-adat — **minden
  szükséges évre egyszerre**, a feldolgozás legelején —, és ahelyett, hogy
  (hiába) próbálna HTTP-vel letölteni, minden hiányzó/elavult évhez
  egyértelmű instrukciót ad: a pontos URL és a pontos célfájlnév (pl.
  `breviarData_2026.json`), hogy böngészőből lementve biztosan jó névvel
  kerüljön a helyére,
- a `generate.py`-t ezután **lokálisan** futtatjuk (a felhasználó gépén),
- a generált `batyuk/*.json` kimenetet **commitoljuk** a repóba,
- a `validate-pr.yml` CI ezután **nem generál**, csak validálja a commitolt
  `batyuk/` tartalmat (darabszám, nem üres, érvényes JSON, séma).

## Döntések

- **Cache-korra az 1 napos határ**: a meglévő
  `file_handler.isFileOldOrMissing(path, max_age_seconds)` függvényt újrahasz-
  náljuk, csak a breviar-hívásnál 86400-ra állítjuk a jelenlegi 1 óra (3600)
  helyett. Nincs új cache-mechanizmus.
- **Nincs automatikus letöltési kísérlet, ha a cache elavult**: a kód ne
  próbálkozzon HTTP-vel (az biztosan 403-at kapna). Mivel egy futás több évet
  is érinthet (`--previous-years 1 --do-next-year` → akár 3 év egyszerre), a
  cache-ellenőrzés **minden szükséges évre lefut a legelején**, mielőtt bármi
  más elindulna, és ha van hiányzó/elavult év, egy közös hibaüzenetben
  listázza mindet: pontos URL + pontos célfájlnév (`breviarData_{year}.json`)
  minden érintett évhez — így egy menetben kiderül, mit kell letölteni, nem
  kell háromszor újrafuttatni a scriptet.
- **A "szükséges évek" köre szélesebb, mint a `--previous-years`/
  `--do-next-year` által adott évek**: `loadLocalSolemnities()`
  (`lib/data_loader.py:140-142`) minden feldolgozott évhez betölti a
  **szomszédos (±1) éveket is** (a vasárnapra eső helyi főünnepek
  kigyűjtéséhez). Ezt eddig figyelmen kívül hagytam — enélkül az előzetes
  ellenőrzés hiányos lenne. Konkrétan: évek = {2025, 2026, 2027} esetén a
  valóban szükséges breviar-fájlok halmaza {2024, 2025, 2026, 2027, 2028} —
  pontosan ezt láttuk is a korábbi CI-logban. **Ez nem felesleges munka**: a
  `years` mindig összefüggő tartomány (`--previous-years`/`--do-next-year`
  miatt), a tartomány közepén lévő éveknek a szomszédai már benne vannak a
  kért halmazban (2026 szomszédai: 2025, 2027 — mindkettő már ott van); csak
  a tartomány két szélső éve (2025 és 2027) néz ki egyet a saját szélén
  túlra (2024, illetve 2028). Ezért az előzetes ellenőrzésnek elég a
  `[min(years)-1, max(years)+1]` egybefüggő tartományt néznie — nem kell
  minden évhez külön-külön ±1-et unózni, mert a `years` halmaz eleve
  összefüggő.
- **Mellékesen javítandó inkonzisztencia**: a `loadLocalSolemnities` jelenleg
  a szomszédos évekre csak azt nézi, létezik-e a fájl (`os.path.exists`), a
  korát nem — ellentétben a fő évek `isFileOldOrMissing` (1 napos) ellenőrzé-
  sével. Ezt egységesítjük, hogy a szomszédos évek cache-e is maximum 1 napos
  lehet, különben csendben örökre elavulhatna.
- **`--previous-years 1 --do-next-year` marad** (a `--year` pedig az
  alapértelmezett, mindig a mai év) — ez a felhasználó kimondott igénye:
  "az év minden pillanatában meglegyen az aktuális, a következő és az előző
  naptári év is, több nem kell". Ebből a `loadLocalSolemnities` ±1-es
  paddingja miatt **mindig 5 breviar-fájl** lesz szükséges (bázisév −2-től
  bázisév +2-ig) — ez nem csökkenthető anélkül, hogy az "előző/következő év
  mindig megvan" elvárásból engednénk. Ez tehát a minimális ár a kimondott
  igényhez, nem túltervezés.
- **A `breviarData_{year}.json` cache-fájlok nem kerülnek a repóba** — ezek a
  felhasználó gépén lokális, kézzel frissített nyers adatok, nem build-
  eredmény. Marad a `.gitignore`-ban.
- **A `batyuk/*.json` kikerül a `.gitignore`-ból** — ez lesz a commitolt
  build-eredmény, amit a validáció ellenőriz, és amit a deploy felhasznál.
- **A validáció ne csak darabszámot nézzen**: ellenőrizze, hogy az
  `igenaptar.json`-ban szereplő minden dátumhoz **tényleg létezik** a
  megfelelő `batyuk/{date}.json` napi fájl (nem csak hogy "elég sok" van
  belőlük), és hogy minden generált évhez megvan a `batyuk/{year}.json`,
  `batyuk/{year}_simple.json`, `batyuk/{year}_index.json` hármas is — nem
  csak a napi fájlokat nézi.
- **Új, egyszerű validáló lépés** ezekre — a meglévő `validate_igenaptar.py`
  mellé tesszük egy kis kiegészítésként (nem külön fájlba), mert a kettő
  logikailag összetartozik (ugyanaz a "validáld, ami a repóban van" lépés).
- **`static.yml` újraélesztése, átalakítva**: a napi `schedule` (cron) trigger
  törlésre kerül — ne fusson naponta. Csak `push` a `main`-re indítja. A
  `generate.py`-futtatás helyett a (kiegészített) validáló lépést futtatja,
  és csak ha az zöld, nyomja le a meglévő, commitolt `batyuk/` tartalmat a
  deploy lépésekkel. Nincs generálás a deployban, mert az már a commitban
  benne van.
- **CI függőségek egyszerűsítése**: mivel `generate.py` többé nem fut CI-ban,
  a `pip install -r requirements.txt` lépés mindkét workflow-ban
  (`validate-pr.yml`, `static.yml`) felcserélhető egy `pip install
  jsonschema`-ra — a validáláshoz csak ez kell, a `requests`/`xmltodict`/
  `Levenshtein` már nem. Kevesebb függőség, gyorsabb CI.
- **Helper HTML a kézi letöltés megkönnyítésére**: amikor a preflight-
  ellenőrzés hiányzó/elavult évet talál, a szöveges hibaüzenet mellett a
  script egy `breviar_letoltes.html` fájlt is generál a repo gyökerében
  (sima string-formázással, nincs új függőség) a hiányzó évek pontos
  URL-jeivel és célfájlneveivel. **Nincs gitignore-olva** — sima, trackelt
  fájl, csak nem a `batyuk/` alatt van, így sosem kerül be a deployba
  (a `static.yml` csak a `batyuk/` mappát tölti fel). Egyszerűbb így
  tisztán tartani a fájlokat, mint elrejtett generált fájlként kezelni. A fájl JS-e minden évhez egy gombot ad:
  `fetch()` + `Blob` + `<a download="breviarData_{year}.json">` próbálja
  egyből a helyes névvel elmenteni a választ. **Nem garantált, hogy ez
  működik** — ha a `breviar.sk` nem küld megengedő CORS headert, a `fetch()`
  elhasal (ezt csak valódi böngészőből lehet kideríteni, a sandboxból nem).
  Ezért a gomb mellett mindig ott van a sima link + a pontos elmentendő
  fájlnév is, kézi Ctrl+S fallbackként — így akkor is jobb, mint a puszta
  szöveg, ha a CORS blokkol.
- **Tudatos korlátozás, amit érdemes leírni a README-ben**: a CI ezentúl csak
  a *struktúrát* validálja (van-e elég fájl, érvényes-e, nem üres-e), nem azt,
  hogy a `batyuk/` tartalma **naprakész-e** a `readings/` vagy a feldolgozó
  kód (`lib/*.py`) legutóbbi módosításaihoz képest — azt csak a lokális
  `generate.py`-futtatás biztosítja. Ha egy PR olvasmányt vagy
  feldolgozólogikát módosít, de nem futtatják utána a generálást és nem
  commitolják a frissített `batyuk/` fájlokat, a CI zölden átmegy, de az éles
  oldal tartalma elmarad a forrástól. Ez a README-ben explicit figyelmeztetés
  lesz, nem csak hallgatólagos elvárás.
- **Régi batyuk/*.json fájlok automatikus törlése generálás előtt**: a
  `generate.py` eddig sosem törölt, csak felülírt/hozzáírt - ezért a
  korábbi évek/futások már nem releváns napi és évi fájljai (pl. egy olyan
  év, ami kiesett a `--previous-years`/`--do-next-year` ablakból)
  örökre a `batyuk/` mappában maradtak volna, és évről évre halmozódtak
  volna. Megoldás: a generálás elején (`cleanOldBatyukJsonFiles`) törli az
  összes `batyuk/*.json` fájlt, és csak azután írja újra, amit az
  aktuális futás tényleg előállít. A `batyuk/` alatti nem-JSON fájlokat
  (html, css, zip, readme.md - kézzel karbantartott frontend-eszközök)
  nem érinti.
- **Repó-méret, elfogadott velejárója**: 3 év × ~365 napi fájl + évi
  összesítők (`{year}.json`, `_simple`, `_index`) + `igenaptar.json` ≈
  1100 commitolt fájl. A napi fájlok tartalma évek között stabil (csak
  forrásváltozásra módosul), de az `igenaptar.json` a futtatás napjától
  függő ±30/365 napos ablakot tartalmaz, így az minden egyes újragenerálásnál
  diffel — ez a jelenlegi szűrési logika velejárója, nem új probléma.

## Checklist

- [x] `lib/data_loader.py` / `generate.py`: a breviar-cache ellenőrzése 1
      napra állítva, a `[min(years)-1, max(years)+1]` egybefüggő
      tartományra, a feldolgozás legelején lefut (`ensureBreviarDataReady`,
      hívva `generate.py main()`-ből a years összeállítása után, a
      generálási ciklus előtt); ha van hiányzó/elavult év, egy közös
      hibaüzenetben listázza mindegyik pontos URL-jét és célfájlnevét,
      majd hibával leáll. Letesztelve: cache nélkül mind az 5 szükséges év
      (2024-2028) felsorolásra került, exit code 1; egy teszt-XML
      konvertálása után az adott év lekerült a hiányzó listáról.
      **Terven túli egyszerűsítés**: a `loadLocalSolemnities`-ben és a régi
      `generateLelkiBatyuk`-ban lévő per-call `isFileOldOrMissing`/
      `downloadBreviarData` ellenőrzést nem `isFileOldOrMissing`-re
      cseréltük, hanem **teljesen töröltük** - mivel a preflight a
      generálási ciklus előtt mindig lefut és garantálja a frissességet,
      ott már redundáns lett volna.
      Emellett a `downloadBreviarData` HTTP-letöltő függvényt
      **lecseréltük** `convertBreviarXml`-re (kézzel letöltött nyers XML
      lokális, hálózat nélküli konvertálása JSON-ra) - ezt egy fontos,
      korábban át nem gondolt részlet indokolta: a cgi-bin válasza XML, a
      `loadBreviarData` viszont JSON-t vár, tehát a böngészőből mentett
      fájl nem lehet közvetlenül `breviarData_{year}.json` - kell egy
      staging `breviarRaw_{year}.xml` + lokális konverziós lépés. A
      `requests` csomag emiatt már sehol nem használt, kivéve a
      `requirements.txt`-ből is.
- [x] `.gitignore`: `batyuk/*.json` és a felesleges gyökérszintű
      `igenaptar.json` sor eltávolítva; `breviarRaw*.xml` hozzáadva a
      `breviarData*.json` mellé (mindkettő lokális, nem build-eredmény). A
      `breviar_letoltes.html` nincs gitignore-olva. Leellenőrizve: `git
      status` a `batyuk/*.json` fájlokat untracked-ként mutatja.
- [x] `breviar_letoltes.html` generálása a preflight hibaágban: minden
      hiányzó/elavult évhez egy "Letöltés" gomb (fetch+blob+download a
      helyes névvel) és egy fallback link + a pontos elmentendő fájlnév
      kiírva. Letesztelve: a fájl helyesen generálódott mind az 5 hiányzó
      évre, a HTML/JS szerkezete ellenőrizve (nem futtatva valódi
      böngészőben, mivel az automatikus fetch sikere a breviar.sk CORS
      fejlécétől függ, ami innen nem tesztelhető).
- [x] `validate_igenaptar.py` kiegészítése: ellenőrzi, hogy az
      `igenaptar.json`-ban szereplő minden dátumhoz megvan a
      `batyuk/{date}.json` napi fájl (érvényes, nem üres JSON), és hogy
      minden érintett évhez megvan a `batyuk/{year}.json`,
      `{year}_simple.json`, `{year}_index.json` is. Letesztelve szintetikus
      mintán (külön scratchpad mappában): hiányzó napi fájl, üres napi
      fájl, hiányzó évi összesítő, üres évi összesítő mind helyesen
      jelzett hibaként; majd mindet kijavítva az új szakasz zöldet adott.
- [x] `.github/workflows/validate-pr.yml`: a "Run generate script" lépés
      törölve, helyette a kiegészített `validate_igenaptar.py` fut a
      commitolt `batyuk/` tartalmon.
- [x] `.github/workflows/static.yml`: a `schedule` (cron) trigger törölve;
      a `generate.py`-hívás lecserélve a (kiegészített) validáló lépésre;
      a deploy lépések (Setup Pages / Upload artifact / Deploy to GitHub
      Pages) megmaradtak, generálás nélkül.
- [x] `validate-pr.yml` és `static.yml`: `pip install -r requirements.txt`
      helyett `pip install jsonschema`.
- [x] `README.md` frissítve: új "Zsolozsma-adat biztosítása" szakasz a
      kézi letöltésről; a "Feldolgozási Folyamat" ábra kiegészítve a 0.
      preflight-lépéssel; a `lib.data_loader` kódrészlet
      `ensureBreviarDataReady`/`convertBreviarXml`-re frissítve; a "🤖
      GitHub Actions Integráció" szakasz átírva (CI nem generál, csak
      validál) + explicit figyelmeztetés a staleness-korlátozásról; a
      `breviar.kbs.sk` hivatkozás frissítve `breviar.sk`-ra.
- [x] requirements.txt: `requests` sor eltávolítva (sehol nem használt
      többé a kódban).
- [x] `generate.py`: `cleanOldBatyukJsonFiles()` - a generálás elején
      törli az összes régi `batyuk/*.json` fájlt (a nem-JSON frontend-
      eszközöket nem érinti), hogy a korábbi évek/futások elavult kimenete
      ne halmozódjon fel. Letesztelve: a sessionben talált 734 régi,
      elavult `batyuk/*.json` fájl (amire a felhasználó korábban "ne bízz
      benne"-ként hivatkozott) a függvény hívásával helyesen törlődött, a
      `batyuk/*.html`/`.css`/`.zip`/`readme.md` fájlok érintetlenül
      maradtak.
- [x] Kézi letöltés (valódi `breviarRaw_{year}.xml` fájlok böngészőből) — a
      felhasználó egy `--disable-web-security --user-data-dir=...`-vel
      indított, elkülönített Chrome-instance-szel (a CORS miatt, ha a sima
      `fetch()` nem ment volna át) letöltötte mind az 5 évet (2024-2028).
- [x] Lokális generálás valódi adattal + teljes végpróba — a felhasználó
      lefuttatta a `generate.py`-t a valódi, letöltött adattal, ez
      hibátlanul létrehozta a `batyuk/2025.json` … `2027.json` és a
      hozzájuk tartozó napi/összesítő fájlokat, majd a
      `validate_igenaptar.py` is lefutott: **SIKERES**, 396 nap,
      mindegyikhez megvan a napi fájl és minden évi összesítő (1
      figyelmeztetés: 10 ünnepnek nincs olvasmánya - ez egy meglévő,
      ettől a változástól független adathiány, nem a mostani munka
      hibája).

## Nyitott kérdések

Nincs — a korábbi kérdések (static.yml viselkedése, `--previous-years`/
`--do-next-year` paraméterezés, validáció küszöbszáma) eldöntve, ld.
Döntések.

## Teendők a felhasználónál

- Amikor a script jelzi, hogy nincs friss `breviarData_{year}.json`: megnyitni
  a mellette generált `breviar_letoltes.html` fájlt böngészőben, és
  évenként rákattintani a "Letöltés" gombra (ha automatikusan lemegy a
  helyes névvel), vagy ha az nem sikerül, a fallback linkre kattintva
  Ctrl+S-sel elmenteni a kiírt, pontos névvel. A `--previous-years 1
  --do-next-year` paraméterezéssel ez **mindig 5 fájlt** jelent: a bázisév
  (a futtatás éve) −2-től +2-ig. Most (2026-ban) ez `breviarData_2024.json`
  … `breviarData_2028.json`; jövőre már `breviarData_2025.json` …
  `breviarData_2029.json` lesz.
- A `generate.py` évenkénti lokális futtatása, és a `batyuk/` változásainak
  commitolása/pusholása — ez ezentúl kézi, nem automatikus lépés.
- **Olvasmány- vagy feldolgozólogika-módosító PR után**: a `generate.py`
  újrafuttatása és a frissült `batyuk/` fájlok commitolása **ugyanabba a
  PR-be** (vagy legalábbis mielőbb utána) — a CI ezt már nem ellenőrzi
  automatikusan, ld. a Döntések "Tudatos korlátozás" pontját.
