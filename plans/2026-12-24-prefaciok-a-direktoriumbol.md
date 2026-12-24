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

## Nyitott kérdések
- Újabb Szentek Miseszövegei: van-e belőle PDF vagy fotó? (a többi hiányzó könyörgéshez)
- Örök Főpap: a Krisztus papságáról szóló prefáció és a votív mise átvétele
