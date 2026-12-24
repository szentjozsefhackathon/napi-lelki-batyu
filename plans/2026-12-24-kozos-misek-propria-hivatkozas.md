# Közös misék bekötése: `propria` hivatkozás az ünneplésen

> Állapot: kész (1–3. rész), a 4. rész külön döntésre vár · 2026-12-24

## Cél
A „Lelkipásztorok miséje, 737. vagy hithirdetők miséje, 742.” utalás ne `info` szöveg legyen a
`parts`-ban, hanem hivatkozás a bejegyzésen. A generátor ebből kitölti a szent hiányzó
misetételeit, a mise oldal pedig mindegyik átvett tételnél kiírja, honnan való.

## Háttér (mért tények)
- A példa a `misekonyv/szentek.json`-ban van, nem a `readings/`-ben: a beolvasztáskor a
  rubrikákat szándékosan kihagytuk. A `readings/`-ben 11 `info` van, más jellegűek (lásd lent).
- 164 misekönyvi bejegyzésben van ilyen utalás; 155-nek már megvan a párja a `readings/`-ben,
  8 egyházmegyei székesegyházé a közös `SzekesegyhazFelszentelése` alá tartozik, 1 szövegként
  utal (06-16: „Mise, mint november 11-én”).
- A 155-ből **143-nak hiányos a miséje**: 121-nél csak könyörgés van, 22-nél a három könyörgés.
  A kezdőének és az áldozási ének mindegyiknél hiányzik.
- A közös misék szövege **már ki van nyerve**: `misekonyv/egyeb.json`, `KOZOS-…` kulcsok.
- Az utalások 21 különböző oldalszámot használnak, mindegyik egy misecsoport kezdőoldala. Az
  eltolás a PDF-hez képest nem állandó (61–63), ezért kézi táblázat kell, nem képlet.
- Az ünneplésen már van egy rokon mező, a `comunia` (a breviárium közösei, pl. „lelkipásztorok –
  papok”). Az a zsolozsmáé, nem hivatkozás, és nem mindig egyezik a misekönyvvel: marad.
- A tételeken már van `propria` szöveges címke („Évközi 34. vasárnap”), és a mise oldal kiírja.

## Döntések
- **Forrás:** a bejegyzésen, a `parts` mellett `"propria": ["KOZOS-Lelkipasztorok",
  "KOZOS-Hithirdetok"]`. **Mindig lista**, egy elemnél is: így egyféle alakot kell kezelni.
  A sorrend a könyvé, az első az alapértelmezett.
- **Bármely kulcsra mutathat**, nem csak közösre (06-16 → `11-11`).
- **Új fájl: `readings/kozos.json`**, `{kulcs: [mise, mise, …]}`. A betöltőben egy sor a
  `sources` listában. Azért nem a `misekonyv/`-ből olvassuk, mert a generátor forrása a `readings/`.
- **Csoportra hivatkozunk, nem egyetlen misére**, mert a könyv is a csoportot adja meg.
- **Liturgikus idő:** a vértanúk és Szűz Mária miséinél a húsvéti, adventi és karácsonyi változat
  ugyanabban a csoportban áll, `season` listával; a generátor választ. Így a „726. vagy 730.”
  egyetlen hivatkozás, és áthelyezett ünnepnél is jó szöveg jön.
- **Kitöltés:** csak a hiányzó tétel jön a közösből, a szent saját szövege marad. Az első
  hivatkozás első, időben illő miséjéből, minden tétel ugyanabból a miséből.
- **Címke:** az átvett tétel a meglévő `propria` szöveget kapja, pl. „Lelkipásztorok miséje”. A
  `Tetel.astro` ezt már kiírja, ott nincs teendő.
- **A mise oldal tetején** egy sor: „A hiányzó részek: lelkipásztorok miséje vagy hithirdetők
  miséje”. Csak akkor, ha tényleg vettünk át valamit.
- **Kimenet:** az ünneplésen `propria: [{ "id", "name" }]`, hogy a név feloldás nélkül kiírható
  legyen. (A tételen lévő `propria` szöveg marad; az API.md-ben a kettőt külön leírjuk.)
- **Hol fut:** az `_applyPossibility()`-ben, mert ott a `parts` még biztosan a szenté. Az
  emléknapoknál (10–12) onnan magától a `parts2`-be kerül.
- **Megemlékezésnél** (nagyböjt, dec. 17–24., karácsony nyolcada) a `propria` törlődik: ott csak a
  kollekta a szenté, minden más a köznapról van.
- **Alternatíva, amit elvetettem:** az összes közös mise betöltése „vagy” listaként. Két
  csoportnál 6 kezdőének állna egymás alatt a nyomtatott lapon.

### Változások a kivitelezés közben
- **Választó a cím alatt:** a mise oldalon minden választható közös mise kattintható (JS nélkül);
  nyomtatásban csak a kiválasztott marad. Ezért az ünneplés `propria` listája a hiányzó tételek
  szövegét is hozza (a napi fájlok összmérete ettől kb. 18%-kal nőtt).
- **Az utalásból a beolvasztó csinál hivatkozást**, nem az átalakító: a `misekonyv/` így a könyv
  hű kivonata marad. Csak a hiányos misék kaptak hivatkozást: 152 bejegyzés.
- **Emléknap mise oldala:** eddig a „Mise” link üres köznapi lapra vitt; most a szent miséje jön.
- **Csoportnév:** az egy és a több vértanú miséje külön névvel látszik.

## Bemásolt közös szövegek a szenteknél
Néhány szentnél a `readings/`-ben teljes mise áll, de a könyv csak könyörgést és utalást ad:
a többi tétel a közösből van bemásolva. Minden szent minden tételét összevetettem az összes közös
mise azonos típusú tételével (szövegegyezés).

| Ünneplés | A közösből való | Teendő |
|---|---|---|
| 11-09 Lateráni bazilika | mind az 5 (Templomszentelés B) | törlés |
| 01-18 Szent Margit | 4, a könyörgés saját (Szüzek 1) | törlés |
| 11-19 Szent Erzsébet | 4, a könyörgés saját (Jótékonykodók) | törlés |
| 07-23 Szent Brigitta | 2 könyörgés (Szerzetesek 7) | törlés, a hivatkozás `KOZOS-Szerzetesek` |
| 09-24 Szent Gellért | 2 ének (Egy vértanú 6) | törlés |
| 01-26 Timóteus és Titusz | több miséből összerakva, újabb szöveggel | marad |
| 05-23 Apor Vilmos | több tétel, de a könyv is nála közli | marad |
| 09-07 kassai vértanúk, 02-14 Cirill és Metód | egy-két ének, nem a csoport első miséjéből | marad |

- **Szabály:** csak azt töröljük, ahol a könyv a közösre utal, **és** a generátor a hivatkozásból
  ugyanazt a szöveget adja vissza. Különben a törlés csendben másik szöveget hozna.
- **Egyező, de saját énekek** (pl. Szent Imre, Szent Ágoston kezdőéneke): maradnak, mert a könyv a
  szentnél közli őket; ugyanaz a szentírási vers több helyen is előfordul.
- **A szent neve:** a közösben „Szent N.” áll, a bemásolt szövegben már a név. Hogy a törléssel ne
  vesszen el, a generátor beírja a nevet, ha az ünneplés nevében egyetlen szent van. Több szentnél
  vagy ragozott alaknál („Szent N.-t”) marad az „N.”, mint a könyvben.

## A csoportok
| Kulcs | Könyvoldal | Forrás (`KOZOS-…`) |
|---|---|---|
| `KOZOS-Templomszenteles-A` / `-B` | 709 / 711 | Templomszentelés évfordulóján A / B |
| `KOZOS-SzuzMaria` | 713 | Szűz Mária 1–6 (4: advent, 5: karácsony, 6: húsvét) |
| `KOZOS-TobbVertanu` | 721, 728 | Vértanúk 1–5, húsvétkor 8–9 |
| `KOZOS-EgyVertanu` | 726, 730 | Vértanúk 6–7, húsvétkor 10 |
| `KOZOS-Papak` | 733 | Lelkipásztorok 1–2 |
| `KOZOS-Puspokok` | 735 | Lelkipásztorok 3–4 |
| `KOZOS-Lelkipasztorok` | 737 | Lelkipásztorok 5–7 |
| `KOZOS-Egyhazszervezok` | 740 | Lelkipásztorok 8–9 |
| `KOZOS-Hithirdetok` | 742 | Lelkipásztorok 10–12 |
| `KOZOS-Egyhaztanitok` | 746 | Egyháztanítók 1–2 |
| `KOZOS-Szuzek` | 748 | Szüzek 1–4 |
| `KOZOS-Szentek` | 753 | Szentek általános 1–6 |
| `KOZOS-Szerzetesek` | 759 | Szentek általános 7–8 |
| `KOZOS-Jotekonykodok` | 761 | Szentek általános 9 |
| `KOZOS-Nevelok` | 762 | Szentek általános 10 |
| `KOZOS-SzentAsszonyok` | 763 | Szentek általános 11–12 |
| `VOTIV-16` | 908 | Összes szentekről (csak 11-13) |

## Checklist
### 1. Adat
- [~] (a beolvasztóban lett megoldva, lásd Döntések) `misekonyv_atalakitas.py`: az utaló rubrikából `propria` lista lesz → kész, ha: mind a 164
      utalás átalakul, a többi `info` (pl. „Ezt a misét december 24-én este mondjuk”) változatlan
- [x] `misekonyv_beolvasztas.py`: a `propria` átvétele és a `readings/kozos.json` előállítása →
      kész, ha: a 17 csoport + `VOTIV-16` megvan, a meglévő `parts` változatlan, ismételve 0 teendő
- [x] 8 egyházmegyei székesegyház: a `SzekesegyhazFelszentelése` kapja a templomszentelés
      hivatkozását → kész, ha: egy ilyen napon teljes mise jelenik meg
- [x] A meglévő 11 `info` közül a 05-29 (VI. Pál) kap `propria: ["KOZOS-Papak"]`-ot; a többi marad

### 2. Generátor
- [x] `sources` bővítése, `fillFromPropria()` doctesttel; a „mise rendje szerinti hely” logika a
      beolvasztóból közös helyre kerül → kész, ha: a doctestek átmennek
- [x] „Szent N.” helyére a szent neve → kész, ha: 11-28-án „Szent Jakab” áll, 01-02-án (Vazul és
      Gergely) marad az „N.”
- [x] A bemásolt 17 tétel törlése az 5 ünneplésnél, a kitöltés elkészülte **után** → kész, ha: a
      generált szöveg a törlés előttivel egyezik (írásjel, apró szórendi eltérés megengedett, kiírva)
- [x] Validátor-figyelmeztetés (nem buktató), ha egy szent tétele szó szerint a hivatkozott közösé →
      kész, ha: a törlés után nem jelez az 5 ünneplésnél
- [x] Megemlékezésnél a `propria` törlése → kész, ha: 2025-12-29-én (Becket) nincs közös szöveg
- [x] `validate_igenaptar.py`: feloldhatatlan `propria` hivatkozás **buktató** hiba; séma és
      API.md frissítve → kész, ha: egy elrontott kulcsra a validátor hibát ad
- [x] Összevetés a mostani kimenettel → kész, ha: csak hozzáadott tétel és új `propria` a különbség

### 3. Web
- [x] Forrás-sor a mise oldal tetején, `tipusok.ts` bővítése → kész, ha: a 2025-11-28-i „saját
      mise” lapon (Marchiai Szent Jakab) 5 tétel látszik, 4 „Lelkipásztorok miséje” címkével
- [x] Húsvéti próba: egy áprilisi vértanúnál a húsvéti változat jön
- [x] `npm --prefix web run build` hibátlan

### 4. Később, külön döntéssel
- [ ] Kb. 45 szentnek sem saját miséje, sem misekönyvi utalása nincs, főleg újabbak (Pio atya,
      Fausztina, II. János Pál). A breviárium `comunia` mezőjéből javaslatlista készíthető, amit
      te hagysz jóvá.
- [x] Választó a mise oldalon (a felhasználó kérésére előrehozva): `KozosMiseValaszto.astro`

## Ami marad `info`
- Olvasmány-közösre mutató utalások (08-09, Szeplőtelen Szív, székesegyház): másik könyvre, a
  *Szentek miseolvasmányai*-ra mutatnak, amelynek közös olvasmányai nincsenek meg nálunk.
- Valódi megjegyzések: Nagyszombat, 11-02, 10-21, 09-20, 09-28, pünkösdhétfő.
- A helyi ünneplések generált „kié az ünneplés” része.

## Eldöntött kérdések (felhasználó, 2026-12-24)
- A hiányzó tételeket a generátor kitölti, és ahol több mise választható, a cím alatt váltani lehet.
- 02-03 és 04-11: a könyv szövegét követjük (`KOZOS-Puspokok`), nem az oldalszámát.

## Teendők a felhasználónál
- Commit csak kérésre. Közben egy másik munkamenet is módosította a `generate.py`-t és a
  `lib/reading_processor.py`-t (évközi köznapok miséje): a commitnál ezeket szét kell választani.
