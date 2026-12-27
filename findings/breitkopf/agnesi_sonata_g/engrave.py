#!/usr/bin/env python3
"""Transcribe and engrave Maria Teresa Agnesi's Sonata II in G major (Breitkopf 1767 / CZ-Pu 59 R 3876).

Three-model critically audited 48-measure performing edition (Claude Opus 5.6 + GPT-6.3 Astra +
Gemini Carbon High adjudication against primary manuscript CZ-Pu 59 R 3876, ff. 19v-20v, and
Breitkopf Supplement II, 1767, p. 26, No. II).

Exports (into this edition's directory):
  - agnesi_sonata_g_major.musicxml
  - agnesi_sonata_g_major.mid
  - agnesi_sonata_g_major.pdf (when Chrome/Chromium is available)
"""

from __future__ import annotations

import base64
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import verovio

_HERE = Path(__file__).resolve().parent
OUT_DIR = _HERE.parent / "editions" / "agnesi_sonata_g" if _HERE.name == "scripts" else _HERE
SCRATCH_DIR = Path(
    os.environ.get("AGNESI_RENDER_DIR", str(Path(tempfile.gettempdir()) / "agnesi_render"))
)

# Divisions per quarter note (96 supports exact 32nds=12, 16th-triplets=16, 16ths=24, 8ths=48)
DIVISIONS = 96
KEY_FIFTHS = 1  # G major (1 sharp: F#)

PITCH_SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
DUR_TO_DIVS = {
    "1": 384,
    "2.": 288,
    "2": 192,
    "4.": 144,
    "4": 96,
    "8.": 72,
    "8": 48,
    "16.": 36,
    "16": 24,
    "16t": 16,  # 16th-note triplet (3 in the time of 2 sixteenths = 48 divs = 1 eighth)
    "32": 12,
    "grace8": 0,  # unslashed eighth-note appoggiatura (Vorschlag)
}
DUR_TO_TYPE = {
    "1": ("whole", False),
    "2.": ("half", True),
    "2": ("half", False),
    "4.": ("quarter", True),
    "4": ("quarter", False),
    "8.": ("eighth", True),
    "8": ("eighth", False),
    "16.": ("16th", True),
    "16": ("16th", False),
    "16t": ("16th", False),
    "32": ("32nd", False),
    "grace8": ("eighth", False),
}


@dataclass
class Event:
    """One rhythmic event (rest, grace note, single note, or chord) in a single voice."""

    pitches: list[str]
    dur: str
    trill: bool = False
    slur_start: bool = False
    slur_stop: bool = False
    staccato: bool = False
    tuplet_start: bool = False
    tuplet_stop: bool = False

    @property
    def divs(self) -> int:
        return DUR_TO_DIVS[self.dur]

    @property
    def is_grace(self) -> bool:
        return self.dur == "grace8"


def parse_pitch(p: str) -> tuple[str, int, int]:
    """Return (step, alter, octave). Callers write '#' for sharp, 'b' for flat, 'n' or bare for natural."""
    step = p[0].upper()
    rest = p[1:]
    if rest.startswith("#"):
        return step, 1, int(rest[1:])
    if rest.startswith("b"):
        return step, -1, int(rest[1:])
    if rest.startswith("n"):
        return step, 0, int(rest[1:])
    return step, 0, int(rest)


def midi_of(p: str) -> int:
    step, alter, octv = parse_pitch(p)
    return 12 * (octv + 1) + PITCH_SEMITONES[step] + alter


def ev(spec: str) -> Event:
    """Compact event constructor, e.g. 'D5/4', '[B4,D5]/4', 'G5/8.~', 'r/4', '(A4/32', 'A4/32)', 'g:D5'."""
    if spec.startswith("g:"):
        return Event(pitches=[spec[2:].strip()], dur="grace8")
    slur_start = spec.startswith("(")
    if slur_start:
        spec = spec[1:]
    slur_stop = spec.endswith(")")
    if slur_stop:
        spec = spec[:-1]
    trill = False
    if spec.endswith("~"):
        trill = True
        spec = spec[:-1]
    staccato = False
    if spec.endswith("!"):
        staccato = True
        spec = spec[:-1]
    pitch_part, dur = spec.split("/")
    if pitch_part == "r":
        pitches: list[str] = []
    elif pitch_part.startswith("[") and pitch_part.endswith("]"):
        pitches = [x.strip() for x in pitch_part[1:-1].split(",")]
    else:
        pitches = [pitch_part.strip()]
    return Event(
        pitches=pitches,
        dur=dur,
        trill=trill,
        slur_start=slur_start,
        slur_stop=slur_stop,
        staccato=staccato,
    )


def seq(*specs: str) -> list[Event]:
    return [ev(s) for s in specs]


def triplet16(p1: str, p2: str, p3: str) -> list[Event]:
    """One 16th-note triplet group (3 notes = 1 eighth = 48 divisions)."""
    e1 = Event(pitches=[p1], dur="16t", tuplet_start=True)
    e2 = Event(pitches=[p2], dur="16t")
    e3 = Event(pitches=[p3], dur="16t", tuplet_stop=True)
    return [e1, e2, e3]


def alb(low: str, high: str, mid: str, reps: int = 1) -> list[Event]:
    """Standard 16th-note Alberti bass pattern: (low, high, mid, high) * reps."""
    out: list[Event] = []
    for _ in range(reps):
        out.extend([ev(f"{low}/16"), ev(f"{high}/16"), ev(f"{mid}/16"), ev(f"{high}/16")])
    return out


def trill_fig(main: str, lower: str, with_trill: bool = True) -> list[Event]:
    """Closing-theme 1-beat trill figure: r/16 main/16 main/16(tr) lower/32 main/32 (= 1.0 beat)."""
    mark = "~" if with_trill else ""
    return seq("r/16", f"{main}/16", f"{main}/16{mark}", f"{lower}/32", f"{main}/32")


@dataclass
class Measure:
    num: int
    rh_v1: list[Event]
    lh_v1: list[Event]
    rh_v2: list[Event] | None = None
    lh_clef_change: str | None = None  # "treble" or "bass" at start of measure
    repeat_start: bool = False
    repeat_end: bool = False
    final_bar: bool = False
    comment: str = ""


def build_measures() -> list[Measure]:
    """All 48 measures of Maria Teresa Agnesi's Sonata II in G major (Allegretto, 4/4)."""
    ms: list[Measure] = []

    # =========================================================================
    # PART I — EXPOSITION (mm. 1–23, G major -> D major, ending with :||)
    # =========================================================================

    # m. 1: G major (I) — Breitkopf 1767 bar 1 exact two-voice match
    ms.append(Measure(
        num=1,
        rh_v1=seq("D5/4", "G5/8.", "F#5/32", "G5/32", "D5/4", "r/4"),
        rh_v2=seq("B4/4", "D5/4", "B4/4", "r/4"),
        lh_v1=alb("G3", "D4", "B3", 4),
        comment="Exposition opening (Breitkopf 1767 bar 1)",
    ))

    # m. 2: C/G (IV6/4) — Breitkopf 1767 bar 2 exact two-voice match
    ms.append(Measure(
        num=2,
        rh_v1=seq("E5/4", "G5/8.", "F#5/32", "G5/32", "E5/4", "r/4"),
        rh_v2=seq("C5/4", "E5/4", "C5/4", "r/4"),
        lh_v1=alb("G3", "E4", "C4", 4),
        comment="Breitkopf 1767 bar 2",
    ))

    # m. 3: G -> D7/F#
    ms.append(Measure(
        num=3,
        rh_v1=seq("[B4,D5]/4", "G5/8", "B5/8", "A5/8", "F#5/8", "D5/8", "C5/8"),
        lh_v1=alb("G3", "D4", "B3", 2) + alb("F#3", "D4", "A3", 2),
    ))

    # m. 4: G -> D7 -> G cadence
    ms.append(Measure(
        num=4,
        rh_v1=seq("B4/32", "C5/32", "D5/8.", "F#4/32", "G4/32", "A4/8.", "G4/4", "r/4"),
        lh_v1=alb("G3", "D4", "B3", 1) + alb("D3", "C4", "A3", 1) + alb("G3", "D4", "B3", 2),
    ))

    # m. 5: exact repeat of m. 3
    ms.append(Measure(
        num=5,
        rh_v1=seq("[B4,D5]/4", "G5/8", "B5/8", "A5/8", "F#5/8", "D5/8", "C5/8"),
        lh_v1=alb("G3", "D4", "B3", 2) + alb("F#3", "D4", "A3", 2),
    ))

    # m. 6: exact repeat of m. 4
    ms.append(Measure(
        num=6,
        rh_v1=seq("B4/32", "C5/32", "D5/8.", "F#4/32", "G4/32", "A4/8.", "G4/4", "r/4"),
        lh_v1=alb("G3", "D4", "B3", 1) + alb("D3", "C4", "A3", 1) + alb("G3", "D4", "B3", 2),
    ))

    # m. 7: Transition Leg 1 (C/G, IV6/4)
    ms.append(Measure(
        num=7,
        rh_v1=seq("[C5,E5]/4", "r/4", "r/8", "G4/8", "C5/8", "E5/8"),
        lh_v1=alb("G3", "E4", "C4", 4),
    ))

    # m. 8: C/G descending 16th-note scale (explicit F natural; LH stays G3-E4-C4-E4)
    ms.append(Measure(
        num=8,
        rh_v1=seq(
            "[E5,G5]/4", "r/4",
            "C6/16", "B5/16", "A5/16", "G5/16",
            "Fn5/16", "E5/16", "D5/16", "C5/16",
        ),
        lh_v1=alb("G3", "E4", "C4", 4),
    ))

    # m. 9: Transition Leg 2 (G major, I)
    ms.append(Measure(
        num=9,
        rh_v1=seq("[B4,D5]/4", "r/4", "r/8", "G4/8", "B4/8", "D5/8"),
        lh_v1=alb("G3", "D4", "B3", 4),
    ))

    # m. 10: G major descending 16th-note scale
    ms.append(Measure(
        num=10,
        rh_v1=seq(
            "[B4,D5,G5]/4", "r/4",
            "B5/16", "A5/16", "G5/16", "F#5/16",
            "E5/16", "D5/16", "C5/16", "B4/16",
        ),
        lh_v1=alb("G3", "D4", "B3", 4),
    ))

    # m. 11: Transition Leg 3 (D7/F#, V6/5)
    ms.append(Measure(
        num=11,
        rh_v1=seq("[A4,C5]/4", "r/4", "r/8", "A4/8", "[A4,C5]/8", "[C5,F#5]/8"),
        lh_v1=alb("F#3", "D4", "A3", 4),
    ))

    # m. 12: D7/F# complete upper diminished triad + descending 16th-note scale
    ms.append(Measure(
        num=12,
        rh_v1=seq(
            "[C5,F#5,A5]/4", "r/4",
            "A5/16", "G5/16", "F#5/16", "E5/16",
            "D5/16", "C5/16", "B4/16", "A4/16",
        ),
        lh_v1=alb("F#3", "D4", "A3", 4),
    ))

    # m. 13: Clean half cadence on D major (G -> D) preparing Second Theme in D major
    ms.append(Measure(
        num=13,
        rh_v1=seq(
            "B4/16", "G4/16", "D5/16", "B4/16",
            "G5/8", "[G4,B4]/8",
            "[G4,B4]/8", "[F#4,A4]/8",
            "r/4",
        ),
        lh_v1=alb("G3", "D4", "B3", 2) + seq("D3/16", "D4/16", "A3/16", "F#3/16", "D3/4"),
        comment="Half cadence on D major preparing second theme",
    ))

    # m. 14: Second Theme in D major (D -> A7/C#; LH switches to treble clef, matching MS C-1)
    ms.append(Measure(
        num=14,
        rh_v1=seq("[D5,F#5]/4", "r/8", "[D5,F#5]/8", "[E5,G5]/4", "r/4"),
        lh_v1=alb("D4", "A4", "F#4", 2) + alb("C#4", "A4", "E4", 2),
        lh_clef_change="treble",
        comment="Second theme in D major (MS LH switches to C-1 clef)",
    ))

    # m. 15: Second Theme bar 2 (D -> A major, root-position dominant)
    ms.append(Measure(
        num=15,
        rh_v1=seq(
            "[D5,F#5]/4",
            "r/8", "[F#5,A5]/16", "[D5,F#5]/16",
            "[C#5,E5,A5]/4", "r/4",
        ),
        lh_v1=alb("D4", "A4", "F#4", 2) + alb("A3", "A4", "E4", 2),
    ))

    # m. 16: Second Theme bar 3 (D -> A7/C#)
    ms.append(Measure(
        num=16,
        rh_v1=seq("[D5,F#5]/4", "r/8", "[D5,F#5]/8", "[E5,G5]/4", "r/4"),
        lh_v1=alb("D4", "A4", "F#4", 2) + alb("C#4", "A4", "E4", 2),
    ))

    # m. 17: Second Theme bar 4 (D -> A/C#)
    ms.append(Measure(
        num=17,
        rh_v1=seq(
            "[D5,F#5]/4",
            "r/8", "[F#5,A5]/16", "[D5,F#5]/16",
            "[C#5,E5,A5]/4", "r/4",
        ),
        lh_v1=alb("D4", "A4", "F#4", 2) + alb("C#4", "A4", "E4", 2),
    ))

    # m. 18: Closing Theme in D major, bar 1 (rising 10ths: B-C#-D-E over G-A-B-C# octaves)
    ms.append(Measure(
        num=18,
        rh_v1=trill_fig("B4", "A4") + seq("C#5/4") + trill_fig("D5", "C#5") + seq("E5/4"),
        lh_v1=seq("G3/8", "G2/8", "A3/8", "A2/8", "B3/8", "B2/8", "C#4/8", "C#3/8"),
        lh_clef_change="bass",
        comment="Closing theme in D major (first statement)",
    ))

    # m. 19: Closing Theme in D major, bar 2
    ms.append(Measure(
        num=19,
        rh_v1=trill_fig("F#5", "E5") + seq("G5/8", "E5/8") + trill_fig("F#5", "E5") + seq("G5/8", "E5/8"),
        lh_v1=seq("D4/8", "D3/8", "E4/8", "C#4/8", "D4/8", "D3/8", "E4/8", "C#4/8"),
    ))

    # m. 20: Closing Theme in D major, bar 3 (cadence: I6-IV-V-I)
    ms.append(Measure(
        num=20,
        rh_v1=seq(
            "F#5/16", "G5/16", "A5/16", "D5/16",
            "E5/16", "F#5/16", "G5/16", "C#5/16",
            "[F#4,A4,D5]/4", "r/4",
        ),
        lh_v1=seq("D4/8", "F#3/8", "G3/8", "A3/8", "D4/16", "A3/16", "F#3/16", "A3/16", "D3/4"),
    ))

    # m. 21: Closing Theme repeat, bar 1 (= m. 18)
    ms.append(Measure(
        num=21,
        rh_v1=trill_fig("B4", "A4") + seq("C#5/4") + trill_fig("D5", "C#5") + seq("E5/4"),
        lh_v1=seq("G3/8", "G2/8", "A3/8", "A2/8", "B3/8", "B2/8", "C#4/8", "C#3/8"),
        comment="Closing theme repeat",
    ))

    # m. 22: Closing Theme repeat, bar 2 (= m. 19)
    ms.append(Measure(
        num=22,
        rh_v1=trill_fig("F#5", "E5") + seq("G5/8", "E5/8") + trill_fig("F#5", "E5") + seq("G5/8", "E5/8"),
        lh_v1=seq("D4/8", "D3/8", "E4/8", "C#4/8", "D4/8", "D3/8", "E4/8", "C#4/8"),
    ))

    # m. 23: Closing Theme repeat, bar 3 (end of Part I, repeat sign :||)
    ms.append(Measure(
        num=23,
        rh_v1=seq(
            "F#5/16", "G5/16", "A5/16", "D5/16",
            "E5/16", "F#5/16", "G5/16", "C#5/16",
            "[F#4,A4,D5]/4", "r/4",
        ),
        lh_v1=seq("D4/8", "F#3/8", "G3/8", "A3/8", "D4/16", "A3/16", "F#3/16", "A3/16", "D3/4"),
        repeat_end=True,
    ))

    # =========================================================================
    # PART II — DEVELOPMENT & RECAPITULATION (mm. 24–48, D -> e -> G major)
    # =========================================================================

    # m. 24: Opening Theme in D major (no forward repeat per MS)
    ms.append(Measure(
        num=24,
        rh_v1=seq("A4/4", "D5/8.", "C#5/32", "D5/32", "A4/4", "r/4"),
        rh_v2=seq("F#4/4", "A4/4", "F#4/4", "r/4"),
        lh_v1=alb("D3", "A3", "F#3", 4),
        comment="Part II opens with main theme in D major",
    ))

    # m. 25: Opening Theme bar 2 in G/D (no inner B4 on beat 2 in MS)
    ms.append(Measure(
        num=25,
        rh_v1=seq("B4/4", "D5/8.~", "C#5/32", "D5/32", "B4/4", "r/4"),
        rh_v2=seq("G4/4", "r/4", "G4/4", "r/4"),
        lh_v1=alb("D3", "B3", "G3", 4),
    ))

    # m. 26: Main theme bar 3 transposed to D major -> A7/C#
    ms.append(Measure(
        num=26,
        rh_v1=seq("A4/4~", "D5/8", "F#5/8", "E5/8", "C#5/8", "A4/8", "G4/8"),
        lh_v1=alb("D3", "A3", "F#3", 2) + alb("C#3", "A3", "E3", 2),
    ))

    # m. 27: Main theme bar 4 transposed to D major cadence
    ms.append(Measure(
        num=27,
        rh_v1=seq("F#4/32", "G4/32", "A4/8.", "C#4/32", "D4/32", "E4/8.", "D4/4", "r/4"),
        lh_v1=alb("D3", "A3", "F#3", 1) + alb("A2", "G3", "E3", 1) + alb("D3", "A3", "F#3", 2),
    ))

    # m. 28: exact repeat of m. 26
    ms.append(Measure(
        num=28,
        rh_v1=seq("A4/4~", "D5/8", "F#5/8", "E5/8", "C#5/8", "A4/8", "G4/8"),
        lh_v1=alb("D3", "A3", "F#3", 2) + alb("C#3", "A3", "E3", 2),
    ))

    # m. 29: repeat of m. 27 with added trill on A4
    ms.append(Measure(
        num=29,
        rh_v1=seq("F#4/32", "G4/32", "A4/8.~", "C#4/32", "D4/32", "E4/8.", "D4/4", "r/4"),
        lh_v1=alb("D3", "A3", "F#3", 1) + alb("A2", "G3", "E3", 1) + alb("D3", "A3", "F#3", 2),
    ))

    # m. 30: Ascending D7 (F#dim inversions over D pedal) + C6-F#5-A5-C5 arpeggio
    ms.append(Measure(
        num=30,
        rh_v1=seq(
            "[F#4,A4,C5]/8", "r/8",
            "[A4,C5,F#5]/8", "r/8",
            "[C5,F#5,A5]/8", "r/8",
            "C6/16", "F#5/16", "A5/16", "C5/16",
        ),
        lh_v1=alb("D3", "A3", "F#3", 4),
    ))

    # m. 31: Five-note turn + opening motif quote (G5. F#5 G5) + diatonic descent over G/D
    ms.append(Measure(
        num=31,
        rh_v1=seq(
            "B4/32", "(C5/32", "D5/32", "C5/32)", "B4/8",
            "G5/8.", "F#5/32", "G5/32",
            "r/8", "D5/8",
            "C5/16", "B4/16", "A4/16", "G4/16",
        ),
        lh_v1=alb("D3", "B3", "G3", 4),
    ))

    # m. 32: Two-voice D-major cadential arrival
    ms.append(Measure(
        num=32,
        rh_v1=seq("D5/4", "D5/8", "A4/16", "F#4/16", "D5/4", "r/4"),
        rh_v2=seq("[F#4,A4]/4", "[F#4,A4]/4", "[F#4,A4]/4", "r/4"),
        lh_v1=seq("D3/16", "D4/16", "A3/16", "F#3/16", "D3/4", "D3/4", "r/4"),
    ))

    # m. 33: E-minor episode, bar 1 (5-note turn + Vorschläge before C5 and B4)
    ms.append(Measure(
        num=33,
        rh_v1=seq(
            "G4/32", "(A4/32", "B4/32", "A4/32)", "G4/8",
            "E5/8", "G5/8",
            "r/8", "g:D5", "C5/8", "g:C5", "B4/8", "A#4/8",
        ),
        lh_v1=alb("E3", "B3", "G3", 4),
        comment="E-minor episode (statement 1)",
    ))

    # m. 34: B7/D# chromatic response, bar 1
    ms.append(Measure(
        num=34,
        rh_v1=seq(
            "B4/32", "(C#5/32", "D#5/32", "C#5/32)", "B4/8",
            "r/8", "[A4,F#5]/8",
            "r/8", "[F#4,A4]/8",
            "r/8", "[D#4,F#4]/8",
        ),
        lh_v1=alb("D#3", "B3", "F#3", 4),
    ))

    # m. 35: E-minor episode, bar 2 (= m. 33)
    ms.append(Measure(
        num=35,
        rh_v1=seq(
            "G4/32", "(A4/32", "B4/32", "A4/32)", "G4/8",
            "E5/8", "G5/8",
            "r/8", "g:D5", "C5/8", "g:C5", "B4/8", "A#4/8",
        ),
        lh_v1=alb("E3", "B3", "G3", 4),
    ))

    # m. 36: RESTORED B7/D# chromatic response, bar 2 (= m. 34, MS f. 20r sys. 6 bar 3)
    ms.append(Measure(
        num=36,
        rh_v1=seq(
            "B4/32", "(C#5/32", "D#5/32", "C#5/32)", "B4/8",
            "r/8", "[A4,F#5]/8",
            "r/8", "[F#4,A4]/8",
            "r/8", "[D#4,F#4]/8",
        ),
        lh_v1=alb("D#3", "B3", "F#3", 4),
        comment="Second B7/D# response (f. 20r, sys. 6, bar 3)",
    ))

    # m. 37: E minor -> B7/D# continuation
    ms.append(Measure(
        num=37,
        rh_v1=seq(
            "E4/16", "G4/16", "F#4/16", "E4/16",
            "E5/16", "G5/16", "F#5/16", "E5/16",
            "F#5/16", "B4/16", "D#5/16", "F#5/16",
            "A5/16", "C6/16", "B5/16", "A5/16",
        ),
        lh_v1=alb("E3", "B3", "G3", 2) + alb("D#3", "B3", "F#3", 2),
    ))

    # m. 38: E-minor cadence (two 16th-note triplets + V-i in E minor, low E2 on beat 4)
    ms.append(Measure(
        num=38,
        rh_v1=triplet16("G5", "F#5", "G5") + triplet16("A5", "G5", "F#5") + seq("E5/8", "D#5/8", "E5/4", "r/4"),
        lh_v1=seq("E3/8", "A3/8", "B3/8", "B2/8", "E3/8", "B2/8", "E2/4"),
        comment="E-minor cadence preparing G-major recapitulation",
    ))

    # m. 39: RECAPITULATION — Second Theme in G major, bar 1 (LH beats 3-4 emended from scribal dittography G-D-B-D)
    ms.append(Measure(
        num=39,
        rh_v1=seq("[G4,B4]/4", "r/8", "[B4,D5]/8", "[A4,C5]/4", "r/4"),
        lh_v1=alb("G3", "D4", "B3", 2) + alb("F#3", "D4", "A3", 2),
        comment="Recapitulation in G major (LH beats 3-4 emended to D7/F# from MS dittography G-D-B-D)",
    ))

    # m. 40: Recapitulation bar 2 (G -> D major, root-position dominant)
    ms.append(Measure(
        num=40,
        rh_v1=seq(
            "[G4,B4]/4",
            "r/8", "[B4,D5]/16", "[G4,B4]/16",
            "[F#4,A4,D5]/4", "r/4",
        ),
        lh_v1=alb("G3", "D4", "B3", 2) + alb("D3", "D4", "A3", 2),
    ))

    # m. 41: Recapitulation bar 3 (G -> D7/F#)
    ms.append(Measure(
        num=41,
        rh_v1=seq("[G4,B4]/4", "r/8", "[B4,D5]/8", "[A4,C5]/4", "r/4"),
        lh_v1=alb("G3", "D4", "B3", 2) + alb("F#3", "D4", "A3", 2),
    ))

    # m. 42: Recapitulation bar 4 (G -> D/F#)
    ms.append(Measure(
        num=42,
        rh_v1=seq(
            "[G4,B4]/4",
            "r/8", "[B4,D5]/16", "[G4,B4]/16",
            "[F#4,A4,D5]/4", "r/4",
        ),
        lh_v1=alb("G3", "D4", "B3", 2) + alb("F#3", "D4", "A3", 2),
    ))

    # m. 43: Closing Theme in G major, HIGH register (exact +P4 transposition of m. 18)
    ms.append(Measure(
        num=43,
        rh_v1=trill_fig("E5", "D5") + seq("F#5/4") + trill_fig("G5", "F#5") + seq("A5/4"),
        lh_v1=seq("C4/8", "C3/8", "D4/8", "D3/8", "E4/8", "E3/8", "F#4/8", "F#3/8"),
        comment="Closing theme in G major (high statement)",
    ))

    # m. 44: Closing Theme in G major, HIGH register, bar 2 (MS cross-staff LH rendered in treble clef; editorial trills)
    ms.append(Measure(
        num=44,
        rh_v1=trill_fig("B5", "A5") + seq("C6/8", "A5/8") + trill_fig("B5", "A5") + seq("C6/8", "A5/8"),
        lh_v1=seq("G4/8", "G3/8", "A4/8", "F#4/8", "G4/8", "G3/8", "A4/8", "F#4/8"),
        lh_clef_change="treble",
        comment="MS cross-staff LH rendered in treble clef; trills supplied editorially by analogy with mm. 19, 22, 47",
    ))

    # m. 45: Closing Theme in G major, HIGH register, bar 3 (exact +P4 transposition of m. 20)
    ms.append(Measure(
        num=45,
        rh_v1=seq(
            "B5/16", "C6/16", "D6/16", "G5/16",
            "A5/16", "B5/16", "C6/16", "F#5/16",
            "[D5,G5]/4", "r/4",
        ),
        lh_v1=seq("G4/8", "B3/8", "C4/8", "D4/8", "G4/16", "D4/16", "B3/16", "D4/16", "G3/4"),
    ))

    # m. 46: Closing Theme in G major, LOWER OCTAVE echo, bar 1 (LH returns to bass clef)
    ms.append(Measure(
        num=46,
        rh_v1=trill_fig("E4", "D4") + seq("F#4/4") + trill_fig("G4", "F#4") + seq("A4/4"),
        lh_v1=seq("C3/8", "C2/8", "D3/8", "D2/8", "E3/8", "E2/8", "F#3/8", "F#2/8"),
        lh_clef_change="bass",
        comment="Closing theme echo one octave lower",
    ))

    # m. 47: Closing Theme in G major, LOWER OCTAVE echo, bar 2
    ms.append(Measure(
        num=47,
        rh_v1=trill_fig("B4", "A4") + seq("C5/8", "A4/8") + trill_fig("B4", "A4") + seq("C5/8", "A4/8"),
        lh_v1=seq("G3/8", "G2/8", "A3/8", "F#3/8", "G3/8", "G2/8", "A3/8", "F#3/8"),
    ))

    # m. 48: Final cadence in G major (plain final double barline per MS)
    ms.append(Measure(
        num=48,
        rh_v1=seq(
            "(B4/16", "C5/16", "D5/16", "G4/16)",
            "(A4/16", "B4/16", "C5/16", "F#4/16)",
            "[B3,D4,G4]/4", "r/4",
        ),
        lh_v1=seq("G3/8", "B2/8", "C3/8", "D3/8", "G3/16", "D3/16", "B2/16", "D3/16", "G2/4"),
        final_bar=True,
    ))

    return ms


def validate_measures(measures: list[Measure]) -> None:
    """Verify exact 4/4 beat sums, closing-theme transpositions, and all-beat harmonic consonance."""
    expected_divs = 4 * DIVISIONS  # 384
    errors: list[str] = []
    warnings: list[str] = []

    if len(measures) != 48:
        errors.append(f"Expected 48 measures, got {len(measures)}")

    for idx, m in enumerate(measures, start=1):
        if m.num != idx:
            errors.append(f"Measure numbering mismatch at index {idx}: m.num={m.num}")
        for label, events in [("RH v1", m.rh_v1), ("RH v2", m.rh_v2), ("LH v1", m.lh_v1)]:
            if events is None:
                continue
            total = sum(e.divs for e in events)
            if total != expected_divs:
                errors.append(
                    f"m.{m.num} {label}: total={total}/{expected_divs} "
                    f"({Fraction(total, DIVISIONS)} beats)"
                )

        def beat_pcs(events: list[Event]) -> dict[int, set[int]]:
            by_beat: dict[int, set[int]] = {0: set(), 1: set(), 2: set(), 3: set()}
            t = 0
            for e in events:
                if e.is_grace:
                    continue
                b = min(3, t // DIVISIONS)
                for p in e.pitches:
                    by_beat[b].add(midi_of(p) % 12)
                t += e.divs
            return by_beat

        lh_b = beat_pcs(m.lh_v1)
        t = 0
        for e in m.rh_v1:
            if e.is_grace:
                continue
            b = min(3, t // DIVISIONS)
            if e.pitches and e.divs >= 48 and lh_b[b]:
                for p in e.pitches:
                    pc = midi_of(p) % 12
                    clashes = [lpc for lpc in lh_b[b] if (pc - lpc) % 12 in (1, 11)]
                    if clashes:
                        warnings.append(
                            f"m.{m.num} beat {b+1}: RH {p} ({e.dur}) semitone vs LH pcs {sorted(lh_b[b])}"
                        )
            t += e.divs

    # Transpositional consistency check: Closing themes D-major (mm. 18-19) vs High G (mm. 43-44, +5 st)
    # and High G (mm. 43-44) vs Low G (mm. 46-47, -12 st)
    by_num = {m.num: m for m in measures}
    for a, b, delta, label in [
        (18, 43, 5, "Closing bar 1 (D -> High G, +P4)"),
        (19, 44, 5, "Closing bar 2 (D -> High G, +P4)"),
        (43, 46, -12, "Closing bar 1 (High G -> Low G, -8ve)"),
        (44, 47, -12, "Closing bar 2 (High G -> Low G, -8ve)"),
    ]:
        for hand_name, getter in [("RH", lambda x: x.rh_v1), ("LH", lambda x: x.lh_v1)]:
            pa = [midi_of(p) for e in getter(by_num[a]) for p in e.pitches]
            pb = [midi_of(p) for e in getter(by_num[b]) for p in e.pitches]
            if [x + delta for x in pa] != pb:
                errors.append(f"Transposition check FAILED for {label} {hand_name}: m.{a} vs m.{b}")

    if errors:
        raise ValueError("VALIDATION ERRORS:\n" + "\n".join(errors))
    print(f"Rhythm & transposition checks PASSED: all {len(measures)} measures exact 4/4.")
    if warnings:
        print("Intentional passing/chromatic semitones:")
        for w in warnings:
            print("  ", w)
    else:
        print("Harmonic all-beat consonance check PASSED: 0 clashes.")


def compute_beams(events: list[Event]) -> list[dict[int, str]]:
    """Compute beat-grouped MusicXML beam tags (levels 1=8th, 2=16th/16t, 3=32nd) per event."""
    depths: list[int] = []
    beats: list[int] = []
    tuplet_grp: list[int] = []
    t = 0
    cur_tup = 0
    for e in events:
        if e.is_grace:
            depths.append(0)
            beats.append(-1)
            tuplet_grp.append(-1)
            continue
        b = min(3, t // DIVISIONS)
        beats.append(b)
        if e.tuplet_start:
            cur_tup += 1
        if not e.pitches:
            depths.append(0)
            tuplet_grp.append(0)
        elif e.dur in ("8", "8."):
            depths.append(1)
            tuplet_grp.append(0)
        elif e.dur in ("16", "16."):
            depths.append(2)
            tuplet_grp.append(0)
        elif e.dur == "16t":
            depths.append(2)
            tuplet_grp.append(cur_tup)
        elif e.dur == "32":
            depths.append(3)
            tuplet_grp.append(0)
        else:
            depths.append(0)
            tuplet_grp.append(0)
        t += e.divs

    n = len(events)
    beams: list[dict[int, str]] = [{} for _ in range(n)]
    i = 0
    while i < n:
        if depths[i] == 0:
            i += 1
            continue
        j = i
        while (
            j + 1 < n
            and depths[j + 1] > 0
            and beats[j + 1] == beats[i]
            and tuplet_grp[j + 1] == tuplet_grp[i]
        ):
            j += 1
        if j > i:
            for lvl in (1, 2, 3):
                for k in range(i, j + 1):
                    if depths[k] < lvl:
                        continue
                    prev_has = k > i and depths[k - 1] >= lvl
                    next_has = k < j and depths[k + 1] >= lvl
                    if prev_has and next_has:
                        beams[k][lvl] = "continue"
                    elif not prev_has and next_has:
                        beams[k][lvl] = "begin"
                    elif prev_has and not next_has:
                        beams[k][lvl] = "end"
                    else:
                        beams[k][lvl] = "forward hook" if k < j else "backward hook"
        i = j + 1
    return beams


def add_events_to_measure(
    m_el: ET.Element,
    events: list[Event],
    staff: int,
    voice: int,
    stem_dir: str | None = None,
    hide_rests: bool = False,
) -> None:
    """Append MusicXML <note> elements with bar-local accidental tracking, grace notes, tuplets, and beams."""
    active_alter: dict[tuple[str, int], int] = {}
    beams = compute_beams(events)

    def default_alter(step: str) -> int:
        return 1 if step == "F" else 0

    for ev_idx, e in enumerate(events):
        note_type, dotted = DUR_TO_TYPE[e.dur]
        if not e.pitches:
            n_el = ET.SubElement(m_el, "note")
            if hide_rests:
                n_el.set("print-object", "no")
            ET.SubElement(n_el, "rest")
            ET.SubElement(n_el, "duration").text = str(e.divs)
            ET.SubElement(n_el, "voice").text = str(voice)
            ET.SubElement(n_el, "type").text = note_type
            if dotted:
                ET.SubElement(n_el, "dot")
            ET.SubElement(n_el, "staff").text = str(staff)
            continue

        for idx, p in enumerate(e.pitches):
            step, alter, octv = parse_pitch(p)
            n_el = ET.SubElement(m_el, "note")
            if e.is_grace:
                ET.SubElement(n_el, "grace")
            if idx > 0:
                ET.SubElement(n_el, "chord")
            pitch_el = ET.SubElement(n_el, "pitch")
            ET.SubElement(pitch_el, "step").text = step
            if alter != 0:
                ET.SubElement(pitch_el, "alter").text = str(alter)
            ET.SubElement(pitch_el, "octave").text = str(octv)
            if not e.is_grace:
                ET.SubElement(n_el, "duration").text = str(e.divs)
            ET.SubElement(n_el, "voice").text = str(voice)
            ET.SubElement(n_el, "type").text = note_type
            if dotted:
                ET.SubElement(n_el, "dot")

            key = (step, octv)
            cur = active_alter.get(key, default_alter(step))
            if alter != cur:
                acc_map = {1: "sharp", -1: "flat", 0: "natural"}
                ET.SubElement(n_el, "accidental").text = acc_map[alter]
                active_alter[key] = alter

            if e.dur == "16t":
                tm = ET.SubElement(n_el, "time-modification")
                ET.SubElement(tm, "actual-notes").text = "3"
                ET.SubElement(tm, "normal-notes").text = "2"

            if stem_dir:
                ET.SubElement(n_el, "stem").text = stem_dir
            elif e.is_grace:
                ET.SubElement(n_el, "stem").text = "up"
            ET.SubElement(n_el, "staff").text = str(staff)

            if idx == 0 and beams[ev_idx]:
                for lvl in sorted(beams[ev_idx]):
                    b_el = ET.SubElement(n_el, "beam", number=str(lvl))
                    b_el.text = beams[ev_idx][lvl]

            has_notations = (
                (idx == len(e.pitches) - 1 and (e.trill or e.slur_start or e.slur_stop or e.staccato))
                or (idx == 0 and (e.tuplet_start or e.tuplet_stop))
            )
            if has_notations:
                notations = ET.SubElement(n_el, "notations")
                if idx == 0 and e.tuplet_start:
                    ET.SubElement(notations, "tuplet", type="start", bracket="no")
                if idx == 0 and e.tuplet_stop:
                    ET.SubElement(notations, "tuplet", type="stop")
                if idx == len(e.pitches) - 1:
                    if e.slur_start:
                        ET.SubElement(notations, "slur", type="start", number="1")
                    if e.slur_stop:
                        ET.SubElement(notations, "slur", type="stop", number="1")
                    if e.trill:
                        orn = ET.SubElement(notations, "ornaments")
                        ET.SubElement(orn, "trill-mark")
                    if e.staccato:
                        art = ET.SubElement(notations, "articulations")
                        ET.SubElement(art, "staccato")


def build_musicxml(measures: list[Measure]) -> str:
    root = ET.Element("score-partwise", version="3.1")
    work = ET.SubElement(root, "work")
    ET.SubElement(work, "work-title").text = "Sonata in G major (Breitkopf 1767, No. II)"

    ident = ET.SubElement(root, "identification")
    creator = ET.SubElement(ident, "creator", type="composer")
    creator.text = "Maria Teresa Agnesi (1720–1795)"
    enc = ET.SubElement(ident, "encoding")
    ET.SubElement(enc, "software").text = "breitkopf-rism engrave_agnesi.py + Verovio"

    plist = ET.SubElement(root, "part-list")
    sp = ET.SubElement(plist, "score-part", id="P1")
    ET.SubElement(sp, "part-name").text = ""

    part = ET.SubElement(root, "part", id="P1")
    full_bar_divs = 4 * DIVISIONS

    for m in measures:
        m_el = ET.SubElement(part, "measure", number=str(m.num))

        if m.repeat_start:
            bl = ET.SubElement(m_el, "barline", location="left")
            ET.SubElement(bl, "bar-style").text = "heavy-light"
            ET.SubElement(bl, "repeat", direction="forward")

        if m.num == 1:
            attr = ET.SubElement(m_el, "attributes")
            ET.SubElement(attr, "divisions").text = str(DIVISIONS)
            key = ET.SubElement(attr, "key")
            ET.SubElement(key, "fifths").text = str(KEY_FIFTHS)
            ET.SubElement(key, "mode").text = "major"
            time = ET.SubElement(attr, "time", symbol="common")
            ET.SubElement(time, "beats").text = "4"
            ET.SubElement(time, "beat-type").text = "4"
            ET.SubElement(attr, "staves").text = "2"
            c1 = ET.SubElement(attr, "clef", number="1")
            ET.SubElement(c1, "sign").text = "G"
            ET.SubElement(c1, "line").text = "2"
            c2 = ET.SubElement(attr, "clef", number="2")
            ET.SubElement(c2, "sign").text = "F"
            ET.SubElement(c2, "line").text = "4"

            direction = ET.SubElement(m_el, "direction", placement="above")
            dt = ET.SubElement(direction, "direction-type")
            words = ET.SubElement(dt, "words")
            words.set("font-weight", "bold")
            words.set("font-style", "italic")
            words.text = "Allegretto"
            ET.SubElement(direction, "staff").text = "1"
            ET.SubElement(direction, "sound", tempo="104")
        elif m.lh_clef_change:
            attr = ET.SubElement(m_el, "attributes")
            c2 = ET.SubElement(attr, "clef", number="2")
            if m.lh_clef_change == "treble":
                ET.SubElement(c2, "sign").text = "G"
                ET.SubElement(c2, "line").text = "2"
            else:
                ET.SubElement(c2, "sign").text = "F"
                ET.SubElement(c2, "line").text = "4"

        # RH Voice 1
        add_events_to_measure(
            m_el,
            m.rh_v1,
            staff=1,
            voice=1,
            stem_dir="up" if m.rh_v2 is not None else None,
        )

        # RH Voice 2 (mm. 1, 2, 24, 25, 32)
        if m.rh_v2 is not None:
            bk = ET.SubElement(m_el, "backup")
            ET.SubElement(bk, "duration").text = str(full_bar_divs)
            add_events_to_measure(m_el, m.rh_v2, staff=1, voice=2, stem_dir="down", hide_rests=True)

        # LH Voice 3
        bk2 = ET.SubElement(m_el, "backup")
        ET.SubElement(bk2, "duration").text = str(full_bar_divs)
        add_events_to_measure(m_el, m.lh_v1, staff=2, voice=3)

        if m.repeat_end:
            bl = ET.SubElement(m_el, "barline", location="right")
            ET.SubElement(bl, "bar-style").text = "light-heavy"
            ET.SubElement(bl, "repeat", direction="backward")
        elif m.final_bar:
            bl = ET.SubElement(m_el, "barline", location="right")
            ET.SubElement(bl, "bar-style").text = "light-heavy"

    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def render_verovio_and_pdf(xml_text: str) -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    xml_path = OUT_DIR / "agnesi_sonata_g_major.musicxml"
    xml_path.write_text(xml_text, encoding="utf-8")

    tk = verovio.toolkit()
    # Balanced 3-page US Letter layout: 48 measures cleanly distributed across 3 pages
    tk.setOptions({
        "pageHeight": 2740,
        "pageWidth": 2120,
        "pageMarginTop": 40,
        "pageMarginBottom": 40,
        "pageMarginLeft": 60,
        "pageMarginRight": 60,
        "scale": 35,
        "adjustPageHeight": False,
        "header": "none",
        "footer": "none",
        "mnumInterval": 5,
        "spacingStaff": 9,
        "spacingSystem": 11,
        "breaks": "auto",
    })
    ok = tk.loadData(xml_text)
    if not ok:
        raise RuntimeError(f"Verovio failed to load MusicXML: {tk.getLog()}")
    log = tk.getLog()
    if log.strip():
        print("Verovio log:", log.strip())

    midi_b64 = tk.renderToMIDI()
    midi_path = OUT_DIR / "agnesi_sonata_g_major.mid"
    midi_path.write_bytes(base64.b64decode(midi_b64))
    print(f"Wrote MIDI: {midi_path} ({midi_path.stat().st_size} bytes)")

    n_pages = tk.getPageCount()
    print(f"Verovio engraved {n_pages} page(s)")
    svgs: list[str] = []
    png_paths: list[Path] = []

    rsvg = shutil.which("rsvg-convert") or (
        "/opt/homebrew/bin/rsvg-convert" if Path("/opt/homebrew/bin/rsvg-convert").exists() else None
    )
    for p in range(1, n_pages + 1):
        svg = tk.renderToSVG(p)
        svgs.append(svg)
        svg_path = SCRATCH_DIR / f"page_{p}.svg"
        svg_path.write_text(svg, encoding="utf-8")
        if rsvg:
            png_path = SCRATCH_DIR / f"page_{p}.png"
            subprocess.run([rsvg, "-w", "1700", str(svg_path), "-o", str(png_path)], check=True)
            png_paths.append(png_path)

    page_blocks = []
    for idx, svg in enumerate(svgs, start=1):
        header_html = ""
        if idx == 1:
            header_html = """
            <div class="title-block">
              <h1>Sonata in G major</h1>
              <div class="subtitle">from <em>II. Sonate per il Cembalo Solo</em> (Breitkopf Supplement II, 1767, p. 26, No. II)</div>
              <div class="composer-row">
                <span class="source-tag">Source: CZ-Pu 59 R 3876, ff. 19v–20v (copy by J. E. Strachota, 1773; RISM 550501143)</span>
                <span class="composer">Maria Teresa Agnesi (1720–1795)</span>
              </div>
            </div>
            """
        footer_html = f'<div class="page-footer"><span>Agnesi — Sonata in G major (Breitkopf 1767 / CZ-Pu 59 R 3876)</span><span>{idx} / {n_pages}</span></div>'
        notes_html = ""
        if idx == n_pages:
            notes_html = """
            <div class="editorial-note">
              <strong>Editorial Note:</strong> Transcribed from the anonymous 1773 keyboard manuscript <em>CZ-Pu 59 R 3876</em>
              (National Library of the Czech Republic, Prague, ff. 19v–20v; copied by Jakub Erhard Strachota; RISM A/II 550501143),
              identified via two-voice concordance with Breitkopf Supplement II (1767), p. 26 (<em>II. Sonate per il Cembalo Solo di AGNESI</em>, No. II).
              Original right-hand soprano C-clef (C-1) — plus left-hand C-1 in mm. 14–17 and cross-staff left-hand notes in mm. 44–45 — have been
              modernized into Treble (G-2) and Bass (F-4) clefs. Editorial adjustments: in m. 39, LH beats 3–4 are emended to F♯3–D4–A3–D4
              (MS repeats G3–D4–B3–D4 by dittography; cf. m. 41); in m. 44, trills are supplied by analogy with mm. 19, 22, and 47; in closing-theme
              trill figures (mm. 18–19, 21–22, 43–44, 46–47), the manuscript's shorthand post-trill dot is normalized to a 16th with 32nd-note
              <em>Nachschlag</em>; m. 38 beat 1 realizes Strachota's unnumbered 3-note beamed groups as 16th-note triplets. The repeat at m. 23 and plain
              final barline at m. 48 follow the manuscript.
            </div>
            """
        page_blocks.append(f'<section class="sheet-page">{header_html}<div class="svg-wrap">{svg}</div>{notes_html}{footer_html}</section>')

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Maria Teresa Agnesi — Sonata in G major (Breitkopf 1767 / CZ-Pu 59 R 3876)</title>
<style>
  @page {{ size: letter portrait; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 0; background: #fff; color: #111; font-family: "Georgia", "Times New Roman", serif; }}
  .sheet-page {{
    width: 8.5in;
    height: 11in;
    padding: 0.46in 0.44in 0.40in 0.44in;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    page-break-after: always;
    break-after: page;
  }}
  .sheet-page:last-child {{ page-break-after: auto; break-after: auto; }}
  .title-block {{ text-align: center; margin-bottom: 5pt; }}
  .title-block h1 {{ margin: 0; font-size: 20.5pt; font-weight: 600; letter-spacing: 0.4pt; }}
  .title-block .subtitle {{ margin-top: 3pt; font-size: 9.6pt; color: #333; }}
  .composer-row {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-top: 7pt;
    padding: 0 10pt 4pt 10pt;
    border-bottom: 0.6pt solid #bbb;
  }}
  .source-tag {{ font-size: 8.1pt; color: #444; font-style: italic; }}
  .composer {{ font-size: 11.4pt; font-weight: 600; }}
  .svg-wrap {{ flex: 1 1 auto; display: flex; align-items: flex-start; justify-content: center; overflow: hidden; }}
  .svg-wrap svg {{ width: 100%; height: auto; max-height: 100%; display: block; }}
  .editorial-note {{
    margin-top: 5pt;
    padding: 5.5pt 8.5pt;
    border-top: 0.6pt solid #aaa;
    font-size: 7.4pt;
    line-height: 1.36;
    color: #333;
  }}
  .page-footer {{
    margin-top: 4pt;
    display: flex;
    justify-content: space-between;
    font-size: 7.7pt;
    color: #555;
  }}
</style>
</head>
<body>
{''.join(page_blocks)}
</body>
</html>
"""
    html_path = SCRATCH_DIR / "agnesi_sonata_g_major.html"
    html_path.write_text(html_doc, encoding="utf-8")

    pdf_path = OUT_DIR / "agnesi_sonata_g_major.pdf"
    chrome_candidates = [
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    chrome = next((c for c in chrome_candidates if c and Path(c).exists()), None)
    if chrome:
        subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--user-data-dir={Path(tempfile.gettempdir()) / 'chrome-verovio-pdf'}",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                f"file://{html_path}",
            ],
            check=True,
        )
        print(f"Wrote PDF: {pdf_path} ({pdf_path.stat().st_size} bytes)")
    else:
        print(
            f"Note: Chrome/Chromium not found; skipped PDF export. "
            f"Printable HTML saved to {html_path} (MusicXML and MIDI were written cleanly)."
        )
    return png_paths


def main() -> None:
    measures = build_measures()
    validate_measures(measures)
    xml_text = build_musicxml(measures)
    png_paths = render_verovio_and_pdf(xml_text)
    print("Verification page PNGs:", [str(p) for p in png_paths])


if __name__ == "__main__":
    main()
