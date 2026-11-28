"""chord-finder: chord and scale identification toolkit.

Identify chords from note names, find the scales a set of notes fits,
and analyse chord progressions as Roman numerals -- all with real music
theory and only the Python standard library.
"""

from .chords import ChordMatch, identify_chord, parse_chord_symbol
from .notes import NoteError, parse_note, pc_to_name
from .progressions import analyse_progression, progression_numerals
from .scales import ScaleMatch, match_scales

__all__ = [
    "ChordMatch",
    "ScaleMatch",
    "NoteError",
    "analyse_progression",
    "identify_chord",
    "match_scales",
    "parse_chord_symbol",
    "parse_note",
    "pc_to_name",
    "progression_numerals",
]

__version__ = "1.0.0"
