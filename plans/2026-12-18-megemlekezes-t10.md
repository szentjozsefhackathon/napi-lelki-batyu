# Megemlékezés: emléknapok nagyböjtben, dec. 17–24-én és karácsony nyolcadában (T-10, #71)

> Állapot: kész (commitra vár; képernyős ellenőrzés a felhasználónál) · 2026-12-18

## Cél

Ezekben az időszakokban a szentek emléknapjai nem ünnepelhetők, csak **megemlékezésül** vehető a szent kollektája a napi kollekta helyett:

- december 17–24. (advent utolsó napjai),
- karácsony nyolcada (dec. 25 – jan. 1.),
- nagyböjt hétköznapjai.

A szabály szövege (általános tudnivalók): „…amikor a szentek emléknapjai nem ünnepelhetők, megemlékezésként mégis vehető a napi kollekta helyett a napi szentről szóló kollekta.” Vagyis a szentnek ilyenkor **nincs saját olvasmánya és saját mise-szövege**, csak a kollektája jöhet; minden más a köznapról van.

Kész, ha:
- ezeken a napokon a szent **megemlékezésül** jelenik meg (a szokásos „vagy” sorban, a „választható emléknap” helyett), saját olvasmány nélkül;
- a mise nézeten a szent kollektája (ha megvan nálunk) a „Könyörgés” alatt áll, kis piros címkével: „Megemlékezésül: Szent Szaniszló püspök és vértanú”, a többi mise-tétel a köznapról jön;
- az adatban (API) ez egyértelműen felismerhető.

## Mit mutat most az adat (felmérés 2025–2027)

- Nagyböjtben **46**, dec. 17–24-én **5**, karácsony nyolcadában **9** emléknap-bejegyzés van (köztük helyi és rendi is: Faustino Míguez, Hortai Szent Szalvátor, Becket Szent Tamás kétszer – általános és magyar).
- A zsolozsma-forrás nagyböjtben **már mind „tetszés szerinti emléknap” (level 12)** rangot ad, még a kötelező emléknapoknak is (Perpétua, Patrik, Cirill). A felismerés tehát egyszerű: időszak + az emléknap típusa.
- Most ezek a szentek **saját olvasmánnyal** (`parts2`) jelennek meg, a kártyán „vagy saját: …” választással. Ez a hiba.
- A szentek miseproprium-tételei (kezdőének, könyörgés = kollekta stb.) **csak részben vannak meg**: a felmérésben 7 tetszés szerinti és 7 kötelező emléknapnak van saját `parts2`-beli miseproprium-tétele (pl. Szent Imre, Becket). A többinél a kollekta még hiányzik; erre a T-6/T-7 adatmunka ad majd szöveget.
- A köznapok miseproprium-tételei **adventi (dec. 17–24) és karácsony nyolcadai** napokon megvannak a `parts`-ban; nagyböjtben nincsenek (lásd `API.md`, `propria`).

## Döntések

- **A szent marad rendes `celebration`.** Nem külön lista, nem törlés. Új **rangot** (`celebrationType`) kap: **`"megemlékezésül"`**. A `level` változatlan marad (12, vagy 11 a helyi kötelezőnél), az `e`/`E` jelölés abból jön. A `title` is megújul: „Szent Kázmér (megemlékezésül)”. — Miért: a nézetek, a linkek, a slugok, a „vagy” sor és a helyi ünneplések kezelése változatlan marad, csak a rang szövege és az olvasmányok változnak.
- **Minden emléknap érintett:** általános, helyi (egyházmegyei) és rendi is, tetszés szerinti és kötelező is. **Becket Szent Tamás mindkét bejegyzése megmarad** (általános és magyar), mindkettő „megemlékezésül”.
- **Felismerés:** az ünneplés időszaka (`seasonText`: nagyböjti idő, karácsony nyolcada; adventi idő dec. 17–24.) **és** a `celebrationType` `emléknap` vagy `tetszés szerinti emléknap`. Ünnepet (level 7–8) és főünnepet nem érint (Szent József, Gyümölcsoltó, Szent István marad). Nagyhét és szent három nap kimarad (ott nincs emléknap).
- **Olvasmány:** a szent csak a köznapi olvasmányt kapja (`parts`), a `parts2` üres. A „Köznapi olvasmányok / Saját olvasmányok” szétválás magától eltűnik, a kártyán nincs „vagy saját:”.
- **Miseproprium (propria-részleg):** a kollekta a szentől, a többi a köznapról:
  - a szent saját `könyörgés` (kollekta) tétele — ha megvan a `parts2`-ben — **átkerül a `parts`-ba, a köznap `könyörgés`-ének helyére**, és a `propria` címkéje: `"Megemlékezésül: <szent neve>"`;
  - a többi miseproprium-tétel (kezdőének, felajánló, prefáció, áldozási ének, áldozás utáni) a **köznapról** marad, `propria` címkéje a köznap neve; ahol a köznapnak nincs (nagyböjt), ott nincs, mint ma;
  - ha a szentnek nincs kollektája nálunk: a megemlékezés csak jelzés, a köznap kollektája marad a `parts`-ban; a mise nézet jelzi: „Megemlékezésül: <név> (a szent kollektája nálunk még nincs meg)”;
  - a szent többi saját miseproprium-tételét (kezdőének stb.) **eldobjuk**, azok nem jöhetnek (a szabály szerint csak a kollekta).
  A kód a meglévő `inheritSundayMisePropers` mellé kerül (`lib/reading_processor.py`, `MISE_TETELEK`), hogy később a T-6/T-7 propria-munka egy helyen találja.
- **Egyetemes könyörgés** (a szentekről szóló katalógustétel) a megemlékezésen sem jár: a köznapi könyörgés marad.
- **Megjelenítés:** a rang szövege **„megemlékezésül”** (dőlt), a rövid jelölés a `level`-ből: `e`/`E`; a mise nézeten a „Könyörgés” címke alatt kis piros sor (a `propria` címke piros változata).
- **Kollekta-szöveg** nincs a rendszerben mindenhol; amit nem tudunk, azt nem találjuk ki.

## Checklist

- [ ] Felismerő és átalakító függvény (`lib/data_transformer.py` vagy `lib/reading_processor.py`, pl. `applyCommemoration`) doctestekkel → kész, ha: a doctestek zöldek: nagyböjt hétköznapja, dec. 21., dec. 29. (két Becket), egy évközi emléknap (nem érintett), egy ünnep nagyböjtben (nem érintett), helyi és rendi emléknap, szent kollektával és anélkül
- [ ] Bekötés a `generate.py`-ba a D lépés végére (az olvasmányok megtalálása után) → kész, ha: 2027-03-04-én Szent Kázmér és Meszlényi Zoltán `celebrationType: "megemlékezésül"`, `parts2` üres, és a `title` új; 2026-12-21-én Kaníziusz Szent Péter ugyanígy; egy évközi emléknap változatlan
- [ ] Miseproprium átvétel (kollekta a szentől, a többi köznapi) → kész, ha: 2025-12-29-én a Becket-bejegyzésben a `könyörgés` a szent szövege `propria: "Megemlékezésül: …"` címkével, a többi tétel a köznapé a köznap nevével
- [ ] Adat-diff a mostani kimenettel → kész, ha: csak az érintett napok (nagyböjt, dec. 17–24., dec. 25–jan. 1.) változtak, és ezeken belül csak a megemlékezések
- [ ] Validátor új ellenőrzés (6d) → kész, ha: hibát jelez, ha az időszakban emléknap-típus marad, vagy időszakon kívül van „megemlékezésül”, vagy a megemlékezésnek van `parts2`-e
- [ ] `igenaptar-schema.json` leírása → kész, ha: a `celebrationType` leírása említi az új értéket
- [ ] Web: `rangSzoveg` / `rangRovidSzoveg` új esete, a mise nézet piros címkéje (`propria-cimke` piros változat), a napi lap rövid magyarázata → kész, ha: `npm run check` 0/0/0, és képernyőn látszik 2027-03-04 (nagyböjt), 2026-12-21 (advent), 2026-12-29 (nyolcad)
- [x] OG-képek, heti nézet átnézése → kész, ha: a heti kártya és a heti nézet jól mutatja a megemlékezéses napot
- [ ] `API.md` → kész, ha: az új `celebrationType` érték, a `parts2` üres volta és a `propria` címkék leírva
- [ ] Todolist: T-10 a 4. szakaszba, a P-listából ki → kész, ha: a 2.3 szakaszból és a priorizált listából eltűnt
- [ ] Commit (két rész: kód + generált), a #71-re hivatkozva

## Nyitott kérdések

- ~~A rövid jelölés~~ — eldőlt: a naptárban **`m`** (dőlt), hogy ne keveredjen az `e`/`E` emléknappal (felhasználói kérés, 2026-12-18).
- **A szent kollektája hiányzik** (a többség): a mise nézeten a „nálunk még nincs meg” jelzés kell-e, vagy elég a megemlékezésül-címke? Alapértelmezés: kell, hogy ne tűnjön hibának.

## Teendők a felhasználónál

- A két kérdés eldöntése (az alapértelmezés mehet).
- Képernyős ellenőrzés a kész nézeteken (nagyböjti és karácsony nyolcadai napok).
- Hogy a #71 a commit után záródjon-e (a hiányzó szent-kollekták miatt T-6/T-7-hez kötődhet).
