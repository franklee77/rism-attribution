"""Unified Plaine & Easie Code (PAEC) parser and symbolic feature extractor.

Used identically on both RISM (MARC 031) and extracted Breitkopf incipits so
interval, diatonic, and rest-aware rhythmic (IOI) representations are guaranteed
compatible with each other and with Verovio MEI semantics.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

LETTER_TO_SEMITONE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
LETTER_TO_DIATONIC = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}

DURATION_MAP = {
    "0": 4.0,       # longa
    "9": 2.0,       # breve
    "1": 1.0,       # whole
    "2": 0.5,       # half
    "4": 0.25,      # quarter
    "8": 0.125,     # eighth
    "6": 0.0625,    # sixteenth
    "3": 0.03125,   # thirty-second
    "5": 0.015625,  # sixty-fourth
    "7": 0.0078125, # 128th
}

SHARP_ORDER = "FCGDAEB"
FLAT_ORDER = "BEADGCF"


@dataclass
class ParsedNote:
    midi: int
    diatonic: int
    duration: float
    letter: str
    accidental: int
    octave: int
    is_grace: bool = False
    is_chord_top: bool = False
    rest_after: float = 0.0

    @property
    def ioi(self) -> float:
        """Inter-onset interval: sounding duration + intervening rests before next pitched note."""
        return self.duration + self.rest_after


@dataclass
class ParsedIncipit:
    clef: str
    key_sig: str
    time_sig: str
    pae: str
    notes: List[ParsedNote] = field(default_factory=list)
    parse_ok: bool = True
    warnings: List[str] = field(default_factory=list)
    measures: List[Tuple[float, bool]] = field(default_factory=list)
    # Each entry in measures: (total_duration_in_whole_notes, has_complex_construct)

    def _extract_vectors(
        self, notes: List[ParsedNote], use_ioi: bool = True
    ) -> Tuple[List[int], List[int], List[int], List[int], List[float]]:
        midis = [n.midi for n in notes]
        diat = [n.diatonic for n in notes]
        chrom_iv = [midis[i + 1] - midis[i] for i in range(len(midis) - 1)]
        diat_iv = [diat[i + 1] - diat[i] for i in range(len(diat) - 1)]
        dur_ratios: List[float] = []
        for i in range(len(notes) - 1):
            d1 = notes[i].ioi if use_ioi else notes[i].duration
            d2 = notes[i + 1].ioi if use_ioi else notes[i + 1].duration
            if d1 > 0 and d2 > 0:
                dur_ratios.append(round(math.log2(d2 / d1), 2))
            else:
                dur_ratios.append(0.0)
        return midis, chrom_iv, diat_iv, diat, dur_ratios

    def raw_interval_vectors(self) -> Tuple[List[int], List[int], List[float]]:
        """Return aligned (raw_chrom_iv, raw_diat_iv, raw_dur_ratios) across all notes incl. graces."""
        _, all_chrom, all_diat, _, all_dur = self._extract_vectors(self.notes, use_ioi=False)
        return all_chrom, all_diat, all_dur

    def to_features(self) -> dict:
        main_notes = [n for n in self.notes if not n.is_grace]
        _, all_chrom, all_diat, _, _ = self._extract_vectors(self.notes, use_ioi=True)
        main_midis, main_chrom, main_diat, _, main_dur = self._extract_vectors(main_notes, use_ioi=True)
        return {
            "note_count": len(main_notes),
            "total_note_count": len(self.notes),
            "midi_pitches": main_midis,
            "chromatic_intervals": main_chrom,
            "diatonic_intervals": main_diat,
            "duration_ratios": main_dur,
            "raw_chromatic_intervals": all_chrom,
            "raw_diatonic_intervals": all_diat,
            "parse_ok": self.parse_ok,
        }


def normalize_pae_for_verovio(pae: str) -> str:
    """Auto-normalize harmless PAEC syntax quirks so parse_pae and Verovio agree cleanly.

    Normalizations performed (preserving identical musical semantics):
    1. Mid-incipit clef changes (%F-4, %C-1, %G-2, %C-3, %C-4, etc.):
       Ensure a single space follows the clef token when followed by non-space
       (e.g. ``%F-4,AE`` -> ``%F-4 ,AE``).
    2. Beam-end ties: move ``+`` inside the beam immediately after the note
       letter (e.g. ``{6''B3GA8A}+`` -> ``{6''B3GA8A+}``).
    3. Tuplet duration placement:
       - Explicit ``;N)`` tuplets with duration inside ``(`` or ``({``:
         move duration before ``(`` (e.g. ``({8GF'''D};3)`` -> ``8({GF'''D};3)``,
         ``(6AGF;3)`` -> ``6(AGF;3)``).
       - Prefix-3 tuplets written ``(3{8...})`` or ``(38...)`` (ONLY when ``3`` is
         immediately followed by a duration digit or ``{`` + duration digit and
         has no ``;N`` suffix, preserving RISM 32nd-note triplets like ``(3FED)``):
         rewrite to ``8({...};3)`` / ``8(...;3)``.
    """
    if not pae:
        return ""
    s = pae.strip()

    # 1. Mid-incipit clef change must be followed by a space for Verovio
    s = re.sub(r"(%[GCFgcf][+-]?\d)(?=\S)", r"\1 ", s)

    # 2. Tie '+' placed immediately after closing beam '}' -> move inside beam
    s = re.sub(r"([A-Ga-g])(t?)\}\+", r"\1+\2}", s)

    # 3a. Explicit ';N)' tuplets: move duration before '(' ONLY if not already preceded by a duration
    s = re.sub(r"(?<![0-9.])\((\{?)([0-9]+\.?)(?=[^()]*;\d+\))", r"\2(\1", s)

    # 3b. Prefix '(38...)' or '(3{8...})' triplet shorthand -> '8(...;3)' / '8({...};3)'
    def _fix_prefix_triplet(m: re.Match) -> str:
        brace, dur, body = m.group(1), m.group(2), m.group(3)
        if ";" in body:
            return m.group(0)
        return f"{dur}({brace}{body};3)"

    s = re.sub(r"(?<![0-9.])\(3(\{?)([0-9]+\.?)([^()]+)\)", _fix_prefix_triplet, s)

    return s


def parse_key_signature(key_sig: str) -> dict:
    """Parse PAEC key signature ($n), e.g. 'xFCG', 'bBEA', '[xF]', 'xFCnC' -> {letter: acc}."""
    acc = {k: 0 for k in LETTER_TO_SEMITONE}
    if not key_sig:
        return acc
    s = key_sig.strip().replace("[", "").replace("]", "")
    sign: Optional[int] = None
    for ch in s:
        if ch == "x":
            sign = 1
        elif ch == "b":
            sign = -1
        elif ch == "n":
            sign = 0
        elif ch in acc and sign is not None:
            acc[ch] = sign
    return acc


def infer_key_from_sig(key_sig: str) -> str:
    """Return canonical sharp/flat count label (e.g. '+3 (A/f#)', '-1 (F/d)')."""
    acc = parse_key_signature(key_sig)
    sharps = sum(1 for v in acc.values() if v > 0)
    flats = sum(1 for v in acc.values() if v < 0)
    major_sharps = ["C", "G", "D", "A", "E", "B", "F#", "C#"]
    minor_sharps = ["a", "e", "b", "f#", "c#", "g#", "d#", "a#"]
    major_flats = ["C", "F", "Bb", "Eb", "Ab", "Db", "Gb", "Cb"]
    minor_flats = ["a", "d", "g", "c", "f", "bb", "eb", "ab"]
    if sharps and not flats and sharps <= 7:
        return f"+{sharps} ({major_sharps[sharps]}/{minor_sharps[sharps]})"
    if flats and not sharps and flats <= 7:
        return f"-{flats} ({major_flats[flats]}/{minor_flats[flats]})"
    if not sharps and not flats:
        return "0 (C/a)"
    return f"custom({key_sig})"


def _expand_bang_repeats(pae: str) -> str:
    """Expand PAEC repetition blocks '! ... !f' (and multiple 'f's)."""
    out = []
    i = 0
    n = len(pae)
    last_block = ""
    while i < n:
        if pae[i] == "!":
            j = pae.find("!", i + 1)
            if j == -1:
                out.append(pae[i + 1 :])
                break
            block = pae[i + 1 : j]
            last_block = block
            out.append(block)
            i = j + 1
            while i < n and pae[i] == "f":
                out.append(block)
                i += 1
        elif pae[i] == "f" and last_block:
            out.append(last_block)
            i += 1
        else:
            out.append(pae[i])
            i += 1
    return "".join(out)


def _default_octave_for_clef(clef: str) -> int:
    # Official PAEC/Verovio rule: initial default octave before any ' or , is always 4 (').
    return 4


def _match_inline_keysig(s: str, start: int) -> Tuple[str, int]:
    """Match a mid-incipit $keysig strictly by valid circle-of-fifths letter order.

    Prevents swallowing unspaced pitch letters (e.g. ``$bBD`` matches ``$bB``
    leaving pitch ``D`` intact).
    Returns (keysig_content, end_index).
    """
    n = len(s)
    i = start + 1  # skip '$'
    if i >= n:
        return "", i
    bracketed = False
    if s[i] == "[":
        bracketed = True
        i += 1
    content_start = i
    if i < n and s[i] == "x":
        i += 1
        order_idx = 0
        while i < n and order_idx < len(SHARP_ORDER) and s[i] == SHARP_ORDER[order_idx]:
            i += 1
            order_idx += 1
    elif i < n and s[i] == "b":
        i += 1
        order_idx = 0
        while i < n and order_idx < len(FLAT_ORDER) and s[i] == FLAT_ORDER[order_idx]:
            i += 1
            order_idx += 1
    elif i < n and s[i] == "n":
        i += 1
        if bracketed:
            while i < n and s[i] in "ABCDEFG":
                i += 1
    ks = s[content_start:i]
    if bracketed and i < n and s[i] == "]":
        i += 1
    return ks, i


def _find_matching_paren(s: str, open_idx: int) -> int:
    """Find the matching ')' for '(' at open_idx, respecting nested parens (e.g. fermatas)."""
    depth = 0
    for idx in range(open_idx, len(s)):
        c = s[idx]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return idx
    return -1


def _count_tuplet_events(inner: str) -> int:
    """Count top-level rhythmic events (notes/chords and '-' rests) inside a (...) group.

    Excludes grace notes (q, g, qq...r), inline clef/key/time changes, and chord
    continuations (^note).
    """
    cnt = 0
    i = 0
    n = len(inner)
    in_grace_single = False
    in_grace_group = False
    chord_pending = False
    while i < n:
        ch = inner[i]
        if ch == "%":
            m = re.match(r"%[GCFgcf][+-]?\d", inner[i:])
            i += len(m.group(0)) if m else 1
            continue
        if ch == "$":
            _, i = _match_inline_keysig(inner, i)
            continue
        if ch == "@":
            m = re.match(r"@[0-9]+/[0-9]+|@[cCoO][./|]?", inner[i:])
            i += len(m.group(0)) if m else 1
            continue
        if ch == ";":
            m = re.match(r";\d+", inner[i:])
            i += len(m.group(0)) if m else 1
            continue
        if ch == "q":
            if i + 1 < n and inner[i + 1] == "q":
                in_grace_group = True
                i += 2
            else:
                in_grace_single = True
                i += 1
            continue
        if ch == "g":
            in_grace_single = True
            i += 1
            continue
        if ch == "r":
            in_grace_group = False
            i += 1
            continue
        if ch == "^":
            chord_pending = True
            i += 1
            continue
        if ch == "-":
            if not (in_grace_single or in_grace_group):
                cnt += 1
            in_grace_single = False
            chord_pending = False
            i += 1
            continue
        if ch in LETTER_TO_SEMITONE:
            if not (in_grace_single or in_grace_group):
                if not chord_pending:
                    cnt += 1
            in_grace_single = False
            chord_pending = False
            i += 1
            continue
        i += 1
    return cnt


def _tuplet_scale_for_num(tnum: int) -> float:
    if tnum <= 1:
        return 1.0
    if tnum == 2:
        return 3.0 / 2.0
    if tnum == 3:
        return 2.0 / 3.0
    if tnum == 4:
        return 3.0 / 4.0
    if tnum == 5:
        return 4.0 / 5.0
    if tnum == 6:
        return 4.0 / 6.0
    if tnum == 7:
        return 4.0 / 7.0
    if tnum == 9:
        return 8.0 / 9.0
    # General power-of-2 numbase below tnum
    numbase = 1 << (tnum.bit_length() - 1)
    if numbase == tnum:
        numbase = max(1, tnum - 1)
    return float(numbase) / float(tnum)


def parse_pae(
    pae: str,
    clef: str = "G-2",
    key_sig: str = "",
    time_sig: str = "",
) -> ParsedIncipit:
    """Parse a Plaine & Easie Code ($p) string into normalized melodic ParsedNote sequence.

    Rules handled (aligned with Verovio PAEC MEI semantics):
    - Normalization equivalent to normalize_pae_for_verovio before tokenizing
    - Absolute PAEC octave indicators (', '', ''', ,, ,,,), default octave 4
    - Key signature ($n) + barline-scoped accidentals (x, xx, b, bb, n)
    - Tighter mid-incipit clef (%...), key ($...), and meter (@...) changes
    - Sticky dotted durations (4.'CDE -> all three dotted quarters)
    - Multi-digit rhythmic group shorthand cycling (8.6{'ADEF}, {866DFA}, 68.{FA}, 24EF)
    - Ties (+) merged into single melodic onset (incl. tied chords +^), summing durations
    - Chords (^) collapsed to highest melodic pitch, preserving dotted durations across all notes
    - Grace notes (g, q, qq...r) flagged is_grace=True while propagating running duration
    - Measure repeats (i) replaying both notes and rests, and bang-repeat blocks (!... !f)
    - Explicit (;N), unmarked 3-note triplets (GFE), prefix (3{8...}), and nested fermatas (C)
    - Rest-aware inter-onset intervals (rest_after accumulated between pitched notes; leading/trailing ignored)
    """
    result = ParsedIncipit(clef=clef or "", key_sig=key_sig or "", time_sig=time_sig or "", pae=pae or "")
    if not pae or not pae.strip():
        result.parse_ok = False
        result.warnings.append("empty_pae")
        return result

    norm_pae = normalize_pae_for_verovio(pae.strip())
    s = _expand_bang_repeats(norm_pae)
    key_acc = parse_key_signature(key_sig)
    bar_acc: dict = {}  # (letter, octave) -> acc

    octave = _default_octave_for_clef(clef)
    # Running rhythmic pattern: list of (base_dur, dot_mult) cycled across notes/rests
    dur_pattern: List[Tuple[float, float]] = [(0.25, 1.0)]
    dur_idx = 0

    pending_acc: Optional[int] = None
    in_grace_single = False
    in_grace_group = False
    grace_dur_override: Optional[float] = None
    tie_next = False
    tie_carry_acc: Optional[Tuple[str, int, int]] = None  # (letter, octave, acc)
    chord_has_tie = False

    # Chord accumulation
    chord_pending = False
    chord_notes: List[ParsedNote] = []
    chord_slot_dur: Optional[float] = None

    # Rest accumulation between consecutive non-grace pitched notes (for IOI)
    pending_rest_after_last_note = 0.0
    last_main_note: Optional[ParsedNote] = None

    # Measure repeat buffer & measure duration tracking
    # Event tuple: ("note", ParsedNote) or ("rest", float)
    prev_measure_events: List[Tuple[str, object]] = []
    cur_measure_events: List[Tuple[str, object]] = []
    cur_measure_dur = 0.0
    cur_measure_complex = False

    # Tuplet scaling stack
    tuplet_stack: List[float] = []

    def current_tuplet_scale() -> float:
        scale = 1.0
        for f in tuplet_stack:
            scale *= f
        return scale

    def next_pattern_dur() -> float:
        nonlocal dur_idx
        base, mult = dur_pattern[dur_idx % len(dur_pattern)]
        dur_idx += 1
        return base * mult

    def flush_chord():
        nonlocal chord_notes, chord_slot_dur, tie_next, tie_carry_acc, chord_has_tie
        nonlocal pending_rest_after_last_note, last_main_note
        nonlocal cur_measure_dur, cur_measure_complex
        if not chord_notes:
            chord_slot_dur = None
            return
        best = max(chord_notes, key=lambda n: (n.midi, n.diatonic))
        if len(chord_notes) > 1:
            best.is_chord_top = True
            cur_measure_complex = True

        if not best.is_grace:
            cur_measure_dur += best.duration
            if tie_next and last_main_note is not None and last_main_note.midi == best.midi:
                # Tied continuation merges into previous onset; any rest wasn't between distinct onsets
                last_main_note.duration += best.duration
                cur_measure_complex = True
                tie_next = False
                tie_carry_acc = None
                cur_measure_events.append(("note", best))
            else:
                if last_main_note is not None and pending_rest_after_last_note > 0.0:
                    last_main_note.rest_after += pending_rest_after_last_note
                pending_rest_after_last_note = 0.0
                result.notes.append(best)
                last_main_note = best
                cur_measure_events.append(("note", best))
                tie_next = False
                tie_carry_acc = None
        else:
            result.notes.append(best)

        if chord_has_tie:
            tie_carry_acc = (best.letter, best.octave, best.accidental)
            tie_next = True
            cur_measure_complex = True
            chord_has_tie = False

        chord_notes = []
        chord_slot_dur = None

    i = 0
    n = len(s)
    while i < n:
        ch = s[i]

        # Whitespace
        if ch.isspace():
            i += 1
            continue

        # Barline / double bar / repeat barline
        if ch == "/":
            flush_chord()
            while i < n and s[i] in "/:":
                i += 1
            if cur_measure_events or cur_measure_dur > 0:
                result.measures.append((round(cur_measure_dur, 6), cur_measure_complex))
                prev_measure_events = list(cur_measure_events)
                cur_measure_events = []
                cur_measure_dur = 0.0
                cur_measure_complex = False
            bar_acc.clear()
            continue

        # Mid-incipit clef (%G-2, %F-4, %C-1, etc.) — tight regex so unspaced digits/pitches aren't swallowed
        if ch == "%":
            flush_chord()
            m = re.match(r"%[GCFgcf][+-][1-5]", s[i:])
            if not m:
                m = re.match(r"%[GCFgcf][+-]?\d", s[i:])
            if m:
                i += len(m.group(0))
            else:
                i += 1
            continue

        # Mid-incipit key signature ($xFC, $bB, etc.) — strict circle-of-fifths order
        if ch == "$":
            flush_chord()
            ks, next_i = _match_inline_keysig(s, i)
            if next_i > i + 1:
                key_acc = parse_key_signature(ks)
                bar_acc.clear()
                i = next_i
            else:
                i += 1
            continue

        # Mid-incipit time signature (@3/4, @c/, @c, @o)
        if ch == "@":
            flush_chord()
            m = re.match(r"@[0-9]+/[0-9]+|@[cCoO][./|]?", s[i:])
            if m:
                i += len(m.group(0))
                cur_measure_complex = True
            else:
                i += 1
            continue

        # Whole-measure rest (= or =4)
        if ch == "=":
            flush_chord()
            m = re.match(r"=\d*", s[i:])
            i += len(m.group(0)) if m else 1
            cur_measure_complex = True
            continue

        # Measure repeat ('i')
        if ch == "i":
            flush_chord()
            if prev_measure_events:
                for etype, payload in prev_measure_events:
                    if etype == "note":
                        pn: ParsedNote = payload  # type: ignore[assignment]
                        if last_main_note is not None and pending_rest_after_last_note > 0.0:
                            last_main_note.rest_after += pending_rest_after_last_note
                        pending_rest_after_last_note = 0.0
                        dup = ParsedNote(
                            midi=pn.midi,
                            diatonic=pn.diatonic,
                            duration=pn.duration,
                            letter=pn.letter,
                            accidental=pn.accidental,
                            octave=pn.octave,
                            is_grace=False,
                            is_chord_top=pn.is_chord_top,
                            rest_after=0.0,
                        )
                        result.notes.append(dup)
                        last_main_note = dup
                        cur_measure_events.append(("note", dup))
                        cur_measure_dur += dup.duration
                    elif etype == "rest":
                        rdur: float = payload  # type: ignore[assignment]
                        if last_main_note is not None:
                            pending_rest_after_last_note += rdur
                        cur_measure_events.append(("rest", rdur))
                        cur_measure_dur += rdur
            i += 1
            continue

        # Grace note prefixes: qq ... r, q, g
        if ch == "q":
            flush_chord()
            if i + 1 < n and s[i + 1] == "q":
                in_grace_group = True
                i += 2
            else:
                in_grace_single = True
                i += 1
            continue
        if ch == "g":
            flush_chord()
            in_grace_single = True
            i += 1
            continue
        if ch == "r":
            flush_chord()
            in_grace_group = False
            grace_dur_override = None
            i += 1
            continue

        # Tie (+) — defer flush_chord() when immediately followed by '^' (+^ tied chords!)
        if ch == "+":
            j = i + 1
            while j < n and s[j].isspace():
                j += 1
            if j < n and s[j] == "^":
                chord_has_tie = True
                i += 1
                continue
            if chord_notes:
                best = max(chord_notes, key=lambda nt: (nt.midi, nt.diatonic))
                tie_carry_acc = (best.letter, best.octave, best.accidental)
            flush_chord()
            if last_main_note is not None and tie_carry_acc is None:
                tie_carry_acc = (last_main_note.letter, last_main_note.octave, last_main_note.accidental)
            tie_next = True
            cur_measure_complex = True
            i += 1
            continue

        # Chord joiner (^)
        if ch == "^":
            chord_pending = True
            i += 1
            continue

        # Tuplets / fermatas: (...;N), unmarked 3-note triplets (GFE), fermatas (C)
        if ch == "(":
            close_idx = _find_matching_paren(s, i)
            scale = 1.0
            if close_idx != -1:
                inner = s[i + 1 : close_idx]
                m_semi = re.search(r";(\d+)$", inner)
                if m_semi:
                    tnum = int(m_semi.group(1))
                    scale = _tuplet_scale_for_num(tnum)
                else:
                    ev_cnt = _count_tuplet_events(inner)
                    if ev_cnt == 3:
                        scale = 2.0 / 3.0
                    elif ev_cnt == 6:
                        scale = 4.0 / 6.0
                    elif ev_cnt == 5:
                        scale = 4.0 / 5.0
                    elif ev_cnt == 7:
                        scale = 4.0 / 7.0
                    # ev_cnt == 1 is a fermata (scale = 1.0)
            if scale != 1.0:
                cur_measure_complex = True
            tuplet_stack.append(scale)
            i += 1
            continue

        if ch == ";":
            m = re.match(r";\d+", s[i:])
            i += len(m.group(0)) if m else 1
            continue

        if ch == ")":
            if tuplet_stack:
                tuplet_stack.pop()
            i += 1
            continue

        # Octave indicators: ''' = 6, '' = 5, ' = 4, , = 3, ,, = 2, ,,, = 1
        if ch == "'":
            cnt = 0
            while i < n and s[i] == "'":
                cnt += 1
                i += 1
            octave = 3 + cnt
            continue

        if ch == ",":
            cnt = 0
            while i < n and s[i] == ",":
                cnt += 1
                i += 1
            octave = 4 - cnt
            continue

        # Accidentals: x, xx, b, bb, n
        if ch == "x":
            if i + 1 < n and s[i + 1] == "x":
                pending_acc = 2
                i += 2
            else:
                pending_acc = 1
                i += 1
            continue
        if ch == "b":
            if i + 1 < n and s[i + 1] == "b":
                pending_acc = -2
                i += 2
            else:
                pending_acc = -1
                i += 1
            continue
        if ch == "n":
            pending_acc = 0
            i += 1
            continue

        # Duration digits & dots — parse maximal contiguous rhythmic pattern (e.g. 8.6, 866, 68., 24, 4.)
        if ch in DURATION_MAP:
            flush_chord()
            new_pat: List[Tuple[float, float]] = []
            while i < n and s[i] in DURATION_MAP:
                dval = DURATION_MAP[s[i]]
                i += 1
                dots = 0
                while i < n and s[i] == ".":
                    dots += 1
                    i += 1
                dot_mult = 2.0 - (0.5 ** dots) if dots > 0 else 1.0
                new_pat.append((dval, dot_mult))
            # Always update running dur_pattern (even on q8 / g8 / qq8 to match Verovio MEI!)
            dur_pattern = new_pat
            dur_idx = 0
            if in_grace_single or in_grace_group:
                grace_dur_override = new_pat[0][0] * new_pat[0][1]
            continue

        if ch == ".":
            dots = 0
            while i < n and s[i] == ".":
                dots += 1
                i += 1
            dot_mult = 2.0 - (0.5 ** dots)
            # Apply dot to current running pattern slot
            base0 = dur_pattern[dur_idx % len(dur_pattern)][0]
            dur_pattern = [(base0, dot_mult)]
            dur_idx = 0
            continue

        # Rest (-) — advances rhythmic cycle and accumulates IOI rest duration after last pitched note
        if ch == "-":
            flush_chord()
            rdur = next_pattern_dur() * current_tuplet_scale()
            if last_main_note is not None:
                pending_rest_after_last_note += rdur
            cur_measure_events.append(("rest", rdur))
            cur_measure_dur += rdur
            pending_acc = None
            in_grace_single = False
            tie_next = False
            tie_carry_acc = None
            i += 1
            continue

        # Pitch letter A-G
        if ch in LETTER_TO_SEMITONE:
            if not chord_pending:
                flush_chord()
            is_chord_cont = chord_pending
            chord_pending = False

            is_grace = in_grace_single or in_grace_group
            if pending_acc is not None:
                acc = pending_acc
                if not is_grace:
                    bar_acc[(ch, octave)] = acc
                pending_acc = None
            elif tie_next and tie_carry_acc and tie_carry_acc[0] == ch and tie_carry_acc[1] == octave:
                acc = tie_carry_acc[2]
            elif (ch, octave) in bar_acc:
                acc = bar_acc[(ch, octave)]
            else:
                acc = key_acc.get(ch, 0)

            midi = (octave + 1) * 12 + LETTER_TO_SEMITONE[ch] + acc
            diatonic = octave * 7 + LETTER_TO_DIATONIC[ch]

            if is_grace:
                dur = grace_dur_override if grace_dur_override is not None else 0.0625
            else:
                if is_chord_cont and chord_slot_dur is not None:
                    # Preserve exact duration & dot across all notes in a chord (e.g. 4.'G^''C^E)
                    dur = chord_slot_dur
                else:
                    dur = next_pattern_dur() * current_tuplet_scale()
                    chord_slot_dur = dur

            note = ParsedNote(
                midi=midi,
                diatonic=diatonic,
                duration=dur,
                letter=ch,
                accidental=acc,
                octave=octave,
                is_grace=is_grace,
            )
            chord_notes.append(note)

            if in_grace_single:
                flush_chord()
                in_grace_single = False
                grace_dur_override = None

            i += 1
            continue

        # Ignore beams ({}), trills (t), brackets, etc.
        i += 1

    flush_chord()
    if cur_measure_events or cur_measure_dur > 0:
        result.measures.append((round(cur_measure_dur, 6), cur_measure_complex))
    if not result.notes:
        result.parse_ok = False
        result.warnings.append("no_notes_parsed")
    return result
