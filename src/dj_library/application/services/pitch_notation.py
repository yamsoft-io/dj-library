"""Musical pitch / Camelot notation helpers."""

import re

_PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_CAMELOT_MINOR = ["8A", "3A", "10A", "5A", "12A", "7A", "2A", "9A", "4A", "11A", "6A", "1A"]
_CAMELOT_MAJOR = ["8B", "3B", "10B", "5B", "12B", "7B", "2B", "9B", "4B", "11B", "6B", "1B"]
_CAMELOT_PATTERN = re.compile(r"^(\d{1,2})([AB])$", re.IGNORECASE)

# Hue degrees per Camelot number (1–12), aligned with common DJ wheel color families.
CAMELOT_NUMBER_HUES: dict[int, int] = {
    1: 0,
    2: 30,
    3: 60,
    4: 90,
    5: 120,
    6: 150,
    7: 180,
    8: 210,
    9: 240,
    10: 270,
    11: 300,
    12: 330,
}


def all_camelot_keys() -> list[str]:
    keys: list[str] = []
    for number in range(1, 13):
        keys.append(f"{number}A")
        keys.append(f"{number}B")
    return keys


def spotify_pitch_to_camelot(key: int | None, mode: int | None) -> str | None:
    if key is None or mode is None or key < 0 or key > 11:
        return None
    if mode == 0:
        return _CAMELOT_MINOR[key]
    if mode == 1:
        return _CAMELOT_MAJOR[key]
    return None


def spotify_pitch_to_name(key: int | None, mode: int | None) -> str | None:
    if key is None or key < 0 or key > 11:
        return None
    pitch = _PITCH_NAMES[key]
    if mode == 0:
        return f"{pitch} minor"
    if mode == 1:
        return f"{pitch} major"
    return pitch


def pitch_name_to_index(name: str | None) -> int | None:
    if not name:
        return None
    normalized = name.strip()
    if normalized in _PITCH_NAMES:
        return _PITCH_NAMES.index(normalized)
    return None


def parse_camelot(code: str | None) -> tuple[int, str] | None:
    if not code:
        return None
    match = _CAMELOT_PATTERN.match(code.strip().upper())
    if not match:
        return None
    number = int(match.group(1))
    if number < 1 or number > 12:
        return None
    return number, match.group(2)


def compatible_camelot_codes(code: str | None) -> set[str]:
    parsed = parse_camelot(code)
    if not parsed:
        return set()
    number, letter = parsed
    other_letter = "A" if letter == "B" else "B"
    prev_number = 12 if number == 1 else number - 1
    next_number = 1 if number == 12 else number + 1
    return {
        f"{number}{letter}",
        f"{number}{other_letter}",
        f"{prev_number}{letter}",
        f"{next_number}{letter}",
    }


def camelot_compatible(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    return b.upper() in compatible_camelot_codes(a)


def bpm_compatible(a: float | None, b: float | None, tolerance_percent: float = 6.0) -> bool:
    if a is None or b is None or a <= 0 or b <= 0:
        return False
    delta = abs(a - b) / a * 100
    return delta <= tolerance_percent


def bpm_relationship(
    a: float | None,
    b: float | None,
    *,
    tolerance_percent: float = 6.0,
    close_bpm_delta: float = 10.0,
    ratio_tolerance_percent: float = 8.0,
) -> str | None:
    if a is None or b is None or a <= 0 or b <= 0:
        return None
    if bpm_compatible(a, b, tolerance_percent):
        return "same"
    if abs(a - b) <= close_bpm_delta:
        return "close"
    ratio = b / a
    if abs(ratio - 2.0) / 2.0 * 100 <= ratio_tolerance_percent:
        return "double_time"
    if abs(ratio - 0.5) / 0.5 * 100 <= ratio_tolerance_percent:
        return "half_time"
    return "large_jump"
