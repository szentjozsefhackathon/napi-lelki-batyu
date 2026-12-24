# Szentek prefációi a Direktóriumból + négy könyörgés

> Állapot: kész · 2026-12-24

## Cél
Az ünnepek és emléknapok hiányzó prefációja a hivatalos Direktórium szerint megjelenik
(több lehetőségnél választékként), és Kalkuttai Szent Teréz, Newman, Faustina és Rókus
saját könyörgést kap, a dokumentumában megjelölt közös misékkel.

## Döntések
- Csak a forrásban megnevezett prefáció kerül be, a szent típusából nem következtetünk.
  Forrás: Direktórium 2026, 2025, ahol ezekben nincs mise, ott 2024 és 2023 (liturgia.hu/direktorium).
- „szm.” = a szentnek megfelelő, több közül választható: a bejegyzésben megadott közös miséknek
  megfelelő prefációk. Püspök, pápa, hithirdető, egyháztanító → lelkipásztorokról.
- „Saját” miséjű „szm.” (nincs közös mise megadva): a szent címéből (Edith Stein, Kolbe,
  Antiochiai Ignác, Iréneusz); Domonkosnál lelkipásztorokról / szüzekről és szerzetesekről.
- „pref. a szüzekről” = Prefáció a szüzekről és a szerzetesekről (egyetlen ilyen van).
- Időszaki vagylagos prefáció: adventi I.; húsvéti I–V.; karácsonyi I–III.
- Casciai Szent Rita (05-22): a húsvéti választék kimarad, mert a napja van, hogy pünkösd utánra
  esik (2027), és a forrásadat nem függ az időszaktól.
- Fisher és Morus: a 2026-os „szerzetesek, szm.” elírásnak látszik, a 2023-as és 2024-es
  „pref. a vértanúkról” az irányadó.
- A saját bejegyzésbe írt prefációban is kitöltjük a „Szent N.” helyőrzőt.
- Örök Főpap: a votív mise a könyvben az Oltáriszentség prefációit adja, de a Direktórium (2023–2026) az
  ünnepre a „Krisztus papságáról és a papok szolgálatáról” szólót írja elő, ezért ez a saját tétel.

## Checklist
- [x] Prefációk (174 bejegyzés) és a négy könyörgés beírása
- [x] „Szent N.” kitöltése a saját bejegyzés prefációjában
- [x] Újragenerálás, `validate_igenaptar.py` sikeres (444 → 586 teljes mise)
- [x] Ellenőrzés: a kimenet egyezik a táblázattal, a 60 megemlékezés prefációja nem változott
- [x] Web: 4 mintaoldal 200, helyes szöveggel; `npm run check` 0 hiba
- [x] Üresen maradt, mert a Direktórium nem ad meg prefációt: Boldog Özséb, Merici Angéla,
      Béda (2023, 2024: csonka „pref.”), Newman, Quirinus, Marchiai Jakab
- [~] Nareki Szent Gergely — a Direktórium 2025 megadja (szm.), de egyetlen saját tétele sincs nálunk
- [x] Szent Ilona (08-18, Szlovákia) nem kapja Eudes Szent János szövegeit (régi hiba); saját szövege nincs,
      ezért a teljes misék száma 586 → 585
- [x] Newman és Kalkuttai Szent Teréz hivatalos olvasmányai, Faustina alleluja verse
- [x] Örök Főpap: `propria: ["VOTIV-3-B"]` (a Misekönyv rubrikája szerint ez Krisztus örök Főpap votív miséje)
      és a krizmamisével közös, `prefaciok.json`-ba áttett prefáció → 36/36 ünnep teljes
- [x] Örök Főpap: az A, B és C évi olvasmányok géppel összevetve a hivatalos PDF-fel, az eltérések javítva
- [x] Adventi és karácsonyi köznapok egyetemes könyörgései a PDF-ből (olvasmányhoz és evangéliumhoz írt
      változat választékként, a meglévő szövegek megmaradtak); 606 / 875 teljes mise
- [x] Pünkösdhétfő: a Szentlélek votív miséje (`VOTIV-7`, három változat), két új prefáció
- [x] Szűz Mária szombati emléknapja: mind az 54 szombaton a köznapi olvasmányok + `KOZOS-SzuzMaria`
      (a kód eddig csak a 34. hét szombatján vette figyelembe a bejegyzést)
- [x] A szombati Mária-emléknap a „28. A Boldogságos Szűz Máriáról” könyörgést kapja; 607 / 875 teljes mise
- [~] A Szentlélek-mise egyetemes könyörgése — nincs megadott szöveg, szándékosan üres
- [~] A többi hiányzó könyörgés — az Újabb Szentek Miseszövegei nincs meg
