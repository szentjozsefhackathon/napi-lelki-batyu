# Kezdőének és áldozási ének strukturált felbontása

> Állapot: kész, commitra vár · 2026-12-19

## Cél

A `readings/*.json` 478 `kezdőének` / `áldozási ének` tétele ma egyetlen `text` (benne a
„Misekönyv N. oldal” előtag, a záró bibliai hivatkozás és a „vagy” elválasztó). A végén:

- minden ének `{"short_title", "ref"?, "text"}` alakú; a `ref` a záró zárójeles hivatkozás
  (pl. `"Zsolt 65,4"`, `"Vö. Zsolt 22,5"`), a `text` már nem tartalmazza;
- a „Misekönyv N. oldal” előtag **eltűnik** (nem mentjük);
- ahol több ének közül lehet választani („vagy”), ott egy beágyazott alternatíva-lista van
  (mint a prefációknál), nem egy `text` „<i>vagy</i>” jelöléssel;
- a mise oldalon (pl. 2027-01-17) mindkét ének látszik, közöttük piros dőlt „vagy”, a
  hivatkozás az ének mellett;
- a bontást a repóban maradó `split_enekek.py` végzi (a `split_prefaciok.py` mintájára).

## Döntések

- **`ref` mező, nem a szövegben**: az olvasmányoknál/alleluját is így van (`"ref": "Jak 1,12"`),
  a weben a tétel fejlécébe kerül (egy ének esetén a meglévő `kozosRef` mechanizmus adja).
- **„Vö.” a `ref` része marad** (`"Vö. Zsolt 22,5"`): liturgikusan számít (átdolgozott idézet),
  és „akár vö. akár nem” a felhasználó kérése szerint mindkettő hivatkozás.
- **Több ének = beágyazott lista** (a formátum alternatívája): új szerkezeti elem nem kell.
- **A generátor nem teszi vissza a hivatkozást a `text` végére** (a prefációnál a párbeszédet
  a KAPP miatt visszatettük): itt a web a `ref`-et külön mutatja, a visszatett hivatkozás
  duplikálódna. Ha a KAPP-nak a régi alak kell, ez egy kis, utólagos lépés — jelezni kell.
- **Biztonsági ellenőrzés a szkriptben**: az új `text` szó szerint része az eredetinek
  (az ismert elírás-javításokat leszámítva); amit nem tud biztosan szétvágni, azt nem
  módosítja, hanem kilistázza (kézi `OVERRIDES`, mint a `split_prefaciok.py`-ban).
- **Elírás-javítás újrahasznosítva**: `split_prefaciok.fix_text` (û/ô → ű/ő, `<>` → `<br>`).
  Új dependencia nincs.

## Checklist

- [x] Felmérés: minden 478 tétel besorolása (előtag, vagy-elválasztó változatok, záró hivatkozás
      alakjai, szabálytalanok) → kész, ha: a szabálytalan esetek listája megvan
- [x] `split_enekek.py` (idempotens, doctestekkel, `--apply`/`--lista`) → kész, ha: doctestek
      zöldek, száraz futás 0 „nem illeszkedik” tételt jelez (vagy mind az `OVERRIDES`-ban)
- [x] `--apply`: readings/*.json átírva → kész, ha: második futás nem változtat; `git diff
      --stat readings/` csak a vas*/szentek fájlokat érinti
- [x] Web: több ének esetén mindkettő, köztük piros „vagy”; a hivatkozás az ének mellett →
      kész, ha: `npm --prefix web run check` 0/0/0 és a 2027-01-17 mise oldal így néz ki
- [x] Generálás + összevetés a korábbi kimenettel → kész, ha: a kimenet csak a két típuson tér
      el, és ott `ref` + tiszta `text` (a hivatkozás és az előtag nélküli szöveg azonos)
- [x] Validátor + séma: `validate_igenaptar.py` SIKERES; séma/`API.md`/`DEVELOPMENT.md`
      frissítve → kész, ha: a validátor zöld, a doksi leírja az új alakot
- [ ] Commit (két rész) — **csak ha kéred**

## Eredmény (2026-12-19)

- 478 tétel feldolgozva (240 különböző szöveg): 147 több énekes, 609 hivatkozás, 55 `cause`.
- Új, a felmérésben kiderült elem: a dőlt feltétel-címkék („A évben”, „Reggeli misén”, „Amikor a
  szamariai asszonyról szóló Evangéliumot olvastuk”) → `cause`; egy „vVagy” elírás kezelve.
- Kimenet: csak a két típus változott; a szöveg+hivatkozás szó szerint megvan a régiben (6 szövegben
  `ô`→`ő` javítás). Validátor SIKERES, web check 0/0/0.
- A séma nem igényelt módosítást (a `ref`/`cause` már ismert part-mezők).

## Nyitott kérdések

- Eldöntve (felhasználó): a KAPP-nak **nem kell** a régi `text` alak (nincs visszatett hivatkozás).
- Eldöntve (felhasználó): az első ének hivatkozása a fejlécben áll (`.tetel-hely`, a „ÁLDOZÁSI ÉNEK” sorában);
  a „vagy” utáni énekeké a „vagy” sorában, jobbra, ugyanabban a stílusban (piros, félkövér).

## Teendők a felhasználónál

- A weboldal kinézetének átnézése (2027-01-17 és egy több énekes nap), a hivatkozás helye.
