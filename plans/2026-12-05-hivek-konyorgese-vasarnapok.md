# Hívek könyörgése (egyetemes könyörgések) átvitele vasA/B/C.json-ba

> Állapot: kész (1. fázis) · 2026-12-05

## Cél

A `sources/vasA.csv`, `vasB.csv`, `vasC.csv` "egyetemeskonyorgesek"
oszlopa (minden 56 sorban megvan) bekerül a `readings/vasA.json`,
`vasB.json`, `vasC.json` megfelelő (kod szerint azonosított)
bejegyzéseibe, `"Hívek könyörgése"` part-ként, `title`/`intro`/`prayers`/
`outro` struktúrában - pontosan úgy, mint a már meglévő `OrokFopap`
bejegyzés mintája. **Most csak az átvitel/szétparszolás** (1. fázis) a
cél, a szöveg nyelvi/stiláris szépítése (2. fázis) külön, későbbi kérésre
jön.

Kész állapot: mind a 3 fájlban minden olyan bejegyzés megkapja a
`"Hívek könyörgése"` part-ot, amelyiknek a CSV-ben van hozzá tartalma és
még nincs neki, a megfelelő pozícióban (evangélium után, Felajánló
könyörgés előtt), és a `generate.py` ezek után is hibátlanul lefut.

## Döntések

- **A `merge_karacsonyi_koznapok.py`-ban írt `parse_prayer_of_the_faithful`
  újrafelhasználása, de JAVÍTVA.** Két hibát találtam benne a vasA.csv
  minta-soraival tesztelve:
  1. Sortörés-kezelés: a függvény minden nyers CSV-sortörést logikai
     sorhatárnak vett, de a forrásban sok intro/outro szöveg `<br>` NÉLKÜL,
     puszta sorfolytatásként törik - ez csonkolta az intro/outro szöveget
     (pl. "Testvéreim! Jézus Krisztusban teljesedtek be a próféták" - a
     mondat vége lemaradt). Javítás: előbb minden nyers `\n`-t szóközzé
     kell cserélni, csak UTÁNA szabad `<br>` mentén logikai sorokra bontani.
  2. `<i>...</i>` csak-jelölő sorok (pl. "(Összetett kézzel)") az intro elé
     kerülve megzavarták az "első sor = intro" keresést - a valódi intro
     ("Pap: ...") emiatt teljesen elveszett. Javítás: a `"Pap:"` kezdetű
     sorokat keresi meg a FÜGGVÉNY, nem feltételezi, hogy az intro az
     abszolút első sor.
- **Többszörös "Hívek könyörgése" blokk egy mezőben (csak 2 eset: HUS08
  vasB és vasC, Pünkösdvasárnap, két `"Pap:"`-pár, "vagy pünkösdre II."
  jelzéssel elválasztva).** Ha egy sorban 2-nél több `"Pap:"` sor van,
  páronként (`Pap:`...`Pap:`) blokkokra bontjuk, és LISTÁVÁ alakítjuk a
  part-ot (ahogy a projektben más több-alternatívás part-ok is listák).
- **Párosítás: `kod` mező = JSON kulcs közvetlenül** (mind az 56 sor
  mindhárom fájlban pontosan egyezik - ellenőrizve), nincs szükség
  fuzzy/dátum-alapú párosításra, mint a korábbi szentek.json-os munkánál.
- **Idempotens, csak hiányzó bejegyzést tölt ki** - a már meglévő
  (`OrokFopap`) `"Hívek könyörgése"`-t nem írja felül.
- **2. fázis (szépítés) explicit KIMARAD ebből a körből** - a felhasználó
  külön kéri majd, ha jön.

## Checklist

- [x] A `parse_prayer_of_the_faithful` két hibájának feltárása a vasA.csv
      első néhány során (ADV01-ADV04) → kész: sortörés-összevonás és a
      `"Pap:"`-kereső intro hiányossága azonosítva.
- [x] Javított, robusztus parser megírása (`merge_hivek_konyorgese_vas.py`,
      projekt gyökér) → kész: a vasA.csv első 4 során (ADV01-04, az ADV01
      "(Összetett kézzel)" jelöléssel is) csonkolás nélkül, helyesen adja
      vissza az intro/prayers/outro-t; mind a 168 sor (3×56) hibátlanul
      elemezhető (automata ellenőrzés: nincs üres intro/outro/prayers).
- [x] A Pünkösd (HUS08) két-blokkos eset kezelése → kész: vasB/C HUS08
      listává alakítva, mindkét blokk (6 és 7 kéréssel) helyesen kitöltve.
- [x] Éles futtatás mind a 3 `readings/vas*.json`-on → kész: mind a 168
      bejegyzés megkapta a part-ot. Közben előkerült egy hiba: a vasB/C
      NAB03-05 beágyazott TELJES-alternatíva szerkezetébe (lásd a
      2026-12-05-alleluja terv hasonló hibáját) a "Hívek könyörgése"
      először a KÜLSŐ szintre került - javítva: `insert_hivek_konyorgese`
      felismeri ezt a szerkezetet, és mindkét beágyazott alternatívába
      (saját másolattal) szúrja be. vasB/vasC visszaállítva és újra
      lefuttatva a javítás után, vasA érintetlen (annak nem volt ilyen
      problémája).
- [x] Spot-check néhány bejegyzésen kézzel → kész: ADV01-04 (vasA),
      HUS08 (vasB, 2 blokk), NAB03-05 (vasB/C, beágyazott alternatívák) -
      mind helyes.
- [x] `generate.py` teljes futtatása és a kimenet ellenőrzése → kész:
      nincs új hiba/warning (19, változatlan), és 124 generált
      `Hívek könyörgése` szöveg helyesen tartalmazza a "Pap:"/"Lektor:"/
      "Hívek:" formátumot (a `flatten_prayer_of_the_faithful`
      visszaalakítása után ellenőrizve).

## Nyitott kérdések

- Nincs - a párosítás és a struktúra egyértelmű, csak a 2 Pünkösd-sor
  igényel külön kezelést.

## Teendők a felhasználónál

- A 2. fázis (szöveg-szépítés) ütemezése - ez ebben a körben nem
  történik meg, külön kérésre jön majd.
