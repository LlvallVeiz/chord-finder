"""Tests for chord-finder.

Run with:  python -m unittest discover -s tests -v
"""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chordfinder import (  # noqa: E402
    analyse_progression,
    identify_chord,
    match_scales,
    parse_chord_symbol,
    parse_note,
)
from chordfinder.chords import NoteError, chord_notes  # noqa: E402
from chordfinder.cli import main  # noqa: E402
from chordfinder.scales import notes_of_scale  # noqa: E402


class TestNoteParsing(unittest.TestCase):
    def test_natural_notes(self):
        self.assertEqual(parse_note("C"), 0)
        self.assertEqual(parse_note("E"), 4)
        self.assertEqual(parse_note("B"), 11)

    def test_sharps_and_flats(self):
        self.assertEqual(parse_note("F#"), 6)
        self.assertEqual(parse_note("Bb"), 10)
        self.assertEqual(parse_note("A#"), parse_note("Bb"))

    def test_enharmonic_equivalents(self):
        # E# is F, Cb is B, Fb is E, B# is C.
        self.assertEqual(parse_note("E#"), 5)
        self.assertEqual(parse_note("Cb"), 11)
        self.assertEqual(parse_note("Fb"), 4)
        self.assertEqual(parse_note("B#"), 0)

    def test_octave_numbers_ignored(self):
        self.assertEqual(parse_note("C4"), 0)
        self.assertEqual(parse_note("g#3"), 8)

    def test_invalid_names_raise(self):
        for bad in ("H", "R", "C##x", "", "C#m", "7"):
            with self.subTest(bad=bad):
                with self.assertRaises(NoteError):
                    parse_note(bad)


class TestChordRecognition(unittest.TestCase):
    def test_c_major_triad_root_position(self):
        matches = identify_chord(["C", "E", "G"])
        self.assertTrue(matches)
        best = matches[0]
        self.assertEqual(best.symbol, "C")
        self.assertEqual(best.quality, "maj")
        self.assertEqual(best.inversion, "root position")
        self.assertTrue(best.exact)

    def test_c_major_triad_any_order(self):
        # The same pitch classes in any order are still C major; the
        # first note listed is the bass, which decides the inversion.
        for notes, inversion in (
            (["C", "E", "G"], "root position"),
            (["E", "G", "C"], "first inversion"),
            (["G", "C", "E"], "second inversion"),
            (["G", "E", "C"], "second inversion"),
        ):
            with self.subTest(notes=notes):
                best = identify_chord(notes)[0]
                self.assertEqual(best.symbol, "C")
                self.assertEqual(best.inversion, inversion)

    def test_minor_triad(self):
        best = identify_chord(["A", "C", "E"])[0]
        self.assertEqual(best.symbol, "Am")
        self.assertEqual(best.quality, "min")

    def test_diminished_triad(self):
        best = identify_chord(["B", "D", "F"])[0]
        self.assertEqual(best.symbol, "Bdim")
        self.assertEqual(best.quality, "dim")

    def test_augmented_triad(self):
        best = identify_chord(["C", "E", "G#"])[0]
        self.assertEqual(best.symbol, "Caug")

    def test_dominant_seventh(self):
        # G7 = G B D F (root, major 3rd, perfect 5th, minor 7th).
        best = identify_chord(["G", "B", "D", "F"])[0]
        self.assertEqual(best.symbol, "G7")
        self.assertEqual(best.quality, "dom7")
        self.assertTrue(best.exact)

    def test_major_seventh_preferred_over_triad(self):
        # {C, E, G, B} is Cmaj7, not just C -- the more specific
        # (four-note) template wins.
        best = identify_chord(["C", "E", "G", "B"])[0]
        self.assertEqual(best.symbol, "Cmaj7")

    def test_minor_seventh(self):
        best = identify_chord(["D", "F", "A", "C"])[0]
        self.assertEqual(best.symbol, "Dm7")

    def test_flat_key_spelling_kept(self):
        # The user spelled the root Eb, so the answer stays Eb, not D#.
        best = identify_chord(["Eb", "G", "Bb"])[0]
        self.assertEqual(best.symbol, "Eb")

    def test_suspended_chord(self):
        # D G A is ambiguous: Dsus4 (D-G-A) and Gsus2 (G-A-D) are both
        # valid readings of the same pitch classes; either is correct.
        matches = identify_chord(["D", "G", "A"])
        symbols = [m.symbol for m in matches]
        self.assertIn("Dsus4", symbols)
        self.assertIn("Gsus2", symbols)
        self.assertEqual(matches[0].quality, "sus4")

    def test_incomplete_chord_reported_as_partial(self):
        # Two notes of a triad: still recognised, with the missing note.
        matches = identify_chord(["C", "E"])
        best = next(m for m in matches if m.symbol == "C")
        self.assertFalse(best.exact)
        self.assertEqual(best.missing, (7,))  # G is missing

    def test_single_note_is_not_a_chord(self):
        self.assertEqual(identify_chord(["C"]), [])

    def test_chord_symbol_parsing(self):
        parsed = parse_chord_symbol("F#m7b5")
        self.assertEqual(parsed.root_pc, 6)
        self.assertEqual(parsed.quality, "halfdim7")
        self.assertEqual(parse_chord_symbol("C").quality, "maj")
        self.assertEqual(parse_chord_symbol("Am").quality, "min")
        self.assertEqual(parse_chord_symbol("G7").quality, "dom7")
        with self.assertRaises(NoteError):
            parse_chord_symbol("Cxyz")

    def test_chord_notes(self):
        self.assertEqual(chord_notes("C"), [0, 4, 7])
        self.assertEqual(chord_notes("Am"), [9, 0, 4])


class TestScaleMatching(unittest.TestCase):
    def test_c_major_scale_detected(self):
        matches = match_scales(["C", "D", "E", "F", "G", "A", "B"])
        exact = [m for m in matches if m.exact]
        self.assertIn("C major", [str(m).split(" (")[0] for m in exact])
        # All seven modes of C major are exact fits for the same notes.
        self.assertEqual(len(exact), 7)

    def test_minor_pentatonic_detected(self):
        matches = match_scales(["A", "C", "D", "E", "G"])
        self.assertTrue(matches)
        self.assertEqual(matches[0].tonic_name, "A")
        self.assertEqual(matches[0].scale_name, "minor pentatonic")
        self.assertTrue(matches[0].exact)

    def test_blues_scale_detected(self):
        matches = match_scales(["A", "C", "D", "Eb", "E", "G"])
        names = [f"{m.tonic_name} {m.scale_name}" for m in matches if m.exact]
        self.assertIn("A blues", names)

    def test_subset_ranks_most_specific_first(self):
        # C D E G A fits the 5-note pentatonics exactly and the 7-note
        # major scale only partially, so a pentatonic must rank first.
        matches = match_scales(["C", "D", "E", "G", "A"])
        self.assertEqual(matches[0].coverage, 1.0)
        self.assertTrue(matches[0].exact)
        self.assertIn(matches[0].scale_name,
                      ("major pentatonic", "minor pentatonic"))

    def test_notes_of_scale(self):
        self.assertEqual(notes_of_scale("C", "major"),
                         ["C", "D", "E", "F", "G", "A", "B"])
        self.assertEqual(notes_of_scale("A", "minor pentatonic"),
                         ["A", "C", "D", "E", "G"])
        with self.assertRaises(ValueError):
            notes_of_scale("C", "not a scale")


class TestProgressionAnalysis(unittest.TestCase):
    def test_i_v_vi_iv_in_c_major(self):
        # The "Axis" / pop progression: C - G - Am - F.
        numerals = [c.numeral for c in
                    analyse_progression(["C", "G", "Am", "F"], "C")]
        self.assertEqual(numerals, ["I", "V", "vi", "IV"])

    def test_full_diatonic_major_progression(self):
        numerals = [c.numeral for c in analyse_progression(
            ["C", "Dm", "Em", "F", "G", "Am", "Bdim"], "C")]
        self.assertEqual(numerals,
                         ["I", "ii", "iii", "IV", "V", "vi", "vii°"])

    def test_dominant_seventh_numeral(self):
        numerals = [c.numeral for c in
                    analyse_progression(["C", "G7"], "C")]
        self.assertEqual(numerals, ["I", "V7"])

    def test_minor_key_progression(self):
        numerals = [c.numeral for c in analyse_progression(
            ["Am", "F", "C", "G"], "A", minor=True)]
        self.assertEqual(numerals, ["i", "VI", "III", "VII"])

    def test_non_diatonic_chord_flagged(self):
        result = analyse_progression(["Bb"], "C")[0]
        self.assertEqual(result.numeral, "bVII")
        self.assertFalse(result.diatonic)

    def test_transposition(self):
        # I-V-vi-IV in G major is G - D - Em - C.
        numerals = [c.numeral for c in analyse_progression(
            ["G", "D", "Em", "C"], "G")]
        self.assertEqual(numerals, ["I", "V", "vi", "IV"])


class TestCli(unittest.TestCase):
    def _run(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_chord_command(self):
        code, out = self._run(["chord", "C", "E", "G"])
        self.assertEqual(code, 0)
        self.assertIn("C", out)

    def test_chord_command_comma_separated(self):
        code, out = self._run(["chord", "G,B,D,F"])
        self.assertEqual(code, 0)
        self.assertIn("G7", out)

    def test_scale_command(self):
        code, out = self._run(["scale", "C", "D", "E", "F", "G", "A", "B"])
        self.assertEqual(code, 0)
        self.assertIn("major", out)

    def test_progression_command(self):
        code, out = self._run(["progression", "--key", "C",
                               "C", "G", "Am", "F"])
        self.assertEqual(code, 0)
        self.assertIn("I - V - vi - IV", out)

    def test_bad_note_returns_error(self):
        code, _out = self._run(["chord", "C", "H", "G"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
