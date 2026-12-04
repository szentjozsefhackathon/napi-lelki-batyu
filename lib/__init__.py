"""
lib - Napi Lelki Batyú feldolgozási modulok.

Ez a csomag a napi lelki batyú generálásához szükséges
funkciókat logikus modulokra osztja fel:

- error_handler: Hibakezelés és naplózás
- file_handler: Fájl I/O operációk
- data_loader: Adatok betöltése különböző forrásokból
- part_processor: Olvasmányrészek feldolgozása
- data_transformer: Adatok transzformációja és feldolgozása
- reading_processor: Olvasmányok keresése és feldolgozása

Tipikus használat:

    from lib import data_loader, reading_processor

    breviar_data = data_loader.loadBreviarData(2024)
    readings = reading_processor.findReadings(celebration, katolikus_data, lelki_batyu)

Szándékosan NEM importálja itt előre az összes modult: pl. a
data_loader xmltodict-et igényel, ami csak a generate.py-hoz kell,
nem a validate_igenaptar.py-hoz - ha itt eagerly importálnánk,
"from lib import error_handler" is elhasalna hiányzó xmltodict miatt
olyan helyen (CI validáció), ahol az nincs is telepítve.
"""

__version__ = "1.0.0"
__author__ = "Napi Lelki Batyú Development Team"
