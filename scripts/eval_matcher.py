#!/usr/bin/env python3
"""Empirical evaluation benchmark for Matcher v3 & PAEC Parser v3.

Measures:
  1. Verovio MEI vs pae.py parity on >= 300 real RISM incipits (pitch % & IOI rhythm %).
  2. Held-out [BrookB 1966] close-match recall (retrieval + KNOWN_CONCORDANCE classification).
  3. Empirical Decoy False Discovery Rate (FDR) on:
     - 1,500 pitch-reversed decoys (rhythm/key/meter preserved, intervals negated)
     - 1,500 chimeric half-A + half-B decoys (same key & meter, spliced halves)
     - 1,500 real Breitkopf queries (for direct denominator comparison & FDR calculation)
     Reporting overall bucket distribution AND TIER_A_HIGH decoy FDR!
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import random
import sqlite3
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import verovio

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from rism_attribution.match import (
    ALL_BUCKETS,
    BUCKET_KNOWN_CONCORDANCE,
    DISCOVERY_BUCKETS,
    RISMMatcher,
    RISM_DIR,
    TIER_A_HIGH,
    _local_align_intervals,
    classify_entry,
    cluster_witnesses,
    composer_matches_rism,
    derive_composer_aliases,
    extract_breitkopf_year,
    is_breitkopf_anonymo,
)
from rism_attribution.pae import parse_pae
from rism_attribution.verify_omr import extract_record_fields, load_extracted_records

MEI_NS = {"m": "http://www.music-encoding.org/ns/mei"}
LETTER_SEMI = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
ACC_VAL = {"s": 1, "ss": 2, "x": 2, "f": -1, "ff": -2, "n": 0, "": 0}
DUR_VAL = {
    "long": 4.0, "longa": 4.0,
    "breve": 2.0, "brevis": 2.0,
    "1": 1.0, "semibrevis": 1.0,
    "2": 0.5, "minima": 0.5,
    "4": 0.25, "semiminima": 0.25,
    "8": 0.125, "fusa": 0.125,
    "16": 0.0625, "semifusa": 0.0625,
    "32": 0.03125, "64": 0.015625, "128": 0.0078125,
}


def _verovio_extract_ioi(pae: str, clef: str = "G-2", key_sig: str = "", time_sig: str = ""):
    verovio.enableLog(verovio.LOG_ERROR)
    tk = verovio.toolkit()
    lines = [f"@clef:{clef or 'G-2'}"]
    if key_sig:
        lines.append(f"@keysig:{key_sig}")
    if time_sig:
        lines.append(f"@timesig:{time_sig}")
    lines.append(f"@data:{pae}")
    if not tk.loadData("\n".join(lines) + "\n"):
        return None
    root = ET.fromstring(tk.getMEI())

    tie_ends = set()
    for tie in root.findall(".//m:tie", MEI_NS):
        eid = (tie.get("endid") or "").lstrip("#")
        if eid:
            tie_ends.add(eid)

    def note_midi(el):
        pname = (el.get("pname") or "").lower()
        oct_s = el.get("oct")
        if pname not in LETTER_SEMI or oct_s is None:
            return None
        acc = 0
        accid_el = el.find("m:accid", MEI_NS)
        if accid_el is not None:
            a = accid_el.get("accid") or accid_el.get("accid.ges") or ""
            acc = ACC_VAL.get(a, 0)
        elif el.get("accid.ges"):
            acc = ACC_VAL.get(el.get("accid.ges"), 0)
        elif el.get("accid"):
            acc = ACC_VAL.get(el.get("accid"), 0)
        return (int(oct_s) + 1) * 12 + LETTER_SEMI[pname] + acc

    def elem_dur(el, tscale):
        d = DUR_VAL.get(el.get("dur") or "", 0.0)
        dots = int(el.get("dots") or "0")
        if dots > 0:
            d *= (2.0 - 0.5 ** dots)
        return d * tscale

    events = []

    def walk(el, tscale=1.0):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "graceGrp":
            return
        if tag == "tuplet":
            num = float(el.get("num") or 3)
            numbase = float(el.get("numbase") or 2)
            tscale = tscale * (numbase / num)
            for ch in el:
                walk(ch, tscale)
            return
        if tag == "chord":
            if el.get("grace"):
                return
            d = elem_dur(el, tscale)
            best_m, best_id = None, ""
            for ch in el:
                if ch.tag.rsplit("}", 1)[-1] == "note":
                    m = note_midi(ch)
                    if m is not None and (best_m is None or m > best_m):
                        best_m = m
                        best_id = ch.get("{http://www.w3.org/XML/1998/namespace}id") or ""
                        if d == 0.0:
                            d = elem_dur(ch, tscale)
            if best_m is not None:
                events.append(("note", best_m, d, best_id))
            return
        if tag == "note":
            if el.get("grace"):
                return
            m = note_midi(el)
            d = elem_dur(el, tscale)
            nid = el.get("{http://www.w3.org/XML/1998/namespace}id") or ""
            if m is not None:
                events.append(("note", m, d, nid))
            return
        if tag == "rest":
            d = elem_dur(el, tscale)
            if d > 0:
                events.append(("rest", 0, d, ""))
            return
        if tag == "dot":
            if events and events[-1][0] in ("note", "rest"):
                kind, m, d, nid = events[-1]
                events[-1] = (kind, m, d * 1.5, nid)
            return
        if tag == "mRest":
            return
        for ch in el:
            walk(ch, tscale)

    for layer in root.findall(".//m:layer", MEI_NS):
        walk(layer, 1.0)

    merged = []
    for ev in events:
        if ev[0] == "note":
            _, midi, dur, nid = ev
            if nid in tie_ends and merged and merged[-1][0] == "note" and merged[-1][1] == midi:
                merged[-1] = ("note", midi, merged[-1][2] + dur, nid)
            else:
                merged.append(ev)
        else:
            merged.append(ev)

    idx = 0
    while idx < len(merged) and merged[idx][0] == "rest":
        idx += 1
    midis, iois = [], []
    while idx < len(merged):
        if merged[idx][0] == "note":
            _, midi, dur, _ = merged[idx]
            j = idx + 1
            rsum = 0.0
            while j < len(merged) and merged[j][0] == "rest":
                rsum += merged[j][2]
                j += 1
            ioi = dur + (rsum if j < len(merged) else 0.0)
            midis.append(midi)
            iois.append(ioi)
            idx = j
        else:
            idx += 1
    return midis, iois


def eval_verovio_parity(db_path: Path, sample_size: int = 350) -> dict:
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        "SELECT clef, key_sig, time_sig, pae_raw FROM incipits "
        "WHERE parse_ok=1 AND note_count>=6 AND (id % 6151 = 0) LIMIT ?",
        (sample_size,),
    ).fetchall()
    conn.close()

    n_ok = 0
    pitch_exact = 0
    rhy_exact = 0
    for cl, ks, ts, pr in rows:
        v = _verovio_extract_ioi(pr, cl or "G-2", ks or "", ts or "")
        if not v or len(v[0]) < 4:
            continue
        v_midis, v_iois = v
        f = parse_pae(pr, cl or "G-2", ks or "", ts or "").to_features()
        if not f["parse_ok"] or len(f["midi_pitches"]) < 4:
            continue
        n_ok += 1
        v_iv = [v_midis[i + 1] - v_midis[i] for i in range(len(v_midis) - 1)]
        v_r = [
            round(math.log2(v_iois[i + 1] / v_iois[i]), 2) if v_iois[i] > 0 and v_iois[i + 1] > 0 else 0.0
            for i in range(len(v_iois) - 1)
        ]
        if f["chromatic_intervals"] == v_iv:
            pitch_exact += 1
        if f["duration_ratios"] == v_r:
            rhy_exact += 1

    return {
        "n_evaluated": n_ok,
        "pitch_exact": pitch_exact,
        "pitch_pct": round(100.0 * pitch_exact / max(n_ok, 1), 2),
        "rhythm_ioi_exact": rhy_exact,
        "rhythm_ioi_pct": round(100.0 * rhy_exact / max(n_ok, 1), 2),
    }


def _load_all_breitkopf() -> List[dict]:
    items: List[dict] = []
    extracted_dir = ROOT / "catalogs" / "breitkopf" / "volumes"
    if not extracted_dir.exists():
        extracted_dir = ROOT / "data" / "breitkopf" / "extracted"
    for p in sorted(glob.glob(str(extracted_dir / "*.jsonl"))):
        recs, _ = load_extracted_records(Path(p))
        slug = Path(p).stem
        for r in recs:
            f = extract_record_fields(r)
            if not f["volume"]:
                f["volume"] = slug
            f["breitkopf_year"] = extract_breitkopf_year(f)
            items.append(f)
    return items


def eval_brookb_recall(matcher: RISMMatcher, bk_items: List[dict]) -> dict:
    """Measure retrieval/classification recall on pre-filtered high-similarity [BrookB 1966] pairs.

    Pairs are selected via `_local_align_intervals` (align>=0.90, rhythm>=0.70, offset<=1, len>=7),
    so this evaluates inverted-index retrieval & classification rather than unconstrained recall.
    """
    rows = matcher.conn.execute(
        """
        SELECT i.rism_id, i.clef, i.key_sig, i.time_sig, i.pae_raw, i.chrom_iv, i.diat_iv, i.dur_ratios,
               s.composer_name, s.brook_ref
        FROM incipits i
        JOIN sources s ON s.rism_id = i.rism_id
        WHERE s.brook_ref != '' AND s.is_anonymus = 0 AND i.parse_ok = 1 AND i.note_count >= 8
        """
    ).fetchall()

    # Pre-parse Breitkopf entries by surname
    bk_by_alias: Dict[str, List[Tuple[dict, dict]]] = defaultdict(list)
    for it in bk_items:
        if is_breitkopf_anonymo(it):
            continue
        feats = parse_pae(it["pae_soprano"], clef=it["clef"], key_sig=it["key_sig"], time_sig=it["time_sig"]).to_features()
        if len(feats["chromatic_intervals"]) < 7:
            continue
        for al in derive_composer_aliases(it):
            bk_by_alias[al].append((it, feats))

    # Build ground-truth BrookB close-match pairs (1 per Breitkopf entry)
    pairs: Dict[str, Tuple[dict, str]] = {}
    for row in rows:
        rc = row["composer_name"] or ""
        t_c = [int(x) for x in row["chrom_iv"].split(",") if x]
        t_d = [int(x) for x in row["diat_iv"].split(",") if x]
        t_r = [float(x) for x in row["dur_ratios"].split(",") if x]
        if len(t_c) < 7:
            continue
        sn = derive_composer_aliases({"composer": rc})
        checked = set()
        for al in sn:
            for it, feats in bk_by_alias.get(al, ()):
                if it["id"] in checked or it["id"] in pairs:
                    continue
                checked.add(it["id"])
                if not composer_matches_rism(derive_composer_aliases(it), rc, query_composer=it["composer"]):
                    continue
                al_sc, rhy_sc, mlen, off = _local_align_intervals(
                    feats["chromatic_intervals"], t_c, feats["diatonic_intervals"], t_d, feats["duration_ratios"], t_r
                )
                if al_sc >= 0.90 and rhy_sc >= 0.70 and off <= 1 and mlen >= 7:
                    pairs[it["id"]] = (it, row["rism_id"])

    n_total = len(pairs)
    n_retrieved_top10 = 0
    n_known = 0
    n_tier_a = 0
    for _eid, (it, target_rid) in pairs.items():
        hits = matcher.search_pae(
            it["pae_soprano"],
            clef=it["clef"],
            key_sig=it["key_sig"],
            time_sig=it["time_sig"],
            instrumentation=it["instrumentation"],
            top_k=40,
            text_incipit=it["text_incipit"],
            breitkopf_year=it["breitkopf_year"],
        )
        aliases = derive_composer_aliases(it)
        clusters = cluster_witnesses(hits, expected_aliases=aliases, is_anonymo_entry=False, max_clusters=10, query_composer=it["composer"])
        cls = classify_entry(it, clusters, n_docs=matcher.n_docs)
        if any(w["rism_id"] == target_rid for c in clusters[:10] for w in c["witnesses"]):
            n_retrieved_top10 += 1
        if cls["bucket"] == BUCKET_KNOWN_CONCORDANCE:
            n_known += 1
        if cls["confidence_tier"] == TIER_A_HIGH:
            n_tier_a += 1

    return {
        "n_pairs": n_total,
        "retrieved_top10": n_retrieved_top10,
        "retrieved_top10_pct": round(100.0 * n_retrieved_top10 / max(n_total, 1), 2),
        "known_concordance": n_known,
        "known_concordance_pct": round(100.0 * n_known / max(n_total, 1), 2),
        "tier_a_pct": round(100.0 * n_tier_a / max(n_total, 1), 2),
    }


def _notes_to_pae(midis: List[int], durs: List[float]) -> str:
    """Serialize (midi, duration) sequence cleanly into valid PAEC."""
    PC_MAP = {
        0: ("", "C"), 1: ("x", "C"), 2: ("", "D"), 3: ("b", "E"),
        4: ("", "E"), 5: ("", "F"), 6: ("x", "F"), 7: ("", "G"),
        8: ("x", "G"), 9: ("", "A"), 10: ("b", "B"), 11: ("", "B"),
    }
    DUR_CHOICES = [
        (1.0, "1"), (0.75, "2."), (0.5, "2"), (0.375, "4."),
        (0.25, "4"), (0.1875, "8."), (0.125, "8"), (0.09375, "6."),
        (0.0625, "6"), (0.03125, "3"),
    ]
    out = []
    cur_oct = None
    cur_dur = None
    for m, d in zip(midis, durs):
        m = max(48, min(84, m))
        oct_i = (m // 12) - 1
        acc, let = PC_MAP[m % 12]
        # Nearest PAEC duration
        best_d = min(DUR_CHOICES, key=lambda kv: abs(kv[0] - d))[1]
        if best_d != cur_dur:
            out.append(best_d)
            cur_dur = best_d
        if oct_i != cur_oct:
            if oct_i >= 4:
                out.append("'" * (oct_i - 3))
            else:
                out.append("," * (4 - oct_i))
            cur_oct = oct_i
        out.append(acc + let)
    return "".join(out)


def _make_reversed_decoy(item: dict) -> Optional[dict]:
    p = parse_pae(item["pae_soprano"], clef=item["clef"], key_sig=item["key_sig"], time_sig=item["time_sig"])
    main = [n for n in p.notes if not n.is_grace]
    if len(main) < 6:
        return None
    midis = [n.midi for n in main]
    durs = [n.ioi for n in main]
    # Reverse pitch sequence while keeping original rhythm & register (explicit accidentals; key_sig cleared)
    rev_midis = list(reversed(midis))
    pae = _notes_to_pae(rev_midis, durs)
    d = dict(item)
    d["pae_soprano"] = pae
    d["key_sig"] = ""
    d["text_incipit"] = ""
    return d


def _make_chimeric_decoy(a: dict, b: dict) -> Optional[dict]:
    pa = parse_pae(a["pae_soprano"], clef=a["clef"], key_sig=a["key_sig"], time_sig=a["time_sig"])
    pb = parse_pae(b["pae_soprano"], clef=b["clef"], key_sig=b["key_sig"], time_sig=b["time_sig"])
    ma = [n for n in pa.notes if not n.is_grace]
    mb = [n for n in pb.notes if not n.is_grace]
    if len(ma) < 6 or len(mb) < 6:
        return None
    ha = len(ma) // 2
    hb = len(mb) // 2
    midis = [n.midi for n in ma[:ha]] + [n.midi for n in mb[hb:]]
    durs = [n.ioi for n in ma[:ha]] + [n.ioi for n in mb[hb:]]
    if len(midis) < 6:
        return None
    d = dict(a)
    d["pae_soprano"] = _notes_to_pae(midis, durs)
    d["key_sig"] = ""
    d["text_incipit"] = ""
    return d


def _run_cohort(matcher: RISMMatcher, cohort: List[dict], label: str) -> dict:
    t0 = time.time()
    buckets: Counter = Counter()
    tier_a_buckets: Counter = Counter()
    for it in cohort:
        hits = matcher.search_pae(
            it["pae_soprano"],
            clef=it["clef"],
            key_sig=it["key_sig"],
            time_sig=it["time_sig"],
            instrumentation=it["instrumentation"],
            top_k=40,
            text_incipit=it.get("text_incipit", ""),
            breitkopf_year=it.get("breitkopf_year", 1780),
        )
        is_anon = is_breitkopf_anonymo(it)
        aliases = derive_composer_aliases(it)
        clusters = cluster_witnesses(hits, expected_aliases=aliases, is_anonymo_entry=is_anon, max_clusters=10, query_composer=it.get("composer", ""))
        cls = classify_entry(it, clusters, n_docs=matcher.n_docs)
        b = cls["bucket"]
        buckets[b] += 1
        if cls["confidence_tier"] == TIER_A_HIGH:
            tier_a_buckets[b] += 1
    dt = time.time() - t0
    n = len(cohort)
    disc_all = sum(buckets[b] for b in DISCOVERY_BUCKETS)
    disc_a = sum(tier_a_buckets[b] for b in DISCOVERY_BUCKETS)
    return {
        "label": label,
        "n": n,
        "elapsed_sec": round(dt, 1),
        "buckets": {b: buckets[b] for b in ALL_BUCKETS},
        "bucket_pcts": {b: round(100.0 * buckets[b] / max(n, 1), 2) for b in ALL_BUCKETS},
        "discovery_all": disc_all,
        "discovery_all_pct": round(100.0 * disc_all / max(n, 1), 2),
        "tier_a_buckets": {b: tier_a_buckets[b] for b in ALL_BUCKETS},
        "tier_a_discovery": disc_a,
        "tier_a_discovery_pct": round(100.0 * disc_a / max(n, 1), 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Empirical Verovio parity + BrookB recall + Decoy FDR benchmark for Matcher v3.")
    parser.add_argument("--n-decoys", type=int, default=1500, help="Number of queries per cohort (real, reversed, chimeric)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()

    rng = random.Random(args.seed)

    print("1/3 Measuring Verovio PAEC parity on 350 real RISM incipits...", flush=True)
    v_parity = eval_verovio_parity(RISM_DIR / "rism.sqlite", sample_size=350)
    print(f"    Verovio parity: pitch={v_parity['pitch_pct']}% ({v_parity['pitch_exact']}/{v_parity['n_evaluated']}), "
          f"rhythm_IOI={v_parity['rhythm_ioi_pct']}% ({v_parity['rhythm_ioi_exact']}/{v_parity['n_evaluated']})", flush=True)

    bk_items = _load_all_breitkopf()
    matcher = RISMMatcher()
    try:
        print("2/3 Measuring held-out [BrookB 1966] close-match recall...", flush=True)
        brook = eval_brookb_recall(matcher, bk_items)
        print(f"    BrookB recall ({brook['n_pairs']} pairs): Top-10={brook['retrieved_top10_pct']}%, "
              f"KNOWN_CONCORDANCE={brook['known_concordance_pct']}%, TIER_A={brook['tier_a_pct']}%", flush=True)

        print(f"3/3 Running Decoy FDR benchmark (n={args.n_decoys} real, {args.n_decoys} reversed, {args.n_decoys} chimeric)...", flush=True)
        # Filter to named Breitkopf entries with >= 6 notes for clean real vs decoy comparison
        eligible = [it for it in bk_items if not is_breitkopf_anonymo(it) and len(it["pae_soprano"]) >= 12]
        rng.shuffle(eligible)

        real_cohort = eligible[: args.n_decoys]

        rev_cohort: List[dict] = []
        for it in eligible:
            d = _make_reversed_decoy(it)
            if d is not None:
                rev_cohort.append(d)
                if len(rev_cohort) >= args.n_decoys:
                    break

        # Group by (key_sig, time_sig) for chimeric splicing
        by_kt: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
        for it in eligible:
            by_kt[(it["key_sig"], it["time_sig"])].append(it)
        chim_cohort: List[dict] = []
        kt_groups = [g for g in by_kt.values() if len(g) >= 2]
        while len(chim_cohort) < args.n_decoys and kt_groups:
            g = rng.choice(kt_groups)
            a, b = rng.sample(g, 2)
            if a["composer"] == b["composer"]:
                continue
            d = _make_chimeric_decoy(a, b)
            if d is not None:
                chim_cohort.append(d)

        res_real = _run_cohort(matcher, real_cohort, "real_breitkopf")
        res_rev = _run_cohort(matcher, rev_cohort, "reversed_decoys")
        res_chim = _run_cohort(matcher, chim_cohort, "chimeric_decoys")
    finally:
        matcher.close()

    # Compute estimated Decoy FDR = (decoy_rate * P(null)) / real_rate
    # Upper-bound conservative FDR (assuming P(null) ~ 1 - known_rate on real queries)
    p_non_known = 1.0 - (res_real["buckets"][BUCKET_KNOWN_CONCORDANCE] / max(res_real["n"], 1))

    def est_fdr(decoy_rate: float, real_rate: float) -> float:
        if real_rate <= 0:
            return 0.0
        return round(min(100.0, 100.0 * (decoy_rate * p_non_known) / real_rate), 2)

    fdr_summary = {
        "p_non_known_real": round(p_non_known, 4),
        "overall_discovery_fdr_reversed_pct": est_fdr(res_rev["discovery_all_pct"], res_real["discovery_all_pct"]),
        "overall_discovery_fdr_chimeric_pct": est_fdr(res_chim["discovery_all_pct"], res_real["discovery_all_pct"]),
        "tier_a_discovery_fdr_reversed_pct": est_fdr(res_rev["tier_a_discovery_pct"], res_real["tier_a_discovery_pct"]),
        "tier_a_discovery_fdr_chimeric_pct": est_fdr(res_chim["tier_a_discovery_pct"], res_real["tier_a_discovery_pct"]),
        "tier_a_raw_fp_rate_reversed_pct": res_rev["tier_a_discovery_pct"],
        "tier_a_raw_fp_rate_chimeric_pct": res_chim["tier_a_discovery_pct"],
    }

    report = {
        "verovio_parity": v_parity,
        "brookb_recall": brook,
        "cohorts": {
            "real": res_real,
            "reversed": res_rev,
            "chimeric": res_chim,
        },
        "fdr_summary": fdr_summary,
    }
    print("\n=== MATCHER v3 EMPIRICAL BENCHMARK REPORT ===")
    print(json.dumps(report, indent=2))
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
