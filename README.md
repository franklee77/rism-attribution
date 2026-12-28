# rism-attribution

Open symbolic datasets for the original Breitkopf thematic catalogs, a fast local melodic search engine for **RISM** (*Répertoire International des Sources Musicales*), and possible rediscoveries of lost works of music.

This repository brings together three pieces:

1. **Melodically Searchable 18th-Century Thematic Catalogs (`15,145` Incipits across 4 Catalogs):** Barry Brook's standard 1966 reprint indexes Breitkopf only by *composer name*, and digitized library scans are static page images—neither lets you search by melody, key, instrumentation, or lyrics. [`catalogs/`](catalogs/) provides **four** open symbolic thematic catalog datasets as structured JSONL with Verovio-validated Plaine & Easie Code (PAEC), chordal notation, pre-computed pitch/interval/rhythm features, vocal text incipits, and IIIF coordinates:
   - [**Breitkopf (Leipzig, 1762–1787)**](catalogs/breitkopf/README.md) — 22 volumes, **11,868** incipits across **1,307** composers + **[live Verovio explorer](https://franklee77.github.io/rism-attribution/catalogs/breitkopf/)**
   - [**Ringmacher (Berlin, 1773)**](catalogs/ringmacher/README.md) — **627** incipits across **174** composers
   - [**Lukas Sarasin (Basel, ca. 1760–1802)**](catalogs/sarasin/README.md) — handwritten catalog, **1,352** incipits across **226** composers
   - [**Dresden Catholic Court Church (1765 & ca. 1780–84)**](catalogs/dresden_church/README.md) — 2 paired handwritten sacred catalogs, **1,298** incipits across **143** composers
2. **A Fault-Tolerant RISM Melodic Search Engine:** RISM's web search is built for single-query lookups in a browser, not bulk corpus matching, cliché filtering, or fuzzy alignment across 18th-century copyist variants. [`rism_attribution/`](rism_attribution/) and [`scripts/search_rism.py`](scripts/search_rism.py) index RISM's entire free bulk MARCXML dump (**1.66M records**, **2.15M incipits**) locally into SQLite + a transposition-invariant 4-gram/5-gram inverted index with corpus-IDF rarity weighting, rest-aware Smith–Waterman local alignment, MARC `773` parent-collection inheritance, and chronological/lyric guardrails—calibrated on the Dec 1, 2026 RISM snapshot at **96.11%** top-10 target retrieval (`98.89%` `KNOWN_CONCORDANCE`) across 180 pre-filtered high-similarity `[BrookB 1966]` concordances and **0 / 1,500** (`0.00%` observed, `~0.20%` 95% upper bound) `TIER_A_HIGH` false hits on chimeric decoys (see [`docs/benchmark_v3.json`](docs/benchmark_v3.json)).
3. **4-Model-Audited Rediscovery Leads, Misattribution Solves & Attributions ([`FINDINGS.md`](FINDINGS.md)):** Matching all 22 Breitkopf volumes against RISM and adversarially auditing every showcase case across four frontier AI model families surfaced **7 preliminary rediscovery leads** with no named concordance in the RISM snapshot searched—including a complete 48-measure harpsichord sonata by **Maria Teresa Agnesi** (with a modern piano edition), a 1763 *Musique de Table* by **Johann Friedrich Fasch**, a **Carl Stamitz** bassoon concerto listed *verschollen* in Kaiser (1962), a complete 5-part violin concerto by **Wilhelm Gottfried Enderle**, a digitized 1752 violin sonata by **Carl Höckh** copied by J. L. A. Rust, and a **Franz Querfurth** double symphony recovery—plus **2 landmark misattribution / lost-title solves** (de-attributing a `"Mozart" KV deest` manuscript in Poland to **Anton Stamitz** via Breitkopf 1781 & Kaiser, and naming a lost **`TVWV deest` Telemann** comic cantata), **5 strongly supported known-work attributions** pending specialist review (including **Angelo Maria Scaccia's *Op. 1 No. 1*** in Dresden Schrank II `PS-66` and **Štěpán's** `PicŠ Š.117`), and **1 probable 1767 Breitkopf misattribution**.

> **Start here:** Browse the **[live GitHub Pages site](https://franklee77.github.io/rism-attribution/)** (findings showcase, pipeline architecture, and interactive Verovio Breitkopf explorer), or read **[`FINDINGS.md`](FINDINGS.md)** directly on GitHub for all **18 4-model-audited case studies**—complete with cropped 18th-century prints/manuscripts, Verovio-rendered RISM incipits, open-access manuscript links, and the exact offline library/archive verification checks still needed.

## Headline Findings at a Glance

| # | Composer | Work | Matched RISM Source | Highlight |
|---:|---|---|---|---|
| 1 | [**Maria Teresa Agnesi**](FINDINGS.md#1-maria-teresa-agnesi--harpsichord-sonata-ii-in-g-major) | Harpsichord Sonata II in G major | `CZ-Pu 59 R 3876` (Prague) | Listed lost in Grove/Wikipedia; complete 48-bar work recovered ([PDF](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.pdf) · [MIDI](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.mid)) |
| 2 | [**Johann Friedrich Fasch**](FINDINGS.md#2-johann-friedrich-fasch--musique-de-table-in-g-major) | *Musique de Table* in G major | `D-RUl SH 598` (Rudolstadt) | 16/16 unique match + exact subtitle; signed by E. L. Gerber (1776) |
| 3 | [**Carl Stamitz**](FINDINGS.md#3-carl-stamitz--bassoon-concerto-i-in-f-major) | Bassoon Concerto I in F major | `D-SWl Mus.346` (Schwerin) | Listed *verschollen* ("completely lost") in Kaiser (1962) |
| 4 | [**Wilhelm Gottfried Enderle**](FINDINGS.md#4-wilhelm-gottfried-enderle--violin-concerto-in-a-major) | Violin Concerto in A major | `A-M VI 1231` (Melk Abbey) | Unique 9-note triplet fingerprint; all 5 parts survive complete |
| 5 | [**Carl Höckh**](FINDINGS.md#5-carl-hoeckh--violin-sonata-v-in-a-major) | Violin Sonata V in A major | `D-B Mus.ms.anon. 1578` (Berlin) | Complete 4-mvt digitized MS signed *"J. L. A. Rust. Dessau 1752"* (4/4 unanimous) |
| 6 | [**Ignazio Fiorillo**](FINDINGS.md#6-ignazio-fiorillo--sinfonia-i-in-g-major) | Sinfonia I in G major | `N-T XM 120` (Trondheim) | 17/17 verbatim note match + exact 4-part string scoring |
| 7 | [**Franz Querfurth**](FINDINGS.md#7-franz-querfurth--double-symphony-recovery-g-and-c) | Sinfonias IV (G) & I (C) | `D-Z Mu 847` & `Mu 850` (Zwickau) | Double recovery 3 shelfmarks apart (triples RISM symphonies 1 → 3) |
| 8 | [**Christian Friedrich Schale**](FINDINGS.md#8-christian-friedrich-schale--cembalo-flauto-sonatas) | *I. & II. Schale.* (`Cemb & Fl`, Ringmacher 1773) | `D-Bsa SA 4388`, `SA 4425 (3)–(4)` | Double recovery across 3 Berlin Sing-Akademie MSS (4/4 unanimous) |
| 9 | [**Andrea Bernasconi**](FINDINGS.md#9-andrea-bernasconi--overture-11-in-d-major) | *Overture 11* in D (Sarasin, Basel) | `S-Skma Alströmer saml. 172:7` | Unique 22/22-note match in Stockholm (4/4 unanimous) |
| 10 | [**"Mozart" → Anton Stamitz**](FINDINGS.md#8-mozart-kv-deest--stamitz-symphonie-concertante) | *Symphonie Concertante* in F (`DTB F 10`) | `PL-CZ II-172` (Jasna Góra) | De-attributes `"Del Sige Mozart"` (`KV deest`, *"no concordances"*) |
| 11 | [**Georg Philipp Telemann**](FINDINGS.md#9-georg-philipp-telemann--der-weibliche-magister) | *Der weibliche Magister* (`TVWV deest`) | `D-Gs 2° Bibl. Uff. 562-563` | 4/4 unanimous bidirectional solve: names Göttingen's lost Telemann aria |

See **[`FINDINGS.md`](FINDINGS.md)** for full visual comparisons, 6 strongly supported known-work *Anonymus* attributions pending specialist review (including **F.-A. Danican Philidor's** *"Venez sous ces bosquets charmants"* attributing 2 anonymous MSS in Berlin & Brussels, **Angelo Maria Scaccia's *Op. 1 No. 1*** solving Dresden Schrank II `PS-66`, and **Štěpán's** `PicŠ Š.117` restoring missing orchestral parts), and a probable 1767 **Breitkopf misattribution** (**"Seiffert"** → **Carl Höckh**).

## Repository Structure

- [`FINDINGS.md`](FINDINGS.md) — Top-level GitHub-rendered visual showcase of all 15 4-model-audited Breitkopf → RISM case studies.
- [`docs/pipeline.md`](docs/pipeline.md) & [`docs/benchmark_v3.json`](docs/benchmark_v3.json) — End-to-end explanation of the extraction, RISM matching, RISM snapshot provenance, reproducible calibration benchmarks, and multi-model adversarial audit methodology.
- [`findings/`](findings/README.md) — Supporting assets and modern performing editions, organized by source catalog:
  - `findings/breitkopf/agnesi_sonata_g/` — Complete, 3-model-audited modern piano edition of Maria Teresa Agnesi's *Sonata in G major* (`CZ-Pu 59 R 3876`, ff. 19v–20v; [PDF](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.pdf), [MIDI](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.mid), [MusicXML](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.musicxml), [editorial notes](findings/breitkopf/agnesi_sonata_g/README.md), and `engrave.py`).
  - `findings/breitkopf/excerpts/` & `rism_incipits/` — Cropped historical Breitkopf scan excerpts and Verovio-rendered RISM incipit graphics embedded in `FINDINGS.md`.
- `catalogs/` — Machine-readable symbolic incipit datasets extracted from historical thematic catalogs:
  - [`catalogs/breitkopf/`](catalogs/breitkopf/README.md) — All 22 volumes of the Breitkopf Thematic Catalogues (1762–1787; 11,868 records in `volumes/*.jsonl` with IIIF coordinates, bibliographic metadata, PAEC notation, and pre-computed MIR features), MDZ manifest index, and a **[live Verovio catalog explorer](https://franklee77.github.io/rism-attribution/catalogs/breitkopf/)** ([`index.html`](catalogs/breitkopf/index.html)).
- `rism_attribution/` — Core Plaine & Easie Code (PAEC) parser (`pae.py`), Verovio PAEC verifier (`verify_omr.py`), streaming RISM MARCXML indexer (`rism_ingest.py`), and multi-signal matcher (`match.py`).
- `scripts/` — CLI tools:
  - `scripts/fetch_rism.py` — Download RISM's open bulk MARCXML export into `data/rism/`.
  - `scripts/search_rism.py` — Search the local RISM index with a single PAEC incipit or any JSONL catalog file.
  - `scripts/eval_matcher.py` — Reproduce held-out `[BrookB 1966]` recall and decoy false-discovery-rate benchmarks.
- `tests/` — Unit tests.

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
