"""Unit tests for the unified Plaine & Easie Code parser (v3)."""
import math
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "src"))

from rism_attribution.pae import infer_key_from_sig, parse_pae


def test_c_major_scale_and_octaves():
    # C4 D4 E4 F4 G4 A4 B4 C5
    p = parse_pae("4'CDEFGAB''C", clef="G-2", key_sig="", time_sig="c")
    f = p.to_features()
    assert f["parse_ok"]
    assert f["midi_pitches"] == [60, 62, 64, 65, 67, 69, 71, 72]
    assert f["chromatic_intervals"] == [2, 2, 1, 2, 2, 2, 1]
    assert f["diatonic_intervals"] == [1, 1, 1, 1, 1, 1, 1]
    assert f["duration_ratios"] == [0.0] * 7


def test_key_signature_and_barline_accidentals():
    # A major (F#, C#, G#): A4 C#5 C5 (natural in bar 1) / C#5 (reset in bar 2)
    p = parse_pae("4'A''CnC/C", clef="C-1", key_sig="xFCG", time_sig="2/4")
    f = p.to_features()
    assert f["midi_pitches"] == [69, 73, 72, 73]
    assert f["chromatic_intervals"] == [4, -1, 1]
    assert f["diatonic_intervals"] == [2, 0, 0]
    assert infer_key_from_sig("xFCG") == "+3 (A/f#)"


def test_ties_merged_and_grace_notes_separated():
    # Grace note E5 before D5, tied across barline to D5, then C5
    p = parse_pae("q8''E4D+/4D8C", clef="G-2", key_sig="", time_sig="c")
    f = p.to_features()
    # Main notes: D5 (duration 0.5 merged), C5 (duration 0.125)
    assert f["midi_pitches"] == [74, 72]
    assert f["chromatic_intervals"] == [-2]
    assert f["duration_ratios"] == [-2.0]  # 0.125 / 0.5 = 1/4 -> log2 = -2.0
    # Raw includes grace E5 -> D5 -> C5
    assert f["raw_chromatic_intervals"] == [-2, -2]


def test_chords_extract_top_soprano_voice_and_preserve_dots_and_ties():
    # Chords written bottom-up and top-down should both yield top pitch
    p1 = parse_pae("4'C^'E^'G4'D^'F^'A", clef="C-1", key_sig="")
    p2 = parse_pae("4'G^'E^'C4'A^'F^'D", clef="C-1", key_sig="")
    assert p1.to_features()["midi_pitches"] == [67, 69]
    assert p2.to_features()["midi_pitches"] == [67, 69]

    # Bottom-up dotted chord: highest note E5 MUST retain the dotted quarter duration (0.375)
    p_dot = parse_pae("4.'G^''C^E4F", clef="G-2")
    assert [(n.midi, n.duration) for n in p_dot.notes] == [(76, 0.375), (77, 0.25)]

    # Tied chord (+^): E5+^G4+ tied to E5^G4 must NOT split E5 and G4 into sequential notes
    p_tie = parse_pae("4''E+^'G+4''E^'G4''F", clef="G-2")
    assert [(n.midi, n.duration) for n in p_tie.notes] == [(76, 0.5), (77, 0.25)]


def test_measure_repeat_and_bang_repeat():
    p = parse_pae("4'CDEF/i/", clef="G-2")
    assert p.to_features()["midi_pitches"] == [60, 62, 64, 65, 60, 62, 64, 65]

    p2 = parse_pae("!8'CD!f4E", clef="G-2")
    assert p2.to_features()["midi_pitches"] == [60, 62, 60, 62, 64]


def test_transposition_invariance():
    d_maj = parse_pae("4'D8EF4A/G", clef="G-2", key_sig="xFC")
    f_maj = parse_pae("4'F8GA4''C/'B", clef="C-1", key_sig="bB")
    assert d_maj.to_features()["chromatic_intervals"] == f_maj.to_features()["chromatic_intervals"]
    assert d_maj.to_features()["duration_ratios"] == f_maj.to_features()["duration_ratios"]


def test_sticky_dotted_rhythm_matches_verovio():
    # Official PAEC / Verovio rule: 4.'CDE -> ALL notes dotted quarter until new duration
    p = parse_pae("4.'CD8E", clef="G-2")
    assert [n.duration for n in p.notes] == [0.375, 0.375, 0.125]

    p_bar = parse_pae("4.'CD/EF", clef="G-2")
    assert [n.duration for n in p_bar.notes] == [0.375, 0.375, 0.375, 0.375]


def test_multi_digit_rhythmic_group_cycling():
    # 8.6{'ADEF} -> alternating dotted eighth (0.1875) and sixteenth (0.0625)
    p1 = parse_pae("8.6{'ADEF}", clef="G-2")
    assert [n.duration for n in p1.notes] == [0.1875, 0.0625, 0.1875, 0.0625]

    # {866'DFA} -> 0.125, 0.0625, 0.0625
    p2 = parse_pae("{866'DFA}", clef="G-2")
    assert [n.duration for n in p2.notes] == [0.125, 0.0625, 0.0625]

    # 68.{'FA}'BC -> 0.0625, 0.1875, 0.0625, 0.1875
    p3 = parse_pae("68.{'FA}'BC", clef="G-2")
    assert [n.duration for n in p3.notes] == [0.0625, 0.1875, 0.0625, 0.1875]

    # 24'EFG -> 0.5, 0.25, 0.5
    p4 = parse_pae("24'EFG", clef="G-2")
    assert [n.duration for n in p4.notes] == [0.5, 0.25, 0.5]

    # Rest inside rhythmic pattern advances cycle index
    p5 = parse_pae("8.6'C-DE", clef="G-2")
    assert [n.duration for n in p5.notes] == [0.1875, 0.1875, 0.0625]
    # C (0.1875) + rest (0.0625) -> IOI = 0.25
    assert math.isclose(p5.notes[0].ioi, 0.25)


def test_unmarked_triplets_prefix_triplets_and_nested_fermatas():
    # Unmarked 3-note triplet: 8('GFE)4D
    p1 = parse_pae("8('GFE)4D", clef="G-2")
    assert all(math.isclose(p1.notes[k].duration, 0.125 * 2 / 3) for k in range(3))
    assert math.isclose(p1.notes[3].duration, 0.25)

    # Prefix triplet: (3{8'CDE})4F
    p2 = parse_pae("(3{8'CDE})4F", clef="G-2")
    assert all(math.isclose(p2.notes[k].duration, 0.125 * 2 / 3) for k in range(3))
    assert math.isclose(p2.notes[3].duration, 0.25)

    # RISM 32nd-note unmarked triplet: {(3DEF)}4G (3 is duration 32nd, NOT prefix marker!)
    p3 = parse_pae("{(3'DEF)}4G", clef="G-2")
    assert all(math.isclose(p3.notes[k].duration, 0.03125 * 2 / 3) for k in range(3))
    assert math.isclose(p3.notes[3].duration, 0.25)

    # Fermata on single note: 4'C(D)E must NOT be scaled as tuplet
    p4 = parse_pae("4'C(D)E", clef="G-2")
    assert [n.duration for n in p4.notes] == [0.25, 0.25, 0.25]

    # Nested fermata inside tuplet: 8('C(D)E;3)4F
    p5 = parse_pae("8('C(D)E;3)4F", clef="G-2")
    assert all(math.isclose(p5.notes[k].duration, 0.125 * 2 / 3) for k in range(3))
    assert math.isclose(p5.notes[3].duration, 0.25)


def test_grace_note_running_duration_propagation():
    # q8''DC'BA -> grace D is 8th, AND subsequent main notes C, B, A inherit 8th duration
    p1 = parse_pae("q8''DC'BA", clef="G-2")
    main1 = [n for n in p1.notes if not n.is_grace]
    assert [n.midi for n in main1] == [72, 71, 69]
    assert [n.duration for n in main1] == [0.125, 0.125, 0.125]

    # g8''DC'BA also propagates running duration
    p2 = parse_pae("g8''DC'BA", clef="G-2")
    main2 = [n for n in p2.notes if not n.is_grace]
    assert [n.duration for n in main2] == [0.125, 0.125, 0.125]


def test_tighter_inline_clef_and_keysig_regexes():
    # %C-14'C must NOT swallow '4'; %F-4DEF must NOT swallow 'DEF'
    p1 = parse_pae("8'G%C-14'C", clef="G-2")
    assert [(n.midi, n.duration) for n in p1.notes] == [(67, 0.125), (60, 0.25)]

    p2 = parse_pae("4'C%F-4DEF", clef="G-2")
    assert [n.midi for n in p2.notes] == [60, 62, 64, 65]

    # $bBD must parse $bB and leave pitch 'D' intact (D is not next flat after B)
    p3 = parse_pae("4'C$bBD", clef="G-2")
    assert [n.midi for n in p3.notes] == [60, 62]


def test_rest_aware_ioi_prevents_bernasconi_graupner_collapse():
    # Bernasconi symphony: 4''F4-4FF/4F4-4F4-/
    bern = parse_pae("4''F4-4FF/4F4-4F4-/", clef="G-2", key_sig="bB", time_sig="c")
    # Graupner tenor: =5/'8DDDDDD (leading whole-measure rest ignored)
    graup = parse_pae("=5/'8DDDDDD", clef="C-4", key_sig="", time_sig="c")

    bf = bern.to_features()
    gf = graup.to_features()
    # Leading rests ignored -> Graupner has flat 0.0 ratios
    assert gf["duration_ratios"] == [0.0, 0.0, 0.0, 0.0, 0.0]
    # Bernasconi IOIs: [0.5, 0.25, 0.25, 0.5, 0.25] -> ratios [-1.0, 0.0, 1.0, -1.0]
    assert bf["duration_ratios"] == [-1.0, 0.0, 1.0, -1.0]
    assert bf["duration_ratios"] != gf["duration_ratios"][:4]


def test_dataset_features_match_current_parser():
    """Every stored Breitkopf JSONL record must match the current PAEC parser."""
    import json

    vol_dir = _ROOT / "catalogs" / "breitkopf" / "volumes"
    if not vol_dir.exists():
        vol_dir = _ROOT / "data" / "breitkopf" / "extracted"
    if not vol_dir.exists():
        return

    jsonl_files = sorted(vol_dir.glob("*.jsonl"))
    assert len(jsonl_files) == 22

    checked = 0
    for path in jsonl_files:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                notat = rec.get("notation") or {}
                feats = rec.get("features") or rec.get("search_features") or {}
                clef = notat.get("clef") or rec.get("clef") or "G-2"
                key_sig = notat.get("key_sig") if notat.get("key_sig") is not None else (rec.get("key_sig") or "")
                time_sig = notat.get("time_sig") if notat.get("time_sig") is not None else (rec.get("time_sig") or "")
                pae_soprano = notat.get("pae_soprano") if notat.get("pae_soprano") is not None else (rec.get("pae_soprano") or "")

                expected = parse_pae(pae_soprano, clef=clef, key_sig=key_sig, time_sig=time_sig).to_features()
                rid = rec.get("id")
                assert feats.get("inferred_key") == infer_key_from_sig(key_sig), f"{rid}: inferred_key mismatch"
                assert feats.get("note_count") == expected["note_count"], f"{rid}: note_count mismatch"
                assert feats.get("midi_pitches") == expected["midi_pitches"], f"{rid}: midi_pitches mismatch"
                assert feats.get("chromatic_intervals") == expected["chromatic_intervals"], f"{rid}: chromatic_intervals mismatch"
                assert feats.get("diatonic_intervals") == expected["diatonic_intervals"], f"{rid}: diatonic_intervals mismatch"
                assert feats.get("duration_ratios") == expected["duration_ratios"], f"{rid}: duration_ratios mismatch"
                checked += 1

    assert checked == 11868
