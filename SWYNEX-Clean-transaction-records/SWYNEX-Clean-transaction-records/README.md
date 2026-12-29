# SWYNEX — Clean Transaction Records

**Program:** SWYNEX Technologies Data Analyst Internship (Curriculum V2 / Task 01)  
**Project:** Retail profitability (simulated — synthetic practice dataset)  
**Status:** Complete & Validated (5/5 tests passed)

## Overview

This repository cleans, validates, and reconciles the supplied synthetic retail dataset (`data/raw/retail-sales-raw.csv`, 525 rows and 8 fields) without modifying the raw input. No real customer records, credentials, or external production systems are used.

## Original-to-Output Workflow

```text
data/raw/retail-sales-raw.csv (525 raw rows, unchanged)
   │
   ├──► Step 1: Load all columns as text (preserve order_id)
   ├──► Step 2: Remove exact duplicate rows (keep first) ──► output/retail-sales-duplicates.csv (25 rows)
   ├──► Step 3: Trim & Title-Case category/region (8 rows normalized)
   ├──► Step 4: Validate ISO dates & unit_price ──────────► output/retail-sales-quarantine.csv (17 rows)
   ├──► Step 5: Compute revenue = quantity × unit_price (0.0 for returned)
   └──► Step 6: Reconcile counts (483 + 25 + 17 = 525) ───► output/retail-sales-clean.csv (483 rows)
                                                            output/quality-log.csv
                                                            output/validation-results.csv
```

## Reconciliation Summary

| Segment | Row Count | Share of Raw | Output File |
|---|---:|---:|---|
| Accepted (clean) records | 483 | 92.0% | `output/retail-sales-clean.csv` |
| Exact duplicate rows removed (`keep='first'`) | 25 | 4.8% | `output/retail-sales-duplicates.csv` |
| Quarantined invalid records | 17 | 3.2% | `output/retail-sales-quarantine.csv` |
| **Total reconciled** | **525** | **100.0%** | **Matches `data/raw/retail-sales-raw.csv`** |

- **Quarantine breakdown (17 unique rows):** 9 `invalid_date` only, 7 `missing_unit_price` only, 1 with both (`ORD-0086`).
- **Category normalization:** 8 unique rows trimmed and standardized to `['Accessories', 'Electronics', 'Home', 'Office']`.
- **Valid revenue:** 444 non-returned records totaling **699,180.00** (39 returned records assigned `0.00`).

## Validation Evidence

All validation cases were executed automatically by `src/clean_transactions.py` and logged to `output/validation-results.csv`:

| Test ID | Test Case | Expected Result | Observed Result | Status |
|---|---|---|---|---|
| T01 | Normal input (`retail-sales-raw.csv`) | 525 raw rows reconciled to 483 clean, 25 duplicate, 17 quarantined | `raw=525, clean=483, duplicates=25, quarantined=17, reconciled=True, revenue=699,180.00` | PASS |
| T02 | Missing or empty input | Empty CSV raises `ValueError`; missing path raises `FileNotFoundError` | Raised `ValueError` (empty) and `FileNotFoundError` (missing) | PASS |
| T03 | Constraint violation (synthetic rows) | Invalid date, missing price, and negative price quarantined; 1 valid row accepted | `clean=1, quarantined=3` (`invalid_date`, `missing_unit_price`, `negative_unit_price`) | PASS |
| T04 | Unique `order_id` & revenue formula | Zero duplicate IDs; `revenue=0` for returned; `qty * price` for non-returned | `unique_ids=483/483, returned_revenue_sum=0.00, formula_mismatches=0` | PASS |
| T05 | Category normalization | Categories standardized to `['Accessories', 'Electronics', 'Home', 'Office']` | Exact match; `raw_labels_standardized=8` | PASS |

## Key Assumptions, Decisions & Limitations

- **Exact duplicate policy:** All 25 duplicate `order_id` entries were verified to be identical across all 8 fields, so keeping the first occurrence (`keep='first'`) removes redundant records without deleting distinct transactions that share amounts.
- **Quarantine over imputation:** Rows with `invalid-date` or missing `unit_price` are quarantined rather than guessed or imputed, preserving analytical accuracy for profitability calculations.
- **Returned orders:** Valid returned records (`returned = 1`) remain in the clean CSV with `revenue = 0.0` so return counts and net revenue can both be analyzed accurately.
- **Currency & synthetic scope:** `retail-sales-raw.csv` is synthetic practice data with no stated currency symbol, so `unit_price`, `unit_cost`, and `revenue` are reported as unformatted numeric values.
- **Limitation:** Real-world pipelines would additionally verify foreign-key product catalogs, handle partial duplicates with conflicting timestamps, and check currency/tax rules.

## Repository Structure

```text
SWYNEX-Clean-transaction-records/
├── data/raw/
│   ├── retail-sales-raw.csv          # Original input (unchanged)
│   ├── data-dictionary.xlsx          # Supplied field guide
│   └── validation-template.csv       # Supplied test template
├── output/
│   ├── retail-sales-clean.csv        # 483 cleaned records with revenue
│   ├── retail-sales-duplicates.csv   # 25 removed exact duplicates
│   ├── retail-sales-quarantine.csv   # 17 quarantined rows with reasons
│   ├── quality-log.csv               # Step-by-step cleaning audit log
│   └── validation-results.csv        # Executed test results (T01–T05)
├── src/
│   └── clean_transactions.py         # Reproducible cleaning & test script
└── README.md
```

## How to Reproduce

Requires Python 3.8+ and `pandas`:

```bash
python3 src/clean_transactions.py
```
