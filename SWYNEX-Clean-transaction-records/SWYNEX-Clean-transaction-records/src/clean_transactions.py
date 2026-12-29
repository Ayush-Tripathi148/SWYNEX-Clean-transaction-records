"""
SWYNEX Technologies — Data Analyst Internship (Curriculum V2 / Task 01)
Project: Retail profitability (simulated) — Clean transaction records

Reproducible data cleaning, quarantine, reconciliation, and validation script.
Uses only supplied synthetic input (retail-sales-raw.csv). Leaves raw file unchanged.
"""

import csv
import os
import sys
from datetime import datetime
import pandas as pd

EXPECTED_COLUMNS = [
    "order_id", "date", "region", "category",
    "quantity", "unit_price", "unit_cost", "returned"
]


def is_valid_iso_date(value: str) -> bool:
    """Strictly validate YYYY-MM-DD ISO calendar dates."""
    if not isinstance(value, str) or len(value.strip()) != 10:
        return False
    try:
        datetime.strptime(value.strip(), "%Y-%m-%d")
        return True
    except ValueError:
        return False


def clean_retail_transactions(input_path: str, output_dir: str) -> dict:
    """Clean transaction records and write clean, quarantine, duplicate, and quality log CSVs."""
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df_raw = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    if df_raw.empty:
        raise ValueError("Input file is empty (0 records).")

    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df_raw.columns]
    if missing_cols:
        raise ValueError(f"Input file missing required columns: {missing_cols}")

    os.makedirs(output_dir, exist_ok=True)
    raw_count = len(df_raw)
    quality_log = []

    quality_log.append({
        "step_order": 1,
        "stage": "Load raw input",
        "rows_before": raw_count,
        "rows_affected": 0,
        "rows_after": raw_count,
        "action": "Loaded retail-sales-raw.csv as text; kept raw file unchanged",
        "notes": f"Columns: {', '.join(df_raw.columns)}"
    })

    # Step 2: Remove exact duplicate rows (keep first copy)
    dup_mask = df_raw.duplicated(keep="first")
    df_duplicates = df_raw[dup_mask].copy()
    df_dedup = df_raw[~dup_mask].copy()
    dup_count = len(df_duplicates)

    quality_log.append({
        "step_order": 2,
        "stage": "Remove exact duplicates",
        "rows_before": raw_count,
        "rows_affected": dup_count,
        "rows_after": len(df_dedup),
        "action": "Removed exact duplicate rows across all 8 fields (keep='first')",
        "notes": "No distinct transactions removed solely because amounts matched"
    })

    # Step 3: Trim and standardize category & region labels
    cat_orig = df_dedup["category"].copy()
    df_dedup["category"] = df_dedup["category"].str.strip().str.title()
    df_dedup["region"] = df_dedup["region"].str.strip().str.title()
    cat_changed = int((cat_orig != df_dedup["category"]).sum())

    quality_log.append({
        "step_order": 3,
        "stage": "Standardize category labels",
        "rows_before": len(df_dedup),
        "rows_affected": cat_changed,
        "rows_after": len(df_dedup),
        "action": "Trimmed trailing whitespace and applied Title Case to category/region",
        "notes": f"Standardized {cat_changed} inconsistent category label(s)"
    })

    # Step 4: Validate dates strictly and check missing/invalid unit_price
    quarantine_reasons = []
    for _, row in df_dedup.iterrows():
        reasons = []
        if not is_valid_iso_date(row["date"]):
            reasons.append("invalid_date")
        price_str = row["unit_price"].strip()
        if price_str == "":
            reasons.append("missing_unit_price")
        else:
            try:
                if float(price_str) < 0:
                    reasons.append("negative_unit_price")
            except ValueError:
                reasons.append("non_numeric_unit_price")
        quarantine_reasons.append("; ".join(reasons))

    df_dedup["quarantine_reason"] = quarantine_reasons
    q_mask = df_dedup["quarantine_reason"] != ""
    df_quarantine = df_dedup[q_mask].copy()
    df_clean = df_dedup[~q_mask].drop(columns=["quarantine_reason"]).copy()

    bad_date_only = int((df_quarantine["quarantine_reason"] == "invalid_date").sum())
    miss_price_only = int((df_quarantine["quarantine_reason"] == "missing_unit_price").sum())
    both_issues = int((df_quarantine["quarantine_reason"] == "invalid_date; missing_unit_price").sum())

    quality_log.append({
        "step_order": 4,
        "stage": "Quarantine invalid records",
        "rows_before": len(df_dedup),
        "rows_affected": len(df_quarantine),
        "rows_after": len(df_clean),
        "action": "Quarantined rows with invalid ISO dates or missing/invalid unit_price",
        "notes": f"invalid_date only: {bad_date_only}; missing_unit_price only: {miss_price_only}; both: {both_issues}"
    })

    # Step 5: Cast numeric fields and calculate quantity * unit_price for valid non-returned records
    df_clean["order_id"] = df_clean["order_id"].str.strip()
    df_clean["date"] = df_clean["date"].str.strip()
    df_clean["quantity"] = df_clean["quantity"].astype(int)
    df_clean["unit_price"] = df_clean["unit_price"].astype(float)
    df_clean["unit_cost"] = df_clean["unit_cost"].astype(float)
    df_clean["returned"] = df_clean["returned"].astype(int)

    df_clean["revenue"] = df_clean.apply(
        lambda r: round(r["quantity"] * r["unit_price"], 2) if r["returned"] == 0 else 0.0,
        axis=1
    )

    non_returned_count = int((df_clean["returned"] == 0).sum())
    returned_count = int((df_clean["returned"] == 1).sum())
    total_revenue = round(float(df_clean["revenue"].sum()), 2)

    quality_log.append({
        "step_order": 5,
        "stage": "Calculate revenue",
        "rows_before": len(df_clean),
        "rows_affected": non_returned_count,
        "rows_after": len(df_clean),
        "action": "Calculated revenue = quantity * unit_price for valid non-returned rows (0.0 for returned)",
        "notes": f"Non-returned: {non_returned_count}; returned: {returned_count}; total valid revenue: {total_revenue:,.2f}"
    })

    # Step 6: Reconciliation
    reconciled_total = len(df_clean) + len(df_duplicates) + len(df_quarantine)
    assert reconciled_total == raw_count, f"Reconciliation failed: {reconciled_total} != {raw_count}"

    quality_log.append({
        "step_order": 6,
        "stage": "Reconcile row counts",
        "rows_before": raw_count,
        "rows_affected": 0,
        "rows_after": reconciled_total,
        "action": "Verified accepted + duplicate + quarantined == raw row count",
        "notes": f"{len(df_clean)} + {len(df_duplicates)} + {len(df_quarantine)} = {reconciled_total} (MATCH)"
    })

    # Write outputs
    clean_path = os.path.join(output_dir, "retail-sales-clean.csv")
    quarantine_path = os.path.join(output_dir, "retail-sales-quarantine.csv")
    dup_path = os.path.join(output_dir, "retail-sales-duplicates.csv")
    log_path = os.path.join(output_dir, "quality-log.csv")

    df_clean.to_csv(clean_path, index=False)
    df_quarantine.to_csv(quarantine_path, index=False)
    df_duplicates.to_csv(dup_path, index=False)
    pd.DataFrame(quality_log).to_csv(log_path, index=False)

    return {
        "raw_count": raw_count,
        "dup_count": dup_count,
        "cat_changed": cat_changed,
        "quarantine_count": len(df_quarantine),
        "bad_date_only": bad_date_only,
        "miss_price_only": miss_price_only,
        "both_issues": both_issues,
        "clean_count": len(df_clean),
        "non_returned_count": non_returned_count,
        "returned_count": returned_count,
        "total_revenue": total_revenue,
        "reconciled": reconciled_total == raw_count,
        "paths": {
            "clean": clean_path,
            "quarantine": quarantine_path,
            "duplicates": dup_path,
            "quality_log": log_path,
        }
    }


def run_validation_suite(input_path: str, output_dir: str, validation_out: str) -> list:
    """Execute 5 real validation tests (normal, empty/missing, constraint violation, duplicates, categories)."""
    import tempfile
    results = []

    # T01: Normal input (full supplied dataset)
    res = clean_retail_transactions(input_path, output_dir)
    ok_t01 = (
        res["raw_count"] == 525
        and res["clean_count"] == 483
        and res["dup_count"] == 25
        and res["quarantine_count"] == 17
        and res["reconciled"]
    )
    results.append({
        "test_id": "T01",
        "test_case": "Normal input (retail-sales-raw.csv)",
        "expected": "525 raw rows reconciled into 483 clean, 25 exact duplicates, and 17 quarantined; no data loss",
        "observed": f"raw={res['raw_count']}, clean={res['clean_count']}, duplicates={res['dup_count']}, quarantined={res['quarantine_count']}, reconciled={res['reconciled']}, revenue={res['total_revenue']:,.2f}",
        "pass_fail": "PASS" if ok_t01 else "FAIL",
        "evidence": "output/retail-sales-clean.csv; output/quality-log.csv"
    })

    # T02: Missing or empty input
    with tempfile.TemporaryDirectory() as tmp:
        empty_csv = os.path.join(tmp, "empty.csv")
        with open(empty_csv, "w", encoding="utf-8") as f:
            f.write(",".join(EXPECTED_COLUMNS) + "\n")
        try:
            clean_retail_transactions(empty_csv, tmp)
            obs_t02 = "No error raised"
            ok_t02 = False
        except ValueError as e:
            obs_t02 = f"Raised ValueError: {e}"
            ok_t02 = True

        # Also check missing file path
        missing_csv = os.path.join(tmp, "does-not-exist.csv")
        try:
            clean_retail_transactions(missing_csv, tmp)
            obs_t02 += " | Missing file: no error"
            ok_t02 = False
        except FileNotFoundError as e:
            obs_t02 += " | Missing file raised FileNotFoundError"

    results.append({
        "test_id": "T02",
        "test_case": "Missing or empty input",
        "expected": "Empty CSV raises ValueError and missing path raises FileNotFoundError without writing corrupt output",
        "observed": obs_t02,
        "pass_fail": "PASS" if ok_t02 else "FAIL",
        "evidence": "Automated validation log (T02 synthetic empty & missing file test)"
    })

    # T03: Constraint violation (invalid date & missing/negative unit_price)
    with tempfile.TemporaryDirectory() as tmp:
        bad_csv = os.path.join(tmp, "constraint_test.csv")
        with open(bad_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(EXPECTED_COLUMNS)
            w.writerow(["SYN-0001", "2026-02-30", "North", "home ", "2", "100", "60", "0"])   # invalid date
            w.writerow(["SYN-0002", "2026-03-10", "East", "Office", "1", "", "50", "0"])      # missing price
            w.writerow(["SYN-0003", "2026-03-11", "West", "Home", "3", "-25", "10", "0"])     # negative price
            w.writerow(["SYN-0004", "2026-03-12", "South", "Home", "2", "50", "30", "0"])     # valid row
        res_t03 = clean_retail_transactions(bad_csv, tmp)
        ok_t03 = (res_t03["clean_count"] == 1 and res_t03["quarantine_count"] == 3 and res_t03["reconciled"])
        q_df = pd.read_csv(os.path.join(tmp, "retail-sales-quarantine.csv"))
        reasons_seen = "; ".join(q_df["quarantine_reason"].tolist())

    results.append({
        "test_id": "T03",
        "test_case": "Constraint violation (invalid date, missing & negative unit_price)",
        "expected": "3 violating synthetic rows quarantined with reasons; 1 valid row accepted",
        "observed": f"clean={res_t03['clean_count']}, quarantined={res_t03['quarantine_count']}, reasons=[{reasons_seen}]",
        "pass_fail": "PASS" if ok_t03 else "FAIL",
        "evidence": "Automated validation log (T03 synthetic constraint test)"
    })

    # T04: Exact duplicate removal & revenue calculation on non-returned rows
    df_clean = pd.read_csv(res["paths"]["clean"], dtype={"order_id": str})
    unique_ids = df_clean["order_id"].nunique()
    ret_rev_sum = float(df_clean.loc[df_clean["returned"] == 1, "revenue"].sum())
    non_ret_mismatch = int((
        (df_clean.loc[df_clean["returned"] == 0, "quantity"] * df_clean.loc[df_clean["returned"] == 0, "unit_price"]).round(2)
        != df_clean.loc[df_clean["returned"] == 0, "revenue"].round(2)
    ).sum())
    ok_t04 = (unique_ids == len(df_clean)) and (ret_rev_sum == 0.0) and (non_ret_mismatch == 0)

    results.append({
        "test_id": "T04",
        "test_case": "Unique order_id & revenue formula verification",
        "expected": "Zero duplicate order_ids in clean CSV; revenue=0 for returned rows; revenue=quantity*unit_price for non-returned",
        "observed": f"unique_ids={unique_ids}/{len(df_clean)}, returned_revenue_sum={ret_rev_sum:.2f}, formula_mismatches={non_ret_mismatch}",
        "pass_fail": "PASS" if ok_t04 else "FAIL",
        "evidence": "output/retail-sales-clean.csv; output/retail-sales-duplicates.csv"
    })

    # T05: Category trimming & Title Case standardization
    cats = sorted(df_clean["category"].unique().tolist())
    expected_cats = ["Accessories", "Electronics", "Home", "Office"]
    ok_t05 = (cats == expected_cats)
    results.append({
        "test_id": "T05",
        "test_case": "Category label normalization",
        "expected": "All categories trimmed and standardized to ['Accessories', 'Electronics', 'Home', 'Office']",
        "observed": f"categories={cats}; raw_labels_standardized={res['cat_changed']}",
        "pass_fail": "PASS" if ok_t05 else "FAIL",
        "evidence": "output/retail-sales-clean.csv; output/quality-log.csv"
    })

    pd.DataFrame(results).to_csv(validation_out, index=False)
    return results


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    raw_file = os.path.join(base_dir, "data", "raw", "retail-sales-raw.csv")
    out_dir = os.path.join(base_dir, "output")
    val_file = os.path.join(out_dir, "validation-results.csv")

    print("Running SWYNEX retail transaction cleaning pipeline...")
    val_results = run_validation_suite(raw_file, out_dir, val_file)
    for r in val_results:
        print(f"  [{r['pass_fail']}] {r['test_id']}: {r['test_case']} -> {r['observed']}")

    if any(r["pass_fail"] != "PASS" for r in val_results):
        sys.exit(1)
    print("All validation checks PASSED.")
