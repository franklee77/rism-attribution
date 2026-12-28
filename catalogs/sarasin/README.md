# Lukas Sarasin Thematic Catalogue (Basel, ca. 1760–1802)

Handwritten *Katalog der Lucas Sarasin'schen Musiksammlung* (Basel, `CH-Bu HKun d III 9`), digitized open access via `e-manuscripta.ch` (`DOI 10.7891/e-manuscripta-13836`, public domain).

## Dataset Summary

- **Total symbolic incipits:** `1,352`
- **Normalized composer strings:** `226`
- **Format:** Clean 4-block JSONL (`source`, `metadata`, `notation`, `features`) with Verovio-validated Plaine & Easie Code (PAEC) and pre-computed pitch/interval/IOI features matching `rism_attribution/pae.py`.

## Volumes

- [`volumes/sarasin_1760_1802.jsonl`](volumes/sarasin_1760_1802.jsonl) — `1,352` incipits

## Searching Against RISM

```bash
.venv/bin/python scripts/search_rism.py \
  --jsonl catalogs/sarasin/volumes/sarasin_1760_1802.jsonl \
  --bucket ANONYMUS_CONCORDANCE_CANDIDATE --tier TIER_A_HIGH
```
