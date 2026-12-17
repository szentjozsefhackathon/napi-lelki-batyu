# Szerzetesrendi naptárak (RR-24)

> Állapot: adat és megjelenítés kész (nincs commitolva); a névlista döntésre vár · 2026-12-17

## Hol tartunk

**Kész:** mind az öt rend (ferences, verbita, jezsuita, szalézi, piarista) mind az
öt éve (2024-2028) le van töltve, és bekerült a 2025-2027-es adatba és a
weblapra. A regressziós próba, a validátor, a build és a linkpróba rendben.

**Nincs kész:**

- döntés az 1-6. kérdésről (lent, a „Nyitott kérdések" alatt); közülük **csak az
  1. akadályozza a lezárást**;
- a rendek ünnepeinek átnézése (3. kör);
- 16 ünnep és főünnep olvasmánya (4. kör, adatmunka);
- a Mise lap és a nyomtatás megnézése rendi ünneppel;
- **commit: a felhasználó jelzésére vár.** Két részben menne: adat és generátor
  (a tervekkel, `README.md`-vel, `API.md`-vel), aztán a weblap.

## Cél

A ferences, verbita, jezsuita, szalézi és piarista naptár eltérései helyi
ünneplésként (`local`, `scope: közösség`) bekerülnek a napi adatba. A generátor
a breviar.sk rendi fájlját napról napra összeveti az alap naptárral, és ami a
rendnél más, azt felveszi. Ha egy rendi fájl nincs letöltve, a futás akkor is
végigmegy; amint a fájl ott van, a rend magától bekerül.

A `local` mező, az `info` rész és a megjelenítés alapja már kész
(`plans/2026-12-17-helyi-unneplesek.md`), ez a terv arra épül.

## Mi van a letöltött ferences fájlokban

Mind az öt év megvan (2024-2028). Évente 63-66 napon van eltérés, és 66-72
ünneplés új vagy más. 2026-ban:

| Eset | Példa |
|---|---|
| plusz tetszés szerinti emléknap (37) | 01-14 Pordenonei Boldog Odorik |
| saját emléknap köznap vagy választható szent helyén | 05-16 Cortonai Szent Margit (máshol Nepomuki Szent János) |
| magasabb rang | 06-13 Páduai Szent Antal: emléknap helyett ünnep |
| főünnep vasárnap | 10-04 Szent Ferenc atyánk |
| egyetlen templom főünnepe (4) | 06-13 „Pasarét: a templom búcsúünnepe" |
| alacsonyabb rang, ezért a köznap is választható | 06-15 Boldog Jolán |
| csak a név más, a rang ugyanaz | 09-23 Pietrelcinai Szent Pió „… az I. Rendből" |

A rendi elemeken `LiturgicalCalendar: HU OFM` áll, de ez önmagában nem elég az
eltéréshez: van ilyen jelölésű elem, amely azonos az általánossal (Kolbe
Szent Maximilián), és van eltérés e jelölés nélkül (06-15 köznap).

## Döntések

### Letöltés

- **Egy táblázat a rendekről** a `data_loader.py`-ban; új rend = egy új sor:

  | `k=` | `id` | Név a lapon |
  |---|---|---|
  | `huofm` | `ofm` | Ferencesek |
  | `husvd` | `svd` | Verbiták |
  | `husj` | `sj` | Jezsuiták |
  | `husdb` | `sdb` | Szaléziak |
  | `huschp` | `schp` | Piaristák |

  A `hu` az alap naptár, az marad a mai `breviarRaw_{év}.xml`.
- **Fájlnév:** `breviarRaw_{k}_{év}.xml`, ahogy a ferencesek már el vannak
  nevezve. A cím a mai, `&k={k}` végződéssel.
- **A rendi fájl nem kötelező, és a kora sem számít.** Hiány miatt nem áll le a
  futás. A végén egy összesítő sor mondja meg, melyik rend melyik éve hiányzik.
  Sérült fájl (pl. elmentett Cloudflare-oldal) figyelmeztetés, és az a rend
  arra az évre kimarad. Az alap naptár továbbra is kötelező.
- **`breviar_letoltes.html`:** egy külön „Szerzetesrendek (nem kötelező)"
  szakaszban a hiányzó rendi fájlok is ott vannak, gombbal. Ehhez a lap akkor
  is elkészül, ha csak rendi fájl hiányzik.
- **Nincs külön JSON-cache** a rendeknek: az XML-t közvetlenül olvassuk, így
  kevesebb a fájl, és nem lehet elavult.

### Összehasonlítás

- **Minden rendi elem, amelynek nincs azonos párja az alap naptár aznapi
  elemei közt, helyi ünneplés lesz.** Azonos, ha a neve és a típusa egyezik.
  Szín, kulcs vagy `typeLocal` eltérése nem számít.
- **Ha csak a név tér el, az valószínűleg hiba** (a felhasználó döntése): nem
  kerül be, hanem listára megy, és egyenként eldöntjük. Csak névben eltérő az,
  ahol azonos típusú alapelem áll a helyén, és a rendnél az alapelem nincs meg
  (választható emléknapnál a névnek is hasonlítania kell).
- **Ezzel az „elmarad" eset is megoldódik:** 06-15-én a rendi lista köznapja
  kerül be helyi köznapként, mert az alapban nincs. Külön szabály nem kell.
- **Ami az alapban megvan, de a rendnél nincs, azt nem írjuk ki külön**, mert a
  rendi elem mondja meg, mi van helyette. Ha egy napon csak hiány van, rendi
  elem nélkül, arra figyelmeztet a generátor.
- **Rang a típusból:** főünnep 4, ünnep 8, emléknap 11, tetszés szerinti 12,
  köznap 13. A fájl általános szinteket (3, 7, 10) ír, de nálunk ez helyi.
- **Egy templom ünnepe:** ha a szint 4 és a név `Hely: …` alakú, akkor
  `scope: templom`, a hely a név elejéről („Pasarét"), az `id` a rendé.
- **`typeLocal` a rendi fájlban:** „A Klarisszáknál: Főünnep" a `note`-ba kerül.
  Ha a szöveg már szerepel a `readings/helyi_unnepek.json`-ban, eldobjuk: a
  07-27-i „A szlovákiai egyházmegyékben" a forrás hibája.
- **Dupla Szent Ferenc:** ahol van rendi fájl, ott a `helyi_unnepek.json`-ból
  jövő, azonos `id`-jű bejegyzés kimarad. Fájl nélkül marad, mint ma.
- **Vasárnapra eső templomi főünnep:** a breviar ezt itt is kihagyja (2027-06-13
  Pasarét, Esztergom). A szomszédos évek rendi fájljából pótoljuk, a mai
  `addLocalSolemnities` szabályával. Ha a szomszéd év nincs meg, kimarad.

### Olvasmányok: ez a legnagyobb buktató

A mai kereső, ha egy dátum alatt csak **egy** szent van, **név-ellenőrzés
nélkül** annak az olvasmányát adja. Cortonai Szent Margit így Nepomuki Szent
János miséjét kapná, Boldog Angelina pedig Szent Henrikét. Ezért rendi elemnél:

1. először a rend saját fájlja (`readings/ofm.json`), ha van;
2. utána a meglévő fájlok, **de csak névegyezéssel** (Antal, Bonaventura, Klára
   így megkapja a sajátját, az „áldozópap … az I. Rendből" toldalék nélkül mérve);
3. ha nincs találat: emléknapnál a köznapi olvasmány; ünnepnél és főünnepnél nincs
   olvasmány, csak az `info` rész. Idegen szent szövege soha.

A hiányzó saját olvasmány nem hiba, hanem egy teendőlista: rendenként egy
összesítő sor, nem 70 figyelmeztetés. A templomszentelés évfordulója a meglévő
`SzekesegyhazFelszentelése` olvasmányait kapja.

Üres `ofm.json`-t nem hozunk létre; akkor készül, amikor van mit beleírni. A
szerkezete ugyanaz, mint a `szentek.json`-é.

### Megjelenés

- **Ugyanúgy, mint az egyházmegyék** (a felhasználó döntése): a kártyán és a
  naptárban is, a hely neve helyén a renddel: „Ferencesek:
  Páduai Szent Antal – ÜNNEP". Ha több rend is van, egymás után, a táblázat
  sorrendjében.
- **A link mindig a rend jelével végződik** (`…-ofm`), nem csak névütközéskor.
  Így egy később letöltött rend nem mozdítja el a meglévő linkeket.
- Olvasmány nélküli ünnepnél a „nincs nálunk" üzenet jelenik meg, nem egy
  magában álló `info` (ez a helyi ünneplések tervéből maradt nyitva).

## Amire vigyázni kell

- **Méret:** egy rend évente kb. 70 ünneplés a mai 530 mellé, és minden emléknap
  viszi a köznapi olvasmányokat is. Öt rendnél ez akár 60%-kal nagyobb
  `igenaptar.json` (ma 8,9 MB) lehet. *Megmérve csak +14%: a többi rendnek
  sokkal kevesebb saját ünnepe van.*
- **KAPP:** minden rendi ünneplés megjelenik náluk is a lista végén.
- **Eltűnő adat:** ha egy rendi fájl nincs meg azon a gépen, ahol a generátor
  fut, a korábban bekerült rendi ünneplések eltűnnek az újragenerált adatból. Az
  összesítő sor ezért a futás legvégén áll.
- A `HU OFM` jelölésre nem építünk, csak a tényleges eltérésre. Ha egy rendi fájlban egész évre nincs eltérés, valószínűleg az alap naptár
  lett rossz néven elmentve: erre figyelmeztetünk.

## Checklist

### 1. kör: adat

- [x] Rendtáblázat, fájlnév, cím, betöltő → kész, ha a T1 mind a négy esete jó.
- [x] Letöltőlap rendi szakasza → kész, ha a 20-25 hiányzó fájl ott van a
      helyes címmel és névvel.
- [x] Összehasonlítás (`compareOrderDay`) → kész, ha a T2 doctestek és a T3
      mintanapok jók.
- [x] Olvasmánykeresés névegyezéssel → kész, ha a T4 szerint egy rendi elem sem
      kap idegen olvasmányt.
- [x] Vasárnapi templomi főünnepek → kész, ha 2027-06-13-án ott van Pasarét és
      Esztergom.
- [x] Séma, `API.md`, validátor (helyi köznap, 13-as szint; rendi `id`-k)
      → kész, ha a validátor sikeres.
- [x] Regressziós próba (T5) és méretmérés → kész, ha a rendi elemek nélkül
      minden nap azonos a maival. Eredmény: 1095 napból 0 eltérés; az
      `igenaptar.json` mind az öt renddel 8,9 → 10,1 MB (+14%).

### 2. kör: megjelenítés

- [x] Slug a rend jelével, kártya, napi, Olvasmányok és Mise lap → kész, ha a
      T6 szerint minden mai link él, és `npm run check` 0 hiba.
- [x] Olvasmány nélküli helyi ünnep üzenete → kész, ha a 2027-01-16-i lapon
      (Szent Berárd) a „nincs nálunk" szöveg látszik.
- [x] „Mi ez?" és `README.md` egy-egy mondata a rendi naptárakról.

### 3. kör: a többi rend (ahogy a fájlok megjönnek)

- [x] Mind az öt rend fájlja megjött, és bekerült (2026: ferencesek 65, jezsuiták
      35, szaléziak 29, piaristák 17, verbiták 3 ünneplés).
- [ ] Mise lap és nyomtatás szemre → kész, ha egy rendi ünnep (pl. 2027-01-31
      Bosco Szent János) mindkettőn rendben van.
- [ ] Átnézés rendenként → egy rend kész, ha a felhasználó átnézte:
      [ ] ferencesek · [ ] jezsuiták · [ ] szaléziak · [ ] piaristák · [ ] verbiták

### 4. kör: saját olvasmányok (adatmunka, nem feltétele a lezárásnak)

Ennek a 16 ünnepnek és főünnepnek nincs olvasmánya, csak az `info` része. Helyük a
`readings/{id}.json`, a `szentek.json` szerkezetével:

- [ ] ferencesek: 01-16 Szent Berárd, 05-24 assisi bazilika, 08-02 Porciunkula,
      09-17 stigmatizáció, 11-29 a rend szentjei
- [ ] jezsuiták: 04-22 a Társaság Édesanyja, 05-16 Bobola Szent András, 11-06 a
      Társaság szentjei
- [ ] szaléziak: 02-25 Versiglia és Caravario, 05-06 Savio Szent Domonkos, 05-13
      Mazzarello, 05-25 Segítő Szűz Mária (2026-ban áthelyezve, a 05-24-i szöveg
      megvan)
- [ ] piaristák: 05-08 a Kegyes Iskolák Édesanyja, 11-27 Kalazanci Szent József
- [ ] verbiták: 01-15 Janssen Szent Arnold, 01-29 Freinademetz Szent József

A templomszentelések (Esztergom, Rózsadomb) a meglévő
`SzekesegyhazFelszentelése` bejegyzést kapják, de abban nincs olvasmányhely.

## Tesztterv

**T1. Hiányzó fájlok**, ideiglenes mappában: nincs egyetlen rendi fájl sem; csak
egy év van meg; a fájl HTML, nem XML; minden megvan. Elvárt: a futás mindig
végigmegy, az első esetben a kimenet azonos a maival.

**T2. Doctest** az összehasonlításra: azonos elem → semmi; új név → helyi;
magasabb rang → helyi; köznap csak a rendnél → helyi köznap; `Pasarét: …` →
templom; ismert egyházmegyei szöveg → nem kerül a `note`-ba.

**T3. Mintanapok:**

| Nap | Elvárt |
|---|---|
| 2026-01-14 | Boldog Odorik, 12, köznapi olvasmánnyal |
| 2026-05-16 | Cortonai Szent Margit, 11, **nem** Nepomuki olvasmányai |
| 2026-06-13 | Antal 8 (saját olvasmányával), Esztergom és Pasarét 4 `templom` |
| 2026-06-15 | helyi köznap és Boldog Jolán 12 |
| 2026-08-14 | Kolbe: nincs rendi elem, mert azonos |
| 2026-08-11 | Klára 8, a `note`-ban a klarisszákkal |
| 2026-10-04 | **egy** Szent Ferenc-főünnep, nem kettő |

**T4. Olvasmányok:** lista minden rendi elemről: név → a kapott olvasmány
forrásának neve. Ezt végig kell olvasni, mert a névhasonlóságot gép nem tudja
biztosan megítélni.

**T5. Semmi nem romlott el:** a rendi elemeket elhagyva mind az 1095 nap azonos
a mostanival. Egyetlen várt kivétel a 10-04-i, `helyi_unnepek.json`-ból jövő
ferences bejegyzés, amelyet a rendi fájlé vált ki.

**T6. Linkek és szemre:** minden mai cím él; telefonos és asztali képernyőkép a
2027-06-13-i napról (rend és két templom).

## Nyitott kérdések

1. **Csak névben eltérő ünneplések:** jó-e a lenti táblázat javaslata (4 azonos, 5
   külön)? **Amíg erről nincs döntés, a terv nem zárható le.** *Addig: egyik sem
   szerepel az adatban.*
2. **Elírások a forrásban:** „feleszentelése" (szalézi, 10-25), „Páduaui" (Pasarét,
   06-13), „Társalapító-nője" (szalézi, 05-13). Javítsuk nálunk, vagy szóljunk a
   breviar.sk-nak? Javaslat: szóljunk nekik. *Addig: így látszanak a lapon.*
3. **Nagyon hosszú nevek:** pl. 01-31 „Bosco Szent János áldozópap, a Szalézi
   Szent Ferenc Társaság, …" öt sor is lehet a kártyán. Rövidítsük a kártyán és a
   naptárban az első vesszőig? Javaslat: igen, a teljes név az ünneplés lapján
   marad. *Addig: mindenhol a teljes név.*
4. **Áthelyezett ünnep olvasmánya:** 2026-05-25-én a szalézi Segítő Szűz Mária a
   05-24-i helyéről van áttéve, ezért nem találja a meglévő szöveget. Keresse a
   generátor az eredeti napon is? Javaslat: igen, névegyezéssel. *Addig: nincs
   olvasmánya.*
5. **Templomszentelés olvasmányai:** a meglévő „Székesegyház felszentelése"
   bejegyzésben nincs olvasmányhely, csak két rész. Ez az egyházmegyei
   székesegyházakat is érinti. Ki pótolja a szöveget?
6. **Rendek neve a lapon:** jó-e a Ferencesek, Verbiták, Jezsuiták, Szaléziak,
   Piaristák, illetve a templomoknál a „Ferencesek temploma"?

### Csak névben eltérő ünneplések (lezárási feltétel)

A generátor nem veszi fel őket, hanem minden futásnál kilistázza, amíg nincs
róluk döntés a `readings/helyi_unnepek.json` `csak_nevben` listájában
(`azonos`: nem kell; `kulon`: mégis saját ünneplés).

| | Nap | Rend | Rendi név | Alapnév | Javaslat |
|---|---|---|---|---|---|
| [ ] | 06-08 | ofm | Prágai Szent Ágnes, szűz a II. Rendből | Prágai Szent Ágnes szűz | azonos |
| [ ] | 09-23 | ofm | Pietrelcinai Szent Pió szerzetes és áldozópap az I. Rendből | Pietrelcinai Szent Pió áldozópap | azonos |
| [ ] | 10-11 | ofm | Szent XXIII. János, pápa a III. Rendből | Szent XXIII. János pápa | azonos |
| [ ] | 10-23 | ofm | Kapisztrán Szent János, pap az I. Rendből | Kapisztrán Szent János áldozópap | azonos |
| [ ] | 11-19 | ofm | Árpád-házi Szent Erzsébet, a ferences világi rend védőszentje | Árpád-házi Szent Erzsébet | külön: a védőszent-cím tartalom |
| [ ] | 03-19 | sj | Szent József …, Jézus Társaságának védőszentje | Szent József … jegyese | külön: ugyanezért |
| [ ] | 02-06 | ofm | Keresztelő Szent Péter, Miki Pál és vértanú társai | Miki Szent Pál és társai vértanúk | külön: a ferences vértanút emeli ki |
| [ ] | 02-06 | sj | Miki Szent Pál …; Boldog Spinola Károly, Kimura Sebestyén …, Kibe Kasui Péter … | Miki Szent Pál és társai vértanúk | külön: több boldogot ünnepel |
| [ ] | 09-07 | sj | Pongrácz Szent István, Grodzieski Szent Menyhért … a Rendtartomány védőszentjei | Szent Márk, István és Menyhért …, kassai vértanúk | külön: védőszentek |

Ahol csak írásjel tér el (Gonzága Szent Alajos, egy vessző), az magától azonosnak
számít.

## Teendők a felhasználónál

- Válasz az 1-6. kérdésre.
- A rendek ünnepeinek átnézése (3. kör).
- Jelzés, ha mehet a commit.
- Szólni a KAPP-nak, hogy a rendi ünneplések is megjelennek a listában.
