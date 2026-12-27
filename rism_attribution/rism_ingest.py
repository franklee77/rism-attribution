"""Streaming MARCXML -> SQLite indexer for the full RISM database (v3).

Streams data/rism/source-latest.xml.gz with flat RAM usage (<200 MB) and indexes
all ~1.66M records and ~2.15M Plaine & Easie musical incipits into data/rism/rism.sqlite
using the Verovio-aligned PAEC parser (v3) and full MARC attribution/date/type metadata.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lxml import etree

from .pae import parse_pae

_PKG_PARENT = Path(__file__).resolve().parent.parent
ROOT = _PKG_PARENT.parent if _PKG_PARENT.name == "src" else _PKG_PARENT
RISM_DIR = ROOT / "data" / "rism"

# Multilingual keywords indicating a record already carries an attribution note
ATTR_KEYWORDS_RE = re.compile(
    r"\b("
    r"attributed|ascribed|formerly ascribed|probably by|composed by|identical with|"
    r"zugeschrieben|wahrscheinlich von|fälschlich|auch unter dem namen|identisch mit|"
    r"attribuito|probabilmente di|falsamente|"
    r"attribué|probablement de|faussement|"
    r"przypisywany|připisováno|atribuido|"
    r"olim|brookb|breitkopf"
    r")\b",
    re.IGNORECASE,
)

BROOK_RE = re.compile(r"(BrookB\s*1966[^;|]*|Breitkopf\s*(?:Cat|Themat|Suppl)[^;|]*)", re.IGNORECASE)
ANON_NAMES = {"anonymus", "anonymous", "anon.", "anon", "unknown", ""}

# Only true composer / attributed-composer MARC 700$4 relator codes
COMPOSER_RELATORS = {"cmp", "att"}

_YEAR_RE = re.compile(r"\b(1[4-9]\d{2}|20\d{2})\b")
_RANGE_SHORT_RE = re.compile(r"\b(1[4-9]\d{2})\s*[-–/]\s*(\d{2})\b")
_DECADE_RE = re.compile(r"\b(1[4-9]\d)[xX\-?]\b")
_CENTURY_X_RE = re.compile(r"\b(1[4-9])[xX\-?]{2}\b")
_CENTURY_ORD_RE = re.compile(r"\b(1[5-9]|20)\s*(?:\.\s*(?:sc|jh|s\.?|c\.?)|(?:th|st|nd|rd)\s*c)", re.IGNORECASE)
_BEFORE_RE = re.compile(r"\b(?:before|vor|ante|avant|bis)\s+(1[4-9]\d{2}|20\d{2})\b", re.IGNORECASE)
_AFTER_RE = re.compile(r"\b(?:after|nach|post|après|seit|ab)\s+(1[4-9]\d{2}|20\d{2})\b", re.IGNORECASE)
_LIFE_RANGE_RE = re.compile(r"(1[4-9]\d{2}|20\d{2})\s*[c.?]*\s*[-–]\s*(1[4-9]\d{2}|20\d{2})?")
_DEATH_ONLY_RE = re.compile(r"(?:^[-–]\s*|[†d]\.?\s*)(1[4-9]\d{2}|20\d{2})")


def _fmt_ints(vals: List[int]) -> str:
    return ",".join(str(v) for v in vals)


def _fmt_floats(vals: List[float]) -> str:
    return ",".join(f"{v:.2f}" for v in vals)


def parse_date_bounds(date_raw: str, field_008: str = "") -> Tuple[Optional[int], Optional[int]]:
    """Parse (date_min, date_max) integer years from MARC 260$c / 264$c / 046 / 008."""
    s = (date_raw or "").strip()
    years: List[int] = []

    if s:
        # Handle "before 1780" / "after 1830"
        mb = _BEFORE_RE.search(s)
        ma = _AFTER_RE.search(s)
        if mb and not ma:
            return None, int(mb.group(1))
        if ma and not mb:
            return int(ma.group(1)), None

        # Handle abbreviated ranges like "1760-70"
        for m in _RANGE_SHORT_RE.finditer(s):
            y1 = int(m.group(1))
            y2 = (y1 // 100) * 100 + int(m.group(2))
            if y2 < y1:
                y2 += 100
            years.extend([y1, y2])

        for m in _YEAR_RE.finditer(s):
            years.append(int(m.group(1)))

        if years:
            return min(years), max(years)

        # Decade patterns like "176x" or "176-"
        md = _DECADE_RE.search(s)
        if md:
            base = int(md.group(1)) * 10
            return base, base + 9

        # Century patterns like "17xx" / "18xx"
        mcx = _CENTURY_X_RE.search(s)
        if mcx:
            base = int(mcx.group(1)) * 100
            return base, base + 99

        # Century ordinals like "18.sc", "18. Jh.", "19th c."
        mco = _CENTURY_ORD_RE.search(s)
        if mco:
            c = int(mco.group(1))
            return (c - 1) * 100 + 1, c * 100

    # Fallback to MARC 008 positions 7-10 and 11-14 if valid 4-digit years
    if field_008 and len(field_008) >= 15:
        for seg in (field_008[7:11], field_008[11:15]):
            if seg.isdigit():
                y = int(seg)
                if 1400 <= y <= 2030:
                    years.append(y)
        if years:
            return min(years), max(years)

    return None, None


def parse_composer_lifespan(composer_dates: str) -> Tuple[Optional[int], Optional[int]]:
    """Parse (birth_year, death_year) from MARC 100$d (e.g. '1714-1788', '1912-1997')."""
    s = (composer_dates or "").strip()
    if not s:
        return None, None
    # Skip pure century or floruit strings like '18.sc' or 'fl. 1760'
    low = s.lower()
    if "fl." in low or "sc" in low or "jh" in low:
        return None, None
    m = _LIFE_RANGE_RE.search(s)
    if m:
        b = int(m.group(1))
        d = int(m.group(2)) if m.group(2) else None
        if d is not None and d < b:
            return None, None
        return b, d
    md = _DEATH_ONLY_RE.search(s)
    if md:
        return None, int(md.group(1))
    return None, None


def classify_record_type(rism_id: str, leader: str, f593_list: List[str]) -> str:
    """Classify record_type into 'print', 'manuscript', 'collection', or 'unknown'."""
    f593 = " ; ".join(f593_list).lower()
    if "print" in f593:
        return "print"
    rid_num = rism_id.split("/")[-1] if "/" in rism_id else rism_id
    if rid_num.startswith(("990", "991", "992", "993")):
        return "print"
    if len(leader) >= 7 and leader[6] == "c":
        return "print"
    if "composite" in f593 or "collection" in f593:
        return "collection"
    if len(leader) >= 8 and leader[6:8] in ("dc", "pc"):
        return "collection"
    if "manuscript" in f593 or "autograph" in f593:
        return "manuscript"
    if len(leader) >= 7 and leader[6] == "d":
        return "manuscript"
    return "unknown"


def _init_db(db_path: Path) -> sqlite3.Connection:
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA synchronous = OFF")
    conn.execute("PRAGMA journal_mode = OFF")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -200000")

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
            record_type TEXT NOT NULL DEFAULT 'unknown',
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

        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )
    return conn


def _parse_record(elem: etree._Element) -> Tuple[tuple, List[tuple]]:
    rism_id = ""
    leader = ""
    field_008 = ""
    composer_name = ""
    composer_auth_id = ""
    composer_qualifier = ""
    composer_dates = ""
    title_parts: List[str] = []
    uniform_title = ""
    scoring_parts: List[str] = []
    date_raw = ""
    siglum = ""
    shelfmark = ""
    parent_rism_id = ""
    brook_refs: List[str] = []
    cat_refs: List[str] = []
    notes_list: List[str] = []
    digital_urls: List[str] = []
    added_composers: List[str] = []
    f593_list: List[str] = []
    already_attributed = 0

    incipit_rows: List[tuple] = []

    for child in elem:
        tag_local = child.tag.rsplit("}", 1)[-1]
        if tag_local == "leader":
            leader = (child.text or "").strip()
            continue
        if tag_local == "controlfield":
            ctag = child.get("tag")
            if ctag == "001":
                rism_id = (child.text or "").strip()
            elif ctag == "008":
                field_008 = child.text or ""
            continue
        if tag_local != "datafield":
            continue

        mtag = child.get("tag")
        if mtag not in {
            "031", "046", "100", "240", "245", "260", "264",
            "382", "500", "510", "590", "593", "594", "700", "773", "852", "856",
        }:
            continue

        # Collect subfields
        subs: Dict[str, List[str]] = {}
        for sf in child:
            code = sf.get("code")
            txt = (sf.text or "").strip()
            if code and txt:
                subs.setdefault(code, []).append(txt)

        if mtag == "100":
            if not composer_name and "a" in subs:
                composer_name = subs["a"][0]
            if not composer_auth_id and "0" in subs:
                composer_auth_id = subs["0"][0]
            if not composer_qualifier and "j" in subs:
                composer_qualifier = subs["j"][0]
            if not composer_dates and "d" in subs:
                composer_dates = subs["d"][0]

        elif mtag == "700":
            # Strictly separate relator codes ($4) from qualifiers ($j).
            # ONLY store composer / attributed-composer entries ($4 in {'cmp', 'att'}),
            # NEVER copyists (scr), former owners (fmo), dedicatees (dte), or librettists (lbt/lyr).
            relators = [r.lower() for r in subs.get("4", [])]
            quals = subs.get("j", [])
            name700 = subs.get("a", [""])[0]
            if name700 and any(r in COMPOSER_RELATORS for r in relators):
                qual_str = ",".join(quals) if quals else ",".join(r for r in relators if r in COMPOSER_RELATORS)
                added_composers.append(f"{name700} | {qual_str}")
                already_attributed = 1

        elif mtag == "240":
            parts = []
            for k in ("a", "m", "n", "r"):
                if k in subs:
                    parts.extend(subs[k])
            if parts and not uniform_title:
                uniform_title = " ; ".join(parts)

        elif mtag == "245":
            for k in ("a", "b"):
                if k in subs:
                    title_parts.extend(subs[k])

        elif mtag in ("260", "264"):
            if not date_raw and "c" in subs:
                date_raw = subs["c"][0]

        elif mtag == "046":
            if not date_raw:
                dvals = subs.get("k", []) + subs.get("l", [])
                if dvals:
                    date_raw = "-".join(dvals)

        elif mtag == "593":
            if "a" in subs:
                f593_list.extend(subs["a"])

        elif mtag == "594":
            for k in ("a", "b", "c", "e", "f", "g", "h", "i", "k", "l", "m", "n"):
                if k in subs:
                    scoring_parts.extend(subs[k])

        elif mtag == "382":
            if "a" in subs:
                scoring_parts.extend(subs["a"])

        elif mtag == "852":
            if not siglum and "a" in subs:
                siglum = subs["a"][0]
            if not shelfmark and "c" in subs:
                shelfmark = subs["c"][0]

        elif mtag == "773":
            if not parent_rism_id and "w" in subs:
                parent_rism_id = subs["w"][0]

        elif mtag == "510":
            ref_a = subs.get("a", [""])[0]
            ref_c = subs.get("c", [""])[0]
            ref_full = f"{ref_a} {ref_c}".strip()
            if ref_full:
                cat_refs.append(ref_full)
                if "brook" in ref_full.lower() or "breitkopf" in ref_full.lower():
                    brook_refs.append(ref_full)
                already_attributed = 1

        elif mtag in ("500", "590"):
            for txt in subs.get("a", []):
                notes_list.append(txt)
                if ATTR_KEYWORDS_RE.search(txt):
                    already_attributed = 1
                bm = BROOK_RE.search(txt)
                if bm:
                    brook_refs.append(bm.group(1).strip())

        elif mtag == "856":
            for u in subs.get("u", []):
                digital_urls.append(u)

        elif mtag == "031":
            pae_raw = subs.get("p", [""])[0]
            if not pae_raw:
                continue
            clef = subs.get("g", [""])[0]
            key_sig = subs.get("n", [""])[0]
            time_sig = subs.get("o", [""])[0]
            parsed = parse_pae(pae_raw, clef=clef, key_sig=key_sig, time_sig=time_sig)
            feats = parsed.to_features()
            incipit_rows.append(
                (
                    rism_id,
                    subs.get("a", [""])[0],
                    subs.get("b", [""])[0],
                    subs.get("c", [""])[0],
                    subs.get("m", [""])[0],
                    subs.get("d", [""])[0],
                    subs.get("t", [""])[0],
                    clef,
                    key_sig,
                    time_sig,
                    subs.get("r", [""])[0],
                    pae_raw,
                    1 if feats["parse_ok"] else 0,
                    feats["note_count"],
                    _fmt_ints(feats["midi_pitches"]),
                    _fmt_ints(feats["chromatic_intervals"]),
                    _fmt_ints(feats["diatonic_intervals"]),
                    _fmt_ints(feats["raw_chromatic_intervals"]),
                    _fmt_floats(feats["duration_ratios"]),
                )
            )

    cname_low = composer_name.strip().lower()
    is_anonymus = 1 if (cname_low in ANON_NAMES or cname_low.startswith("anonymus")) else 0
    record_type = classify_record_type(rism_id, leader, f593_list)
    date_min, date_max = parse_date_bounds(date_raw, field_008)
    comp_birth, comp_death = parse_composer_lifespan(composer_dates)

    scoring_str = ", ".join(dict.fromkeys(scoring_parts))
    notes_summary = " | ".join(notes_list)[:4000] if notes_list else ""
    added_composers_str = "; ".join(dict.fromkeys(added_composers))[:600] if added_composers else ""
    brook_str = " | ".join(dict.fromkeys(brook_refs)) if brook_refs else ""
    cat_refs_str = " | ".join(dict.fromkeys(cat_refs))[:1000] if cat_refs else ""
    dedup_urls = list(dict.fromkeys(digital_urls))
    digital_url = dedup_urls[0] if dedup_urls else ""
    digital_urls_json = json.dumps(dedup_urls, ensure_ascii=False) if dedup_urls else ""

    source_row = (
        rism_id,
        composer_name,
        composer_auth_id,
        composer_qualifier,
        composer_dates[:60],
        comp_birth,
        comp_death,
        is_anonymus,
        record_type,
        " : ".join(title_parts)[:400],
        uniform_title[:300],
        scoring_str[:250],
        date_raw[:80],
        date_min,
        date_max,
        siglum[:60],
        shelfmark[:120],
        parent_rism_id[:40],
        brook_str[:300],
        already_attributed,
        added_composers_str,
        cat_refs_str,
        notes_summary,
        digital_url[:300],
        digital_urls_json[:2000],
    )
    return source_row, incipit_rows


def ingest_rism(
    xml_gz_path: Path,
    db_path: Path,
    limit: Optional[int] = None,
    batch_size: int = 10000,
) -> dict:
    t0 = time.time()
    conn = _init_db(db_path)
    cur = conn.cursor()

    src_batch: List[tuple] = []
    inc_batch: List[tuple] = []
    n_sources = 0
    n_incipits = 0
    n_parse_ok = 0
    n_anonymus = 0
    n_brook = 0
    n_prints = 0
    n_added_cmp = 0

    proc = subprocess.Popen(
        ["gzip", "-dc", str(xml_gz_path)],
        stdout=subprocess.PIPE,
        bufsize=1024 * 1024,
    )
    assert proc.stdout is not None

    src_sql = "INSERT OR REPLACE INTO sources VALUES (" + ",".join("?" * 25) + ")"
    inc_sql = (
        "INSERT INTO incipits (rism_id,work_no,movement_no,excerpt_no,voice_role,heading,"
        "text_incipit,clef,key_sig,time_sig,key_label,pae_raw,parse_ok,note_count,"
        "midi_pitches,chrom_iv,diat_iv,raw_chrom_iv,dur_ratios) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
    )

    try:
        context = etree.iterparse(proc.stdout, events=("end",), recover=True)
        for _, elem in context:
            tag_local = elem.tag.rsplit("}", 1)[-1]
            if tag_local != "record":
                continue

            src_row, inc_rows = _parse_record(elem)
            if src_row[0]:
                src_batch.append(src_row)
                inc_batch.extend(inc_rows)
                n_sources += 1
                n_incipits += len(inc_rows)
                n_parse_ok += sum(r[12] for r in inc_rows)
                if src_row[7] == 1:
                    n_anonymus += 1
                if src_row[8] == "print":
                    n_prints += 1
                if src_row[18]:
                    n_brook += 1
                if src_row[20]:
                    n_added_cmp += 1

            elem.clear()
            while elem.getprevious() is not None:
                del elem.getparent()[0]

            if len(src_batch) >= batch_size:
                cur.executemany(src_sql, src_batch)
                cur.executemany(inc_sql, inc_batch)
                conn.commit()
                src_batch.clear()
                inc_batch.clear()

                if n_sources % 100000 == 0:
                    dt = time.time() - t0
                    print(
                        f"  {n_sources:>9,} sources | {n_incipits:>9,} incipits "
                        f"| {n_prints:,} prints | {n_brook:,} BrookB | {dt:6.1f}s ({n_sources/dt:,.0f} rec/s)",
                        flush=True,
                    )

            if limit and n_sources >= limit:
                break
    finally:
        proc.stdout.close()
        proc.terminate()
        proc.wait()

    if src_batch:
        cur.executemany(src_sql, src_batch)
    if inc_batch:
        cur.executemany(inc_sql, inc_batch)
    conn.commit()

    print("Building SQLite indexes...", flush=True)
    t_idx = time.time()
    conn.executescript(
        """
        CREATE INDEX idx_sources_anonymus ON sources(is_anonymus);
        CREATE INDEX idx_sources_composer ON sources(composer_name);
        CREATE INDEX idx_sources_anon_comp ON sources(is_anonymus, composer_name);
        CREATE INDEX idx_sources_parent ON sources(parent_rism_id) WHERE parent_rism_id != '';
        CREATE INDEX idx_sources_siglum_shelf ON sources(siglum, shelfmark);
        CREATE INDEX idx_sources_record_type ON sources(record_type);
        CREATE INDEX idx_sources_brook ON sources(brook_ref) WHERE brook_ref != '';
        CREATE INDEX idx_incipits_rism_id ON incipits(rism_id);
        CREATE INDEX idx_incipits_note_count ON incipits(note_count);
        CREATE INDEX idx_incipits_key_chrom ON incipits(key_sig, chrom_iv);
        """
    )
    stats = {
        "schema_version": "3",
        "n_sources": n_sources,
        "n_incipits": n_incipits,
        "n_parse_ok": n_parse_ok,
        "parse_ok_pct": round(100.0 * n_parse_ok / max(n_incipits, 1), 2),
        "n_anonymus": n_anonymus,
        "n_prints": n_prints,
        "n_added_composers": n_added_cmp,
        "n_brook_sources": n_brook,
        "elapsed_sec": round(time.time() - t0, 1),
        "index_sec": round(time.time() - t_idx, 1),
    }
    for k, v in stats.items():
        conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, str(v)))
    conn.commit()
    conn.close()
    print(f"Done in {stats['elapsed_sec']}s: {json.dumps(stats, indent=2)}")
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ingest RISM MARCXML export into local SQLite and optionally build the 4-gram inverted index."
    )
    parser.add_argument("--xml", type=Path, default=RISM_DIR / "source-latest.xml.gz")
    parser.add_argument("--db", type=Path, default=RISM_DIR / "rism.sqlite")
    parser.add_argument("--index-dir", type=Path, default=None, help="Output directory for inverted index (default: <db_dir>/inv_index)")
    parser.add_argument("--build-index", action="store_true", help="Also build the 4-gram inverted index after ingest")
    parser.add_argument("--index-only", action="store_true", help="Skip MARCXML ingest and only build the inverted index from an existing --db")
    parser.add_argument("--limit", type=int, default=None, help="Optional record limit for quick testing")
    args = parser.parse_args()

    if not args.index_only:
        ingest_rism(args.xml, args.db, limit=args.limit)
    if args.build_index or args.index_only:
        from .match import build_inverted_index

        out_dir = args.index_dir or (args.db.parent / "inv_index")
        build_inverted_index(db_path=args.db, out_dir=out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
