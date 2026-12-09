# Előesti szentmisék jelzése a direktórium-kártyán (T-14)

> Állapot: terv kész, kivitelezés nem kezdődött el · 2026-12-09

## Cél

Ha egy napon az **esti** szentmisén már a **másnapot** kell venni, ez látszódjon
a direktórium-kártyán - a másnapi ünneplés nevével és egy odavezető linkkel. Ma
ez sehol nem látszik: az előesti olvasmányrend helyesen a másnapnál van (pl. a
`Vigília - Szűz Mária mennybevétele` ünneplés 08-15-nél), de aki 08-14-et nézi,
semmit nem lát belőle.

Kész, ha: 2026-08-14 kártyáján ott a jelzés Nagyboldogasszonyra mutató linkkel,
2026-04-04-én (Nagyszombat) Húsvétvasárnapra mutatóval, minden szombaton a
másnapi vasárnappal - és egy köznapon (pl. 2026-08-13) nincs semmi.

## A szabály

Előeste **csak a főünnepeket és a vasárnapokat illeti** (a felhasználó
megfogalmazásában). Ebből, a nap **első** ünneplésének adatain:

```
(holnap.dayofWeek === 0 || holnap.celebrationType === "főünnep")
  && holnap.celebrationType !== "saját szöveg"
  && holnap.level <= ma.level
```

Ellenőrizve a teljes 2025-2027-es generált adaton: **186 nap** (2026-ban 63),
ebből **18 vigíliás** (évi 6: Húsvét, Pünkösd, Keresztelő Szent János,
Péter-Pál, Nagyboldogasszony, Karácsony) és 168 sima. A lista végignézve nincs
benne egyetlen olyan nap sem, ahol a másnap se nem vasárnap, se nem főünnep.

Amit a szabály helyesen kizár:

- **Hamvazószerda** - `level: 2`, de `celebrationType: "köznap"`, szerda.
  (A nyers „level 1-4" szabály ezt hibásan behozta volna.)
- **Nagypéntek, Nagyszombat, Halottak napja** - mindhárom
  `celebrationType: "saját szöveg"`. A `level` itt is félrevezetne: Nagypéntek
  `level: 1`, Halottak napja `level: 3`.
- **Ünnepek (`ünnep`, level 5-8) hétköznap** - nincs első vesperásuk.

Amit helyesen **behoz**, és amiért nem egyszerűsíthető tovább:

- **Nagyszombat → Húsvétvasárnap**: mindkettő `level: 1`, ezért kell `<=` a `<`
  helyett. A 2025-2027-es adaton a `<=` a `<`-hez képest pontosan ezt a három
  napot adja hozzá, semmi mást. Külön Nagyszombat-szabály így nem kell.
- **Urunk ünnepei vasárnapon** (Urunk megkeresztelkedése, Gyertyaszentelő,
  Szent Kereszt felmagasztalása, lateráni bazilika, Szent Család): ezek
  `ünnep` rangúak (level 5), tehát hétköznap nem volna előestéjük - de mivel
  vasárnapra esnek és a vasárnapot helyettesítik, első vesperásuk van. A
  `dayofWeek === 0` ág ezt magától, külön kivétel nélkül kezeli.
- **A rangösszehasonlítás valódi munkát végez**: ha szombatra főünnep esik és
  másnap évközi vasárnap van (pl. 2026-08-15 → 08-16), nincs jelzés, mert a
  főünnep II. vesperása erősebb. Ha viszont adventi vasárnap követi a szombati
  főünnepet, van jelzés, mert az adventi vasárnap erősebb.

## Döntések

- **Minden vasárnapra kiírjuk**, nem csak a főünnep-rangúakra - hiába
  köztudott a szombat esti vasárnapi mise. *(A felhasználó döntése; korábban
  felmerült, hogy zaj lenne, de az aszimmetria rosszabb.)*

- **Két szövegváltozat**, aszerint, hogy a másnapi ünneplések közt van-e
  `Vigília` nevű:
  - vigíliás: `Este már vigília: ` + a másnapi ünneplés neve
  - sima: `Este már a másnapról: ` + a másnapi ünneplés neve

  *(A 3. pont példájában „Este:" szerepelt prefixként - a 2./5. pont szerinti
  két változatot vettem véglegesnek; ha mégis az „Este:" a jó, egy sor.)*

- **A nevet nem rövidítjük.** - Jó hosszan: „Urunk születése: Karácsony –
  Vigília mise". A hosszú név maga mondja el, miről van szó.

- **Rang és liturgikus szín nem kerül ki** a jelzésbe. - A címsor formájából
  (és egy kattintásból) úgyis kiderül.

- **A link a másnapi lapra mutat** (`/{iso}/`), nem a konkrét ünneplés
  olvasmányaira. - Ott együtt látszik minden részlet, és az a lap gyarapodik.

- **`NapLink`-et használunk, nem `<a href>`-et.** - Ablakszél-szabály: a
  generált adat 2027-12-31-ig megvan, a megjelenítési ablak rövidebb
  (`ABLAK_JOVO_HONAP`). Ha a másnap kilóg, a `NapLink` magától sima szöveggé
  fokozza le a linket, a jelzés szövege megmarad.

- **Nyomtatásban is látszik** (nem kap `.csak-kepernyon` osztályt). - A
  nyomtatott direktórium a papnak/felolvasónak szól, pont ez kell neki papíron.

- **A `DirektoriumKartya.astro`-ba kerül.** - Egy helyen megírva mindhárom
  nézetben megjelenik: címlap (`pages/index.astro`), napi lap
  (`pages/[datum]/index.astro`), heti nézet (`pages/het/[vasarnap]/index.astro`).

- **Egyházmegyei főünnepöket most nem kezeljük, de a használat fel van jegyezve.**
  - Van néhány nap, ahol a főünnep nem az első ünneplés, hanem alternatívaként a
  második (pl. 2026-06-28: `évközi 13. vasárnap` mellett `Gyulafehérvár: A
  székesegyház felszentelése`). A kívánt megjelenés: „Este a váci egyházmegyében
  már másnapról vesszük". Ez `typeLocal`-téma, ezért az `RR-8`-hoz jegyeztük fel.

## Generátor-mező

A jelző **bekerül a generátorba** - így a KAPP és a többi API-fogyasztó is
megkapja, nem csak a honlap. Helye: a `date` objektum, a `proPopulo` mellett
(nap-szintű liturgikus származtatott adat; az előeste a NAP estéjéről szól, nem
egy-egy ünneplésről, így nem is ismétlődik a többszörös ünneplésű napokon).

**Beszédes értékek, nem 0/1/2:**

| `date.anticipatedMass` | jelentés |
|---|---|
| `null` | nincs előeste |
| `"vigília"` | van, és saját **vigília-miséje** van (a másnap első ünneplése a „Vigília…") |
| `"másnap"` | van, de a másnap **saját szövegeit** vesszük |

Miért a szöveges érték a jobb (a felhasználó felvetése, egyetértek vele):

- **Nincs sorrendi viszony** a két „van" eset között - egyik sem „több" a
  másiknál, csak másféle. A `level` és a `dayOfPenance` számai valódi
  skálát kódolnak (rang, szigor), ezért ott jó a szám; itt egy számozás
  hamis skálát sugallna.
- **Önmagát magyarázza** a nyers JSON-ban is: `"anticipatedMass": "vigília"`
  olvasva azonnal érthető, a `2` csak a doksival együtt.
- **Van rá bőven precedens** a projektben: `celebrationType` (`"főünnep"`,
  `"köznap"`, `"saját szöveg"`), `colorText`, `seasonText` - mind szöveges,
  magyar, ékezetes felsorolás-érték. Ezért `"vigília"` ékezettel.

**Kulcs angolul, érték magyarul** - ez a ház mintája: `celebrationType:
"köznap"`, `colorText: "zöld"`, `seasonText: "évközi idő"`. Az
`anticipatedMass` azért pontos név, mert az *anticipated Mass* angolul
pontosan ezt jelenti: a következő nap miséje, előző este megtartva - és
mindkét „van" eset ilyen, csak az egyikhez tartozik saját vigília-formulárium
is. Az értékek viszont magyarok maradnak, mert ebben az API-ban minden
felsorolás-érték magyar, és a fogyasztó (KAPP) is ezeket kezeli mindenhol.
*(Ha mégis teljesen angolul kellene: `null` / `"vigil"` / `"nextDay"`.)*

**A mező mindig ki van írva**, a `null`-os eset is. Erre is van precedens: a
`typeLocal` és a `comunia` is mindig ott van, `null` értékkel, ha nincs adat.

**Nem kerül mellé a cél dátuma**: a honlapnak nem kell (a `napAdat()`
build-időben úgyis betölti a másnapot). A nevet pedig semmiképp nem
duplikáljuk - az elavulna.

Egy apróság a megvalósításkor eldöntendő, de nem blokkoló: a `"másnap"`
helyett **`"másnapról"`** jobban olvasható („anticipatedMass: másnapról"), és
egybecseng a kártya szövegével („Esti misét már a másnapról").

## Checklist

- [ ] **Generátor**: `date.anticipatedMass` előállítása (`null` / `"vigília"` /
      `"másnap"`), minden napra kiírva. Hely: a napok közti összehasonlítás kell
      hozzá, tehát ott, ahol már minden nap megvan (`generate.py` /
      `lib/data_transformer.py` nap-szintű utófeldolgozás).
      → kész, ha: 2026-08-14-en `"vigília"`, 2026-08-13-on `null`, egy
      tetszőleges szombaton `"másnap"`, 2026-04-04-en (Nagyszombat) `"vigília"`.
- [ ] **Teljes lista ellenőrzése** a generált adaton: 2025-2027-ben 186 nap kap
      nem-`null` értéket, ebből 18 a `"vigília"`. A lista nem tartalmaz
      Hamvazószerdát, Nagycsütörtököt, Nagypénteket, Halottak napját.
- [ ] **API.md** kiegészítése az új mezővel (a három érték jelentésével együtt),
      és `web/src/data/tipusok.ts` - a `date` objektum típusa bővül
      (`anticipatedMass: "vigília" | "másnap" | null`).
- [ ] **Megjelenítés** a `DirektoriumKartya.astro`-ban, az ünneplések után, a
      zsolozsma-sor környékén; a két szövegváltozat a `date.anticipatedMass`
      értéke szerint; a másnapi ünneplés neve a `napAdat(holnapIso)` első
      ünnepléséből; `NapLink`-kel a másnapi lapra.
      → kész, ha: a dev-szerveren 2026-08-14 kártyáján ott a vigíliás szöveg és
      a link 2026-08-15-re visz; 2026-08-13-on nincs semmi.
- [ ] **CSS** a `konyv.css`-ben, a kártya többi `small` / `--tinta-halvany`
      stílusával összhangban.
      → kész, ha: mobilon (≤600px) sem lóg ki.
- [ ] **`npx astro check` 0 hiba** (a `celebrationType` a típusban opcionális,
      `undefined`-ra is kezelni kell).
- [ ] **Ablakszél**: az ablak utolsó napján a jelzés szövege megvan, de nem link.
      → kész, ha: a build kimenetében ott `<span>` van, nem `<a>`.
- [ ] **Nyomtatási kép** ellenőrzése a heti nézeten (nem tör szét blokkot).
- [ ] **Dokumentáció**: a `T-14` átkerül a `plans/2016-12-06-todolist.md`
      4. szakaszába, és eltűnik a 2. szakaszból meg a priorizált listából
      (a sorszámok csúsznak).

