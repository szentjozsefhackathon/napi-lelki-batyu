# 🙏 Napi Lelki Batyu

[![Deploy Static Content](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/static.yml/badge.svg)](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/static.yml)
[![JSON/YAML Validate](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/json-validate.yml/badge.svg)](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/json-validate.yml)

Minden napra megadja a napi szenteket, olvasmányokat, liturgikus
információkat és imádságokat.

## 🌐 Az eredmény

https://szentjozsefhackathon.github.io/napi-lelki-batyu/

- **Naptár nézet** (egy év összefoglalva): https://szentjozsefhackathon.github.io/napi-lelki-batyu/naptar.html
- **Napi nézet** (egy konkrét nap): https://szentjozsefhackathon.github.io/napi-lelki-batyu/?date=2024-06-30

---

## 📚 Az adatok API-ként

A feldolgozás eredménye (a `batyuk/*.json` fájlok) ugyanazon a GitHub
Pages-en publikusan, közvetlenül is elérhető - más liturgikus
alkalmazások, egyházi oldalak is felhasználhatják:

```
https://szentjozsefhackathon.github.io/napi-lelki-batyu/[ÉÉÉÉ].json
https://szentjozsefhackathon.github.io/napi-lelki-batyu/[ÉÉÉÉ]-HH-NN.json
```

A pontos fájllista, a JSON mezők jelentése (dátum, ünnep, olvasmányok),
valamint a liturgikus rangok és színek kódjai az
**[API.md](API.md)**-ben vannak részletesen leírva.

---

## 🚀 Saját gépen futtatva

### 1. Függőségek telepítése

```bash
pip install -r requirements.txt
```

### 2. Zsolozsma-adat biztosítása

A zsolozsma-naptár forrása (`breviar.sk`) Cloudflare JS-challenge mögött
van, emiatt sima HTTP-kliensből (így a `generate.py`-ból sem) nem
tölthető le automatikusan - kézzel, böngészőből kell egyszer megszerezni.

```bash
python generate.py
```

Ha nincs elég friss adat, a program nem hasal el csendben, hanem
legenerálja a repo gyökerébe a `breviar_letoltes.html` fájlt, és leáll.
Nyisd meg ezt böngészőben, és évenként töltsd le a hiányzó nyers XML-t
(a "Letöltés" gombbal, vagy ha az nem menne, a linkre kattintva
Ctrl+S-sel, a kiírt pontos névvel).

Ha megvannak a fájlok, futtasd újra a `python generate.py`-t - ez a
mentett nyers XML-eket lokálisan, hálózat nélkül konvertálja JSON
cache-re, majd folytatja a generálást.

### 3. Validálás

```bash
python validate_igenaptar.py
```

Ellenőrzi, hogy a generált `batyuk/` tartalom érvényes, teljes és
megfelel a sémának. A `generate.py` kimenete a repóba commitolt
build-eredmény - lásd a [DEVELOPMENT.md](DEVELOPMENT.md) "GitHub Actions
Integráció" szakaszát arról, miért ezt kézzel, lokálisan kell futtatni.

### 4. Frontend tesztelése lokálisan (opcionális)

A `batyuk/` mappa HTML/JS felülete `fetch()`-csel tölti be a JSON
fájlokat (pl. `naptar.html` a `2026.json`-t). Ha a HTML-t közvetlenül
fájlként (`file://`) nyitod meg böngészőben, ez **nem fog működni** - a
böngésző CORS-szabálya nem engedi, hogy egy lokális fájl egy másik
lokális fájlt `fetch()`-csel lekérjen.

**Egyszerű megoldás: indíts egy lokális webszervert** a `batyuk/`
mappából, és onnan nyisd meg:

```bash
cd batyuk
python -m http.server 8000
```
majd: http://localhost:8000/naptar.html

**Ha nem akarsz szervert indítani**, alternatívaként egy ideiglenes,
kikapcsolt-biztonságú, különálló Chrome-profillal is megnézheted a
`file://`-ról megnyitott HTML-t:

- **macOS:**
  ```bash
  open -na "Google Chrome" --args --disable-web-security --user-data-dir="/tmp/chrome-cors-test"
  ```
- **Windows** (cmd/PowerShell):
  ```powershell
  "C:\Program Files\Google\Chrome\Application\chrome.exe" --disable-web-security --user-data-dir="C:\temp\chrome-cors-test"
  ```
- **Linux:**
  ```bash
  google-chrome --disable-web-security --user-data-dir="/tmp/chrome-cors-test"
  ```

⚠️ Ez a böngésző-instance minden oldalon kikapcsolja a biztonsági
korlátozásokat - csak ebben a tesztben használd, utána zárd be, és ne
jelentkezz be benne semmilyen fiókba.

### Részletesebben

A feldolgozás belső működése (mappastruktúra, lépésenkénti folyamat,
`lib` modulok, hibakezelés, CI) a **[DEVELOPMENT.md](DEVELOPMENT.md)**-ben
van leírva.

---

**Utolsó frissítés:** 2026-12-04
