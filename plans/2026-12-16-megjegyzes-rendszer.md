# Megjegyzés-rendszer (T-12, T-13, T-15, T-16, T-23)

> Állapot: kész, két ellenőrzés nyitva · 2026-12-16 (a motor, a megjelenítés és a szövegek commitolva; nyitva: a szövegek végső átnézése, a mobil/nyomtatás ellenőrzése, 2028 határesetei)

## Cél

Egy naphoz **nulla, egy vagy több megjegyzés** tartozhat. Mindegyiknek van egy
rövid alakja a direktórium-kártyán, és egy hosszabb, magyarázó alakja a napi
nézetben, az olvasmányok felett, nyitott lenyílóban.

Kész, ha 2027-02-07-en (évközi 5. vasárnap) a kártyán ott a Balázs-áldás és a
világ éhezőiért szóló nap rövid üzenete, alatta nyitva a két hosszú szöveg, egy
átlagos köznapon pedig nincs semmi.

## Hol tároljuk? Egy új fájlban, mindent

`readings/megjegyzesek.json`, és **a `szentek.json`-ba semmi**, a
Balázs-áldás és a hamvazás sem. Az okok a mostani adatból:

- **Balázs napján a saját tartalom nem jut el a lapra.** Tetszés szerinti
  emléknapon a `szentek.json` tartalma a `parts2`-be kerül, a napi lap viszont
  csak a `parts` info-részeit olvassa. Több mai megjegyzés emiatt most sem
  látszik (pl. Szent Vencel, Boldog IV. Károly).
- **A megjegyzés nem az ünneplésé, hanem a napé.** A Balázs-áldás a következő
  vasárnapra is kell, és ha febr. 3. vasárnapra esik, Balázs nincs is a
  naptárban.
- **Hamvazószerda nincs a `szentek.json`-ban**, hanem az `olvasmanyok.json`-ban.
  Két helyre írnánk ugyanazt a fajta adatot.
- **A gyűjtések és világnapok úgyis külön fájlt kérnek.** Ha az megvan, a
  másik néhány tétel is elfér benne, és egy helyen kell keresni.

A `commentaries.json` sem jó: ünnepléshez kötött, a web nem jeleníti meg, és az
egyetlen bejegyzése (virágvasárnap) a kódkeresés hibája miatt nem is kapcsolódik
a naphoz.

Az `info` részek maradnak, ahol vannak: azok az adott ünneplés **olvasmányairól**
szólnak, nem a napról.

## A fájl formája

```json
{
  "balazs-aldas": {
    "when": { "date": "02-03" },
    "on": [0, "nextSunday"],
    "title": "Balázs-áldás",
    "short": "Ma végezhető a Balázs-áldás.",
    "text": "Hosszabb magyarázat a híveknek…"
  }
}
```

**`when` - a horgony-nap.** Négyféle lehet:

| Szabály | Példa | Mire kell |
|---|---|---|
| `date` | `"02-03"` | Balázs, Mindenszentek, jan. 1., szept. 1. |
| `readingsId` | `"NAB04"` | nagyböjt 4. vasárnapja; a kulcs a `vasA/B/C.json` vagy az `olvasmanyok.json` kulcsa |
| `celebration` | `"Szent József, a Boldogságos Szűz Mária jegyese"` | áthelyezhető ünnep |
| `sundayOfMonth` | `"10/-2"` | október utolsó előtti vasárnapja |

A `readingsId` és a `celebration` a generátor **már meglévő** indexeiből
(`index_readings_id`, `index_name`) egyszerű kikeresés. A vasárnapi kulcs
**évbetű nélkül** áll, ahogy a `vasA.json`-ban: a `NAB04` az `ANAB04`, `BNAB04`
és `CNAB04` napra is illik.

A `szentek.json` kulcsai naptári dátumok (`02-03`), ezért ott a `date` szabály
használja ugyanazt az alakot, de a **dátumot** nézi, nem az aznapi ünneplést. Így
a Balázs-áldás akkor is megjelenik, ha febr. 3. vasárnap.

**`on` - a horgonyhoz képest mikor jelenjen meg.** Napok száma (`0`, `-1`, `-7`)
vagy `"previousSunday"`, `"nextSunday"`, `"nearestSunday"`. Ha elmarad: `[0]`.

**`skipIfSunday`** (elhagyható): ha a horgony-nap vasárnapra esik, a megjegyzés
kimarad. Csak a `T-13` használja: vasárnapra eső ünnepet nem kell külön kihirdetni.

**Szövegek.** A `short` és a `text` közül az egyik elhagyható: `short` nélkül
nincs a kártyán, `text` nélkül nincs a napi nézetben. Ha az előzetes más szöveget
kíván („jövő vasárnap gyűjtés"), az külön bejegyzés ugyanazzal a `when`-nel.

## Az első tartalom

### Liturgikus megjegyzések (`T-12`, `T-23`)

| Megjegyzés | Szabály | 2026 | 2027 |
|---|---|---|---|
| Hamvazószerda | `NAB003Szerda` | 02-18 | 02-10 |
| Hamvazás a következő vasárnapon | `NAB01` | 02-22 | 02-14 |
| Balázs-áldás | `02-03`, `[0, nextSunday]` | 02-03, 02-08 | 02-03, 02-07 |
| Szent József nagyböjtben | `celebration` | 03-19 | 03-19 |
| Rózsaszín, nagyböjt 4. | `NAB04`, `[-1, 0]` | 03-14, 03-15 | 03-06, 03-07 |
| Rózsaszín, advent 3. | `ADV03`, `[-1, 0]` | 12-12, 12-13 | 12-11, 12-12 |
| Mindenszentek estéje (`T-23`) | `11-01` | 11-01 | 11-01 |

- Szent Józsefet névvel keressük: 2028-ban márc. 20-ra kerül, és a `readingsId`
  is `03-20` lesz `03-19` helyett (`T-22`).
- A rózsaszín szombatra is kell, mert a hivatalos szöveg „a ma esti és a
  következő nap" szertartásairól szól.

### Parancsolt ünnep előtti vasárnap (`T-13`)

Öt bejegyzés (`01-01`, `01-06`, `08-15`, `11-01`, `12-25`), mind
`["previousSunday"]` és `skipIfSunday`. Pl. 2027. jan. 1. → 2026-12-27; 2027.
aug. 15. vasárnap, ezért kimarad.

### Világnapok, könyörgőnapok (`T-15`)

| Megemlékezés | Szabály | 2026 |
|---|---|---|
| A béke világnapja | `01-01` | 01-01 |
| Isten igéjének vasárnapja | `EVK03` | 01-25 |
| Szerzetesi hivatásokért | `02-02` | 02-02 |
| A betegek világnapja | `02-11` | 02-11 |
| Könyörgő nap a világ éhezőiért | `NAB003Szerda`, `[-3]` | 02-15 |
| Jó termésért (Búzaszentelő) | vasárnap `4/-1` | 04-26 |
| Papi hivatásokért | `HUS04` | 04-26 |
| Mise a Szentatyáért | `05-08` | 05-08 |
| Társadalmi kommunikáció világnapja | `HUS06` | 05-10 |
| Nagyszülők és idősek világnapja | vasárnap `7/4` | 07-26 |
| Teremtésvédelem világnapja | `09-01` | 09-01 |
| Táskaáldás (javaslat) | vasárnap `9/1` | 09-06 |
| Elvándorlók és menekültek világnapja | vasárnap `9/-1` | 09-27 |
| Terménybetakarítási hálaadás | vasárnap `10/1` | 10-04 |
| Missziós vasárnap | vasárnap `10/-2` | 10-18 |
| Szegények világnapja | `EVK33` | 11-15 |

### Országos gyűjtések (`T-16`)

Mindegyik két bejegyzés: a napján (`[0]`) és az előző vasárnapon (`[-7]`, csak
`short`: „Jövő vasárnap gyűjtés…"). A két utolsónál, ahol a horgony nem maga a
gyűjtés napja, az `on` értéke más.

| Gyűjtés | Szabály | 2026 |
|---|---|---|
| Katolikus iskolák | vasárnap `2/-1` | 02-22 |
| Szentföld | `NAB05` | 03-22 |
| Missziók | vasárnap `10/-2` | 10-18 |
| Péter-fillér | `06-29`, `["nearestSunday"]` | 06-28 |
| Karitász | `11-19`, `["nextSunday"]` | 11-22 |

Az utóbbi kettő előzeteséhez az `on` elemei összetehetők:
`["nearestSunday", -7]` egy listaelemként (`[["nearestSunday", -7]]`) azt jelenti,
hogy a legközelebbi vasárnap előtt egy héttel.

A 2026-os dátumok a todolist Függelékével egyeznek (a horgony-napok a 2024-2028-as
breviar-adaton ellenőrizve).

## A szövegek

- **`short`**: a direktórium hivatalos, egyszerű mondata, lehetőleg szó szerint a
  todolist Függelékéből, szükség esetén rövidítve.
- **`text`**: a híveket támogató lelkiségi magyarázat, **egy bekezdésben**, Elek
  László SJ hangján (az `eletiras-elek-laszlo-hangjan` skill-lel).
- Claude írja a vázlatot, a felhasználó javítja. Jóváhagyás nélkül nem kerül be
  szöveg a fájlba.

## Döntések

- **A liturgikus napot a meglévő olvasmány-azonosító jelöli** (`NAB04`, `ADV03`),
  nem új kulcsforma. *(A felhasználó javaslata.)* A korábbi időszak-hét-nap
  kulcsnál (`6-4-0`) olvashatóbb, és advent 3. vasárnapja dec. 17-én is
  ugyanaz a kulcs.
- **Egyetlen új fájl**, vegyes tárolás nélkül. *(A felhasználó döntése.)*
- **Az első körbe minden bekerül**: `T-12`, `T-13`, `T-15`, `T-16`, `T-23`. *(A
  felhasználó döntése.)*
- **A hosszú szövegek mind nyitva vannak.** *(A felhasználó döntése.)*
- **Könyörgő nap vs. világnap.** Ami nem egyértelmű világnap, az könyörgő nap.
  *(A felhasználó döntése.)* Ezért a szerzetesi és papi hivatásokért, az
  Isten igéjének vasárnapja, a Szentatyáért és a világ éhezőiért, valamint a
  búzaszentelő napja „Könyörgő nap …” szöveget kap. A „Táskaáldás” és a
  „Terménybetakarítási hálaadás” bejegyzést nem változtattam, ezeket a
  felhasználó még eldönti.
- **Missziós vasárnap és missziós gyűjtés egy bejegyzés** (`misszios-vasarnap`:
  „Missziós vasárnap. Országos gyűjtés a missziók javára."), mert ugyanarra a
  napra esnek; az előzetes (`gyujtes-misszio-elozetes`) is egy. Ez zárta le a
  korábbi nyitott kérdést.
- **A Balázs-áldás és a rózsaszín rövid szövege kicsit átfogalmazva** a
  todolist szó szerinti szövegéhez képest, hogy ugyanaz a mondat igaz legyen
  mindkét napon, ahol megjelenik („Február 3-án és az azt követő vasárnapon…",
  „A szombat esti és a vasárnapi szertartásokon…").
- **A Mindenszentek esti üzenet nem említ rangszámot**, csak azt, hogy Halottak
  napjának nincs előestéje (ez a `T-14` szabályából következik, ellenőrzött).
- **Nap-szintű `notes` lista a kimenetben**, a `date` és a `celebration` mellett,
  `{id, title, short, text}` elemekkel. Üresen is kiírjuk (`[]`), mint a többi
  mezőt. Így az API-fogyasztók is megkapják.
- **A szabályt a generátor értékeli ki**, a honlap csak megjelenít.
- **A kártyán** a rövid üzenetek az ünneplések után, a zsolozsma-sor előtt állnak,
  soronként egy. Nyomtatásban is látszanak.
- **A napi nézetben** a kártya és az első ünneplés címe között, a nap összes
  ünneplése felett, egyszer. Mindegyik külön `<details open>`, a meglévő
  `.kinyithato` stílussal. A címlap mai napja ugyanígy.
- **A naptár-nézetbe csak a megjegyzés címe kerül** (a rövid üzenettel
  rendelkezőké), apró betűvel az ünnepek alatt. Az RSS-be és az OG-képre most
  nem kerül. *(Változás: eredetileg a naptárba sem került volna; a felhasználó
  kérte.)*
- **Új fájlok:** az adatfájl, `lib/note_processor.py` és
  `web/src/components/Megjegyzes.astro`. Új függőség nincs.

## Checklist

- [x] `lib/note_processor.py`: a négy `when` és az `on` kiértékelése → 21 doctest
      lefut hiba nélkül, köztük az évhatár (jan. 1. előtti vasárnap az előző
      évben: 2026-12-27) és a `nearestSunday` mind a négy irányban
- [~] 2028-as határesetek (advent 3. = 12-17, Szent József = 03-20) → **nem
      ellenőrzött**: a 2028-as év napjait nem generáltam (a `generate.py`
      minden futáskor törli a korábbi kimenetet). A horgony-kulcsok a nyers
      2028-as naptárban megvannak (`3A`, `20.3.`), de a kikeresést nem futtattam
- [x] A szabályok próbája a todolist Függelékén → mind a 16 világnap és a 4+1
      gyűjtés-sor kifejezhető; a 2026-os és 2027-es dátumuk egyezik a
      táblázatokkal (36 bejegyzés, 0 eltérés, a `Függelék` szerint)
- [x] Szövegvázlatok csoportonként → a `T-12`+`T-23`, a `T-13`, a `T-15`
      (terménybetakarítás és táskaáldás is) és a `T-16` hosszú szövege megírva;
      az „előzetes" (jövő vasárnapi) bejegyzéseknek csak rövid üzenetük van.
      A felhasználó még egyszer átnézi (lásd „Teendők a felhasználónál")
- [x] `readings/megjegyzesek.json` → létezik, mind a 36 bejegyzés benne van,
      commitolva (888f9cf); a szövegek végső átnézése a felhasználónál van
- [x] Bekötés a `generate.py`-ba, a napi ciklus utáni lépésbe → 2025-2027
      újragenerálva, nincs figyelmeztetés; minden napnak van `notes` kulcsa
- [x] Elgépelés elleni védelem → egy szándékosan rossz nevű bejegyzés
      `error()`-t ad, a jó nevű a helyére kerül
- [x] `igenaptar-schema.json`, `API.md`, `DEVELOPMENT.md`, `tipusok.ts` →
      `validate_igenaptar.py` sikeres (a két figyelmeztetés régi: 4 olvasmány
      nélküli ünneplés, 15 `short_title: null`, ez a `T-1`)
- [x] `DirektoriumKartya.astro`: rövid üzenetek → a kész HTML-ben látszik a
      címlapon, a napi és a heti nézeten (2027-02-07); a nem érintett napon
      (2027-02-08) nincs elem
- [x] `Megjegyzes.astro` a napi lapon és a címlapon → a kész HTML-ben
      `<details ... open>`; **két hosszú szöveg egymás alatt** egyetlen napon
      sem fordul elő a mostani adatban, ezt nem láttam
- [x] `npm run check` (0 hiba) és `npm run build` (2054 oldal) hibátlan
- [ ] Mobil (≤600px) és nyomtatási kép ellenőrzése böngészőben → **nem
      ellenőrizve**, nincs képernyőkép-eszköz ebben a munkamenetben
- [x] Naptár nézet: a megjegyzések címe röviden (csak a rövid üzenettel
      rendelkezőké) → a kész 2027-es naptár HTML-jében a 02-03-i és 02-07-i
      napon látszik; `npm run check` 0 hiba
- [x] Generált kimenet commitolva (e62d133)
- [x] `T-12`, `T-13`, `T-15`, `T-16`, `T-23` átvezetése a todolist 4. szakaszába
      → megtörtént (a felhasználó kérésére, a szövegek végső átnézése nélkül)

## Nyitott kérdések

- A `T-13` és a `T-15` (12 világnap) bejegyzéseihez hosszú szöveg készült. A
  `T-15` szövegei az interneten (Magyar Kurír, Vatikán) ellenőrzött tényekre
  épülnek: Aperuit illis (2019), szerzetesi élet napja (1997), betegek napja
  (1992, Lourdes), Jó Pásztor vasárnapja, Leó pápa kommunikációs üzenete. Kell-e
  hosszú szöveg a `T-16` (gyűjtések) bejegyzéseihez, vagy elég a rövid üzenet?
  → Kell, megírva (Péter-fillér: a pápa karitatív céljaira; Szentföld: a
  ferencesek intézményeire; missziós: Pápai Missziós Művek; Karitász: rászoruló
  magyar családok).
- **A gyűjtések útja (egyházmegye → MKPK/Róma):** a keresésben nem találtam
  forrást arra, hogy a befolyt összeg általában az egyházmegyén át jut-e
  tovább, vagy melyik gyűjtést hol használják fel. A szövegekbe ezért csak a
  megerősített címzett került. Ezt a püspöki körlevelekből / MKPK-ból érdemes
  pontosítani. A katolikus iskolák gyűjtésének felhasználásáról sincs forrás.
- **Kétszeres hosszú szöveg egy napon:** 2026-04-26-án a búzaszentelő és a papi
  hivatások egymás alá kerül. Elfogadható, vagy a Búzaszentelő kapjon
  elsőbbséget?

## Teendők a felhasználónál

- A liturgikus állítások és hivatkozások (Præorator 147. o., RMÁR 305., PS 25.)
  ellenőrzése; ezeket a todolistből vesszük át.
- `T-23`: a „Halottak napja 2-es, Mindenszentek 3-as rang" állítás ellenőrzése. A
  mi adatunkban mindkettő 3-as szintű; ezért a szövegbe nem került rangszám.
- **A Præorator oldalszáma:** a Balázs-áldásnál és a terménybetakarítási
  hálaadásnál is „147. old." áll a jegyzetedben. Az egyik elírás lehet.
- **2031. november 1. szombat, november 2. vasárnap.** Ilyenkor Halottak napja
  vasárnapra esik, és a „ma este még Mindenszentek miséjét mondjuk" üzenet
  tévedhet. A generátor ma 2028-ig számol, de a szabály előtte érdemes
  átgondolni.
- **A szövegek átnézése** (`readings/megjegyzesek.json`, a `T-12`/`T-23`
  hosszú szövegei), és hogy a lelkiségi állítások (pl. a Balázs-legenda, a
  Laetare/Gaudete elnevezés) rendben vannak-e.

## Mellékesen talált hibák (nem ennek a tervnek a része)

- A `parts2`-be kerülő `info` részek nem jelennek meg a napi lapon.
- A `commentaries.json` virágvasárnapi kommentárja sosem kapcsolódik a naphoz:
  `findCommentaries()` a `readingsId`-t (`ANAB06`) veti össze a
  `readingsBreviarId`-vel (`6P`).
- 2025-11-02 (vasárnap) `évközi 31. vasárnap`-ként szerepel, pedig a
  `szentek.json` saját megjegyzése szerint ilyenkor is a halottak napi misét kell
  venni. Legközelebb 2031-ben fordul elő.
