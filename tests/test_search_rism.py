"""Offline unit tests for scripts/search_rism.py against a tiny synthetic RISM index."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

try:
    from rism_attribution.match import RISMMatcher, build_inverted_index
    from rism_attribution.pae import parse_pae
except ImportError:
    from rism_attribution.match import RISMMatcher, build_inverted_index  # type: ignore[no-redef]
    from rism_attribution.pae import parse_pae  # type: ignore[no-redef]

from search_rism import search_jsonl_catalog, search_single_pae  # noqa: E402


def _make_tiny_rism(tmp_path: Path) -> tuple[Path, Path]:
    db_path = tmp_path / "rism.sqlite"
    idx_dir = tmp_path / "inv_index"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE sources (
            rism_id TEXT PRIMARY KEY,
            composer_name TEXT,
            composer_auth_id TEXT,
            composer_qualifier TEXT,
            composer_dates TEXT,
            composer_birth INTEGER,
            composer_death INTEGER,
            is_anonymus INTEGER NOT NULL,
            record_type TEXT,
            title TEXT,
            uniform_title TEXT,
            scoring TEXT,
            date_raw TEXT,
            date_min INTEGER,
            date_max INTEGER,
            siglum TEXT,
            shelfmark TEXT,
            parent_rism_id TEXT,
            brook_ref TEXT,
            already_attributed INTEGER NOT NULL DEFAULT 0,
            added_composers TEXT,
            cat_refs TEXT,
            notes_summary TEXT,
            digital_url TEXT,
            digital_urls_json TEXT
        );
        CREATE TABLE incipits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rism_id TEXT NOT NULL,
            work_no TEXT,
            movement_no TEXT,
            excerpt_no TEXT,
            voice_role TEXT,
            heading TEXT,
            text_incipit TEXT,
            clef TEXT,
            key_sig TEXT,
            time_sig TEXT,
            key_label TEXT,
            pae_raw TEXT,
            parse_ok INTEGER NOT NULL,
            note_count INTEGER NOT NULL,
            midi_pitches TEXT,
            chrom_iv TEXT,
            diat_iv TEXT,
            raw_chrom_iv TEXT,
            dur_ratios TEXT
        );
        """
    )

    entries = [
        (
            "sources/280002269",
            "Anonymus",
            1,
            "Music de table",
            "vl 2, vla, violone, ob 1, fag",
            1776,
            "D-RUl",
            "SH 598",
            "vl 2",
            "G-2",
            "xF",
            "2/4",
            "6{,G'GFG}{,G'BAB}/{,G'GFG}{,G''DCD}/{,G'GFG}{,G''GFG}/",
        ),
        (
            "sources/999000001",
            "Mozart, Wolfgang Amadeus",
            0,
            "Symphony",
            "vl 1, vl 2, vla, b",
            1780,
            "A-Wn",
            "Mus.Hs. 1",
            "vl 1",
            "G-2",
            "",
            "c",
            "4'C8DE4F8GA/4B''C2D/",
        ),
    ]

    for (
        rid, comp, is_anon, title, scoring, year, siglum, shelf,
        voice, clef, key_sig, time_sig, pae_raw,
    ) in entries:
        conn.execute(
            "INSERT INTO sources VALUES (" + ",".join("?" * 25) + ")",
            (
                rid, comp, "", "", "", None, None, is_anon, "manuscript",
                title, title, scoring, str(year), year, year, siglum, shelf,
                "", "", 0, "", "", "", "", "",
            ),
        )
        feats = parse_pae(pae_raw, clef=clef, key_sig=key_sig, time_sig=time_sig).to_features()
        conn.execute(
            "INSERT INTO incipits (rism_id,work_no,movement_no,excerpt_no,voice_role,heading,"
            "text_incipit,clef,key_sig,time_sig,key_label,pae_raw,parse_ok,note_count,"
            "midi_pitches,chrom_iv,diat_iv,raw_chrom_iv,dur_ratios) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                rid, "1", "1", "1", voice, "", "", clef, key_sig, time_sig, "",
                pae_raw, 1 if feats["parse_ok"] else 0, feats["note_count"],
                ",".join(str(x) for x in feats["midi_pitches"]),
                ",".join(str(x) for x in feats["chromatic_intervals"]),
                ",".join(str(x) for x in feats["diatonic_intervals"]),
                ",".join(str(x) for x in feats["raw_chromatic_intervals"]),
                ",".join(f"{x:.2f}" for x in feats["duration_ratios"]),
            ),
        )
    conn.commit()
    conn.close()

    build_inverted_index(db_path=db_path, out_dir=idx_dir)
    return db_path, idx_dir


def test_search_single_pae_finds_anonymus_fasch(tmp_path: Path):
    db_path, idx_dir = _make_tiny_rism(tmp_path)
    matcher = RISMMatcher(db_path=db_path, index_dir=idx_dir)
    try:
        clusters = search_single_pae(
            matcher,
            pae="{6,G'GFG}{6,G'BAB}/{6,G'GFG}{6,G''DCD}/",
            clef="G-2",
            key_sig="xF",
            time_sig="2/4",
            anonymus_only=True,
        )
        assert clusters
        rep = clusters[0]["representative"]
        assert rep["rism_id"] == "sources/280002269"
        assert rep["is_anonymus"] is True
    finally:
        matcher.close()


def test_search_jsonl_catalog_batch(tmp_path: Path):
    db_path, idx_dir = _make_tiny_rism(tmp_path)
    matcher = RISMMatcher(db_path=db_path, index_dir=idx_dir)
    try:
        jsonl_path = tmp_path / "sample.jsonl"
        jsonl_path.write_text(
            json.dumps(
                {
                    "id": "part3_1763_flauto:p029_single_r_r07",
                    "volume": "part3_1763_flauto",
                    "composer": "Fasch, Johann Friedrich",
                    "instrumentation": "Ob. Conc. 1 Fl. Viol. Viola, Bassone oblig. Violonc.",
                    "clef": "G-2",
                    "key_sig": "xF",
                    "time_sig": "2/4",
                    "pae_soprano": "{6,G'GFG}{6,G'BAB}/{6,G'GFG}{6,G''DCD}/",
                }
            )
            + "\n",
            encoding="utf-8",
        )

        results, counts = search_jsonl_catalog(matcher, jsonl_path=jsonl_path, anonymus_only=True)
        assert sum(counts.values()) == 1
        assert len(results) == 1
        assert results[0]["top_match"]["rism_id"] == "sources/280002269"
        assert results[0]["bucket"] == "ANONYMUS_CONCORDANCE_CANDIDATE"
    finally:
        matcher.close()
