# chord-finder

A chord and scale identification toolkit in pure Python (standard library
only). Give it notes and it tells you what chord they form, which scales
they fit, and — given chord symbols and a key — the Roman numerals of a
progression.

## Features

- **Note names ↔ pitch classes** — sharps, flats, double accidentals and
  enharmonic equivalents (`Bb` = `A#`, `E#` = `F`, `Cb` = `B`), with
  optional octave numbers (`C4`) ignored.
- **Chord recognition** — 21 chord qualities: major, minor, diminished,
  augmented, sus2, sus4, power chord, maj7, min7, dominant 7th,
  diminished 7th, half-diminished 7th, augmented 7th, 7sus4, major/minor
  6th, add9, minor add9, 6/9, maj9, dominant 9th, minor 9th. The most
  specific (largest) exact match wins, so `{C, E, G, B}` is `Cmaj7`,
  not just `C`. Incomplete chords are reported as partial matches with
  the missing notes listed.
- **Inversions** — the first note you list is treated as the bass note,
  so `E G C` is recognised as `C` in first inversion.
- **Scale matching** — 12 scale types (major, natural/harmonic/melodic
  minor, the 7 diatonic modes, major/minor pentatonic, blues) in all 12
  keys. Matches are ranked by coverage: a scale you play in full ranks
  above one you only partly use.
- **Progression analysis** — Roman numerals in a major or natural minor
  key (`I – V – vi – IV`), with 7th-chord suffixes (`V7`), diminished
  (`vii°`), half-diminished (`iiø7`) and non-diatonic chords flagged
  (`bVII`).

## Quick start

Requires Python 3.10+; no third-party dependencies.

```bash
# Identify a chord (first note = bass note)
python -m chordfinder chord C E G
# C

python -m chordfinder chord G B D F
# G7

python -m chordfinder chord E G C --all
# C (first inversion, E in bass)

# Which scales contain these notes?
python -m chordfinder scale C D E G A
# A minor pentatonic (exact match)
# C major pentatonic (exact match)
# ...

# Roman numerals of a progression (the "Axis" pop progression)
python -m chordfinder progression --key C C G Am F
# Key: C major
#        C  ->  I
#        G  ->  V
#       Am  ->  vi
#        F  ->  IV
#   I - V - vi - IV

# A minor-key progression
python -m chordfinder progression --key A --minor Am F C G
# i - VI - III - VII

# Print the notes of a scale
python -m chordfinder show C major
# C major: C D E F G A B
```

Notes can be comma-separated too: `python -m chordfinder chord C,E,G`.

## How it works

### Pitch classes

The octave is divided into twelve equal-tempered semitones. Every note
name maps to a pitch class, an integer 0–11 with C = 0:

| pitch class | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sharp name | C | C# | D | D# | E | F | F# | G | G# | A | A# | B |
| flat name | C | Db | D | Eb | E | F | Gb | G | Ab | A | Bb | B |

Chord and scale identity depends only on pitch classes, never on octaves
or spelling — which is why `Bb` and `A#` are the same note here.

### Chord recognition

Each chord quality is a template of semitone offsets from its root, e.g.
major triad `{0, 4, 7}` (root, major 3rd, perfect 5th), dominant 7th
`{0, 4, 7, 10}`. Recognition tries every pitch class in the input as a
candidate root and compares the input's interval set against the
templates. Exact matches are ranked by template size (more notes =
more specific); if nothing matches exactly, the best partial match is
reported with its missing notes.

### Scales

A scale is a set of semitone offsets from its tonic. The seven diatonic
modes are rotations of the major scale — Dorian starts on the 2nd
degree, Phrygian on the 3rd, Lydian on the 4th, Mixolydian on the 5th,
Locrian on the 7th. Harmonic minor raises the 7th degree, melodic minor
raises the 6th and 7th; the pentatonics drop the two most dissonant
degrees, and the blues scale adds the flattened 5th ("blue note") to the
minor pentatonic.

### Roman numerals

Diatonic triads in a major key are `I ii iii IV V vi vii°`; in natural
minor they are `i ii° III iv v VI VII`. Uppercase = major, lowercase =
minor/diminished, `°` = diminished, `ø` = half-diminished, `+` =
augmented, and a trailing `7` marks a seventh chord. Chords outside the
key get their chromatic alteration (`bVII`, `#IV`) and are flagged as
non-diatonic — in practice these are usually borrowed chords or
secondary dominants.

## Project layout

```
chordfinder/
    __init__.py       public API
    __main__.py       `python -m chordfinder`
    cli.py            argparse front-end (chord / scale / progression / show)
    notes.py          note-name parsing, pitch classes, spellings
    chords.py         chord templates, recognition, inversions, symbols
    scales.py         scale definitions and matching
    progressions.py   Roman-numeral analysis
tests/
    test_chordfinder.py   unit tests (unittest, stdlib only)
```

## Tests

```bash
python -m unittest discover -s tests -v
```

35 tests cover note parsing (including enharmonics and invalid input),
chord recognition in every inversion, dominant-7th and 9th chords,
scale detection, Roman-numeral analysis in major and minor keys, and
the CLI itself.

## License

MIT.
