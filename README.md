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

A `generate.py` az évi összesítőket és az `igenaptar.json`-t a
`static/` mappába írja, a frontend HTML/CSS mellé - így egy sima
lokális webszerver elég (a `static/` mappán kívül eső `napi_batyuk/`-ot
nem szolgálja ki, így a konkrét napi nézet, `?date=...`, lokálisan nem
fog adatot találni - élesben ez nem probléma, ott a deploy bemásolja):

```bash
cd static
python -m http.server 8000
```
majd: http://localhost:8000/naptar.html

### Részletesebben

A feldolgozás belső működése (mappastruktúra, lépésenkénti folyamat,
`lib` modulok, hibakezelés, CI) a **[DEVELOPMENT.md](DEVELOPMENT.md)**-ben
van leírva.

---

**Utolsó frissítés:** 2026-12-04
