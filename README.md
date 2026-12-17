# 🙏 Napi Lelki Batyu

[![Deploy Static Content](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/static.yml/badge.svg)](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/static.yml)
[![JSON/YAML Validate](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/json-validate.yml/badge.svg)](https://github.com/szentjozsefhackathon/napi-lelki-batyu/actions/workflows/json-validate.yml)

Minden napra megadja a napi szenteket, olvasmányokat, liturgikus
információkat és imádságokat.

## 🌐 Az eredmény

https://szentjozsefhackathon.github.io/napi-lelki-batyu/

A frontend egy Astro-oldal (`web/`, lásd a `plans/` könyvtárban a
"statikus oldalak újratervezése" tervet), könyv-tipográfiával, nyomtatható
Mise- és Olvasmányok-lappal:

- **Naptár nézet** (egy év összefoglalva, tömören):
  https://szentjozsefhackathon.github.io/napi-lelki-batyu/naptar/2026/
- **Heti direktórium** (egy liturgikus hét, vasárnaptól szombatig):
  https://szentjozsefhackathon.github.io/napi-lelki-batyu/het/2026-12-06/
- **Napi nézet** (egy konkrét nap címlapja):
  https://szentjozsefhackathon.github.io/napi-lelki-batyu/2026-12-06/
- **Mise** / **Olvasmányok** (nyomtatható lapok):
  .../2026-12-06/mise/ és .../2026-12-06/olvasmanyok/
- Könyvjelzős belépő is van: .../nap?date=ma, .../mise?date=2026-12-06, stb.

A HTML-lapok egy gördülő ablakra (-30 nap / +9 hónap) készülnek - a nyers
JSON-adat (lásd lent) ettől függetlenül a teljes generált évekre elérhető.

---

## 📚 Az adatok API-ként

A feldolgozás eredménye (a generált JSON fájlok) ugyanazon a GitHub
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

A szerzetesrendek naptárai (`breviarRaw_huofm_2026.xml` és társai, a
rendek listája: `ORDERS` a `lib/data_loader.py`-ban) nem kötelezők: ami
hiányzik, az kimarad, és a futás végén egy sor jelzi. Figyelem: ilyenkor a
korábban generált adatból is eltűnnek az adott rend ünneplései.

### 3. Validálás

```bash
python validate_igenaptar.py
```

Ellenőrzi, hogy a generált tartalom (`static/igenaptar.json` és a
hozzá tartozó fájlok) érvényes, teljes és megfelel a sémának. A
`generate.py` kimenete a repóba commitolt build-eredmény - lásd a
[DEVELOPMENT.md](DEVELOPMENT.md) "GitHub Actions Integráció" szakaszát
arról, miért ezt kézzel, lokálisan kell futtatni.

### 4. Frontend tesztelése lokálisan (opcionális)

A frontend a `web/` alatti Astro-projekt (folyamatban lévő átállás, lásd a
`plans/` könyvtárat). A `generate.py` az évi összesítőket és az
`igenaptar.json`-t a `static/` mappába írja, a napi fájlokat
(`YYYY-MM-DD.json`) viszont a `napi_batyuk/` mappába - az Astro `npm run
dev` előtt lefutó script ezeket másolja a `web/public/` alá, úgy, ahogy
élesben is egy mappába kerülnek:

```bash
cd web
npm install   # csak első alkalommal
npm run dev
```
majd: http://localhost:4321/napi-lelki-batyu/

### Részletesebben

A feldolgozás belső működése (mappastruktúra, lépésenkénti folyamat,
`lib` modulok, hibakezelés, CI) a **[DEVELOPMENT.md](DEVELOPMENT.md)**-ben
van leírva.

---

**Utolsó frissítés:** 2026-12-05
