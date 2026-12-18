# „Könyörgés a népért” külön tétellé (#64)

> Állapot: kész, commitra vár · 2026-12-19

## Cél
A nagyböjti vasárnapok (NAB01–06, A/B/C év) „áldozás utáni könyörgés”
végén lévő „Könyörgés a népért” ne a záró könyörgés szövegének része legyen,
hanem külön `short_title: "könyörgés a népért"` tétel, amely a mise oldalon
pontosan úgy viselkedik, mint az áldozás utáni könyörgés (külön fejléc,
nyomtatás, nézet-szűrés).

## Döntések
- Új `short_title`: `könyörgés a népért` (a mise-tételek közé, az `áldozás utáni
  könyörgés` után) — az alternatíva (a meglévő tétel `cause`-a) nem ad külön fejlécet.
- A feloldó szöveg („Könyörgés a népért:”) és a `<br>` elválasztók elhagyódnak az
  új tétel szövegéből; a fejléc a `short_title` lesz.
- Egyszeri adat-átalakítás scratchpad-szkripttel (nem kerül a repóba): csak 24
  tétel, idempotens a szöveg alapján.

## Checklist
- [x] `vasA/B/C.json`: 24 tétel szétbontva → kész, ha: a „Könyörgés a népért” szöveg sehol nincs a `text`-ben, és 24 új tétel van
- [x] `MISE_TETELEK` bővítve: `web/src/lib/parts.ts`, `lib/reading_processor.py`, `validate_igenaptar.py` → kész, ha: a validátor 8. lépése nem jelez fedetlen short_title-t
- [x] Újragenerálás → kész, ha: a nagyböjti vasárnapok kimenetében új tétel és csak ez változik
- [x] `npm --prefix web run check` 0/0/0, a mise oldal vizuálisan ellenőrizve (2027-02-14 körüli nagyböjti vasárnap)
- [x] Doksi (API.md rövid említés), todolist
- [ ] Commit (kérésre)

## Nyitott kérdések
- Hétköznapi nagyböjti propriák: az adatban nincs ilyen „népért” szöveg, tehát nincs mit szétszedni.
