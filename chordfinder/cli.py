"""Command-line interface for chord-finder.

Usage (run from the repository root)::

    python -m chordfinder chord C E G        # identify a chord
    python -m chordfinder chord C,E,G --all  # show every candidate reading
    python -m chordfinder scale C D E F G A B
    python -m chordfinder progression --key C C G Am F
    python -m chordfinder progression --key A --minor Am F C G
"""

from __future__ import annotations

import argparse
import sys

from .chords import identify_chord
from .notes import NoteError, parse_notes, pc_to_name, split_note_args
from .progressions import analyse_progression
from .scales import SCALE_TYPES, match_scales, notes_of_scale


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chordfinder",
        description="Chord and scale identification toolkit.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    chord = sub.add_parser("chord", help="identify a chord from note names")
    chord.add_argument("notes", nargs="+",
                       help="note names, e.g. C E G (first note = bass)")
    chord.add_argument("--all", action="store_true",
                       help="show every candidate reading, not just the best")

    scale = sub.add_parser("scale", help="find scales containing the notes")
    scale.add_argument("notes", nargs="+", help="note names, e.g. C D E G A")
    scale.add_argument("--limit", type=int, default=5,
                       help="how many matches to show (default 5)")

    prog = sub.add_parser("progression",
                          help="Roman-numeral analysis of chord symbols")
    prog.add_argument("chords", nargs="+",
                      help="chord symbols, e.g. C G Am F")
    prog.add_argument("--key", required=True,
                      help="tonic of the key, e.g. C or F#")
    prog.add_argument("--minor", action="store_true",
                      help="analyse in the natural minor key")

    show = sub.add_parser("show", help="print the notes of a scale")
    show.add_argument("tonic", help="tonic note name, e.g. C")
    show.add_argument("scale", nargs="?", default="major",
                      help="scale name (default: major)")
    return parser


def _cmd_chord(args: argparse.Namespace) -> int:
    note_names = split_note_args(args.notes)
    try:
        matches = identify_chord(note_names)
        parse_notes(note_names)  # raises NoteError for bad input
    except NoteError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not matches:
        print("need at least two different notes to identify a chord.")
        return 1
    shown = matches if args.all else matches[:1]
    for match in shown:
        print(match)
        if args.all:
            quality = match.quality
            print(f"    quality: {quality}; notes: "
                  + ", ".join(pc_to_name(p) for p in match.notes))
    if not args.all and len(matches) > 1:
        print(f"({len(matches) - 1} other reading(s); use --all to list them)")
    return 0


def _cmd_scale(args: argparse.Namespace) -> int:
    note_names = split_note_args(args.notes)
    try:
        matches = match_scales(note_names)
    except NoteError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not matches:
        print("no scale contains all of those notes.")
        return 1
    for match in matches[: args.limit]:
        print(match)
        print(f"    {match.description}")
    return 0


def _cmd_progression(args: argparse.Namespace) -> int:
    try:
        results = analyse_progression(args.chords, args.key, args.minor)
    except NoteError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    mode = "minor" if args.minor else "major"
    print(f"Key: {args.key.strip()} {mode}")
    for chord in results:
        flag = "" if chord.diatonic else "  (non-diatonic)"
        print(f"  {chord.symbol:>6}  ->  {chord.numeral}{flag}")
    print("  " + " - ".join(c.numeral for c in results))
    return 0


def _cmd_show(args: argparse.Namespace) -> int:
    try:
        notes = notes_of_scale(args.tonic, args.scale)
    except (NoteError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        if isinstance(exc, ValueError) and "unknown scale" in str(exc):
            print("known scales: " + ", ".join(sorted(SCALE_TYPES)))
        return 2
    print(f"{args.tonic.strip()} {args.scale}: {' '.join(notes)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point; returns a process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "chord":
        return _cmd_chord(args)
    if args.command == "scale":
        return _cmd_scale(args)
    if args.command == "progression":
        return _cmd_progression(args)
    if args.command == "show":
        return _cmd_show(args)
    parser.error("unknown command")  # pragma: no cover
    return 2  # pragma: no cover


if __name__ == "__main__":
    raise SystemExit(main())
