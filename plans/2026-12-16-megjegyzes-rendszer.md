# Megjegyzés-rendszer (T-12, T-13, T-15, T-16, T-23)

> Állapot: terv, a fő döntések megvannak, a megvalósítás nem kezdődött el · 2026-12-16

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
| A világ éhezőiért | `NAB003Szerda`, `[-3]` | 02-15 |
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
- **Nap-szintű `notes` lista a kimenetben**, a `date` és a `celebration` mellett,
  `{id, title, short, text}` elemekkel. Üresen is kiírjuk (`[]`), mint a többi
  mezőt. Így az API-fogyasztók is megkapják.
- **A szabályt a generátor értékeli ki**, a honlap csak megjelenít.
- **A kártyán** a rövid üzenetek az ünneplések után, a zsolozsma-sor előtt állnak,
  soronként egy. Nyomtatásban is látszanak.
- **A napi nézetben** a kártya és az első ünneplés címe között, a nap összes
  ünneplése felett, egyszer. Mindegyik külön `<details open>`, a meglévő
  `.kinyithato` stílussal. A címlap mai napja ugyanígy.
- **A naptár-nézetbe, az RSS-be és az OG-képre most nem kerül.**
- **Új fájlok:** az adatfájl, `lib/note_processor.py` és
  `web/src/components/Megjegyzes.astro`. Új függőség nincs.

## Checklist

- [ ] `lib/note_processor.py`: a négy `when` és az `on` kiértékelése → kész, ha a
      doctestek lefutnak, köztük 2028 (advent 3. = 12-17, Szent József = 03-20)
      és az évhatár (jan. 1. előtti vasárnap az előző évben)
- [ ] A szabályok próbája a todolist Függelékén → kész, ha mind a 15 világnap és
      mind az 5 gyűjtés kifejezhető, és a 2026-os dátumuk egyezik a táblázattal
- [ ] Szövegvázlatok csoportonként (`T-12`+`T-23`, `T-13`, `T-15`, `T-16`) → kész,
      ha a felhasználó mindegyik csoportot átnézte
- [ ] `readings/megjegyzesek.json` a jóváhagyott szövegekkel → kész, ha a fenti
      táblázatok minden sora benne van
- [ ] Bekötés a `generate.py`-ba, a napi ciklus utáni lépésbe → kész, ha a 2026-os
      és 2027-es dátumok egyeznek a fenti táblázatokkal
- [ ] Elgépelés elleni védelem: ha egy bejegyzés egy évben egyetlen napra sem
      illik (és nem a `skipIfSunday` miatt), `error()` → kész, ha egy szándékosan elrontott név megjelenik az
      összefoglalóban
- [ ] `igenaptar-schema.json`, `API.md`, `DEVELOPMENT.md`, `tipusok.ts` → kész, ha
      a `validate_igenaptar.py` hibátlan
- [ ] `DirektoriumKartya.astro`: rövid üzenetek → kész, ha 2027-02-07-en látszik a
      címlapi, heti és napi kártyán
- [ ] `Megjegyzes.astro` a napi lapon és a címlapon → kész, ha nyitva jelenik meg,
      és két megjegyzés is elfér egymás alatt
- [ ] `npx astro check` és `npm run build` hibátlan
- [ ] Mobil (≤600px) és nyomtatási kép ellenőrzése böngészőben
- [ ] `T-12`, `T-13`, `T-15`, `T-16`, `T-23` átvezetése a todolist 4. szakaszába

## Nyitott kérdések

- Október utolsó előtti vasárnapján a Missziós vasárnap és a missziós gyűjtés
  ugyanarra a napra esik. Két külön megjegyzés legyen, vagy egy közös? A
  szövegvázlatnál dől el.

## Teendők a felhasználónál

- A liturgikus állítások és hivatkozások (Præorator 147. o., RMÁR 305., PS 25.)
  ellenőrzése; ezeket a todolistből vesszük át.
- `T-23`: a „Halottak napja 2-es, Mindenszentek 3-as rang" állítás ellenőrzése. A
  mi adatunkban mindkettő 3-as szintű.

## Mellékesen talált hibák (nem ennek a tervnek a része)

- A `parts2`-be kerülő `info` részek nem jelennek meg a napi lapon.
- A `commentaries.json` virágvasárnapi kommentárja sosem kapcsolódik a naphoz:
  `findCommentaries()` a `readingsId`-t (`ANAB06`) veti össze a
  `readingsBreviarId`-vel (`6P`).
- 2025-11-02 (vasárnap) `évközi 31. vasárnap`-ként szerepel, pedig a
  `szentek.json` saját megjegyzése szerint ilyenkor is a halottak napi misét kell
  venni. Legközelebb 2031-ben fordul elő.
