"""Chord-progression analysis: Roman numerals in a key.

In a major key the diatonic triads are, by degree:

    I   ii  iii  IV  V   vi  vii-dim

and in a natural minor key:

    i   ii-dim  III  iv  v   VI  VII

Uppercase numerals are major (or augmented, marked ``+``), lowercase are
minor (or diminished, marked ``deg``).  A 7th chord adds ``7`` to the
numeral (``V7``, ``ii7``).  A chord whose root is not diatonic to the key
is shown with its chromatic alteration (``bVI``, ``#iv-dim``) and flagged
as non-diatonic -- in practice these are usually borrowed chords or
secondary dominants.
"""

from __future__ import annotations

from dataclasses import dataclass

from .chords import parse_chord_symbol
from .notes import parse_note

#: Degree -> (numeral, expected quality) for the major scale.
_MAJOR_DEGREES: dict[int, tuple[str, str]] = {
    0: ("I", "maj"),
    2: ("II", "min"),
    4: ("III", "min"),
    5: ("IV", "maj"),
    7: ("V", "maj"),
    9: ("VI", "min"),
    11: ("VII", "dim"),
}

#: Degree -> (numeral, expected quality) for the natural minor scale.
_MINOR_DEGREES: dict[int, tuple[str, str]] = {
    0: ("I", "min"),
    2: ("II", "dim"),
    3: ("III", "maj"),
    5: ("IV", "min"),
    7: ("V", "min"),
    8: ("VI", "maj"),
    10: ("VII", "maj"),
}

#: Qualities that count as "seventh chords" for the ``7`` suffix.
_SEVENTH_QUALITIES = {"maj7", "min7", "dom7", "dim7", "halfdim7",
                      "aug7", "7sus4"}


@dataclass(frozen=True)
class ProgressionChord:
    """One chord of a progression, analysed in its key."""

    symbol: str
    numeral: str
    degree: int
    diatonic: bool
    quality: str


def _numeral_for(root_interval: int, quality: str,
                 degrees: dict[int, tuple[str, str]]) -> tuple[str, bool]:
    """Roman numeral for a chord root at ``root_interval`` above the tonic."""
    prefix = ""
    if root_interval in degrees:
        base, _expected = degrees[root_interval]
        diatonic = True
    else:
        # Non-diatonic root: name it from the nearest diatonic degree.
        # Convention: flattened degrees take "b" of the degree above
        # (bII, bIII, bVI, bVII); the tritone takes "#" of the degree below
        # (#IV, the Lydian raised 4th).
        below = max(d for d in degrees if d < root_interval)
        above = min(d for d in degrees if d > root_interval)
        if root_interval == 6:
            prefix, base = "#", degrees[below][0]
        else:
            prefix, base = "b", degrees[above][0]
        diatonic = False
    # Case first (the accidental prefix stays as-is): minor and diminished
    # numerals are lowercase, major and augmented uppercase.
    if quality in ("min", "min7", "min6", "min9", "madd9",
                   "dim", "dim7", "halfdim7"):
        numeral = prefix + base.lower()
    else:
        numeral = prefix + base.upper()
    if quality in ("dim", "dim7"):
        numeral += "°"
    elif quality == "aug":
        numeral += "+"
    elif quality == "halfdim7":
        numeral += "ø"
    if quality in _SEVENTH_QUALITIES:
        numeral += "7"
    return numeral, diatonic


def analyse_progression(chord_symbols: list[str], key: str,
                        minor: bool = False) -> list[ProgressionChord]:
    """Analyse chord symbols as Roman numerals in ``key``.

    ``chord_symbols`` are symbols like ``"C"``, ``"Am"``, ``"G7"``.
    ``key`` is a tonic note name (``"C"``, ``"F#"``); pass ``minor=True``
    for a natural minor key.
    """
    tonic_pc = parse_note(key)
    degrees = _MINOR_DEGREES if minor else _MAJOR_DEGREES
    results: list[ProgressionChord] = []
    for symbol in chord_symbols:
        parsed = parse_chord_symbol(symbol)
        root_interval = (parsed.root_pc - tonic_pc) % 12
        numeral, diatonic = _numeral_for(root_interval, parsed.quality,
                                         degrees)
        results.append(ProgressionChord(
            symbol=parsed.symbol, numeral=numeral,
            degree=root_interval, diatonic=diatonic,
            quality=parsed.quality))
    return results


def progression_numerals(chord_symbols: list[str], key: str,
                         minor: bool = False) -> list[str]:
    """Just the Roman numerals of a progression, e.g. ``["I", "V", "vi"]``."""
    return [c.numeral for c in analyse_progression(chord_symbols, key, minor)]


def describe_progression(chord_symbols: list[str], key: str,
                         minor: bool = False) -> str:
    """One-line summary, e.g. ``"I - V - vi - IV in C major"``."""
    numerals = progression_numerals(chord_symbols, key, minor)
    mode = "minor" if minor else "major"
    return " - ".join(numerals) + f" in {key.strip()} {mode}"
