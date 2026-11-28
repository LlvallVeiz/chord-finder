"""Scale matching: which scales contain a given set of notes?

A scale is a set of pitch classes (semitone offsets from its tonic).
The seven diatonic modes, the pentatonic scales and the blues scale are
the standard Western sets:

* major (Ionian): whole-whole-half-whole-whole-whole-half
  -> ``[0, 2, 4, 5, 7, 9, 11]``
* natural minor (Aeolian): ``[0, 2, 3, 5, 7, 8, 10]``
* the other modes are rotations of the major scale (Dorian starts on the
  2nd degree, Phrygian on the 3rd, Lydian on the 4th, Mixolydian on the
  5th, Locrian on the 7th);
* harmonic minor raises the 7th degree (``[0, 2, 3, 5, 7, 8, 11]``);
  melodic minor raises the 6th and 7th (``[0, 2, 3, 5, 7, 9, 11]``);
* major pentatonic ``[0, 2, 4, 7, 9]`` and minor pentatonic
  ``[0, 3, 5, 7, 10]`` drop the two most dissonant degrees;
* blues adds the flattened 5th ("blue note") to the minor pentatonic:
  ``[0, 3, 5, 6, 7, 10]``.

A set of notes "fits" a scale when every note is in the scale.  Matches
are ranked by coverage -- what fraction of the scale's notes the input
actually uses -- so a full C major scale ranks above a scale that merely
contains the same notes plus extras.
"""

from __future__ import annotations

from dataclasses import dataclass

from .notes import parse_note, pc_to_name

#: Scale type -> (semitone offsets from the tonic, description).
SCALE_TYPES: dict[str, tuple[list[int], str]] = {
    "major": ([0, 2, 4, 5, 7, 9, 11],
              "Ionian mode; whole-whole-half-whole-whole-whole-half"),
    "natural minor": ([0, 2, 3, 5, 7, 8, 10],
                      "Aeolian mode; the relative minor of the major scale"),
    "harmonic minor": ([0, 2, 3, 5, 7, 8, 11],
                       "natural minor with a raised 7th degree"),
    "melodic minor": ([0, 2, 3, 5, 7, 9, 11],
                      "natural minor with raised 6th and 7th degrees"),
    "dorian": ([0, 2, 3, 5, 7, 9, 10],
               "2nd mode of the major scale; minor with a raised 6th"),
    "phrygian": ([0, 1, 3, 5, 7, 8, 10],
                 "3rd mode of the major scale; minor with a flat 2nd"),
    "lydian": ([0, 2, 4, 6, 7, 9, 11],
               "4th mode of the major scale; major with a raised 4th"),
    "mixolydian": ([0, 2, 4, 5, 7, 9, 10],
                   "5th mode of the major scale; major with a flat 7th"),
    "locrian": ([0, 1, 3, 5, 6, 8, 10],
                "7th mode of the major scale; diminished tonic"),
    "major pentatonic": ([0, 2, 4, 7, 9],
                         "five-note major scale; no 4th or 7th degree"),
    "minor pentatonic": ([0, 3, 5, 7, 10],
                         "five-note minor scale; no 2nd or 6th degree"),
    "blues": ([0, 3, 5, 6, 7, 10],
              "minor pentatonic plus the flattened 5th (blue note)"),
}


@dataclass(frozen=True)
class ScaleMatch:
    """One scale that contains the input notes."""

    tonic_pc: int
    tonic_name: str
    scale_name: str
    description: str
    coverage: float  # fraction of the scale's notes present in the input
    present: tuple[int, ...]
    missing: tuple[int, ...]

    @property
    def exact(self) -> bool:
        """True when the input notes are exactly the scale's notes."""
        return not self.missing

    def __str__(self) -> str:
        label = f"{self.tonic_name} {self.scale_name}"
        if self.exact:
            return f"{label} (exact match)"
        missing = ", ".join(pc_to_name(p) for p in self.missing)
        return f"{label} (covers {self.coverage:.0%}; missing {missing})"


def scale_pitch_classes(tonic_pc: int, scale_name: str) -> frozenset[int]:
    """Pitch-class set of a scale rooted at ``tonic_pc``."""
    intervals, _ = SCALE_TYPES[scale_name]
    return frozenset((tonic_pc + iv) % 12 for iv in intervals)


def match_scales(note_names: list[str]) -> list[ScaleMatch]:
    """Find every scale (of every tonic) containing all the input notes.

    Results are ranked by coverage (highest first), then by fewest
    missing notes, then alphabetically -- so the most specific scale wins.
    Returns an empty list when the input has no notes.
    """
    if not note_names:
        return []
    input_pcs = frozenset(parse_note(n) for n in note_names)
    results: list[ScaleMatch] = []
    for tonic_pc in range(12):
        for scale_name, (intervals, description) in SCALE_TYPES.items():
            scale_pcs = frozenset((tonic_pc + iv) % 12 for iv in intervals)
            if not input_pcs <= scale_pcs:
                continue
            present = tuple(sorted(input_pcs))
            missing = tuple(sorted(scale_pcs - input_pcs))
            results.append(ScaleMatch(
                tonic_pc=tonic_pc,
                tonic_name=pc_to_name(tonic_pc),
                scale_name=scale_name,
                description=description,
                coverage=len(input_pcs) / len(scale_pcs),
                present=present,
                missing=missing,
            ))
    results.sort(key=lambda m: (-m.coverage, len(m.missing),
                                m.tonic_name, m.scale_name))
    return results


def notes_of_scale(tonic: str, scale_name: str) -> list[str]:
    """Note names of a scale, e.g. ``notes_of_scale("C", "major")``."""
    key = scale_name.strip().lower()
    if key not in SCALE_TYPES:
        raise ValueError(
            f"unknown scale {scale_name!r}; known scales: "
            + ", ".join(sorted(SCALE_TYPES)))
    tonic_pc = parse_note(tonic)
    intervals, _ = SCALE_TYPES[key]
    prefer_sharps = tonic not in ("F", "Bb", "Eb", "Ab", "Db", "Gb")
    return [pc_to_name((tonic_pc + iv) % 12, prefer_sharps)
            for iv in intervals]
