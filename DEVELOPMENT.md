# Napi Lelki Batyu - Fejlesztői dokumentáció

Ez a dokumentum a feldolgozás belső működését írja le: kinek szól, aki a
kódon dolgozik vagy a generálás/validálás lépéseit mélyebben meg akarja
érteni. Ha csak futtatni akarod a projektet, elég a [README.md](README.md);
ha az adatokat API-ként akarod felhasználni, lásd az [API.md](API.md)-t.

## Mappastruktúra

```
napi-lelki-batyu/
├── lib/                          # Feldolgozási modulok
│   ├── error_handler.py         # Hibakezelés és naplózás
│   ├── file_handler.py          # JSON fájlkezelés
│   ├── data_loader.py           # Breviar-cache biztosítása, XML/JSON adatok betöltése
│   ├── data_transformer.py      # Adattranszformáció és feldolgozás
│   ├── reading_processor.py     # Olvasmánykereső
│   └── part_processor.py        # HTML olvasmányrészek feldolgozása
│
├── sources/                      # Eredeti CSV adatok
│   ├── vasA.csv, vasB.csv, vasC.csv        # Vasárnapi olvasmányok (A, B, C év)
│   ├── olvasmanyok.csv                     # Hétköznapi olvasmányok (I-II év)
│   ├── szentek.csv                         # Szentek saját olvasmányai
│   └── saint.csv                           # Angol nyelvű saint adatok
│
├── readings/                     # Feldolgozott JSON olvasmányok
│   ├── vasA.json, vasB.json, vasC.json    # Feldolgozott vasárnapi olvasmányok
│   ├── olvasmanyok.json                    # Feldolgozott hétköznapi olvasmányok
│   ├── szentek.json                        # Feldolgozott szentek
│   ├── commentaries.json                   # Kommentárok
│   └── errors.txt                          # Feldolgozási hibák napló
│
├── batyuk/                       # Generált kimeneti JSON fájlok (commitolt build-eredmény)
│   │                                        # + a frontend statikus fájljai (kézzel karbantartva,
│   │                                        # nem a generate.py írja), mert a deploy ugyanebből
│   │                                        # a mappából tölt fel mindent a GitHub Pages-re:
│   ├── index.html, ma.html, holnap.html,   # Frontend HTML oldalak
│   │   nap.html, naptar.html
│   ├── igenaptar.css                       # Frontend stílus
│   ├── images.zip                          # Frontend képek
│   ├── readme.md                           # Frontend-specifikus megjegyzések
│   │
│   ├── 2024.json                           # Teljes év (komplex, types-elhöz)
│   ├── 2024_simple.json                    # Teljes év (egyszerű)
│   ├── 2024_index.json                     # Indexek (gyors kereséshez)
│   ├── 2024-01-15.json                     # Egy nap minden ünnepe
│   ├── igenaptar.json                      # Szűrt verzió (frontend számára)
│   └── ... (sok 2024-XX-XX.json fájl)
│
├── generate.py                   # Főprogram: napi lelki batyu generálása
├── generateparts.py              # CSV feldolgozó (fejlesztéshez)
├── validate_igenaptar.py         # Igenaptar + batyuk validáló script
├── igenaptar-schema.json         # JSON Schema az igenaptar.json-hez
├── README.md                     # Rövid áttekintés, saját gépen futtatás
├── API.md                        # Az adatok API-ként: fájlok, séma, rangok, színek
└── DEVELOPMENT.md                # Ez a fájl
```

## Feldolgozási folyamat

```
0. ZSOLOZSMA-ADAT BIZTOSÍTÁSA (lásd a README.md "Zsolozsma-adat biztosítása" szakaszát)
   ├─ friss breviarData_YYYY.json minden szükséges évre? -> folytatás
   ├─ van hozzá friss breviarRaw_YYYY.xml? -> lokális konvertálás JSON-ra
   └─ különben: breviar_letoltes.html generálása + leállás

1. RÉGI batyuk/*.json KIMENET TÖRLÉSE
   └─ hogy a korábbi évek/futások elavult fájljai ne halmozódjanak fel
      (a batyuk/ alatti nem-JSON frontend-eszközöket nem érinti)

2. ADATOK BETÖLTÉSE
   ├─ breviarData_2024.json → dict
   └─ readings/*.json → dict

3. NAPI FELDOLGOZÁS (minden napra)
   ├─ XML celebration → dict (transformCelebration)
   ├─ Speciális ünnepek szétbontása (karácsony, húsvét)
   ├─ Olvasmánykódok generálása (regex alapján)
   ├─ Olvasmányok keresése (fuzzy matching)
   ├─ Kommentárok keresése
   ├─ Év-paritás szerinti szűrés
   └─ Parts feldolgozása (HTML → JSON)

4. FÁJLOK MENTÉSE
   ├─ batyuk/YYYY-MM-DD.json (minden nap)
   ├─ batyuk/YYYY.json (teljes év)
   ├─ batyuk/YYYY_simple.json (egyszerű verzió)
   ├─ batyuk/YYYY_index.json (indexek)
   └─ batyuk/igenaptar.json (szűrt verzió)

5. FRONTEND ÁLTAL HASZNÁLT FÁJLOK
   ├─ batyuk/igenaptar.json (30 nap múlt + 365 nap jövő)
   └─ batyuk/YYYY-MM-DD.json (konkrét nap)
```

A `batyuk/` kimenet a repóba commitolt build-eredmény (lásd lent a
"GitHub Actions Integráció" szakaszt).

## API Modulok

#### 📦 `lib.file_handler`
```python
from lib import file_handler

# JSON formázott mentése
file_handler.writeDataFormattedJSONfile(data, "batyuk/2024.json")

# Fájl öregsség ellenőrzése (adott korlátnál régebbi?)
if file_handler.isFileOldOrMissing("breviarData_2024.json", max_age_seconds=86400):
    ...  # 1 napnál régebbi vagy hiányzik
```

#### 📦 `lib.data_loader`
```python
from lib import data_loader

# Minden szükséges évhez (a kért évek + a loadLocalSolemnities miatti
# szomszédos évek) friss breviar-cache biztosítása - ha hiányzik/elavult,
# legenerálja a breviar_letoltes.html segédfájlt és leállítja a programot
data_loader.ensureBreviarDataReady({2025, 2026, 2027})

# Kézzel letöltött nyers XML (breviarRaw_2024.xml) lokális konvertálása
# breviarData_2024.json cache-re - nincs hozzá hálózati hívás
data_loader.convertBreviarXml(2024)

# Zsolozsma JSON betöltése
breviar = data_loader.loadBreviarData(2024)

# Readings JSON betöltése
readings = data_loader.loadKatolikusData()
```

#### 📦 `lib.data_transformer`
```python
from lib import data_transformer

# Év-paritás (I vagy II)
parity = data_transformer.yearIorII("C", 2024, "5")  # → "I"

# Bűnbánati nap szintje
level = data_transformer.dayOfPenance(celebration)  # → 0-3

# XML celebration transzformálása
cel = data_transformer.transformCelebration(xml_cel, day)

# Indexek építése
data_transformer.index_celebration_data(...)
```

#### 📦 `lib.reading_processor`
```python
from lib import reading_processor

# Olvasmánykódok generálása
reading_processor.createReadingIds(celebration, day)

# Olvasmányok keresése
reading_processor.findReadings(celebration, readings, lelki_batyu)

# Kommentárok keresése
reading_processor.findCommentaries(celebration, readings)

# Köznapok olvasmányai hozzáadása
reading_processor.addreadingstolevel10(celebration, readings)
```

#### 📦 `lib.part_processor`
```python
from lib import part_processor

# HTML olvasmány feldolgozása
part = part_processor.partFromReading(html_text, "01-15")

# HTML zsoltár feldolgozása
psalm = part_processor.partFromPsalm(html_psalm)
```

## CSV → JSON feldolgozás (`generateparts.py`)

⚠️ **FIGYELMEZTETÉS:** A `readings/` mappában kézzel finomított adatok vannak! Csak akkor futtasd ezt, ha új CSV adatok érkeztek!

```bash
python generateparts.py
```

Ez feldolgozza a `sources/*.csv` fájlokat és generálja a `readings/*.json` fájlokat.

## Hibakezelés és biztonsági lépések

### 🚨 JSON validálás

A `generate.py` futtatása után **kötelezően** futtasd a validálást:

```bash
python validate_igenaptar.py
```

Ez megvédi az alkalmazást attól, hogy hibás adatok kerüljenek az igenaptar.json-ba.

### 📋 Validálási lépések

1. **Fájllétezés**: ellenőrzi, hogy az `igenaptar.json` fájl megvan-e
2. **JSON szintaxis**: biztosítja, hogy a fájl érvényes JSON
3. **Schema validálás**: ellenőrzi, hogy a JSON megfelel az `igenaptar-schema.json` sémának
4. **Tartalom-ellenőrzések**:
   - Napok száma (minimum 300 elvárás)
   - Minden naphoz van-e ünnep
   - Ünnepekhez vannak-e olvasmányok
5. **Batyuk teljesség-ellenőrzés**:
   - Minden `igenaptar.json`-ban szereplő naphoz megvan-e a `batyuk/{date}.json` napi fájl (érvényes, nem üres JSON)
   - Minden érintett évhez megvan-e a `batyuk/{year}.json`, `{year}_simple.json`, `{year}_index.json` is

### ⚠️ Hibakezelés

**JSON Decode hibák leállítják az alkalmazást:**

Ha a JSON betöltésénél hiba lép fel (szintaxis, típushiba, stb.), az alkalmazás:
1. Kiír egy **KRITIKUS HIBA** üzenetet
2. **Naplózza** a hibát a `readings/errors.txt` fájlba
3. **Leállítódik** `exit(1)` kóddal

Ez biztosítja, hogy hibás adatok ne kerüljenek a rendszerbe.

### 🤖 GitHub Actions Integráció

**A `generate.py` NEM fut a CI-ban** - a `breviar.sk` Cloudflare JS-challenge
mögött van, HTTP klienssel (tehát GitHub Actions-ből sem) nem tölthető le
automatikusan. Ezért a munkafolyamat:

1. A `generate.py`-t **lokálisan, kézzel** futtatjuk (a zsolozsma-adat kézi
   letöltésével, lásd a README.md "Zsolozsma-adat biztosítása" szakaszát).
2. A generált `batyuk/*.json` kimenetet **commitoljuk** a repóba - ez a
   build-eredmény, nem a CI generálja.
3. A CI (`validate-pr.yml` és `static.yml`) **csak validál**, nem generál:

```yaml
# .github/workflows/validate-pr.yml / static.yml

- name: Install dependencies
  run: pip install jsonschema

- name: Validate igenaptar.json and batyuk/
  run: python validate_igenaptar.py
  continue-on-error: false        # Ha validáció fails, workflow leállítódik
```

**Ez azt jelenti:**
- Ha az `igenaptar.json` nem valid, vagy hiányzik/üres/sérült egy
  `batyuk/{date}.json` vagy `batyuk/{year}[._]*.json` fájl, az Actions fails
- **Hibás vagy hiányos adat nem fog publikálódni a GitHub Pages-en**
- **Fontos korlátozás**: a CI csak a `batyuk/` *szerkezetét* ellenőrzi (van-e
  elég fájl, érvényes-e, nem üres-e) - azt **nem**, hogy a tartalma
  naprakész-e a `readings/` vagy a feldolgozó kód (`lib/*.py`) legutóbbi
  módosításaihoz képest. **Ha egy PR olvasmányt vagy feldolgozólogikát
  módosít, utána kézzel futtatni kell a `generate.py`-t, és a frissült
  `batyuk/` fájlokat ugyanabba a PR-be (vagy legalábbis mielőbb utána)
  commitolni** - a CI ezt nem ellenőrzi automatikusan, zölden átmehet
  elavult `batyuk/` tartalommal is.

### 🔍 Hibakeresés

A feldolgozás közben fellépő hibák több helyen találhatók:

1. **Konzolon** - valós idejű hibaüzenetek
2. **`readings/errors.txt`** - feldolgozási hibák naplója:
   ```
   2024-03-02 21:00:00.123456 -- Ez az olvasmánykód (ABC123) hiányzik a kulcsok között...
   ```
3. **GitHub Actions** - az Actions run sikertelen lesz, ha hiba van

## Adatforrások

- **Breviar:** https://breviar.sk/ (XML - digitális zsolozsma; Cloudflare
  JS-challenge mögött, kézi letöltés szükséges - lásd a README.md-t)
- **Readings:** `sources/*.csv` (igenaptar.katolikus.hu adatbázis)
- **Commentaries:** `readings/commentaries.json` (saját és egyházi források)

## Technikai részletek

- **Függőségek:** `xmltodict`, `Levenshtein`, `jsonschema`
- **Python verzió:** 3.8+
- **Karakterkódolás:** UTF-8
- **Típusjelzések:** Type hints az összes függvénynél
