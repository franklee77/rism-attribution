# Dresden Catholic Court Church Thematic Catalogues (1765 & ca. 1780–84)

Two paired handwritten Dresden Catholic Court Church thematic catalogues: SBB Berlin `Mus.ms.theor. Kat. 186` (1765, `PPN828245908`, Public Domain Mark 1.0) and SLUB Dresden `Bibl.Arch.III.Hb,Vol.788,3` (ca. 1780–84, `id425373169`, Public Domain Mark 1.0).

## Dataset Summary

- **Total symbolic incipits:** `1,298`
- **Normalized composer strings:** `143`
- **Format:** Clean 4-block JSONL (`source`, `metadata`, `notation`, `features`) with Verovio-validated Plaine & Easie Code (PAEC) and pre-computed pitch/interval/IOI features matching `rism_attribution/pae.py`.

## Volumes

- [`volumes/dresden_sbb_1765.jsonl`](volumes/dresden_sbb_1765.jsonl) — `850` incipits
- [`volumes/dresden_slub_1780.jsonl`](volumes/dresden_slub_1780.jsonl) — `448` incipits

## Searching Against RISM

```bash
.venv/bin/python scripts/search_rism.py \
  --jsonl catalogs/dresden_church/volumes/dresden_sbb_1765.jsonl \
  --bucket ANONYMUS_CONCORDANCE_CANDIDATE --tier TIER_A_HIGH
```
