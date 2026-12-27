# Pipeline & Verification Methodology

This document explains how the `rism-attribution` dataset and curated attribution leads were built—written for both **software engineers** and **musicologists**.

---

## 1. The Problem in Plain English

In the late 18th century, the Leipzig publishing house of **Johann Gottlob Immanuel Breitkopf** issued 22 **thematic catalogues** (*Parts I–VI* and *Supplements I–XVI*, 1762–1787). Because printing full orchestral scores was expensive, Breitkopf sold handwritten copies on demand—and advertised roughly 15,000 works by printing the composer's name, instrumentation, and the opening 2–4 measures of music (an **incipit**) for every piece. Thousands of those works later disappeared from view.

Meanwhile, **RISM** (*Répertoire International des Sources Musicales*) maintains the world's largest open inventory of historical music manuscripts: over **1.66 million records** and **2.15 million machine-readable musical incipits**, including **292,716** manuscripts currently catalogued as **`Anonymus`** (no composer name on the surviving parts).

Until recently, bridging the two was very difficult at scale:
- **Breitkopf was never searchable by melody:** Barry Brook's standard 1966 reprint indexes Breitkopf by *composer name*, not by musical notes. If you hold an anonymous manuscript in Rudolstadt or Prague, there is no practical way to look it up in ~900 dense pages of 18th-century movable type.
- **RISM only indexes surviving sources, not lost catalogues:** Unless a specialist manually transcribes a Breitkopf incipit into RISM's text encoding (**Plaine & Easie Code**, or **PAEC**) and searches for it one piece at a time, an anonymous manuscript and its 1767 Breitkopf listing can sit in plain sight for 250 years without ever meeting.

My goal was to build a systematic, rigorously calibrated bridge between **all 22 Breitkopf volumes** and **all 2.15 million RISM incipits**—and then stress-test the resulting candidates with the skepticism of an archival musicologist.

---

## 2. Architecture Overview

The workflow splits into two halves: an **extraction & triage pipeline** (Stages 1–4 and 6) and an **open, 100% offline symbolic matching engine** (Stage 5, published in this repository), followed by **multi-model adversarial auditing** (Stage 7).

```text
  MDZ Munich IIIF Scans (22 Breitkopf vols)       RISM Open Bulk MARCXML (1.66M records)
                     │                                               │
                     ▼                                               ▼
  [Stage 1] Spread Splitting & Staff Cropping       [Ingest] Streaming MARCXML -> SQLite
            (isolate 5-line staves; drop blanks               (pae.py: 99.7% pitch /
             and 6-line French lute tablature)                 99.4% rhythm parity)
                     │                                               │
                     ▼                                               ▼
  [Stage 2] Pre-OMR Visual Triage                   [Index]  2.15M Incipits Inverted Index
            (drop headers, blanks, lute)                     (chromatic 4-grams + diatonic
                     │                                        5-grams + corpus IDF)
                     ▼                                               │
  [Stage 3] Strictly Blind Vision OMR                                │
            (transcribe to PAEC; zero access                         │
             to RISM during transcription)                           │
                     │                                               │
                     ▼                                               │
  [Stage 4] Deterministic Symbolic QA                                │
            (pae.py + strict Verovio engraving                       │
             + interior-bar beat-sum checks)                         │
                     │                                               │
                     └────────────► [Stage 5] Offline Multi-Signal Matcher ◄────────────┘
                                     (rism_attribution/match.py)
                                                     │
                                                     ▼
                                    [Stage 6] Automated Verification Gates
                                     ├─ Gate 6A: Full-page composer heading check
                                     └─ Gate 6B: Un-incipited RISM survival check
                                                     │
                                                     ▼
                                    [Stage 7] Multi-Model Adversarial Audit
                                     (4 frontier model families + direct scan zoom
                                      + live RISM MARC + thematic catalogue checks)
```

---

## 3. Key Terms & Concepts

Because this project bridges archival musicology and information retrieval, here is a quick plain-English reference for the technical terms used below.

### Musicology & Archival Terms
- **Thematic catalogue & Incipit:** A historical publisher's or archive's index that identifies each work by printing its opening 2–4 measures of music (an *incipit*).
- **RISM (`rism.online`):** *Répertoire International des Sources Musicales*—the international open catalogue of surviving historical music manuscripts and prints (1.66M records, 2.15M encoded incipits, ~293k *Anonymus*).
- **Plaine & Easie Code (PAEC):** RISM's compact ASCII text encoding for musical incipits (e.g., `4''D{8.G3FG}4D-`), capturing clef, key signature, meter, pitches, rhythms, grace notes, and barlines.
- **Verovio:** An open-source music-notation engraving library developed and maintained by the **RISM Digital Center** in Switzerland. It compiles PAEC, MusicXML, and MEI directly into vector sheet music (SVG) with no GUI—so it serves both as a strict syntax validator for extracted incipits and as the engraving engine for the showcase graphics and Agnesi PDF.
- **MARCXML & Shelfmarks:** The standard library-cataloguing XML format used by RISM (including copyists, dates, and parent-collection links such as field `773`), paired with an archive code and call number (e.g., `D-RUl SH 598` = Rudolstadt State Archive, shelfmark `SH 598`).
- **IIIF:** *International Image Interoperability Framework*—an open web standard used by libraries like MDZ Munich to serve high-resolution archival page scans.

### Search, Machine Learning & Validation Terms
- **OMR (Optical Music Recognition):** Transcribing images of printed or handwritten music into machine-readable symbolic notation (here performed by multimodal vision models).
- **Chromatic 4-gram & Inverted Index:** Breaking a melody into overlapping 4-note pitch-interval steps (transposition-invariant, so a copy in G major matches an entry in D major) and indexing them like words in a search engine for sub-second lookup across 2.15M RISM incipits.
- **Corpus IDF (Rarity Weighting):** *Inverse Document Frequency*—gives high weight to distinctive melodic turns and low weight to 18th-century clichés (like a plain C-major triad or scale) so common formulas don't trigger false hits.
- **Smith–Waterman Local Alignment:** A classic sequence-alignment algorithm (originally from bioinformatics) adapted to musical intervals, allowing matches to survive minor 18th-century copyist variants or 1-note OMR slips.
- **Inter-Onset Interval (IOI) Rhythm:** Measures rhythmic timing by the elapsed duration from one note's start to the next (including intervening rests), preventing melodies with rests from collapsing onto continuous runs.
- **AUROC (Area Under the ROC Curve):** Measures how cleanly a yes/no classifier separates true examples from false ones—literally the probability that the model scores a random "yes" higher than a random "no" (`0.50` = coin flip, `1.000` = perfect separation on the test set).
- **Decoy False Discovery Rate (FDR):** A stress test measuring how often the matcher falsely flags synthetic "fake" melodies (reversed or spliced real incipits) as high-confidence matches.

---

## 4. Stage-by-Stage Breakdown

### Stages 1–2: Archival Acquisition, Segmentation & Visual Triage
- **Source scans:** All 22 Breitkopf volumes (1762–1787) were fetched via the **Bayerische Staatsbibliothek / MDZ Munich** open IIIF manifests (see `catalogs/breitkopf/catalog.json`).
- **Segmentation:** Earlier *Parts I–VI* and *Supplement I* are single-page scans; *Supplements II–XVI* are two-page spreads. My cropper splits spreads along the spine gutter, isolates each 5-line musical incipit strip in the two-column (or full-width) grid, records exact pixel bounding boxes (`source.crop_bbox`), and drops blank spacer staves and 6-line French lute tablature.
- **Pre-OMR visual triage (`gemini-decision-2`):** Using Google's **Gemini Decisions 2 API** (`gemini-decision-2`, a calibrated yes/no classifier with zero output tokens), a lightweight visual gate filters out stray non-music headings, blanks, and tablature (100% separation on validation; AUROC `1.000`) before full Optical Music Recognition (OMR) runs.

### Stage 3: Strictly Blind Vision OMR (`Gemini Neon High`)
- Each cropped staff is transcribed by **`Gemini Neon (High)`** (with **`Gemini Neon (XHigh)`** used on some early batches before standardizing on High) into **Plaine & Easie Code (PAEC)**—the exact symbolic notation standard used by RISM—capturing:
  - **Clef** (`G-2` treble, `C-1` soprano, `C-3` alto, `F-4` bass, etc.), **key signature**, and **time signature**,
  - **Top melodic line** (`pae_soprano`) and **full chordal voicing** (`pae_full`) for double stops or two-voice keyboard textures,
  - **Diplomatic & normalized bibliographic metadata** (`composer_raw`, `composer_norm`, `instrumentation`, commercial `set_id`, and opening `text_incipit` for vocal works).
- **Strict blindness rule:** During OMR, the model has **zero access to RISM**. It transcribes purely from pixels so it cannot leak, hallucinate, or bias its reading toward known RISM melodies.
- **Output:** **11,868** verified symbolic incipits across all **22 volumes** (`catalogs/breitkopf/volumes/*.jsonl`).

### Stage 4: Deterministic Symbolic QA *(No LLM — Pure Python + Verovio)*
Vision models make subtle musical mistakes—missing a dot, dropping a ledger line, or misreading a rest. Every transcription must pass three deterministic checks before entering the dataset:
1. **Shared PAEC Parser (`rism_attribution/pae.py`):** Converts PAEC into MIDI pitches, chromatic/diatonic intervals, and rest-aware inter-onset-interval (IOI) duration ratios. Benchmarked against Verovio's MEI export across real RISM incipits at **99.71% pitch parity** and **99.42% rhythm parity**.
2. **Strict Verovio Engraving Check (`rism_attribution/verify_omr.py`):** Every PAEC string is compiled through **Verovio**; any warning fails validation.
3. **Interior-Bar Beat-Sum Validator:** Checks that complete interior measures sum to the declared time signature (catching dropped beats or misread flags). Failures are flagged and re-inspected against the scan pixels.

### Stage 5: Offline Multi-Signal RISM Matching *(Open in This Repo — No LLM)*
This is the core matching engine published in `rism_attribution/` and `scripts/search_rism.py`. It uses pure deterministic Python, SQLite, and NumPy—no LLM and no API keys—running **100% locally** against RISM's open bulk MARCXML export:

1. **Streaming MARCXML Ingest (`rism_ingest.py`):** Streams RISM's compressed bulk export into a local SQLite database (`1.66M` records, `2.15M` musical incipits, `292,716` *Anonymus*) and builds a compact CSR inverted index of **transposition-invariant chromatic 4-grams** (plus grace-note-inclusive variants) and **diatonic 5-grams**.
2. **Rarity Weighting (Corpus IDF) & Cliché Gating:** Common 18th-century formulas—like a plain C-major triad fanfare or a descending scale—appear in thousands of unrelated pieces. Every 4-gram is weighted by its **Inverse Document Frequency (IDF)** across all 2.15M RISM incipits, and low-entropy/formulaic openings are automatically gated into `AMBIGUOUS_FORMULA` rather than producing false attribution claims.
3. **Fault-Tolerant Local Alignment:** Top candidates from the inverted index are scored using **Smith–Waterman local sequence alignment** on pitch intervals combined with **rest-aware rhythmic similarity**. Because matching is fuzzy rather than exact-string, it gracefully survives minor 18th-century copyist variants *and* occasional 1-step OMR slips (for example, it still ranked **Ignazio Fiorillo's** anonymous Trondheim symphony #1 even when blind OMR misread the final two sixteenth notes as `EECC` instead of `EE'BB`—a slip my visual audit later caught and corrected).
4. **Musicological Guardrails:**
   - **MARC `773` Parent Inheritance:** Anonymous sub-entries inside a named anthology inherit their parent collection's composer so they aren't falsely flagged as `Anonymus`.
   - **Homonymous Family Disambiguation:** Distinguishes composers sharing famous surnames (Bach, Haydn, Graun, Stamitz) via forenames, dates, and authority IDs.
   - **Chronological, Lyric & Genre Vetoes:** Rejects anachronistic matches (e.g., a 19th/20th-century composer matched to a 1762 Breitkopf entry), contradictory vocal texts, or wildly incompatible scorings.
   - **Witness Clustering & Bounded Set Boosts:** Groups duplicate manuscripts of the same work across libraries into a single witness cluster, and applies a strictly bounded boost when multiple works from the *same* Breitkopf commercial set match consecutive shelfmarks at the same archive.
5. **Classification & Confidence Tiers:** Every entry is assigned to one of 7 buckets (`KNOWN_CONCORDANCE`, `ANONYMUS_CONCORDANCE_CANDIDATE`, `ATTRIBUTION_CONFLICT`, `BREITKOPF_ANONYMO_IDENTIFIED`, `AMBIGUOUS_FORMULA`, `ALREADY_NOTED_IN_RISM`, `UNMATCHED`) and a confidence tier (`TIER_A_HIGH`, `TIER_B_REVIEW`, `TIER_C_LOW`).

#### Empirical Calibration Benchmarks (`scripts/eval_matcher.py`)
Rather than trusting intuition, I calibrated Stage 5 against pre-filtered `[BrookB 1966]` concordances and synthetic decoys on the finalized 22-volume dataset (full machine-readable output and RISM snapshot provenance in [`docs/benchmark_v3.json`](benchmark_v3.json)):
- **Pre-filtered `[BrookB 1966]` Retrieval Benchmark (`n = 180` pairs):** **`96.11%`** top-10 exact target RISM ID retrieval (`173 / 180`) and **`98.89%`** `KNOWN_CONCORDANCE` classification (`178 / 180`; `67.22%` `TIER_A_HIGH`). *Methodological caveat:* because candidate `[BrookB 1966]` pairs are pre-selected with the matcher's own local-alignment threshold (`align >= 0.90`, `rhythm >= 0.70`, `offset <= 1`, `len >= 7`), this measures **inverted-index retrieval and classification recall on high-similarity pairs**, not unconstrained end-to-end recall across all Brook concordances (including shorter, ornamented, or noisy incipits).
- **Synthetic Decoy Benchmark (`n = 1,500` real, `1,500` pitch-reversed, `1,500` chimeric; `seed = 42`):**
  - **Pitch-reversed decoys (`n = 1,500`):** **`0.20%`** raw `TIER_A_HIGH` discovery false-hit rate (`3 / 1,500`), corresponding to an estimated **`2.23%`** `TIER_A_HIGH` discovery FDR (against a `4.93%` real `TIER_A_HIGH` discovery rate, `p_non_known = 0.5493`).
  - **Chimeric decoys (`n = 1,500`):** **`0.00%`** raw `TIER_A_HIGH` discovery false-hit rate (`0 / 1,500`; 95% binomial upper confidence bound `~0.20%`) and **`0.00%`** estimated `TIER_A_HIGH` discovery FDR.
  - *Methodological caveats:* both decoy generators serialize pitches with explicit accidentals and clear `key_sig` metadata (preserving pitch-class content and rhythm, not the key-signature field), and synthetic reversed/spliced decoys are an easier negative control than genuinely distinct 18th-century works sharing common clichés, key, meter, and scoring.
- **22-Volume Corpus Totals (`11,868` incipits):** `5,000` `KNOWN_CONCORDANCE` (`2,754` `TIER_A_HIGH`), `162` `ANONYMUS_CONCORDANCE_CANDIDATE` (`45` `TIER_A_HIGH`), `986` `ATTRIBUTION_CONFLICT` (`453` `TIER_A_HIGH`), `70` `BREITKOPF_ANONYMO_IDENTIFIED` (`51` `TIER_A_HIGH`), `881` `AMBIGUOUS_FORMULA`, `1` `ALREADY_NOTED_IN_RISM`, `4,768` `UNMATCHED`.

#### Reproducibility & RISM Snapshot Provenance
All matching results and benchmarks in this repository were generated against a single archived RISM bulk MARCXML snapshot (full metadata in [`docs/benchmark_v3.json`](benchmark_v3.json)):
- **RISM Bulk Export:** `source-latest.xml.gz` (RISM `modified_date`: **`2026-12-01`**, downloaded `2026-12-25T11:24:29Z`, `563,456,802` bytes)
- **SHA-256:** `f49a4c15b7f9b4cc74312b3a27ff03d99201b92715fc8bef8d5b5acd34017205`
- **Indexed SQLite Counts:** `1,659,551` sources (`350,349` `is_anonymus=1` total; `258,402` anonymous sources carrying `366,424` encoded incipits), `2,152,716` total musical incipits (`2,152,532` parsed cleanly).

### Stage 6: Automated Verification Gates (`gemini-decision-2`) & Known Blind Spots
High-tier `ANONYMUS` hits next pass two calibrated automated checks powered by **`gemini-decision-2`** (Gemini Decisions 2 API):
- **Gate 6A (Full-Page Heading Check — 100% validation separation, AUROC `1.000`):** Re-inspects the full Breitkopf page around `(column, row)` to ensure a composer heading from an adjacent column or row did not drift onto the wrong incipit.
- **Gate 6B (Un-Incipited RISM Survival Check — ~99% separation accuracy, AUROC `0.988+`):** Queries all named *un-incipited* RISM A/I prints and manuscripts for that composer to separate works that already survive in print (`LIKELY_SURVIVING_PRINT`) from works with no matching named incipited source.

**Why automated screening is never enough:** My subsequent manual audit uncovered four systematic blind spots that can fool any automated Stage 6 check:
1. **18th-century pseudonyms & truncated surnames** (e.g., Breitkopf's `"Sign. AGOSTI"` is actually **Agostino Accorimboni**, whose full opera scores survive under his full name).
2. **Ultra-short or post-rest RISM incipits** (e.g., a known Schloss Zeil copy of **Štěpán's** concerto `PicŠ Š.117` is missing its string parts and encoded only two notes after 9 bars' rest, invisible to 4-gram indexing).
3. **Un-incipited provisional manuscript cards** (e.g., Dresden card entries `D-Dl Mus.3118-O-3/4` with no musical incipit).
4. **Set-level printed collections** (e.g., **Anton Ferdinand Titz's** *Trois duos*, surviving as `RISM A/I T 789`).

Accordingly, automated output is treated strictly as a **candidate shortlist**, never as proof that a work is lost.

---

## 5. Stage 7: Multi-Model Adversarial Audit

I subjected my top candidates for rediscovered manuscripts to an **adversarial cross-examination across four distinct frontier model families**—**Gemini Neon High**, **Gemini Carbon High**, **Claude Opus 5.6**, and **GPT-6.3 Astra**.

Each auditor was instructed to *try to disprove* every candidate by checking:
1. **The raw pixels** of both the cropped incipit and the full Breitkopf page,
2. **Live `rism.online` MARC records** (which expose copyists, historical shelfmarks, watermarks, and recent scholarship not flattened into my offline SQLite table),
3. **Whole-set sibling works** (checking whether Works I, II, III in the same Breitkopf commercial set confirm or contradict the composer heading),
4. **Every inner movement** of multi-movement anonymous manuscripts against all 2.15M RISM incipits, and
5. **External thematic catalogues & digitized primary sources** (e.g., Kaiser 1962 for Stamitz, Kade 1893 for Schwerin, Eitner, Manuscriptorium facsimiles).

### Concrete Errors & Nuances Caught by the Multi-Model Audit
This adversarial step revealed errors that disqualified several leading candidates:

- **Caught a 1767 Breitkopf misattribution (`"Seiffert"` → Carl Höckh):** My first pass flagged `B-Bc 26382/III` as a strong J. G. Seyfert lead. Three independent auditors caught that Breitkopf's companion *Solo II* matches `D-B Mus.ms. 10693` explicitly attributed to **Carl Höckh**, and `B-Bc 26382` is the 1754 personal copybook of Höckh's own violin pupil **F. W. Rust** containing three named Höckh sonatas right next to it. I rejected it and kept it in the showcase as a cautionary counter-example.
- **Caught a 2-note OMR slip (`Fiorillo`, `N-T XM 120`):** One auditor flagged a 2-note mismatch (`{6EECC}` vs. RISM's `{6EE'BB}`); another zoomed into the high-res scan and proved Breitkopf actually prints `{6EE'BB}`—confirming a 17/17 verbatim match. I visually verified the error and fixed the JSONL record.
- **Peer-reviewed my own auditors (`Carl Stamitz`, `D-SWl Mus.346`):** When one model cited Kaiser's catalogue for Stamitz's lost bassoon concerto, a second model pulled the archived Heidelberg PDF of Kaiser (1962) to verify every claim—confirming the *verschollen* declaration on p. 367 (typescript p. 92), correcting the catalogue number from `KaiS 93.1` to `KaiS [92.1]`, exposing an impossible copyist/date pairing on live RISM (Pfeiffer `†1787` vs. `1790–1798`), and showing via base-rate analysis of all 45 Schwerin bassoon concertos that Pfeiffer's hand alone does not prove Stamitz authorship.
- **Verified and engraved a complete score (`Maria Teresa Agnesi`, `CZ-Pu 59 R 3876`):** Two skeptical auditors initially hesitated over RISM's single-voice incipit in an `"organ prelude"`. Pulling the full open-access Manuscriptorium facsimile (`ff. 19v–20v`) settled it decisively: the Prague manuscript reproduces Breitkopf's exact **two-voice right-hand dyads** and is a complete 48-measure binary-form harpsichord sonata with continuous Alberti bass. When I typeset a modern piano edition (`findings/breitkopf/agnesi_sonata_g/`), **Claude Opus 5.6** and **GPT-6.3 Astra** independently audited every measure against the manuscript scans (catching ~28 transcription fixes and restoring 1 skipped bar), with **Gemini Carbon High** adjudicating all 9 remaining paleographic disagreements.

---

## 6. What Is Open Here vs. What Needs Human Musicologists

### What Is Included in `rism-attribution`
- **All 22 cleaned Breitkopf JSONL volumes (`11,868` incipits)** in a uniform, deduplicated 4-block schema (`catalogs/breitkopf/volumes/`). I hope this will be useful to anyone who wants to search the Breitkopf catalogues!
- **Illustrated findings showcase (`FINDINGS.md`)** with cropped Breitkopf scan excerpts, Verovio-rendered RISM incipits, plain-English evidence summaries, and explicit verification caveats.
- **Playable modern edition** of Maria Teresa Agnesi's *Sonata in G major* (`findings/breitkopf/agnesi_sonata_g/`).
- **100% offline, zero-API-key RISM search & benchmark tools** (`rism_attribution/`, `scripts/fetch_rism.py`, `scripts/search_rism.py`, `scripts/eval_matcher.py`), so anyone can index RISM locally and test their own queries or future thematic catalogues.

### Where Musicologists & Archivists Can Help
Computation can narrow 2.15 million incipits down to a handful of extraordinary candidates, but **final confirmation still lives in physical books and undigitized archives**. In particular, my flagship leads still need offline checks of printed thematic catalogues (such as Pfeiffer's 1988 *FaWV* for Fasch, Rhodes 1983/1994 for Stamitz/Schwerin, LaRue Vol. 1 for Fiorillo, and Carrer & Petrucci 2003–2007 / Šedivá 2023 for Agnesi) and scans of undigitized manuscripts in Rudolstadt (`D-RUl SH 598`), Schwerin (`D-SWl Mus.346`), Melk (`A-M VI 1231`), and Trondheim (`N-T XM 120`).

If you are a musicologist, librarian, or performer and recognize any of these sources—or spot an error—please open a GitHub Issue or get in touch via **[franklee.me](https://franklee.me)**!
