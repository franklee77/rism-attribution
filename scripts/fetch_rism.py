#!/usr/bin/env python3
"""Download the RISM monthly bulk MARCXML export and pin its snapshot metadata.

All large files are saved into data/rism/ (gitignored).
"""
import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RISM_DIR = ROOT / "data" / "rism"
FILES_JSON_URL = "https://rism.digital/exports/files.json"
SOURCE_URL = "https://rism.digital/exports/source-latest.xml.gz"
UA = "rism-attribution/1.0 (open scholarly musicology)"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download the RISM monthly bulk MARCXML export (~500 MB) and save snapshot metadata."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=RISM_DIR,
        help=f"Destination directory for RISM export files (default: {RISM_DIR})",
    )
    args = parser.parse_args()
    out_dir = args.out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch files.json for provenance & checksum verification
    req = urllib.request.Request(FILES_JSON_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        files_meta = json.loads(resp.read().decode("utf-8"))
    (out_dir / "files.json").write_text(json.dumps(files_meta, indent=2), encoding="utf-8")
    print(f"Saved {out_dir / 'files.json'}")

    # 2. Download source-latest.xml.gz
    dest = out_dir / "source-latest.xml.gz"
    tmp = out_dir / "source-latest.xml.gz.part"
    t0 = time.time()
    req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length", "0") or 0)
        done = 0
        with tmp.open("wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                done += len(chunk)
                if total and done % (50 * 1024 * 1024) < 1024 * 1024:
                    pct = 100.0 * done / total
                    print(f"  {done / (1024*1024):6.1f} / {total / (1024*1024):.1f} MB ({pct:.1f}%)", flush=True)
    tmp.replace(dest)
    dt = time.time() - t0
    digest = sha256_file(dest)
    size = dest.stat().st_size

    snapshot = {
        "downloaded_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source_url": SOURCE_URL,
        "bytes": size,
        "sha256": digest,
        "elapsed_sec": round(dt, 1),
        "files_json": files_meta,
    }
    (out_dir / "snapshot.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Downloaded {dest.name}: {size / (1024*1024):.2f} MB in {dt:.1f}s (sha256={digest[:16]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
