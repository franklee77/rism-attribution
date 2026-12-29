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


def test_sacred_vocal_orchestral_not_cross_genre_vetoed():
    from rism_attribution.match import _classify_scoring_family, _is_cross_genre_vocal_mismatch

    q_mass = _classify_scoring_family(
        "4 voci, VVni, Ob, Fl, Corni, Basso",
        title="Kyrie e Gloria | Fach 3. Lage 4. Kyrie e Gloria, a 4. voci co' VVni Ob: Fl: Corni e Basso",
    )
    q_mot = _classify_scoring_family(
        "1, 2, 3, 4, 5 parties, Symphonies, Basse Continue",
        title="Motet | 24. Motets a. 1. 2. 3. 4. et 5. parties avec Symphonies",
    )
    assert q_mass == "vocal"
    assert q_mot == "vocal"

    t_basso = _classify_scoring_family("B, 1, vl, 2, vla, bc", "vl 1", "Regina Coeli Laetare")
    t_asolo = _classify_scoring_family("A solo, 1, vl, 2, vla, bc", "vl 1", "Ave Regina Coelorum")
    t_utitle = _classify_scoring_family("", "vl 1", "[without title] | Salve regina ; V (4), Coro, orch ; d")
    t_unscored = _classify_scoring_family("", "vl 1", "[without title]")
    assert t_basso == "vocal"
    assert t_asolo == "vocal"
    assert t_utitle == "vocal"
    assert t_unscored == "unknown"
    for tf in (t_basso, t_asolo, t_utitle, t_unscored):
        assert not _is_cross_genre_vocal_mismatch(q_mass, tf)

    # Instrumental "a 6 Voci" (= parts), Breitkopf "V, B", and "Sotto voce" must remain non-vocal
    assert _classify_scoring_family("a 6 Voci. 2 Corni.", title="Sinfonia I. a 6 Voci. 2 Corni.") != "vocal"
    assert _classify_scoring_family("2 Cor, 2 Ob, 2 Viol, V, B") != "vocal"
    assert _classify_scoring_family("Quattro à Violini", title="294. Largetto. Sotto voce.") == "string"

    # True vocal <-> instrumental collision must still veto
    t_sinf = _classify_scoring_family("vl, 2, vla, 1, b, cor, cemb", "vl 1", "Sinfonia a 2 Corn 2 Violin")
    assert _is_cross_genre_vocal_mismatch(q_mass, t_sinf)


def test_matcher_and_pae_review_regressions():
    from rism_attribution.match import (
        _classify_scoring_family,
        check_chronological_plausibility,
        text_incipit_similarity,
    )
    from rism_attribution.pae import parse_key_signature

    # Free-text title "Sonata in B, 2 vl" must NOT match RISM vocal code B, 2
    assert _classify_scoring_family("vl 1, vl 2, bc", "", "Sonata in B, 2 vl") == "string"
    # Pure tempo heading in text_incipit must NOT force vocal family
    assert _classify_scoring_family("pf", "", "Sonata", text_incipit="Allegro") == "keyboard_solo"
    # parse_key_signature resets naturals in mixed signatures
    ks = parse_key_signature("xFCnC")
    assert ks["F"] == 1 and ks["C"] == 0
    # Word-boundary safety on text_incipit_similarity
    assert text_incipit_similarity("Salve", "Salveremo il mondo") < 1.0
    # Multi-era chronology rejects modern 20th-c. date_min while allowing 19th-c. monastic copies
    assert check_chronological_plausibility(1766, date_min=1835, date_max=1840, query_composer_birth=1693, query_composer_death=1766)[0] is True
    assert check_chronological_plausibility(1766, date_min=1950, date_max=1960, query_composer_birth=1693, query_composer_death=1766)[0] is False
    # Aligned raw grace-note interval vectors
    p_grace = parse_pae("q8'G4A8BC4D", clef="G-2", key_sig="", time_sig="c")
    rc, rd, rr = p_grace.raw_interval_vectors()
    assert len(rc) == len(rd) == len(rr) == 4
