"""
error_handler - Hibakezelés és hibanapló.

Ez a modul az alkalmazás hibáinak kezelésére és naplózására
szolgál. Minden hiba egy központi hibanapló fájlba kerül,
időbélyeggel ellátva.

A `set_context()`-tel beállított "jelenlegi kontextus" (jellemzően a
feldolgozott dátum) automatikusan bekerül minden ezután kiírt hibaüzenet
elé - így a hívóknak (reading_processor, data_transformer, stb.) nem
kell maguknak átadniuk a dátumot minden error() hívásnál.

Minden error()-ral kiírt üzenet emlékezetben is gyűlik
(get_collected_errors()), hogy a generate.py a futás végén csoportosított
összefoglalót tudjon adni, anélkül hogy újra be kellene olvasnia a
fájlt.

Tipikus használat:

    from lib import error_handler
    from lib.error_handler import error, exit_with_error

    error_handler.reset_error_log()  # futás elején
    error_handler.set_context("2024-03-02")
    error("Valami nem stimmel az olvasmánnyal")
    exit_with_error("Kritikus hiba - a program nem folytatható")
"""

import datetime
import sys
from typing import List, Optional, Tuple

_current_context: Optional[str] = None
_collected_errors: List[Tuple[str, str]] = []

# Ekkora szélességre paddeljük ki a felülírt (\r-es) progress-sorokat,
# hogy egy hiba kiírása előtt teljesen eltüntethessük a maradékukat.
_OVERWRITE_LINE_WIDTH = 120


def set_context(context: Optional[str]) -> None:
    """
    A "jelenlegi kontextus" (jellemzően a feldolgozott dátum) beállítása.

    Minden ezután hívott error() ezzel a kontextussal prefixeli az
    üzenetet, hogy a hiba scrollbackben is lássa, melyik naphoz tartozik.

    Args:
        context (Optional[str]): a kontextus szövege (pl. "2024-03-02"),
            vagy None, ha nincs aktuális kontextus
    """
    global _current_context
    _current_context = context


def get_collected_errors() -> List[Tuple[str, str]]:
    """
    Az aktuális futás alatt eddig összegyűlt hibák listája.

    Returns:
        List[Tuple[str, str]]: (kontextus, hibaüzenet) páros minden
        error()-ral kiírt üzenetre; a kontextus "" ha nem volt beállítva
    """
    return list(_collected_errors)


def reset_error_log(error_file: str = 'readings/errors.txt') -> None:
    """
    A hibanapló fájl és az emlékezetben gyűjtött hibalista kiürítése.

    Ezt a generate.py minden futás elején meghívja, hogy a
    readings/errors.txt mindig csak a LEGUTÓBBI futás problémáit
    tartalmazza, ne évekre visszamenőleg halmozódjon.

    Args:
        error_file (str): A hibanapló fájl elérési útja.
    """
    global _collected_errors
    _collected_errors = []

    try:
        with open(error_file, 'w', encoding='utf8') as f:
            pass
    except IOError as e:
        print(f"[HIBAKEZELÉS] Nem sikerült a hibanapló kiürítése: {e}")


def error(text: str, error_file: str = 'readings/errors.txt') -> None:
    """
    Hibaüzenet nyomtatása a konsolra és naplózása fájlba.

    Ez a függvény egy hibaüzenetet mind a konzolra ír ki,
    mind pedig egy hibanapló fájlba menti. Minden üzenet
    időbélyeggel lesz ellátva.

    A kiírás előtt a konzolon lecseréli az esetleg ott lévő, \\r-rel
    felülírt progress-sor maradékát, hogy a hiba sosem keveredjen azzal.
    Ha van beállított kontextus (set_context), az bekerül az üzenet elé.

    Args:
        text (str): A hibaüzenet szövege
        error_file (str): A hibanapló fájl elérési útja.
                         Alapértelmezés: 'readings/errors.txt'

    Returns:
        None

    Raises:
        IOError: Ha a fájlba nem lehet írni

    Examples:
        >>> error("Hiányzó olvasmánykód: ABC123")
        # Konzolon: "Hiányzó olvasmánykód: ABC123"
        # Fájlban: "[2024-03-02 21:00:00.123456] Hiányzó olvasmánykód: ABC123"
    """
    # Formázott üzenet időbélyeggel és (ha van) kontextussal
    timestamp = datetime.datetime.now()
    context_prefix = f"{_current_context}: " if _current_context else ""
    formatted_message = f"{context_prefix}{text}"

    _collected_errors.append((_current_context or '', text))

    # A konzolon lévő, \r-rel felülírt progress-sor maradékának törlése,
    # mielőtt a hibát kiírnánk - így a kettő sosem keveredik
    print('\r' + ' ' * _OVERWRITE_LINE_WIDTH + '\r', end='')

    # Nyomtatás a konsolra
    print(formatted_message)

    # Naplózás a fájlba
    try:
        with open(error_file, 'a', encoding='utf8') as f:
            f.write(f"{timestamp} -- {formatted_message}\n")
    except IOError as e:
        # Ha nem lehet írni, még a konzolra kiírjuk az eredetit
        print(f"[HIBAKEZELÉS] Nem sikerült a hibanapló írása: {e}")


def exit_with_error(text: str, error_file: str = 'readings/errors.txt', exit_code: int = 1) -> None:
    """
    Kritikus hibaüzenet kiírása és a program leállítása.

    Ez a függvény egy kritikus hibaüzenetet mind a konzolra ír ki,
    mind pedig egy hibanapló fájlba menti, majd a programot
    exit_code-dal leállítja.

    Args:
        text (str): A hibaüzenet szövege
        error_file (str): A hibanapló fájl elérési útja.
                         Alapértelmezés: 'readings/errors.txt'
        exit_code (int): A kilépési kód. Alapértelmezés: 1 (hiba)

    Returns:
        None (a függvény nem tér vissza, a program leáll)

    Examples:
        >>> exit_with_error("Hibás JSON fájl - a program nem folytatható")
        # Kiírja a hibát és sys.exit(1)-gyel leállít
    """
    # Hibakezelés az error() függvénnyel
    error(f"KRITIKUS HIBA: {text}", error_file)

    # Program leállítása hibajelzéssel
    sys.exit(exit_code)
