"""Note names and pitch classes.

Western music divides the octave into twelve equal-tempered semitones.
Every note name maps to a *pitch class* -- an integer 0..11 where C = 0:

    C=0  C#/Db=1  D=2  D#/Eb=3  E=4  F=5  F#/Gb=6
    G=7  G#/Ab=8  A=9  A#/Bb=10  B=11

Enharmonic equivalents (E# = F, Cb = B, ...) share a pitch class, so they
are interchangeable for chord and scale identification.  Octave numbers
(``C4``) are accepted and ignored: chord/scale identity depends on pitch
classes, not on octaves.
"""

from __future__ import annotations

import re

# Natural (unmodified) pitch class of each letter name.
_NATURAL_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

#: Canonical sharp spellings, one per pitch class.
SHARP_NAMES = ["C", "C#", "D", "D#", "E", "F",
               "F#", "G", "G#", "A", "A#", "B"]
#: Canonical flat spellings, one per pitch class.
FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F",
              "Gb", "G", "Ab", "A", "Bb", "B"]

# Matches a note name: letter A-G, any run of sharps/flats, optional octave.
_NOTE_RE = re.compile(r"^([A-Ga-g])([#b]*)(\d*)$")


class NoteError(ValueError):
    """Raised when a string is not a valid note name."""


def parse_note(name: str) -> int:
    """Return the pitch class (0..11) of a note name.

    Accepts sharps (``#``), flats (``b``), double accidentals (``##``,
    ``bb``), mixed case, and an optional trailing octave number, which is
    ignored.  Examples: ``"C"`` -> 0, ``"F#"`` -> 6, ``"Bb"`` -> 10,
    ``"E#"`` -> 5 (E# is F), ``"Cb4"`` -> 11 (Cb is B).

    Raises :class:`NoteError` for anything that is not a note name.
    """
    if not isinstance(name, str):
        raise NoteError(f"note name must be a string, got {name!r}")
    match = _NOTE_RE.match(name.strip())
    if match is None:
        raise NoteError(
            f"invalid note name {name!r}: expected a letter A-G followed "
            "by optional sharps (#) or flats (b), e.g. 'C', 'F#', 'Bb'"
        )
    letter, accidentals, _octave = match.groups()
    pc = _NATURAL_PC[letter.upper()]
    for acc in accidentals:
        pc += 1 if acc == "#" else -1
    return pc % 12


def parse_notes(names) -> list[int]:
    """Parse an iterable of note names into a list of pitch classes.

    Duplicates are kept (callers deduplicate where it matters); the
    original order is preserved because the first note is treated as the
    bass note for inversion detection.
    """
    return [parse_note(n) for n in names]


def split_note_args(args) -> list[str]:
    """Split CLI note arguments, accepting space- and comma-separated input.

    ``["C", "E", "G"]`` and ``["C,E,G"]`` both become ``["C", "E", "G"]``.
    """
    notes: list[str] = []
    for arg in args:
        notes.extend(part.strip() for part in arg.split(",") if part.strip())
    return notes


def pc_to_name(pc: int, prefer_sharps: bool = True) -> str:
    """Return the canonical spelling of a pitch class.

    Defaults to sharps (``1`` -> ``"C#"``); with ``prefer_sharps=False``
    flats are used (``1`` -> ``"Db"``).
    """
    table = SHARP_NAMES if prefer_sharps else FLAT_NAMES
    return table[pc % 12]


def spell_like(pc: int, reference: str) -> str:
    """Spell a pitch class the way the user spelled it, if possible.

    If ``reference`` is a valid note name whose pitch class equals ``pc``,
    that spelling is returned verbatim (so an ``"Eb"`` chord stays ``"Eb"``
    instead of becoming ``"D#"``).  Otherwise the canonical sharp spelling
    is used.
    """
    try:
        if parse_note(reference) == pc % 12:
            return reference.strip()
    except NoteError:
        pass
    return pc_to_name(pc)


def interval_semitones(pc_from: int, pc_to: int) -> int:
    """Semitone distance from one pitch class to another, ascending (0..11)."""
    return (pc_to - pc_from) % 12


# Human-readable names for the twelve chromatic intervals, used in docs
# and in the ``--explain`` style output of the chord recogniser.
INTERVAL_NAMES = {
    0: "unison",
    1: "minor 2nd",
    2: "major 2nd",
    3: "minor 3rd",
    4: "major 3rd",
    5: "perfect 4th",
    6: "tritone",
    7: "perfect 5th",
    8: "minor 6th",
    9: "major 6th",
    10: "minor 7th",
    11: "major 7th",
}
