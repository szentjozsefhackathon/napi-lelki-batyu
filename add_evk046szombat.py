#!/usr/bin/env python3
"""add_evk046szombat.py - IDEIGLENES script: a hiányzó "EVK046Szombat"
(évközi idő 4. hét, szombat) köznapi olvasmány hozzáadása a
readings/olvasmanyok.json-hoz.

Forrás: https://igenaptar.katolikus.hu/nap/index.php?holnap=2027-02-06
(2027 "yearParity": "I", tehát az itt szereplő szentlecke az I. évi
ciklushoz tartozik - a II. évi variáns még hiányzik, azt majd külön
kell pótolni, ha előkerül, hasonlóan az EVK036Szombat két-variánsos
szerkezetéhez).

Idempotens: ha a kulcs már létezik, nem csinál semmit.
"""

import json

from split_alleluja_tonus import split_tail

JSON_PATH = "readings/olvasmanyok.json"
KEY = "EVK046Szombat"


def main() -> None:
    with open(JSON_PATH, encoding='utf8') as f:
        data = json.load(f)

    if KEY in data:
        print(f"{KEY} már létezik, nincs mit tenni.")
        return

    alleluja_raw = (
        'Jézus mondja: † „Juhaim hallgatnak szavamra, * ismerem őket és ők '
        'a nyomomban járnak.” Jn 10,27 – 8 G. tónus.'
    )
    clean_text, ref, tone = split_tail(alleluja_raw)

    data[KEY] = {
        "igenaptarId": KEY,
        "name": "4. évközi hét szombat",
        "parts": [
            [
                {
                    "short_title": "szentlecke",
                    "ref": "Zsid 13,15-17.20-21",
                    "teaser": "Isten, aki a halálból feltámasztotta Jézust, lelkünk legfőbb\nPásztorát, vezessen minket minden jóra!",
                    "title": "SZENTLECKE a Zsidókhoz írt levélből",
                    "text": (
                        "Testvéreim!<br>\n"
                        "Jézus által mutassuk be Istennek szüntelenül a dicséret áldozatát: "
                        "nevének ajkunkon fakadó magasztalását! A jótékonyságról és az "
                        "adakozásról meg ne feledkezzetek, mert az ilyen áldozat kedves "
                        "Istennek!<br>\n"
                        "Engedelmeskedjetek elöljáróitoknak, és hallgassatok rájuk, mert ők "
                        "vigyáznak rátok, és nekik kell számot adniuk lelketekről! Bárcsak "
                        "örömmel tehetnétek ezt, nem pedig sóhajtozva, mert ez nem válnék "
                        "javatokra.<br>\n"
                        "A békesség Istene, aki Urunkat, Jézus Krisztust, a juhok legfőbb "
                        "pásztorát az örök szövetség vére által feltámasztotta a halálból, "
                        "tegyen készségessé titeket minden jóra, hogy teljesítsétek "
                        "akaratát! Munkálja bennünk Jézus Krisztus által mindazt, ami "
                        "kedves előtte! Dicsőség neki mindörökké! Ámen."
                    ),
                    "ending": "Ez az Isten igéje.",
                    "cause": "I. évben",
                }
            ],
            {
                "short_title": "zsoltár",
                "ref": "Zsolt 22,1-3a.3b-4.5.6",
                "teaser": "Válasz: <b>Az Úr nékem pásztorom, * ínséget nem kell látnom.</b> (1. vers. - 9. tónus)",
                "text": (
                    "Válasz: <b>Az Úr nékem pásztorom, * ínséget nem kell látnom.</b> "
                    "(1. vers. - 9. tónus)<br>\n"
                    "Előénekes: Az Úr nékem pásztorom, * ínséget nem kell látnom.<br>\n"
                    "Zöldellő mezőkön terelget engem, * csendes vizeken vezet és lelkemet "
                    "felüdíti.<br>\n"
                    "Hívek: Az Úr nékem pásztorom, * ínséget nem kell látnom.<br>\n"
                    "E: Az igazság ösvényén vezet engem, * ahogyan ő megígérte.<br>\n"
                    "A halál sötét völgyében sem félek, mert ott vagy velem, * "
                    "biztonságot ad vessződ és pásztorbotod.<br>\n"
                    "H: Az Úr nékem pásztorom, * ínséget nem kell látnom.<br>\n"
                    "E: Számomra asztalt terítettél, * hogy üldözőimet szégyen érje.<br>\n"
                    "Fejemet megkented olajoddal, * serlegemet csordultig megtöltötted.<br>\n"
                    "H: Az Úr nékem pásztorom, * ínséget nem kell látnom.<br>\n"
                    "E: Jóságod és irgalmad nyomon követ, * életemnek minden napján.<br>\n"
                    "Otthonom lesz az Isten háza, * mindörökké szünet nélkül.<br>\n"
                    "H: Az Úr nékem pásztorom, * ínséget nem kell látnom."
                ),
            },
            {
                "short_title": "alleluja",
                "ref": ref,
                "text": clean_text,
                "tone": tone,
            },
            {
                "short_title": "evangélium",
                "ref": "Mk 6,30-34",
                "teaser": "Jézus megértő szeretettel fordul az emberekhez, mert olyanok,\nmint a pásztor nélküli juhok.",
                "title": "† EVANGÉLIUM Szent Márk könyvéből",
                "text": (
                    "Abban az időben az apostolok visszatértek Jézushoz, és beszámoltak "
                    "mindarról, amit tettek és tanítottak. Ő így szólt hozzájuk: „Gyertek "
                    "ti is, (menjünk) a pusztaságba egy magányos helyre, hogy pihenjetek "
                    "egy kicsit!” Mert olyan nagy jövés-menés volt körülöttük, hogy még "
                    "evésre sem maradt idejük.<br>\n"
                    "Bárkába szálltak tehát, és elmentek egy elhagyatott helyre, hogy "
                    "magukban legyenek. De sokan látták, amikor elmentek, és sokan "
                    "megtudták. Erre minden városból gyalog odasiettek, és megelőzték "
                    "őket.<br>\n"
                    "Amikor Jézus kiszállt és látta a nagy tömeget, megesett rajtuk a "
                    "szíve. Olyanok voltak, mint a pásztor nélküli juhok. Ezért tanítani "
                    "kezdte őket sok mindenre."
                ),
                "ending": "Ezek az evangélium igéi.",
            },
            {
                "short_title": "Hívek könyörgése",
                "title": None,
                "intro": "Bizalommal forduljunk Istenhez, aki Máriát, Krisztus anyját fölébe helyezte minden égi és földi teremtménynek!",
                "prayers": [
                    "Irgalmasság Atyja, köszönjük, hogy a Boldogságos Szűz Máriában égi édesanyát adtál nekünk; add, hogy mindig gyermeki szeretettel ragaszkodjunk hozzá!",
                    "Szűz Mária tanulékony lélekkel figyelt Jézus szavára; add, hogy példája szerint mi is szívünkbe fogadjuk szent Fiad igéit!",
                    "A kereszt alatt álló Máriát megerősítetted a fájdalmak elviselésére; az ő közbenjárására adj erőt nekünk is a kereszt hordozására!",
                    "Szent Fiad feltámadása által örömmel töltötted el Szűz Mária szívét; tölts el minket is a feltámadás reménységével!",
                    "Szűz Máriát testével-lelkével felvetted a mennyei dicsőségbe; földi életünk után add meg nekünk is az örök életet!",
                    "A Boldogságos Szűz Mária a mennyország királynője; az ő közbenjárására fogadd be elhunyt testvéreinket is az örök élet boldogságába!",
                ],
                "outro": "Add meg, kérünk, mindenható Istenünk, hogy mi, a te híveid, akik a Boldogságos Szűz Mária oltalmában bízunk, anyai közbenjárására minden rossztól megszabaduljunk itt a földön, és az örök élet örömére eljussunk a mennyben. Krisztus, a mi Urunk által.",
            },
        ],
    }

    with open(JSON_PATH, 'w', encoding='utf8') as f:
        f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
    print(f"{KEY} hozzáadva és elmentve.")


if __name__ == "__main__":
    main()
