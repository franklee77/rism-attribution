"""OMR & Plaine & Easie Code (PAEC) verifier for extracted Breitkopf datasets (v3).

Validates any extracted catalog JSON or JSONL file (supporting both flat
calibration records and nested 4-block catalog records) using:
  1. rism_attribution.pae.parse_pae (shared symbolic parser + Verovio normalizer)
  2. Verovio PAEC loader & SVG renderer (with Verovio warnings failing strict ok)
  3. Deterministic interior-bar measure beat-sum validator against time_sig

Also flags short (< 5 note non-vocal) incipits, empty/malformed records,
low-confidence entries, duplicate IDs / crop paths / PAEC strings, and
duplicate bound leaves (same printed_page across distinct scan_files).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import threading
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import verovio

from .pae import normalize_pae_for_verovio, parse_pae

# Known physical duplicate bound leaves in MDZ Munich Breitkopf scans (SPEC §2.1)
KNOWN_DUPLICATE_SCANS = {
    ("part4_1763_cembalo", "p004.jpg"),
    ("part4_1763_cembalo", "p005.jpg"),
}

_LYRICS_SINGLE_RE = re.compile(
    r"lyrics\s*:\s*'(.+?)'(?=\s*(?:\.|\(|->|;|,|$))",
    re.IGNORECASE,
)
_LYRICS_DOUBLE_RE = re.compile(
    r'lyrics\s*:\s*"(.+?)"(?=\s*(?:\.|\(|->|;|,|$))',
    re.IGNORECASE,
)
_WORK_LABEL_LYRICS_RE = re.compile(r"\(\s*'([^']{3,})'\s*\)")


def expected_measure_duration(time_sig: str) -> Optional[float]:
    """Return expected measure length in whole notes for standard PAEC time signatures."""
    ts = (time_sig or "").strip().lower().replace(" ", "")
    if not ts:
        return None
    if ts in ("c", "4/4", "c.", "4/4."):
        return 1.0
    if ts in ("c/", "2/2", "¢", "c|"):
        return 1.0
    if ts == "3":
        return 0.75
    m = re.match(r"^(\d+)/(\d+)$", ts)
    if m:
        num, den = int(m.group(1)), int(m.group(2))
        if num > 0 and den > 0:
            return float(num) / float(den)
    return None


def validate_interior_bar_sums(
    pae: str,
    clef: str = "G-2",
    key_sig: str = "",
    time_sig: str = "",
) -> List[dict]:
    """Deterministic interior-bar measure beat-sum validator.

    Checks strictly interior bars (excluding bar 0 which may be a pickup/anacrusis,
    and excluding the trailing incomplete bar if the incipit doesn't end on '/'),
    skipping bars with ties, whole-measure rests, mid-bar meter changes, or chords.
    Returns a list of offending bar dicts: {bar_index, observed, expected}.
    """
    exp = expected_measure_duration(time_sig)
    if exp is None or not pae or "/" not in pae:
        return []
    parsed = parse_pae(pae, clef=clef, key_sig=key_sig, time_sig=time_sig)
    if not parsed.parse_ok or len(parsed.measures) < 2:
        return []

    ends_with_barline = pae.rstrip().endswith("/") or pae.rstrip().endswith("/:")
    # Interior bars: indices 1 .. last_complete_idx
    last_idx = len(parsed.measures) - 1 if ends_with_barline else len(parsed.measures) - 2
    if last_idx < 1:
        return []

    errors: List[dict] = []
    for idx in range(1, last_idx + 1):
        bar_dur, is_complex = parsed.measures[idx]
        if is_complex or bar_dur <= 0.0:
            continue
        if abs(bar_dur - exp) > 0.015:
            errors.append(
                {
                    "bar_index": idx,
                    "observed": round(bar_dur, 4),
                    "expected": round(exp, 4),
                }
            )
    return errors


def extract_text_incipit_from_record(rec: dict) -> str:
    """Extract vocal lyrics / text incipit from explicit fields, notes, or work_label."""
    meta = rec.get("metadata") if isinstance(rec.get("metadata"), dict) else {}
    for candidate in (
        rec.get("text_incipit"),
        rec.get("lyrics"),
        meta.get("text_incipit"),
        meta.get("lyrics"),
    ):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()

    notation = rec.get("notation") if isinstance(rec.get("notation"), dict) else {}
    notes = (
        rec.get("notes")
        or notation.get("notes")
        or notation.get("extraction_notes")
        or meta.get("notes")
        or ""
    )
    if isinstance(notes, str) and notes:
        for rx in (_LYRICS_SINGLE_RE, _LYRICS_DOUBLE_RE):
            m = rx.search(notes)
            if m:
                return m.group(1).strip()

    work_label = rec.get("work_label") or meta.get("work_label") or ""
    if isinstance(work_label, str) and work_label:
        m = _WORK_LABEL_LYRICS_RE.search(work_label)
        if m:
            return m.group(1).strip()

    return ""


def extract_record_fields(rec: dict) -> dict:
    """Normalize either flat calibration records or nested catalog schema records."""
    src = rec.get("source") if isinstance(rec.get("source"), dict) else {}
    meta = rec.get("metadata") if isinstance(rec.get("metadata"), dict) else {}
    notat = rec.get("notation") if isinstance(rec.get("notation"), dict) else {}

    rec_id = str(rec.get("id") or rec.get("crop_id") or "").strip()
    volume = str(rec.get("volume") or src.get("volume") or "").strip()
    tier = str(rec.get("tier") or volume or "").strip()
    scan_file = str(rec.get("scan_file") or src.get("scan_file") or "").strip()
    printed_page = rec.get("printed_page")
    if printed_page is None:
        printed_page = src.get("printed_page")
    crop_path = str(rec.get("crop_path") or src.get("crop_path") or "").strip()
    crop_bbox = rec.get("crop_bbox") if rec.get("crop_bbox") is not None else src.get("crop_bbox")

    composer = str(
        rec.get("composer")
        or meta.get("composer_norm")
        or meta.get("composer_raw")
        or ""
    ).strip()
    composer_raw = str(meta.get("composer_raw") or composer).strip()
    composer_aliases = rec.get("composer_aliases")
    if not isinstance(composer_aliases, list):
        composer_aliases = meta.get("composer_aliases") if isinstance(meta.get("composer_aliases"), list) else []

    work_type = str(rec.get("work_type") or meta.get("work_type") or "").strip()
    work_label = str(rec.get("work_label") or meta.get("work_label") or "").strip()
    if not work_label:
        parts = [
            work_type,
            meta.get("index_in_set") or "",
            meta.get("instrumentation") or "",
            meta.get("collection_label") or "",
        ]
        work_label = " ".join(str(p).strip() for p in parts if p).strip()

    instrumentation = str(
        rec.get("instrumentation")
        or meta.get("instrumentation")
        or work_label
        or meta.get("section")
        or ""
    ).strip()

    set_id = str(rec.get("set_id") or meta.get("set_id") or "").strip()
    clef = str(rec.get("clef") or notat.get("clef") or "G-2").strip()
    key_sig = str(rec.get("key_sig") if rec.get("key_sig") is not None else notat.get("key_sig", "") or "").strip()
    time_sig = str(rec.get("time_sig") if rec.get("time_sig") is not None else notat.get("time_sig", "") or "").strip()
    has_chords = bool(rec.get("has_chords") if "has_chords" in rec else notat.get("has_chords", False))
    pae_soprano = str(rec.get("pae_soprano") if rec.get("pae_soprano") is not None else notat.get("pae_soprano", "") or "").strip()
    notes = str(rec.get("notes") or notat.get("notes") or notat.get("extraction_notes") or "").strip()
    confidence = str(rec.get("confidence") or notat.get("confidence") or "").strip().lower()
    text_incipit = extract_text_incipit_from_record(rec)

    return {
        "id": rec_id,
        "volume": volume,
        "tier": tier,
        "scan_file": scan_file,
        "printed_page": printed_page,
        "crop_path": crop_path,
        "crop_bbox": crop_bbox,
        "composer": composer,
        "composer_raw": composer_raw,
        "composer_aliases": [str(a) for a in composer_aliases if a],
        "work_type": work_type,
        "work_label": work_label,
        "instrumentation": instrumentation,
        "set_id": set_id,
        "clef": clef,
        "key_sig": key_sig,
        "time_sig": time_sig,
        "has_chords": has_chords,
        "pae_soprano": pae_soprano,
        "text_incipit": text_incipit,
        "notes": notes,
        "confidence": confidence,
    }


def load_extracted_records(path: Path) -> Tuple[List[dict], List[str]]:
    """Load extracted Breitkopf records from either a .jsonl or .json file."""
    text = path.read_text(encoding="utf-8")
    errors: List[str] = []

    if path.suffix.lower() == ".jsonl":
        records: List[dict] = []
        for lineno, raw_line in enumerate(text.splitlines(), start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"line {lineno}: invalid JSON ({exc})")
                continue
            if not isinstance(obj, dict):
                errors.append(f"line {lineno}: expected JSON object, got {type(obj).__name__}")
                continue
            records.append(obj)
        return records, errors

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return [], [f"invalid JSON: {exc}"]

    if isinstance(data, list):
        records = [x for x in data if isinstance(x, dict)]
        if len(records) != len(data):
            errors.append(f"{len(data) - len(records)} non-object element(s) in JSON array")
        return records, errors
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        records = [x for x in data["items"] if isinstance(x, dict)]
        return records, errors
    return [], [f"expected JSON array or object with 'items', got {type(data).__name__}"]


_VEROVIO_LOCK = threading.Lock()
_VEROVIO_RESOURCE_PATH = str(Path(verovio.__file__).resolve().parent / "data")


def _run_verovio_capturing_stderr(doc: str) -> Tuple[bool, int, List[str]]:
    """Load PAEC doc in Verovio and render SVG while capturing C++ stderr warnings.

    Serialized with ``_VEROVIO_LOCK`` because ``os.dup2(2)`` redirects process-wide
    stderr, and initializes ``verovio.toolkit(False)`` with the explicit package
    ``data`` resource path because Verovio's default resource path is thread-local.
    """
    with _VEROVIO_LOCK:
        verovio.enableLog(verovio.LOG_WARNING)
        tk = verovio.toolkit(False)
        tk.setResourcePath(_VEROVIO_RESOURCE_PATH)
        tk.setOptions({
            "pageWidth": 900,
            "pageHeight": 320,
            "scale": 34,
            "adjustPageHeight": True,
            "adjustPageWidth": True,
            "footer": "none",
            "header": "none",
        })
        err_text = ""
        ok = False
        svg_len = 0

        try:
            sys.stderr.flush()
            with tempfile.TemporaryFile() as tmp:
                old_fd = os.dup(2)
                os.dup2(tmp.fileno(), 2)
                try:
                    ok = bool(tk.loadData(doc))
                    if ok:
                        svg = tk.renderToSVG(1)
                        svg_len = len(svg)
                finally:
                    os.dup2(old_fd, 2)
                    os.close(old_fd)
                tmp.seek(0)
                err_text = tmp.read().decode("utf-8", errors="replace")
        except OSError:
            ok = bool(tk.loadData(doc))
            if ok:
                svg_len = len(tk.renderToSVG(1))

        warnings = [ln.strip() for ln in err_text.splitlines() if ln.strip()]
        return ok, svg_len, warnings


def check_verovio(
    pae: str,
    clef: str = "G-2",
    key_sig: str = "",
    time_sig: str = "",
    normalize: bool = True,
) -> dict:
    """Validate PAEC syntax and SVG rendering in Verovio with optional auto-normalization."""
    if not pae or not pae.strip():
        return {
            "valid": False,
            "warnings": ["empty PAEC"],
            "normalized_pae": "",
            "was_normalized": False,
            "svg_len": 0,
        }

    norm_pae = normalize_pae_for_verovio(pae) if normalize else pae.strip()
    lines = [f"@clef:{clef or 'G-2'}"]
    if key_sig:
        lines.append(f"@keysig:{key_sig}")
    if time_sig:
        lines.append(f"@timesig:{time_sig}")
    lines.append(f"@data:{norm_pae}")
    doc = "\n".join(lines) + "\n"

    try:
        ok, svg_len, warnings = _run_verovio_capturing_stderr(doc)
    except Exception as exc:
        return {
            "valid": False,
            "warnings": [f"Verovio exception: {exc}"],
            "normalized_pae": norm_pae,
            "was_normalized": norm_pae != pae.strip(),
            "svg_len": 0,
        }

    return {
        "valid": bool(ok and svg_len > 0),
        "warnings": warnings,
        "normalized_pae": norm_pae,
        "was_normalized": norm_pae != pae.strip(),
        "svg_len": svg_len,
    }


def verify_extracted_file(
    path: Path,
    check_crops: bool = False,
    strict_warnings: bool = True,
) -> dict:
    """Run full PAEC + Verovio + bar-sum + structural verification on an extracted JSON/JSONL file."""
    records, json_errors = load_extracted_records(path)

    pae_ok_count = 0
    verovio_ok_count = 0
    normalized_count = 0

    empty_records: List[dict] = []
    pae_failures: List[dict] = []
    verovio_failures: List[dict] = []
    verovio_warnings: List[dict] = []
    bar_sum_errors: List[dict] = []
    short_incipits: List[dict] = []
    low_confidence: List[dict] = []
    missing_crops: List[dict] = []
    known_dup_leaf_hits: List[dict] = []

    id_counts: Counter = Counter()
    crop_to_ids: Dict[str, List[str]] = defaultdict(list)
    pae_sig_to_ids: Dict[Tuple[str, str, str, str], List[str]] = defaultdict(list)
    page_to_scans: Dict[Any, set] = defaultdict(set)
    scan_counts: Counter = Counter()
    composers: Counter = Counter()

    for idx, raw_rec in enumerate(records, start=1):
        f = extract_record_fields(raw_rec)
        rec_id = f["id"] or f"<row {idx}>"

        if f["id"]:
            id_counts[f["id"]] += 1
        else:
            empty_records.append({"row": idx, "id": rec_id, "reason": "missing_id"})

        if f["composer"]:
            composers[f["composer"]] += 1
        if f["scan_file"]:
            scan_counts[f["scan_file"]] += 1
            if (f["volume"], f["scan_file"]) in KNOWN_DUPLICATE_SCANS:
                known_dup_leaf_hits.append({"id": rec_id, "volume": f["volume"], "scan_file": f["scan_file"]})
        if f["printed_page"] is not None and f["scan_file"]:
            page_to_scans[f["printed_page"]].add(f["scan_file"])
        if f["crop_path"]:
            crop_to_ids[f["crop_path"]].append(rec_id)
            if check_crops:
                cp = Path(f["crop_path"])
                if not cp.exists():
                    missing_crops.append({"id": rec_id, "crop_path": f["crop_path"]})

        if f["confidence"] == "low":
            low_confidence.append({"id": rec_id, "composer": f["composer"], "notes": f["notes"]})

        pae_str = f["pae_soprano"]
        if not pae_str:
            empty_records.append({"row": idx, "id": rec_id, "reason": "empty_pae"})
            continue

        # 1. Shared pae.py check
        parsed = parse_pae(pae_str, clef=f["clef"], key_sig=f["key_sig"], time_sig=f["time_sig"])
        feats = parsed.to_features()
        if feats["parse_ok"]:
            pae_ok_count += 1
        else:
            pae_failures.append({
                "id": rec_id,
                "pae": pae_str,
                "warnings": parsed.warnings,
            })

        # Short-incipit threshold aligned with matcher (< 5 notes for non-vocal; < 4 for vocal with lyrics)
        min_notes = 4 if f["text_incipit"] else 5
        if feats["note_count"] < min_notes:
            short_incipits.append({
                "id": rec_id,
                "composer": f["composer"],
                "work_label": f["work_label"],
                "note_count": feats["note_count"],
                "text_incipit": f["text_incipit"],
                "pae": pae_str,
            })

        # 2. Deterministic interior-bar beat-sum validator
        b_errs = validate_interior_bar_sums(
            pae_str, clef=f["clef"], key_sig=f["key_sig"], time_sig=f["time_sig"]
        )
        if b_errs:
            bar_sum_errors.append({
                "id": rec_id,
                "composer": f["composer"],
                "time_sig": f["time_sig"],
                "pae": pae_str,
                "bars": b_errs,
            })

        # 3. Verovio syntax check with auto-normalization
        vres = check_verovio(
            pae_str,
            clef=f["clef"],
            key_sig=f["key_sig"],
            time_sig=f["time_sig"],
            normalize=True,
        )
        if vres["was_normalized"]:
            normalized_count += 1
        if vres["valid"]:
            verovio_ok_count += 1
        else:
            verovio_failures.append({
                "id": rec_id,
                "pae": pae_str,
                "normalized_pae": vres["normalized_pae"],
                "warnings": vres["warnings"],
            })
        if vres["warnings"]:
            verovio_warnings.append({
                "id": rec_id,
                "pae": pae_str,
                "normalized_pae": vres["normalized_pae"],
                "warnings": vres["warnings"],
            })

        # Duplicate musical content check
        sig = (f["composer"].lower(), f["key_sig"], f["time_sig"], pae_str)
        pae_sig_to_ids[sig].append(rec_id)

    duplicate_ids = [
        {"id": rid, "count": cnt}
        for rid, cnt in sorted(id_counts.items())
        if cnt > 1
    ]
    duplicate_crops = [
        {"crop_path": cp, "ids": ids}
        for cp, ids in sorted(crop_to_ids.items())
        if len(ids) > 1
    ]
    duplicate_pae = [
        {"composer": sig[0], "key_sig": sig[1], "time_sig": sig[2], "pae": sig[3], "ids": ids}
        for sig, ids in pae_sig_to_ids.items()
        if len(ids) > 1
    ]
    duplicate_printed_pages = [
        {"printed_page": pg, "scan_files": sorted(scans)}
        for pg, scans in sorted(page_to_scans.items(), key=lambda kv: str(kv[0]))
        if len(scans) > 1
    ]

    total = len(records)
    ok = (
        total > 0
        and len(json_errors) == 0
        and len(empty_records) == 0
        and len(pae_failures) == 0
        and len(verovio_failures) == 0
        and (not strict_warnings or len(verovio_warnings) == 0)
        and len(duplicate_ids) == 0
        and len(known_dup_leaf_hits) == 0
        and (not check_crops or len(missing_crops) == 0)
    )

    return {
        "file": str(path),
        "ok": ok,
        "total_records": total,
        "unique_ids": len(id_counts),
        "unique_composers": len(composers),
        "unique_scans": len(scan_counts),
        "scan_counts": dict(sorted(scan_counts.items())),
        "pae_ok": pae_ok_count,
        "verovio_ok": verovio_ok_count,
        "verovio_auto_normalized": normalized_count,
        "verovio_warning_count": len(verovio_warnings),
        "bar_sum_error_count": len(bar_sum_errors),
        "json_errors": json_errors,
        "empty_records": empty_records,
        "pae_failures": pae_failures,
        "verovio_failures": verovio_failures,
        "verovio_warnings": verovio_warnings,
        "bar_sum_errors": bar_sum_errors,
        "short_incipits": short_incipits,
        "low_confidence": low_confidence,
        "duplicate_ids": duplicate_ids,
        "duplicate_crops": duplicate_crops,
        "duplicate_pae": duplicate_pae,
        "duplicate_printed_pages": duplicate_printed_pages,
        "known_duplicate_leaf_hits": known_dup_leaf_hits,
        "missing_crops": missing_crops,
    }


def format_verification_report(report: dict) -> str:
    """Format a concise, readable summary report for CLI/audit inspection."""
    status = "PASS" if report["ok"] else "FAIL"
    lines = [
        f"=== OMR Verification [{status}]: {report['file']} ===",
        (
            f"Records: {report['total_records']} (unique IDs: {report['unique_ids']}, "
            f"composers: {report['unique_composers']}, scans: {report['unique_scans']})"
        ),
        (
            f"Syntax : pae.py={report['pae_ok']}/{report['total_records']} | "
            f"Verovio={report['verovio_ok']}/{report['total_records']} "
            f"(auto-normalized={report['verovio_auto_normalized']}, warnings={report['verovio_warning_count']})"
        ),
        (
            f"Checks : json_err={len(report['json_errors'])} empty={len(report['empty_records'])} "
            f"bar_sum_err={report.get('bar_sum_error_count', 0)} "
            f"dup_ids={len(report['duplicate_ids'])} dup_pages={len(report['duplicate_printed_pages'])} "
            f"dup_pae={len(report['duplicate_pae'])} short(<5n)={len(report['short_incipits'])} "
            f"low_conf={len(report['low_confidence'])}"
        ),
    ]

    if report["scan_counts"]:
        scan_summary = ", ".join(f"{k}({v})" for k, v in report["scan_counts"].items())
        lines.append(f"Pages  : {scan_summary}")

    if report["json_errors"]:
        lines.append("JSON Errors:")
        for e in report["json_errors"][:10]:
            lines.append(f"  - {e}")

    if report["empty_records"]:
        lines.append("Empty/Malformed Records:")
        for e in report["empty_records"][:10]:
            lines.append(f"  - row={e['row']} id={e['id']} ({e['reason']})")

    if report["pae_failures"]:
        lines.append("PAEC Parse Failures:")
        for e in report["pae_failures"][:10]:
            lines.append(f"  - {e['id']}: {e['pae']} ({e['warnings']})")

    if report["verovio_failures"]:
        lines.append("Verovio Failures:")
        for e in report["verovio_failures"][:10]:
            lines.append(f"  - {e['id']}: {e['pae']} ({e['warnings']})")

    if report["verovio_warnings"]:
        lines.append("Verovio Warnings (post-normalization):")
        for e in report["verovio_warnings"][:10]:
            lines.append(f"  - {e['id']}: {e['warnings']}")

    if report.get("bar_sum_errors"):
        lines.append(f"Interior Measure Beat-Sum Mismatches ({len(report['bar_sum_errors'])}):")
        for e in report["bar_sum_errors"][:10]:
            bstr = ", ".join(f"bar#{b['bar_index']}={b['observed']}!=exp({b['expected']})" for b in e["bars"][:3])
            lines.append(f"  - {e['id']} ({e['composer']}, ts={e['time_sig']}): {bstr} | {e['pae']}")

    if report["duplicate_ids"]:
        lines.append("Duplicate IDs:")
        for e in report["duplicate_ids"][:10]:
            lines.append(f"  - {e['id']} (x{e['count']})")

    if report["known_duplicate_leaf_hits"]:
        lines.append("Known Duplicate Bound Leaves Present (should be skipped!):")
        for e in report["known_duplicate_leaf_hits"][:10]:
            lines.append(f"  - {e['volume']} / {e['scan_file']} ({e['id']})")

    if report["duplicate_printed_pages"]:
        lines.append("Duplicate Printed Pages Across Scans:")
        for e in report["duplicate_printed_pages"][:10]:
            lines.append(f"  - printed_page={e['printed_page']}: {e['scan_files']}")

    if report["duplicate_pae"]:
        lines.append("Duplicate PAEC Signatures (review for copy-paste or duplicate leaves):")
        for e in report["duplicate_pae"][:10]:
            lines.append(f"  - {e['ids']} ({e['composer']} | {e['pae']})")

    if report["short_incipits"]:
        lines.append("Short Incipits (< 5 notes non-vocal / < 4 vocal):")
        for e in report["short_incipits"][:10]:
            txt = f" lyrics={e['text_incipit']!r}" if e["text_incipit"] else ""
            lines.append(f"  - {e['id']} ({e['composer']}, {e['note_count']}n{txt}): {e['pae']}")

    if report["low_confidence"]:
        lines.append("Low-Confidence Flagged Entries:")
        for e in report["low_confidence"][:15]:
            lines.append(f"  - {e['id']} ({e['composer']}): {e['notes']}")

    if report["missing_crops"]:
        lines.append(f"Missing Crop Files ({len(report['missing_crops'])}):")
        for e in report["missing_crops"][:10]:
            lines.append(f"  - {e['id']}: {e['crop_path']}")

    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify extracted Breitkopf JSON/JSONL incipits (PAEC + Verovio + bar-sum + duplicates)."
    )
    parser.add_argument("input_file", type=Path, help="Path to extracted .jsonl or .json file")
    parser.add_argument(
        "--check-crops",
        action="store_true",
        help="Verify that referenced crop_path image files exist on disk",
    )
    parser.add_argument(
        "--allow-warnings",
        action="store_true",
        help="Do not fail ok on Verovio warnings",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write full JSON verification report",
    )
    args = parser.parse_args(argv)

    report = verify_extracted_file(
        args.input_file,
        check_crops=args.check_crops,
        strict_warnings=not args.allow_warnings,
    )
    print(format_verification_report(report))
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
