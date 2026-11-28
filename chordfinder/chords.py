"""Chord recognition from a set of pitch classes.

A chord is identified by the *set* of intervals above its root.  Each
known chord quality is a template: the semitone offsets of its notes from
the root, for example a major triad is ``{0, 4, 7}`` (root, major 3rd,
perfect 5th) and a dominant 7th is ``{0, 4, 7, 10}``.

Recognition tries every pitch class in the input as a candidate root and
scores the match:

* an **exact** match (the input intervals equal a template) wins, with
  more specific (larger) templates ranked first -- so ``{C, E, G, B}``
  is ``Cmaj7``, not just ``C``;
* otherwise the best **partial** match is reported, listing the missing
  and extra notes, so e.g. ``{C, E}`` is reported as an incomplete C major.

The first note supplied is treated as the **bass note**, which decides
the inversion: root position, 1st inversion (3rd in the bass), 2nd
inversion (5th in the bass), or 3rd inversion (7th in the bass).
"""

from __future__ import annotations

from dataclasses import dataclass

from .notes import NoteError, interval_semitones, parse_note, pc_to_name

# Chord templates: quality key -> (interval set from the root, symbol suffix,
# human-readable quality name).  Intervals are semitones above the root;
# 9ths/11ths are written as compound intervals (14 = 2 + 12) so that
# inversions and interval names stay unambiguous.
CHORD_TEMPLATES: dict[str, tuple[frozenset[int], str, str]] = {
    # Triads
    "maj": (frozenset({0, 4, 7}), "", "major triad"),
    "min": (frozenset({0, 3, 7}), "m", "minor triad"),
    "dim": (frozenset({0, 3, 6}), "dim", "diminished triad"),
    "aug": (frozenset({0, 4, 8}), "aug", "augmented triad"),
    "sus2": (frozenset({0, 2, 7}), "sus2", "suspended 2nd triad"),
    "sus4": (frozenset({0, 5, 7}), "sus4", "suspended 4th triad"),
    "5": (frozenset({0, 7}), "5", "power chord"),
    # Seventh chords
    "maj7": (frozenset({0, 4, 7, 11}), "maj7", "major 7th"),
    "min7": (frozenset({0, 3, 7, 10}), "m7", "minor 7th"),
    "dom7": (frozenset({0, 4, 7, 10}), "7", "dominant 7th"),
    "dim7": (frozenset({0, 3, 6, 9}), "dim7", "diminished 7th"),
    "halfdim7": (frozenset({0, 3, 6, 10}), "m7b5", "half-diminished 7th"),
    "aug7": (frozenset({0, 4, 8, 10}), "aug7", "augmented 7th"),
    "7sus4": (frozenset({0, 5, 7, 10}), "7sus4", "dominant 7th sus4"),
    # Sixth / added-note chords
    "maj6": (frozenset({0, 4, 7, 9}), "6", "major 6th"),
    "min6": (frozenset({0, 3, 7, 9}), "m6", "minor 6th"),
    "add9": (frozenset({0, 2, 4, 7}), "add9", "added 9th"),
    "madd9": (frozenset({0, 2, 3, 7}), "m(add9)", "minor added 9th"),
    "6/9": (frozenset({0, 2, 4, 7, 9}), "6/9", "six-nine"),
    # Ninth chords (root + 3rd + 5th + 7th + 9th)
    "maj9": (frozenset({0, 2, 4, 7, 11}), "maj9", "major 9th"),
    "dom9": (frozenset({0, 2, 4, 7, 10}), "9", "dominant 9th"),
    "min9": (frozenset({0, 2, 3, 7, 10}), "m9", "minor 9th"),
}

#: Inversion labels by the index of the bass interval in the template.
INVERSION_NAMES = ("root position", "first inversion",
                   "second inversion", "third inversion", "fourth inversion")


@dataclass(frozen=True)
class ChordMatch:
    """One candidate reading of a set of notes as a chord."""

    root_pc: int
    quality: str
    symbol: str
    bass_pc: int
    inversion: str
    notes: tuple[int, ...]
    missing: tuple[int, ...] = ()
    extra: tuple[int, ...] = ()
    exact: bool = True

    def __str__(self) -> str:
        text = self.symbol
        if self.inversion != "root position":
            text += f" ({self.inversion}, {pc_to_name(self.bass_pc)} in bass)"
        if not self.exact:
            if self.missing:
                missing = ", ".join(pc_to_name(p) for p in self.missing)
                text += f" [missing {missing}]"
            if self.extra:
                extra = ", ".join(pc_to_name(p) for p in self.extra)
                text += f" [extra {extra}]"
        return text


def _best_spelling_for_root(root_pc: int, input_names: list[str]) -> str:
    """Spell the root the way the user spelled it, if they did."""
    for name in input_names:
        try:
            if parse_note(name) == root_pc:
                return name.strip()
        except NoteError:
            continue
    return pc_to_name(root_pc)


def identify_chord(note_names: list[str]) -> list[ChordMatch]:
    """Identify a chord from note names.

    Returns a list of :class:`ChordMatch`, best first.  The list is empty
    only when fewer than two distinct pitch classes are given (a single
    note is not a chord).  Exact matches come first, ordered by template
    size (most notes wins); partial matches follow, ordered by how many
    template notes they cover.
    """
    if len(note_names) < 2:
        return []
    pcs = [parse_note(n) for n in note_names]
    bass_pc = pcs[0]
    unique_pcs = sorted(set(pcs))

    exact: list[tuple[int, ChordMatch]] = []
    partial: list[tuple[int, int, ChordMatch]] = []

    for root_pc in unique_pcs:
        intervals = frozenset(
            interval_semitones(root_pc, pc) for pc in unique_pcs)
        root_name = _best_spelling_for_root(root_pc, note_names)
        for quality, (template, suffix, quality_name) in CHORD_TEMPLATES.items():
            if intervals == template:
                symbol = root_name + suffix
                inversion = _inversion_label(template, bass_pc, root_pc)
                exact.append((len(template), ChordMatch(
                    root_pc=root_pc, quality=quality, symbol=symbol,
                    bass_pc=bass_pc, inversion=inversion,
                    notes=tuple(unique_pcs))))
            else:
                # Partial match: at least the root and one chord tone present,
                # and every template note the input does have must be a
                # chord tone (no wrong notes counted as a match).
                overlap = intervals & template
                if len(overlap) >= 2 and intervals <= template:
                    missing = tuple(sorted(template - intervals))
                    symbol = root_name + suffix
                    inversion = _inversion_label(template, bass_pc, root_pc)
                    partial.append((len(overlap), len(template), ChordMatch(
                        root_pc=root_pc, quality=quality, symbol=symbol,
                        bass_pc=bass_pc, inversion=inversion,
                        notes=tuple(unique_pcs), missing=missing,
                        exact=False)))

    # Most specific exact match first; among partials, most overlap, then
    # fewest missing notes.
    exact.sort(key=lambda item: -item[0])
    partial.sort(key=lambda item: (-item[0], item[1]))
    return [m for _, m in exact] + [m for _, _, m in partial]


def _inversion_label(template: frozenset[int], bass_pc: int, root_pc: int) -> str:
    """Inversion of a chord from its bass note.

    The bass interval's position in the sorted template decides the
    inversion: the root in the bass is root position, the 3rd is first
    inversion, the 5th second, the 7th third.
    """
    bass_interval = interval_semitones(root_pc, bass_pc)
    ordered = sorted(template)
    # 9ths/11ths (intervals >= 12) sit above the octave; map them back to
    # their simple equivalents for inversion purposes.
    simple = sorted({iv % 12 for iv in ordered})
    if bass_interval in simple:
        return INVERSION_NAMES[simple.index(bass_interval)]
    return "root position"


@dataclass
class ParsedChordSymbol:
    """A chord symbol such as ``Am7`` or ``F#dim`` parsed into parts."""

    root_pc: int
    root_name: str
    quality: str
    symbol: str


# Suffixes recognised in chord symbols, longest first so that e.g. "maj7"
# is matched before "7" and "m7b5" before "m7".
_SYMBOL_SUFFIXES: list[tuple[str, str]] = sorted(
    ((suffix, quality) for quality, (_, suffix, _) in CHORD_TEMPLATES.items()
     if suffix),
    key=lambda pair: -len(pair[0]),
)


def parse_chord_symbol(symbol: str) -> ParsedChordSymbol:
    """Parse a chord symbol (``C``, ``Am``, ``G7``, ``Bdim``, ``F#m7b5``).

    The root is a letter plus optional sharps/flats; the remainder is the
    quality suffix.  ``"m"`` alone means minor, an empty suffix means major.
    Raises :class:`NoteError` for an unparseable symbol.
    """
    text = symbol.strip()
    if not text or text[0].upper() not in "ABCDEFG":
        raise NoteError(f"invalid chord symbol {symbol!r}")
    i = 1
    while i < len(text) and text[i] in "#b":
        i += 1
    root_name = text[:i]
    suffix = text[i:]
    root_pc = parse_note(root_name)
    for candidate_suffix, quality in _SYMBOL_SUFFIXES:
        if suffix == candidate_suffix:
            return ParsedChordSymbol(root_pc, root_name, quality,
                                     root_name + candidate_suffix)
    if suffix == "":
        return ParsedChordSymbol(root_pc, root_name, "maj", root_name)
    if suffix == "m":
        return ParsedChordSymbol(root_pc, root_name, "min", root_name + "m")
    raise NoteError(
        f"unknown chord quality in symbol {symbol!r} "
        f"(suffix {suffix!r} not recognised)"
    )


def chord_notes(symbol: str) -> list[int]:
    """Pitch classes of a chord symbol, root first, in ascending intervals."""
    parsed = parse_chord_symbol(symbol)
    template, _, _ = CHORD_TEMPLATES[parsed.quality]
    return sorted({(parsed.root_pc + iv) % 12 for iv in template},
                  key=lambda pc: (pc - parsed.root_pc) % 12)
