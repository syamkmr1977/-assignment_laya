#!/usr/bin/env python3
"""Phase 1 audit for the Laya intent-classification assignment.

Reads local JSON/JSONL files; never modifies source data. The report contains
counts and diagnostics only, not customer/person names or question text.
"""
from __future__ import annotations
import argparse, json, re, sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

INTENTS = {
    "IDENTITY_QUERY", "SMALL_TALK", "SALES_ANALYSIS", "SALES_COMPARISON",
    "CUSTOMER_ANALYSIS", "PRODUCT_ANALYSIS", "REGION_ANALYSIS",
    "SALESMAN_ANALYSIS", "SUPERVISOR_ANALYSIS", "TARGET_ANALYSIS",
    "ACHIEVEMENT_ANALYSIS",
}

def load_jsonl(path: Path):
    rows, errors = [], []
    if not path.exists():
        return rows, [f"Missing file: {path}"]
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("row is not a JSON object")
            rows.append(row)
        except Exception as exc:
            errors.append(f"{path.name}:{line_no}: invalid JSON ({type(exc).__name__})")
    return rows, errors

def norm(text):
    return re.sub(r"[^\w]+", " ", str(text).casefold(), flags=re.UNICODE).strip()

def dataset_report(name, path, expected_count=None):
    rows, errors = load_jsonl(path)
    texts = [norm(r.get("text", "")) for r in rows]
    labels = Counter(str(r.get("intent", "")) for r in rows)
    missing_fields = sum(not str(r.get("text", "")).strip() or not str(r.get("intent", "")).strip() for r in rows)
    invalid_labels = sum(label not in INTENTS for label in labels)
    dupes = len(texts) - len(set(texts))
    report = {
        "name": name, "file": str(path), "rows": len(rows), "json_errors": len(errors),
        "missing_text_or_intent": missing_fields, "invalid_intent_categories": invalid_labels,
        "duplicate_normalized_questions": dupes,
        "intent_counts": {k: labels.get(k, 0) for k in sorted(INTENTS)},
        "extra_fields": sorted(set().union(*(set(r) for r in rows)) - {"text", "intent"}) if rows else [],
        "expected_count": expected_count,
        "count_matches_assignment": None if expected_count is None else len(rows) == expected_count,
    }
    return rows, report, errors

def near_duplicate_pairs(left, right, threshold):
    # Compare only across the two supplied sets. No question text is emitted.
    a = [(i, norm(r.get("text", ""))) for i, r in enumerate(left) if norm(r.get("text", ""))]
    b = [(j, norm(r.get("text", ""))) for j, r in enumerate(right) if norm(r.get("text", ""))]
    exact, near = [], []
    right_map = {}
    for j, t in b:
        right_map.setdefault(t, []).append(j)
    for i, t in a:
        if t in right_map:
            exact.extend((i, j) for j in right_map[t])
            continue
        for j, u in b:
            if t and u and SequenceMatcher(None, t, u).ratio() >= threshold:
                near.append((i, j))
    return exact, near

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", default=".")
    p.add_argument("--master", default="master_data.json")
    p.add_argument("--aliases", default="aliases.json")
    p.add_argument("--dev", default="dev_public.jsonl")
    p.add_argument("--test", default="test.jsonl")
    p.add_argument("--train", default="train.jsonl")
    p.add_argument("--near-threshold", type=float, default=0.92)
    p.add_argument("--report", default="phase1_audit_report.json")
    args = p.parse_args()
    root = Path(args.data_dir)
    summary = {"assignment_intents": sorted(INTENTS), "datasets": {}, "master_data": {}, "aliases": {}, "checks": [], "blocking_issues": [], "warnings": []}

    specs = [
        ("train", args.train, None),
        ("dev", args.dev, 220),
        ("test", args.test, 330),
    ]
    loaded = {}
    for name, filename, expected in specs:
        rows, rep, errs = dataset_report(name, root / filename, expected)
        loaded[name] = rows
        summary["datasets"][name] = rep
        summary["blocking_issues"].extend(errs)
        if not (root / filename).exists():
            summary["blocking_issues"].append(f"{name} dataset missing: {filename}")
        if rep["json_errors"] or rep["missing_text_or_intent"] or rep["invalid_intent_categories"]:
            summary["blocking_issues"].append(f"{name} has malformed rows or invalid labels")
        if rep["duplicate_normalized_questions"]:
            summary["warnings"].append(f"{name} contains normalized duplicate questions")

    master_path, alias_path = root / args.master, root / args.aliases
    try:
        master = json.loads(master_path.read_text(encoding="utf-8-sig"))
        summary["master_data"] = {k: len(v) if isinstance(v, list) else None for k, v in master.items()}
        for required in ("region", "area", "supervisor", "salesman", "route", "customer", "product", "category", "channel"):
            if required not in master:
                summary["blocking_issues"].append(f"master_data missing required key: {required}")
    except Exception as exc:
        master = {}
        summary["blocking_issues"].append(f"Cannot parse master data ({type(exc).__name__})")
    try:
        aliases = json.loads(alias_path.read_text(encoding="utf-8-sig"))
        summary["aliases"] = {k: sum(len(v) for v in val.values()) if isinstance(val, dict) else None
                              for k, val in aliases.items() if not k.startswith("_")}
    except Exception as exc:
        aliases = {}
        summary["blocking_issues"].append(f"Cannot parse aliases ({type(exc).__name__})")

    # Dataset presence and assignment alignment
    if loaded["dev"] and len(loaded["dev"]) != 220:
        summary["warnings"].append("Assignment specifies dev_public.jsonl with 220 rows; supplied dev file differs.")
    if loaded["dev"] and len(loaded["dev"]) == 294 and "entities" in loaded["dev"][0]:
        summary["warnings"].append("Dev rows already contain an entities field; verify it was produced by the required resolver.")
    if loaded["test"] and len(loaded["test"]) != 330:
        summary["warnings"].append("Assignment specifies 330 test rows.")
    if not loaded["train"]:
        summary["blocking_issues"].append("Training dataset is not present; assignment requires it to be generated in Phase 2/3.")

    for a_name, b_name in (("train", "dev"), ("train", "test"), ("dev", "test")):
        exact, near = near_duplicate_pairs(loaded[a_name], loaded[b_name], args.near_threshold)
        summary["checks"].append({"comparison": f"{a_name}_vs_{b_name}", "exact_overlap": len(exact),
                                  "near_overlap_at_or_above_threshold": len(near), "threshold": args.near_threshold})
        if exact or near:
            summary["blocking_issues" if a_name == "train" else "warnings"].append(
                f"{a_name}/{b_name} overlap candidates: exact={len(exact)}, near={len(near)}; manually review before training."
            )

    out = root / args.report
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nReport saved: {out}")
    return 1 if summary["blocking_issues"] else 0

if __name__ == "__main__":
    sys.exit(main())
