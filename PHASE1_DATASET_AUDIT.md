# Phase 1 — Dataset audit (Google Colab)

This phase audits the supplied source files. It does **not** generate training questions or train Laya.

## Current assignment alignment

The assignment document specifies:
- `dev_public.jsonl`: 220 hand-written examples (20 per intent); never train on it.
- `test.jsonl`: 330 examples (30 per intent); never train on it.
- Training data must be generated separately, with exact and near-duplicate leakage checks.
- All 11 labels and the rules in `INTENT_GUIDE.md` are mandatory.
- The resolver must be run consistently over generated train, dev and test inputs.

The repository currently contains `dev_v3.jsonl` (294 rows) rather than `dev_public.jsonl`; its label counts are uneven (30 for nine intents, 18 IDENTITY_QUERY and 6 SMALL_TALK). The repository's `test.jsonl` has 330 rows, 30 per intent. There is no training JSONL file yet. The audit script deliberately reports these mismatches rather than silently renaming or treating the supplied dev file as the assignment dev set.

## Run in Colab

1. Open the notebook at `colab/Phase1_Dataset_Audit.ipynb` in Google Colab.
2. Set Runtime → Change runtime type → GPU (not required for this CPU-only audit).
3. Run all cells. The notebook clones this repository and runs `scripts/audit_dataset.py`.
4. Download `phase1_audit_report.json` from the notebook or save it to Drive.

## Local run

```bash
python scripts/audit_dataset.py --data-dir .
```

Optional explicit filenames:

```bash
python scripts/audit_dataset.py --data-dir . --dev dev_v3.jsonl --test test.jsonl
```

The script writes counts and diagnostics only. It does not print customer names or question text.

## Phase 1 acceptance criteria

- Confirm the correct assignment development file is available.
- Confirm the authoritative test set and ensure it is not exposed to training generation.
- Validate JSONL structure and exact 11-label vocabulary.
- Validate master-data and alias JSON structure.
- Review duplicate and near-duplicate candidates.
- Confirm whether `dev_v3.jsonl` is an additional internal development set or the intended assignment dev set.

## Data privacy warning

`master_data.json` contains customer and employee names. The repository is public. Make it private or replace real master data with a sanitized/mock dataset before further sharing. Do not upload customer-level data, credentials, or API keys to a public repository or public Colab notebook.

## Not included yet

The resolver, synthetic question generator, Laya-format converter, LoRA training, calibration, and model evaluation are subsequent phases. Do not start fine-tuning until the dataset source mismatch and leakage findings are resolved.
