#!/usr/bin/env python3
"""Search a local offline RISM index using a single PAEC melody or a JSONL incipit catalog.

Examples:
  # 1. Search RISM with a single Plaine & Easie Code (PAEC) incipit
  python scripts/search_rism.py \\
    --pae "4''D{8.G3FG}4D-/4E{8.G3FG}4E-" --clef C-1 --key xF --time c --anonymus-only

  # 2. Batch-search a symbolic catalog JSONL (e.g. a Breitkopf volume)
  python scripts/search_rism.py \\
    --jsonl catalogs/breitkopf/volumes/supp02_1767.jsonl \\
    --bucket ANONYMUS_CONCORDANCE_CANDIDATE --tier TIER_A_HIGH --out supp02_hits.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

try:
    from rism_attribution.match import (
        RISMMatcher,
        classify_entry,
        cluster_witnesses,
        derive_composer_aliases,
        extract_breitkopf_year,
        is_breitkopf_anonymo,
    )
    from rism_attribution.verify_omr import extract_record_fields, load_extracted_records
except ImportError:  # Fallback inside private workspace
    from rism_attribution.match import (  # type: ignore[no-redef]
        RISMMatcher,
        classify_entry,
        cluster_witnesses,
        derive_composer_aliases,
        extract_breitkopf_year,
        is_breitkopf_anonymo,
    )
    from rism_attribution.verify_omr import (  # type: ignore[no-redef]
        extract_record_fields,
        load_extracted_records,
    )


def search_single_pae(
    matcher: RISMMatcher,
    pae: str,
    clef: str = "G-2",
    key_sig: str = "",
    time_sig: str = "",
    instrumentation: str = "",
    text_incipit: str = "",
    composer: str = "",
    year: int = 1780,
    top_k: int = 10,
    anonymus_only: bool = False,
) -> list[dict]:
    """Run a single PAEC query against the local RISM index and return ranked clusters."""
    hits = matcher.search_pae(
        pae,
        clef=clef,
        key_sig=key_sig,
        time_sig=time_sig,
        instrumentation=instrumentation,
        text_incipit=text_incipit,
        top_k=max(top_k * 3, 15),
        breitkopf_year=year,
    )
    if anonymus_only:
        hits = [h for h in hits if h.get("is_anonymus")]
    item_stub = {"composer": composer}
    aliases = derive_composer_aliases(item_stub) if composer else None
    clusters = cluster_witnesses(
        hits,
        expected_aliases=aliases,
        is_anonymo_entry=is_breitkopf_anonymo(item_stub) if composer else False,
        max_clusters=top_k,
        query_composer=composer,
    )
    return clusters


def search_jsonl_catalog(
    matcher: RISMMatcher,
    jsonl_path: Path,
    top_k: int = 5,
    limit: int | None = None,
    bucket_filter: str | None = None,
    tier_filter: str | None = None,
    anonymus_only: bool = False,
) -> tuple[list[dict], Counter]:
    """Match entries from a symbolic JSONL catalog file against the local RISM index."""
    records, _ = load_extracted_records(jsonl_path)
    if limit is not None:
        records = records[:limit]

    results: list[dict] = []
    bucket_counts: Counter = Counter()

    for rec in records:
        fields = extract_record_fields(rec)
        pae = fields.get("pae_soprano") or fields.get("pae_full") or ""
        if not pae:
            continue
        composer = fields.get("composer") or ""
        year = extract_breitkopf_year(rec) or 1780
        q_work_label = f"{fields.get('work_type') or (rec.get('metadata') or {}).get('work_type') or ''} | {fields.get('work_label') or ''}".strip(" |")
        hits = matcher.search_pae(
            pae,
            clef=fields.get("clef") or "G-2",
            key_sig=fields.get("key_sig") or "",
            time_sig=fields.get("time_sig") or "",
            instrumentation=fields.get("instrumentation") or "",
            text_incipit=fields.get("text_incipit") or "",
            top_k=max(top_k * 3, 15),
            breitkopf_year=year,
            work_label=q_work_label,
        )
        aliases = derive_composer_aliases(rec)
        clusters = cluster_witnesses(
            hits,
            expected_aliases=aliases,
            is_anonymo_entry=is_breitkopf_anonymo(rec),
            max_clusters=top_k,
            query_composer=composer,
        )
        verdict = classify_entry(rec, clusters, n_docs=max(1, matcher.n_docs))
        bucket = verdict.get("bucket", "UNMATCHED")
        tier = verdict.get("confidence_tier", "")
        bucket_counts[bucket] += 1

        if anonymus_only and bucket != "ANONYMUS_CONCORDANCE_CANDIDATE":
            continue
        if bucket_filter and bucket != bucket_filter:
            continue
        if tier_filter and tier != tier_filter:
            continue

        win_idx = verdict.get("winning_cluster_index")
        top_cluster = (
            clusters[win_idx]
            if isinstance(win_idx, int) and 0 <= win_idx < len(clusters)
            else (clusters[0] if clusters else None)
        )
        rep = (top_cluster.get("representative") or {}) if top_cluster else {}
        results.append(
            {
                "id": rec.get("id"),
                "composer": composer,
                "instrumentation": fields.get("instrumentation") or "",
                "clef": fields.get("clef") or "",
                "key_sig": fields.get("key_sig") or "",
                "time_sig": fields.get("time_sig") or "",
                "pae": pae,
                "bucket": bucket,
                "confidence_tier": tier,
                "top_match": (
                    {
                        "rism_id": rep.get("rism_id"),
                        "rism_url": f"https://rism.online/{rep.get('rism_id')}",
                        "composer": rep.get("composer"),
                        "is_anonymus": bool(rep.get("is_anonymus")),
                        "siglum": rep.get("siglum"),
                        "shelfmark": rep.get("shelfmark"),
                        "witness_count": top_cluster.get("witness_count", 1),
                        "score": round(float(top_cluster.get("score", 0.0)), 4),
                        "align_score": round(float(top_cluster.get("align_score", 0.0)), 4),
                        "rhythm_sim": round(float(top_cluster.get("rhythm_sim", 0.0)), 4),
                        "ngram_idf": round(float(top_cluster.get("ngram_idf", 0.0)), 2),
                    }
                    if top_cluster and rep
                    else None
                ),
            }
        )
    return results, bucket_counts


def format_cluster_line(idx: int, c: dict) -> str:
    rep = c.get("representative") or {}
    rid = rep.get("rism_id", "")
    comp = rep.get("composer") or "Anonymus"
    loc = f"{rep.get('siglum', '')} {rep.get('shelfmark', '')}".strip()
    n_wit = c.get("witness_count", 1)
    wit_note = f" (+{n_wit - 1} witnesses)" if n_wit > 1 else ""
    score = float(c.get("score", 0.0))
    asim = float(c.get("align_score", 0.0))
    rsim = float(c.get("rhythm_sim", 0.0))
    idf = float(c.get("ngram_idf", 0.0))
    return (
        f"  {idx:2d}. [{score:.3f} | align={asim:.2f} rhy={rsim:.2f} idf={idf:.1f}] "
        f"{comp} — {loc}{wit_note} (https://rism.online/{rid})"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pae", help="Single Plaine & Easie Code (PAEC) incipit string to search.")
    mode.add_argument("--jsonl", type=Path, help="Path to a symbolic catalog JSONL file to batch-search.")

    parser.add_argument("--clef", default="G-2", help="PAEC clef for --pae mode (default: G-2).")
    parser.add_argument("--key", dest="key_sig", default="", help="PAEC key signature for --pae mode (e.g. xF, bBE).")
    parser.add_argument("--time", dest="time_sig", default="", help="PAEC time signature for --pae mode (e.g. c, 2/4, 3/8).")
    parser.add_argument("--instrumentation", default="", help="Optional instrumentation hint for --pae mode.")
    parser.add_argument("--text", dest="text_incipit", default="", help="Optional vocal text incipit for --pae mode.")
    parser.add_argument("--composer", default="", help="Optional expected composer name for --pae mode.")
    parser.add_argument("--year", type=int, default=1780, help="Approximate catalog year (default: 1780).")

    parser.add_argument("--anonymus-only", action="store_true", help="Show only Anonymus matches / candidates.")
    parser.add_argument("--bucket", default=None, help="Filter JSONL results by classification bucket.")
    parser.add_argument("--tier", default=None, help="Filter JSONL results by confidence tier (e.g. TIER_A_HIGH).")
    parser.add_argument("--top", type=int, default=10, help="Maximum clusters per query (default: 10).")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of JSONL rows processed.")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON file path to write full results.")

    parser.add_argument(
        "--db",
        type=Path,
        default=ROOT / "data" / "rism" / "rism.sqlite",
        help="Path to local RISM SQLite database (default: data/rism/rism.sqlite).",
    )
    parser.add_argument(
        "--index-dir",
        type=Path,
        default=ROOT / "data" / "rism" / "inv_index",
        help="Path to local RISM inverted index directory (default: data/rism/inv_index).",
    )
    args = parser.parse_args()

    if not args.db.exists():
        print(
            f"Local RISM database not found at {args.db}.\n"
            "Build it first with:\n"
            "  python scripts/fetch_rism.py\n"
            "  python -m rism_attribution.rism_ingest --build-index",
            file=sys.stderr,
        )
        return 2
    if not (args.index_dir / "meta.json").exists():
        print(
            f"Local RISM inverted index not found in {args.index_dir}.\n"
            "Build it from your SQLite database with:\n"
            f"  python -m rism_attribution.rism_ingest --index-only --db {args.db} --index-dir {args.index_dir}",
            file=sys.stderr,
        )
        return 2

    matcher = RISMMatcher(db_path=args.db, index_dir=args.index_dir)

    if args.pae:
        clusters = search_single_pae(
            matcher,
            pae=args.pae,
            clef=args.clef,
            key_sig=args.key_sig,
            time_sig=args.time_sig,
            instrumentation=args.instrumentation,
            text_incipit=args.text_incipit,
            composer=args.composer,
            year=args.year,
            top_k=args.top,
            anonymus_only=args.anonymus_only,
        )
        print(f"Found {len(clusters)} cluster(s) for PAEC query:")
        for i, c in enumerate(clusters, start=1):
            print(format_cluster_line(i, c))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(clusters, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Wrote {args.out}")
        return 0

    results, counts = search_jsonl_catalog(
        matcher,
        jsonl_path=args.jsonl,
        top_k=args.top,
        limit=args.limit,
        bucket_filter=args.bucket,
        tier_filter=args.tier,
        anonymus_only=args.anonymus_only,
    )
    print(f"Processed {sum(counts.values())} entries from {args.jsonl.name}; matched filter: {len(results)}")
    print("Bucket counts:", dict(counts.most_common()))
    for row in results[:25]:
        tm = row.get("top_match") or {}
        print(
            f"  {row['id']} | {row['composer']} | {row['bucket']} ({row['confidence_tier']}) -> "
            f"{tm.get('siglum', '')} {tm.get('shelfmark', '')} ({tm.get('rism_url', '')}) score={tm.get('score')}"
        )
    if len(results) > 25:
        print(f"  ... ({len(results) - 25} more; pass --out results.json to save all)")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps({"bucket_counts": dict(counts), "results": results}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
