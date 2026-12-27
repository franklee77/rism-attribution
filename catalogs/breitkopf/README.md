# Breitkopf Thematic Catalogues (1762–1787)

A structured, machine-readable dataset covering all **22 volumes** (`Parts I–VI` and `Supplements I–XVI`, 1762–1787) of the **Breitkopf Thematic Catalogues** (**11,868** musical works across **1,307** normalized composers).

Rather than storing bare melody strings alone, every record combines four layers of scholarly and computational data:
1. **Archival & pixel-level IIIF provenance** (`source`) so every record maps directly back to its exact 18th-century page and bounding box on MDZ Munich.
2. **Diplomatic & normalized bibliographic metadata** (`metadata`) including exact printed composer spellings, aliases, instrumentation rubrics, vocal text incipits (`1,239` entries), opera titles, and Breitkopf's commercial set groupings.
3. **Symbolic musical notation** (`notation`) in Plaine & Easie Code (both top-voice `pae_soprano` and chordal `pae_full` for multi-voice/double-stop entries), validated through Verovio.
4. **Pre-computed MIR features** (`features`)—MIDI pitches, transposition-invariant pitch intervals, rhythm ratios, and inferred keys—so musicologists and researchers can run corpus-wide queries in Python, R, or `jq` without writing a PAEC parser.

---

## Files in This Folder

- **[Live Interactive Explorer (GitHub Pages)](https://franklee77.github.io/rism-attribution/catalogs/breitkopf/)** ([`index.html`](index.html)) — Interactive browser explorer covering all 22 volumes (auto-loads full `.jsonl` volumes over HTTPS with 5 sample entries pre-loaded for offline viewing, live Verovio sheet-music rendering of every incipit, pagination, a searchable 1,307-composer index, and raw JSON inspection).
- **[`catalog.json`](catalog.json)** — Volume-level index with Bayerische Staatsbibliothek (`bsb_id`) identifiers, call numbers, publication years, genres, and MDZ Munich IIIF manifest URLs.
- **`volumes/*.jsonl`** — 22 newline-delimited JSON files (`part1_1762_sinfonie.jsonl` through `supp16_1785_87.jsonl`), one record per musical incipit (`15.1 MB` total).

For my curated, audited *Anonymus* attribution hits and cropped facsimile comparisons, see [`../../FINDINGS.md`](../../FINDINGS.md).

---

## JSONL Schema Reference

Every line in `volumes/*.jsonl` is a standalone JSON object with **five top-level keys**: `id`, `source`, `metadata`, `notation`, and `features`.

### Top-Level & `source` (Archival Provenance)

| Field | Type | Description |
|---|---|---|
| `id` | `string` | Globally unique entry ID: `<volume>:<page>_<side>_<col>_<row>` (e.g., `supp02_1767:p027_left_r_r01`). |
| `source.volume` | `string` | Volume slug matching `catalog.json` and the filename (`part1_1762_sinfonie` … `supp16_1785_87`). |
| `source.bsb_id` | `string` | Bayerische Staatsbibliothek digital identifier (e.g., `bsb11034621`), used to construct MDZ Munich viewer and IIIF URLs. |
| `source.scan_file` | `string` | Zero-padded MDZ page scan index (e.g., `p027.jpg` → MDZ `?page=27`). |
| `source.printed_page` | `int \| null` | Original 18th-century page number printed on the Breitkopf leaf (e.g., `26`). |
| `source.spread_side` | `string` | `"single"` (Parts I–VI and Supplement I single-page scans) or `"left"` / `"right"` (Supplements II–XVI two-page spreads). |
| `source.column` | `string` | Column on the page: `"left"`, `"right"`, or `"full"` (full-width staves). |
| `source.row_in_column` | `int \| null` | 1-indexed vertical slot of the musical staff within that column. |
| `source.crop_bbox` | `[x0, y0, x1, y1]` | Pixel bounding box on the full-resolution MDZ scan—enables exact IIIF region requests for visual verification. |

### `metadata` (Bibliographic & Commercial-Set Context)

| Field | Type | Description |
|---|---|---|
| `metadata.composer_norm` | `string` | Normalized composer name (e.g., `"Anfossi, Pasquale"`, `"Agnesi, Maria Teresa"`, `"Anonymo"`). |
| `metadata.composer_raw` | `string` | Diplomatic spelling printed in Breitkopf (e.g., `"Pasq. AMFOSSI"`, `"Sign. AGOSTI"`). |
| `metadata.composer_aliases` | `string[]` | Alternative spellings and surname tokens useful for matching historical catalogues and RISM. |
| `metadata.is_anonymo` | `bool` | `true` if Breitkopf itself listed the work as anonymous (*Anonymo* / *Incerto*). |
| `metadata.section` | `string` | Broad genre/section heading printed on the page (e.g., `"SINFONIE"`, `"ARIE, CON STROMENTI"`). |
| `metadata.work_type` | `string` | Work genre parsed from the heading (e.g., `"Sinfonia"`, `"Concerto"`, `"Sonata"`, `"Aria"`). |
| `metadata.work_label` | `string` | Human-readable summary label combining work type, number, instrumentation, and set heading. |
| `metadata.instrumentation` | `string` | Original scoring rubric (`11,509` entries; e.g., `"a 2 C. 2 Ob. 2 Viol. V. e B."`). |
| `metadata.header_text` | `string` | Short rubric directly above the individual staff (e.g., `"IV. a 2 C. 2 Ob. 2 Viol. V. e B."`). |
| `metadata.collection_label` | `string \| null` | Commercial group heading when Breitkopf sold multiple works as a set (e.g., `"IV. Sinfon. da Pasq. AMFOSSI."`). |
| `metadata.opera_title` | `string \| null` | Opera or stage-work title when specified (populated on `779` vocal entries). |
| `metadata.text_incipit` | `string` | Opening sung lyrics for vocal works (`1,239` entries; e.g., `"Quanto fido l'adorai"`). |
| `metadata.tempo` | `string \| null` | Tempo marking when explicitly printed in Breitkopf. |
| `metadata.set_id` | `string` | Identifier grouping sibling entries sold together in the same Breitkopf commercial set. |
| `metadata.set_size` | `int \| null` | Total number of works advertised in that commercial set. |
| `metadata.index_in_set` | `string \| null` | Position of this work within its commercial set (e.g., `"I"`, `"II"`, `"4"`). |

### `notation` (Symbolic Plaine & Easie Code)

| Field | Type | Description |
|---|---|---|
| `notation.clef` | `string` | RISM/PAEC clef code (`G-2` treble, `C-1` soprano, `C-3` alto, `C-4` tenor, `F-4` bass, etc.). |
| `notation.clef_changes` | `array` | Mid-incipit clef changes, if any. |
| `notation.key_sig` | `string` | PAEC key signature (`""` natural, `"xF"` 1 sharp, `"bBE"` 2 flats, etc.). |
| `notation.time_sig` | `string` | PAEC meter (`"c"`, `"c/"`, `"2/4"`, `"3/4"`, `"3/8"`, `"6/8"`, etc.). |
| `notation.pae_soprano` | `string` | Top melodic line encoded in RISM Plaine & Easie Code. |
| `notation.pae_full` | `string \| null` | Full stacked chordal PAEC (using `^`) when double stops or multi-voice chords appear. |
| `notation.has_chords` | `bool` | `true` when the printed incipit contains simultaneous chordal dyads/triads (`2,326` entries). |
| `notation.verovio_valid` | `bool` | Whether the PAEC string compiled cleanly through Verovio with zero warnings. |
| `notation.confidence` | `string` | OMR transcription confidence (`"high"`, `"medium"`, `"low"`). |
| `notation.notes` | `string` | Editorial, chordal, or visual-audit notes (e.g., crop-edge notes or audited pitch corrections). |

### `features` (Pre-Computed Music-Information-Retrieval Features)

| Field | Type | Description |
|---|---|---|
| `features.inferred_key` | `string` | Key signature label inferred from `key_sig` (e.g., `"+2 (D/b)"`, `"-1 (F/d)"`). |
| `features.note_count` | `int \| null` | Count of main (non-grace) sounding notes parsed from `pae_soprano`. |
| `features.midi_pitches` | `int[]` | Sequence of MIDI note numbers (`60` = middle C / C4) for main notes. |
| `features.chromatic_intervals` | `int[]` | Consecutive semitone pitch steps (`midi[i+1] - midi[i]`); transposition-invariant. |
| `features.diatonic_intervals` | `int[]` | Consecutive diatonic scale-degree steps; captures tonal-answer/modal variants. |
| `features.duration_ratios` | `float[]` | Rest-aware `log2(ioi[i+1] / ioi[i])` inter-onset-interval ratios (`0.0` = equal, `1.0` = twice as long, `-1.0` = half as long). |

---

## Example Record

```json
{
  "id": "part6_1765_voci:p013_single_r_r04",
  "source": {
    "volume": "part6_1765_voci",
    "bsb_id": "bsb10624208",
    "scan_file": "p013.jpg",
    "printed_page": 13,
    "spread_side": "single",
    "column": "right",
    "row_in_column": 4,
    "crop_bbox": [692, 996, 1391, 1306]
  },
  "metadata": {
    "composer_norm": "Wagenseil, Georg Christoph",
    "composer_raw": "WAGENSEIL",
    "composer_aliases": ["Wagenseil", "Wagenseil, Georg Christoph"],
    "is_anonymo": false,
    "section": "ARIE, CON STROMENTI. I. SOPRANO.",
    "work_type": "Aria",
    "work_label": "Aria I — Soprano, 2 Violini, Viola, Basso",
    "instrumentation": "Soprano, 2 Violini, Viola, Basso",
    "header_text": "I.",
    "collection_label": "WAGENSEIL.",
    "opera_title": null,
    "text_incipit": "Quanto fido l'adorai",
    "tempo": null,
    "set_id": "part6_1765_voci:wagenseil:aria",
    "set_size": 1,
    "index_in_set": "I"
  },
  "notation": {
    "clef": "C-1",
    "clef_changes": [],
    "key_sig": "xFCG",
    "time_sig": "2/4",
    "pae_soprano": "6''ED/{6CD}{6DE}{6EF}8F/8'GA",
    "pae_full": null,
    "has_chords": false,
    "verovio_valid": true,
    "confidence": "high",
    "notes": ""
  },
  "features": {
    "inferred_key": "+3 (A/f#)",
    "note_count": 11,
    "midi_pitches": [76, 74, 73, 74, 74, 76, 76, 77, 77, 68, 69],
    "chromatic_intervals": [-2, -1, 1, 0, 2, 0, 1, 0, -9, 1],
    "diatonic_intervals": [-1, -1, 1, 0, 1, 0, 1, 0, -6, 1],
    "duration_ratios": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0]
  }
}
```

## Quick Python Example

```python
import glob, json

# List all vocal works in G major mentioning "amore" across all 22 volumes
for path in sorted(glob.glob("catalogs/breitkopf/volumes/*.jsonl")):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if "amore" in (rec["metadata"]["text_incipit"] or "").lower():
                print(rec["id"], rec["metadata"]["composer_norm"], "—", rec["metadata"]["text_incipit"])
```

---

## Source Attribution & Licensing

Original 18th-century prints digitized by the **Bayerische Staatsbibliothek / Münchener DigitalisierungsZentrum (MDZ)** (`https://www.digitale-sammlungen.de/`, [`NoC-NC/1.0`](https://rightsstatements.org/vocab/NoC-NC/1.0/)). See [`catalog.json`](catalog.json) for each volume's exact BSB ID, license URL, and IIIF manifest. The extracted symbolic JSONL dataset in `volumes/` is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/).
