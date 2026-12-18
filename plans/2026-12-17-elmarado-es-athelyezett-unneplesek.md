# Elmaradó és áthelyezett ünneplések (T-11 + T-22)

> Állapot: kész · 2026-12-17

## Cél

Ütközéskor egy ünneplés vagy **eltűnik** abban az évben, vagy **átkerül** másik napra. A végén:

1. Az elmaradó ünneplés rendes napján ott áll a kártyán és a naptárban, hogy elmarad. Az egyházmegyéknél és a rendeknél is.
2. Az áthelyezett ünnep rendes napján ott áll, hová került.
3. Az áthelyezett ünnep a **saját** olvasmányait kapja az új napon (ma nem azt kapja).

## Alapelv: nem számolunk, hanem összevetünk

**Nem mi döntjük el a rangok alapján, hogy mi mit üt ki.** Azt a forrás már eldöntötte. Mi csak összevetjük az évek naptárait, és kimutatjuk a különbséget:

| Rang | Mi történhet vele | Mit keresünk |
|---|---|---|
| főünnep (1–4.) | csak **áthelyeződhet** | a rendes napja utáni 1–21. napon |
| ünnep, emléknap (5–12.) | csak **elmaradhat** | idén megvan-e |

Így a főünnepet az elmaradók között nem is keressük. Az öt év mérése szerint ez a kettéosztás pontos: mind az öt áthelyezett ünnep főünnep, alacsonyabb rangú egy sem csúszott.

A közös alap a **törzsnap**: az a nap, amelyen az ünneplés rendesen áll.

A T-22 oka is ez: a forrás az áthelyezett ünnepnek az **új nap** azonosítóját adja. 2027-04-05-én ezért Gyümölcsoltó neve alatt Ferrer Szent Vince olvasmányai állnak (Lk 12,35-40 a Lk 1,26-38 helyett). Eddig két kézi folt volt: a `12-08` a `special_names`-ben és egy másolt `04-08` kulcs a `szentek.json`-ban.

## Mit mutat az adat (mérve, 2024–2028)

**2026-ban, elmaradók:**

| Kié | Hány | Példa |
|---|---|---|
| általános | 40 (35 napon) | Assisi Szent Ferenc, 10-04 |
| egyházmegyei | 1 | Boldog Scheffler János, 05-17 (Szatmár) |
| ferences | 10 | Porciunkula, 08-02 |
| szalézi | 4 | Megemlékezés az elhunyt rendtársakról, 02-01 |
| jezsuita | 3 | La Colombière Szent Kolos, 02-15 |
| verbita | 1 | Boldog Mzyk Lajos, 06-12 |
| piarista | 1 | Szent Faustino Míguez, 03-08 |

Összesen 60 ünneplés, 46 napon. A rendi számokban csak az van benne, ami az általános naptárban nem marad el.

**Áthelyezés öt év alatt:**

| Ünnep | Honnan | Hová |
|---|---|---|
| Gyümölcsoltó 2024 | márc. 25. | ápr. 8. |
| Szeplőtelen fogantatás 2024 | dec. 8. | dec. 9. |
| Segítő Szűz Mária 2026 (csak szaléziak) | máj. 24. | máj. 25. |
| Gyümölcsoltó 2027 | márc. 25. | ápr. 5. |
| Szent József 2028 | márc. 19. | márc. 20. |

(A rendi naptárakat 2025–2027-re mértem.)

**Optimalizálni nem érdemes:** mind a 30 naptárfájl betöltése 1,1 másodperc, az elemzés 7 ezredmásodperc. Végigmegyünk mindenen.

### A felhasználó példái

Mind a hat egyezik: 2025-11-30 Szent András – Ü; 2025-12-07 Szent Ambrus – E; 2025-12-14 Keresztes Szent János – E; 2025-12-28 Aprószentek – Ü; 2026-01-18 Árpád-házi Szent Margit – Ü; 2026-04-02 Paolai Szent Ferenc – e.

## Döntések

### Elemzés
- **Minden naptárra ugyanaz a lépés fut:** az alapra és az öt rendére, naptáranként külön.
- **Törzsnap:** az a nap, amelyen a név a legtöbb évben áll. Csak a dátumhoz kötött (`nap.hónap.` azonosítójú) ünneplések számítanak. Az összes előkészített évet nézzük (2025–2027-hez 2024–2028-at), mert a ±1 év nem elég: Paolai Szent Ferenc öt évből csak 2025-ben szerepel.
- **Mozgó ünnepnek nincs törzsnapja.** Amelyik név minden évben más napon áll (Egyház Anyja, Szeplőtelen Szív), kimarad.
- **Áthelyezés csak előre, legfeljebb 21 nappal** (a felhasználó döntése).
- **Rendi elmaradást csak akkor írunk ki, ha az általános naptárban nem marad el ugyanaz.** Különben mindenki kétszer olvasná.
- **Egyetlen biztosíték, rangszámolás nélkül:** ha az ünneplés hiányzik, de a napja sima köznap maradt, akkor nincs, ami kiszorította. Ilyenkor naptárváltozás vagy névcsere gyanús: `error()`, jelzés nélkül. Az alap naptárban öt év alatt egy ilyen sem volt.
- **A meg nem talált főünnep a forrás hibája**, `error()`-ral gyűjtjük (ma egy van: Halottak napja 2025).
- **Székesegyház felszentelését nem jelezzük.** A saját templomában főünnep, a vasárnapokra a generátor már most visszateszi.

### Megjelenés
- **~~A `notes` listába kerül, új mező nélkül.~~ Későbbi változás (2026-12-17):** az eltérések a `date.celebrationShifts` strukturált listába kerülnek (`type`, `name`, `level`, `movedTo`, `local`, `except`), a `notes` így csak kézzel írt megjegyzéseket tartalmaz. A szöveget a weboldal rakja össze (`web/src/lib/valtozasok.ts`). Külső fogyasztó még nem használta a jegyzeteket, ezért törhettünk. A `kivéve` az `except` lista. Lásd `API.md`. Az alábbi szövegekben a „jegyzet" ezt a bejegyzést jelenti.
- **A naptárnézetben is látszik**, a nap összes megjegyzése egymás után, „ · ” jellel (a felhasználó döntése). A naptár ezt már most így teszi a `title`-ökkel, ezért abban is ott a név, és a webhez nem kell nyúlni.
- **Áthelyezésnél csak a régi nap kap jelzést**, az új nap nem (a felhasználó döntése).

### Olvasmányok
- **Az áthelyezett ünnep `readingsBreviarId`-je a törzsnapé lesz**, az olvasmánykeresés előtt. Onnantól a meglévő út dolgozik, és a két kézi folt törölhető.

### Kód
- **Egy új fájl: `lib/calendar_shifts.py`.** Tiszta függvények, XML és fájlrendszer nélkül tesztelhetők. A `data_transformer.py` már így is nagy.

### Szövegek (a `title` és a `short` is ez)

| Eset | Szöveg |
|---|---|
| általános | Elmarad: Szent András apostol – Ü |
| több egy napon | Elmarad: Emiliáni Szent Jeromos – e; Bakhita Szent Jozefina szűz – e |
| a rend megtartja | Elmarad: Assisi Szent Ferenc – E (kivéve: Ferencesek) |
| csak a rendnél marad el | Ferencesek, elmarad: Angyalos Boldogasszony (Porciunkula) – Ü |
| csak az egyházmegyében | Szatmári Egyházmegye, elmarad: Boldog Scheffler János püspök és vértanú – E |
| áthelyezés | Urunk születésének hírüladása (Gyümölcsoltó Boldogasszony) áthelyezve: április 5. |
| áthelyezés egy rendnél | Szaléziak: Szűz Mária, keresztények Segítsége, … áthelyezve: május 25. |

- A „kivéve” a nap helyi ünnepléseiből jön (`sameSaint`). Kipróbálva jó: Szent Ferenc–ferencesek, Páduai Szent Antal–ferencesek, Pál fordulása–Szabadka.
- A rang az évek közül a legmagasabb, mert nagyböjtben az emléknap is csak „e”.

## Checklist

### A. Elemzés
- [x] `lib/calendar_shifts.py`: törzsnapok, elmaradók, áthelyezettek → kész, ha: az A-tesztek zöldek (23/23)
- [x] Futtatás az alap és az öt rendi naptárra → kész, ha: hiányzó rendi fájllal is lefut (a `FileNotFoundError` kezelve, az évek betöltése hiányra is ellenálló)
- [x] Kiírás a futás végén, naptáranként → kész, ha: 2026-ra a fenti táblázat számai jönnek ki
  - [~] **Eltérés:** a mért 2026-os alap-szám 41, nem 39. A 46-ból az 5 templomi ünnep (felszentelés, búcsú) kimarad. A „39/35” a tervben tévesen szerepelt.

### B. Áthelyezett ünnep olvasmányai (T-22)
- [x] Törzsnap szerinti azonosító a `createReadingIds` előtt → kész, ha: 2027-04-05 evangéliuma Lk 1,26-38 (a Gyümölcsoltó 2027-04-05 olvasmánya 03-25-ről jön)
- [x] A másolt `04-08` kulcs törlése megtörtént (#66, 2026-12-19, a `szentek.json`-ból). A `12-08` kivétel külön marad. (Eredetileg: nem történt meg. A kézi foltok a `movedRaw` mellett is működnek, a törlés külön lépés, hogy a diff egy tétel legyen.)

### C. Jelzés
- [x] Bejegyzések az F2 lépés után → kész, ha: a B- és C-tesztek zöldek (a valódi napokon az elvárt szöveg; a 2026-05-24 alap-elmaradásnál a „kivéve” nem jelenik meg, mert a szaléziak áthelyezése más napra esik)

### D. Ellenőrzés
- [x] Validátor: új pont (6c: célnap 1–21 nap, célnapi ünneplés megvan) → kész, ha: elrontott adaton hibát ad, a valódin nem (doktesztek: jó, célnap túl messze, célnapon nincs ünneplés)
- [x] Minden teszt Python 3.10-zel is → kész, ha: a CI-vel azonos verzión zöld (validátor SIKERES; a `calendar_shifts` doktesztjei 23/23, a `data_transformer` 6 régi hibája változatlan)
- [x] Összevetés az előző kimenettel → kész, ha: csak a `notes` és az áthelyezett napok változtak (144 nap csak `notes`, 2 nap `celebration`: 2026-05-25 és 2027-04-05)
- [x] `npm run check` és `npm run build` → kész, ha: 0 hiba, nem tűnt el oldal (check 0/0/0, build hibátlan)
- [x] Képernyőkép: kártya, naptár, nyomtatás → kész, ha: 2026-08-02 (általános, ferences, jezsuita, szalézi) is olvasható → még nincs
- [x] Todolist: T-11 és T-22 a 4. szakaszba

## Tesztterv

### A. Egységtesztek (doctest, kitalált mini naptárral)

| Eset | Várt |
|---|---|
| emléknap több évben ugyanazon a napon, idén nincs | elmarad |
| csak egyetlen évben szerepel | az a nap a törzsnapja |
| minden évben más nap | nincs törzsnap |
| főünnep 1, 14 és 21 nappal később | áthelyezve |
| főünnep 22 nappal később, korábban vagy sehol | `error()`, nincs jelzés |
| az emléknap hiányzik, de a nap sima köznap | `error()`, nincs jelzés |
| a rendnél és az általánosban is elmarad | csak az általános jelzés |
| csak a rendnél marad el | rendi jelzés |
| az általánosban elmarad, a rendnél megvan | „(kivéve: …)” |
| nagyböjtben 12., máskor 10. rang | a jelzésben „E” |
| február 29. nem szökőévben | nem omlik össze |

### B. Valódi napok, ahol jelezni kell

| Nap | Várt |
|---|---|
| a felhasználó hat példája | a fenti felsorolás szerint |
| 2026-01-25 | Pál fordulása – Ü, kivéve: Szabadkai Egyházmegye |
| 2026-02-08 | két szent egy sorban |
| 2026-05-17 | Szatmári Egyházmegye és Ferencesek, külön |
| 2026-05-24 | Szűz Mária, keresztények Segítsége általánosan elmarad, a szaléziaknál áthelyezve: május 25. |
| 2026-06-13 | Páduai Szent Antal – E, kivéve: Ferencesek |
| 2026-08-02 | általános, ferences, jezsuita és szalézi sor |
| 2026-10-04 | Assisi Szent Ferenc – E, kivéve: Ferencesek; a naptárban pöttyel a Terménybetakarítás mellett |
| 2027-03-25 | Gyümölcsoltó áthelyezve: április 5. |
| 2027-04-05 | jó olvasmányok; Ferrer Szent Vince – e elmarad |

### C. Valódi napok, ahol nem szabad jelezni

| Nap | Miért |
|---|---|
| 2026-03-25 | Gyümölcsoltó a helyén van |
| 2027-04-05 | az új napon nem írjuk, honnan jött Gyümölcsoltó |
| 2025-04-02 | Paolai Szent Ferenc vehető |
| 2025-11-02 | Halottak napja: a forrás hibája |
| 2026-06-14 | székesegyház felszentelése |
| 2026-05-20, 2026-06-08 | mozgó ünnep korábbi dátuma |

## A forrás hibái

**Nem javítjuk**, csak gyűjtjük. Később egy közös listában elküldjük a forrásnak.

- **2025-11-02, Halottak napja:** a forrás csak az évközi 31. vasárnapot adja, így valószínűleg a mi napunk is hiányos. Legközelebb 2031-ben esik vasárnapra.
- **08-16, Szent Rókus:** helyi emléknap a rangja szerint, de nincs mellette, melyik egyházmegyéé. Nálunk ezért általánosként látszik, és az elmaradása is így jelenik meg.
- A rendi naptárak elírásai és a Szent Gorazd helymegjelölése: `plans/2026-12-17-szerzetesrendi-naptarak.md`.

## Nyitott kérdések

Nincs.

## Teendők a felhasználónál

- A terv jóváhagyása, utána indulhat a kivitelezés.
- A 2026-os lista átnézése a nyomtatott direktóriummal, amikor elkészült.
