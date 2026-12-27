# rism-attribution

Open symbolic datasets for the original Breitkopf thematic catalogs, a fast offline melodic search engine for **RISM** (*Répertoire International des Sources Musicales*), and possible rediscoveries of lost works of music.

This repository brings together three pieces:

1. **A Melodically Searchable Breitkopf Thematic Catalogue (`1762–1787`):** Barry Brook's standard 1966 reprint indexes Breitkopf's 22 catalogues only by *composer name*, and digitized library scans are static page images—neither lets you search by melody, key, instrumentation, or lyrics. [`catalogs/breitkopf/`](catalogs/breitkopf/README.md) provides all **22 volumes** (**11,868** musical incipits across **1,307** composers) as structured JSONL with Verovio-validated Plaine & Easie Code (PAEC), chordal notation, pre-computed pitch/interval/rhythm features, vocal text incipits, commercial set groupings, exact MDZ Munich IIIF coordinates, and a **[live interactive Verovio sheet-music explorer](https://franklee77.github.io/rism-attribution/catalogs/breitkopf/)**.
2. **A Fault-Tolerant Offline RISM Melodic Search Engine:** RISM's web search is built for single-query lookups in a browser, not bulk corpus matching, cliché filtering, or fuzzy alignment across 18th-century copyist variants. [`rism_attribution/`](rism_attribution/) and [`scripts/search_rism.py`](scripts/search_rism.py) index RISM's entire free bulk MARCXML dump (**1.66M records**, **2.15M incipits**) locally into SQLite + a transposition-invariant 4-gram/5-gram inverted index with corpus-IDF rarity weighting, rest-aware Smith–Waterman local alignment, MARC `773` parent-collection inheritance, and chronological/lyric guardrails—calibrated on the Dec 1, 2026 RISM snapshot at **96.11%** top-10 target retrieval (`98.89%` `KNOWN_CONCORDANCE`) across 180 pre-filtered high-similarity `[BrookB 1966]` concordances and **0 / 1,500** (`0.00%` observed, `~0.20%` 95% upper bound) `TIER_A_HIGH` false hits on chimeric decoys (see [`docs/benchmark_v3.json`](docs/benchmark_v3.json)).
3. **Audited Rediscovery Leads & Attributions ([`FINDINGS.md`](FINDINGS.md)):** Matching all 22 Breitkopf volumes against RISM's anonymous manuscripts and adversarially auditing top hits surfaced **5 preliminary rediscovery leads** with no named concordance in the RISM snapshot searched—including a complete 48-measure harpsichord sonata by **Maria Teresa Agnesi** (with a modern piano edition), a 1763 *Musique de Table* by **Johann Friedrich Fasch**, and a **Carl Stamitz** bassoon concerto listed *verschollen* ("completely lost") in Kaiser (1962)—alongside **4 strongly supported attributions** of currently anonymous RISM manuscripts (pending specialist review) and **1 caught 1767 publisher misattribution**.

> **Start here:** Read **[`FINDINGS.md`](FINDINGS.md)** for the illustrated, plain-English showcase of all 10 curated case studies—complete with cropped 18th-century Breitkopf prints, Verovio-rendered RISM incipits, and the exact offline library/archive verification checks still needed.

## Flagship Rediscovery Leads at a Glance

| # | Composer | Work | Anonymous RISM Source | Highlight |
|---:|---|---|---|---|
| 1 | [**Maria Teresa Agnesi**](FINDINGS.md#1-maria-teresa-agnesi--harpsichord-sonata-ii-in-g-major) | Harpsichord Sonata II in G major | `CZ-Pu 59 R 3876` (Prague) | Complete 48-bar work recovered ([PDF](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.pdf) · [MIDI](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.mid)) |
| 2 | [**Johann Friedrich Fasch**](FINDINGS.md#2-johann-friedrich-fasch--musique-de-table-in-g-major) | *Musique de Table* in G major | `D-RUl SH 598` (Rudolstadt) | 16/16 unique match + exact subtitle; signed by E. L. Gerber (1776) |
| 3 | [**Carl Stamitz**](FINDINGS.md#3-carl-stamitz--bassoon-concerto-i-in-f-major) | Bassoon Concerto I in F major | `D-SWl Mus.346` (Schwerin) | Listed *verschollen* ("completely lost") in Kaiser (1962) |
| 4 | [**Wilhelm Gottfried Enderle**](FINDINGS.md#4-wilhelm-gottfried-enderle--violin-concerto-in-a-major) | Violin Concerto in A major | `A-M VI 1231` (Melk Abbey) | Unique 9-note triplet fingerprint; all 5 parts survive complete |
| 5 | [**Ignazio Fiorillo**](FINDINGS.md#5-ignazio-fiorillo--sinfonia-i-in-g-major) | Sinfonia I in G major | `N-T XM 120` (Trondheim) | 17/17 verbatim note match + exact 4-part string scoring |

See **[`FINDINGS.md`](FINDINGS.md)** for full visual comparisons, 4 additional strongly supported *Anonymus* attributions pending specialist review (including a copy of **Štěpán's** `PicŠ Š.117` that restores missing orchestral parts), and the caught **Höckh / "Seiffert"** misattribution counter-example.

## Repository Structure

- [`FINDINGS.md`](FINDINGS.md) — Top-level GitHub-rendered visual showcase of the 10 audited Breitkopf → RISM *Anonymus* case studies.
- [`docs/pipeline.md`](docs/pipeline.md) & [`docs/benchmark_v3.json`](docs/benchmark_v3.json) — End-to-end explanation of the extraction, offline RISM matching, RISM snapshot provenance, reproducible calibration benchmarks, and multi-model adversarial audit methodology.
- [`findings/`](findings/README.md) — Supporting assets and modern performing editions, organized by source catalog:
  - `findings/breitkopf/agnesi_sonata_g/` — Complete, 3-model-audited modern piano edition of Maria Teresa Agnesi's *Sonata in G major* (`CZ-Pu 59 R 3876`, ff. 19v–20v; [PDF](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.pdf), [MIDI](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.mid), [MusicXML](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.musicxml), [editorial notes](findings/breitkopf/agnesi_sonata_g/README.md), and `engrave.py`).
  - `findings/breitkopf/excerpts/` & `rism_incipits/` — Cropped historical Breitkopf scan excerpts and Verovio-rendered RISM incipit graphics embedded in `FINDINGS.md`.
- `catalogs/` — Machine-readable symbolic incipit datasets extracted from historical thematic catalogs:
  - [`catalogs/breitkopf/`](catalogs/breitkopf/README.md) — All 22 volumes of the Breitkopf Thematic Catalogues (1762–1787; 11,868 records in `volumes/*.jsonl` with IIIF coordinates, bibliographic metadata, PAEC notation, and pre-computed MIR features), MDZ manifest index, and a **[live Verovio catalog explorer](https://franklee77.github.io/rism-attribution/catalogs/breitkopf/)** ([`index.html`](catalogs/breitkopf/index.html)).
- `rism_attribution/` — Core Plaine & Easie Code (PAEC) parser (`pae.py`), Verovio PAEC verifier (`verify_omr.py`), streaming RISM MARCXML indexer (`rism_ingest.py`), and multi-signal matcher (`match.py`).
- `scripts/` — Offline CLI tools:
  - `scripts/fetch_rism.py` — Download RISM's open bulk MARCXML export into `data/rism/`.
  - `scripts/search_rism.py` — Search the local RISM index with a single PAEC incipit or any JSONL catalog file.
  - `scripts/eval_matcher.py` — Reproduce held-out `[BrookB 1966]` recall and decoy false-discovery-rate benchmarks.
- `tests/` — Offline unit tests.

## Quick Start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -q tests/
```

### Build the Local RISM Index & Search

```bash
# 1. Download RISM's open bulk MARCXML export (~1.66M records -> data/rism/)
.venv/bin/python scripts/fetch_rism.py

# 2. Ingest MARCXML into SQLite + build the 4-gram inverted index
.venv/bin/python -m rism_attribution.rism_ingest --build-index

# 3. Search RISM with a single PAEC melody (e.g., Fasch's 1763 Musique de Table)
.venv/bin/python scripts/search_rism.py \
  --pae "{6,G'GFG}{6,G'BAB}/{6,G'GFG}{6,G''DCD}/" --clef G-2 --key xF --time 2/4 --anonymus-only

# 4. Or batch-search any extracted JSONL catalog volume
.venv/bin/python scripts/search_rism.py \
  --jsonl catalogs/breitkopf/volumes/supp02_1767.jsonl \
  --bucket ANONYMUS_CONCORDANCE_CANDIDATE --tier TIER_A_HIGH --out supp02_hits.json
```

## Contact & Verification

If you are a musicologist, librarian, archivist, or performer who recognizes one of these manuscripts, has access to one of the offline catalogues or undigitized sources listed in [`FINDINGS.md`](FINDINGS.md), or spots an error, please open a GitHub Issue or reach out via **[franklee.me](https://franklee.me)**.

## Licenses

- **Code (`rism_attribution/`, `scripts/`, `tests/`, `findings/*/*/engrave.py`):** MIT License (see [`LICENSE`](LICENSE)).
- **Curated findings (`FINDINGS.md`), symbolic datasets (`catalogs/`), documentation (`docs/`), rendered incipits & modern editions (`findings/`):** [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (see [`LICENSE`](LICENSE)).
- **Third-party facsimile excerpts (`findings/*/excerpts/`):** Excluded from MIT and CC-BY-4.0; governed by MDZ Munich [`NoC-NC/1.0`](https://rightsstatements.org/vocab/NoC-NC/1.0/) (non-commercial reuse only) and National Library of the Czech Republic / Manuscriptorium open-access terms.

## Data Sources & Attributions

- **RISM Open Data:** Bibliographic metadata and musical incipits matched locally against the [RISM](https://rism.info/) open MARCXML dataset, licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/).
- **Breitkopf Thematic Catalogues (1762–1787):** High-resolution IIIF scans provided by the **Bayerische Staatsbibliothek / Münchener DigitalisierungsZentrum (MDZ)** (`digitale-sammlungen.de`; No Copyright – Non-Commercial Use Only / Public Domain historical prints; individual BSB IDs and IIIF manifest URLs listed in `catalogs/breitkopf/catalog.json`).
- **Maria Teresa Agnesi Manuscript (`CZ-Pu 59 R 3876`, ff. 19v–20v):** Digital facsimile provided open access by the **National Library of the Czech Republic (Národní knihovna České republiky)** via [Manuscriptorium](https://www.manuscriptorium.com/apps/index.php?direct=record&pid=AIPDIG-NKCR__59_R_3876___3ICKKPB-cs) (RISM A/II [`sources/550501143`](https://rism.online/sources/550501143)).
- **Engraving & Symbolic Validation:** Powered by [Verovio](https://www.verovio.org/) (LGPL-3.0).
