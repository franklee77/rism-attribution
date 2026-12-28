# Ringmacher Thematic Catalogue (Berlin, 1773)

Christian Ulrich Ringmacher, *Catalogo de' Soli, Duetti, Trii, Quadri, Quintetti, Partite, de' Concerti e delle Sinfonie...* (Berlin, 1773), digitized by BSB / MDZ Munich (`bsb10599934`, `NoC-NC/1.0`).

## Dataset Summary

- **Total symbolic incipits:** `627`
- **Normalized composer strings:** `174`
- **Format:** Clean 4-block JSONL (`source`, `metadata`, `notation`, `features`) with Verovio-validated Plaine & Easie Code (PAEC) and pre-computed pitch/interval/IOI features matching `rism_attribution/pae.py`.

## Volumes

- [`volumes/ringmacher_1773.jsonl`](volumes/ringmacher_1773.jsonl) — `627` incipits

## Searching Against RISM

```bash
.venv/bin/python scripts/search_rism.py \
  --jsonl catalogs/ringmacher/volumes/ringmacher_1773.jsonl \
  --bucket ANONYMUS_CONCORDANCE_CANDIDATE --tier TIER_A_HIGH
```
