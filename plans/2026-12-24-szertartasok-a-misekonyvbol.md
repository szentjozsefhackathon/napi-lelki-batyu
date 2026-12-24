# Szertartások a Misekönyvből: szent három nap, hamvazás, virágvasárnap, gyertyaszentelés

> Állapot: kész · 2026-12-24

## Cél
A szent három nap (és a másik három rendhagyó nap) saját szertartási szövegei is megjelennek a mise oldalon,
a liturgia sorrendjében, a `Misekonyv_1.pdf` alapján.

## Döntések
- Új `szertartás` short_title (cím + szöveg) — az `info` a napi címlapra kerülne, a többi típusba nem illik.
- A szövegek a `readings/szertartasok.json` közös katalógusban, `sharedRef` hivatkozással — a vigília és a
  virágvasárnap A, B és C évben is szerepel, így nem kell háromszor tárolni.
- A nagypénteki tíz könyörgés egyetlen `egyetemes könyörgések` tétel, a záró ima `könyörgés a népért`.
- Az olvasmányok utáni könyörgések is `szertartás` tételek, hogy a mise `könyörgés`-ével ne keveredjenek.
- A „Vagy:” szövegváltozatok mind megmaradnak, nem választunk közülük.
- A Húsvéti örömének a PDF-ben csak kottakép: a hosszabb szöveget a képről írtam le (236–243. o.).
- A virágvasárnapi első antifóna is kottakép (197. o.), onnan leírva. A rövidebb Húsvéti örömének (244–249. o.) kimaradt.
- A generátor `MISE_TETELEK` listájában nincs `szertartás`: az a lista más napra átvihető tételeké.
- Virágvasárnap a bevonulás evangéliuma évenként (A, B, C) külön tétel.

## Checklist
- [x] Katalógus és hivatkozások → kész, ha: a katalógus szavai egyeznek a PDF szövegével, a javítások felsorolva
- [x] Húsvéti örömének → kész, ha: a leírt szöveg újraolvasva egyezik a kottaképpel
- [x] Generátor, ellenőrző és web ismeri a `szertartás` típust → kész, ha: `npm run check` 0 hiba
- [x] Szent Ignác (07-31) áldozás utáni könyörgése a Misekönyvből
- [x] Krizmamise: a hiánylista ne kérjen egyetemes könyörgést (a Misekönyv szerint elmarad)
- [x] Újragenerálás → kész, ha: a validátor sikeres, és csak az érintett napok változtak
- [x] Web → kész, ha: a hat nap oldala a jó sorrendben mutatja a szövegeket
- [x] Húsvéti vigília: nincs Hitvallás → kész, ha: a vigília `hitvallas` mezője üres, a húsvétvasárnapié „van”
- [x] Kinézet a Misekönyv szerint → kész, ha: a hat nap képernyőképe a könyvoldalakkal összevetve egyezik
      (piros rubrika, középre tett nagybetűs alcím, szereplők külön hasábban, dallamjelzés a jobb szélen)
- [x] API.md, DEVELOPMENT.md, séma leírja a `szertartás` típust
- [x] KAPP → kész, ha: a `static/ÉÉÉÉ.json` minden részének van `title` kulcsa
- [x] A nagypénteki és a vigíliai olvasmányhiány a #81-es issue-ban

## Nyitott kérdések
- A Misekönyv többi anyaga (ünnepélyes áldások, könyörgések a népért, rituális, votív és gyászmisék) jöjjön-e.

## Teendők a felhasználónál
