# ARRAX v6.0 Back-Office Ledger Reconciliation Report
**Track**: `Track 6: Open Track — Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator`  
**Run ID**: `run_20261128_133325_619ee1`  
**Reconciliation Timestamp**: `2026-11-28 13:33:25`  
**Input Source**: `test_ledger.csv` (`C:\Users\amaan\AppData\Local\Temp\pytest-of-amaan\pytest-30\test_corrupted_data_recovery0\test_ledger.csv`)  
**Clean Output**: `cleaned_test_ledger.csv`  

---

## 1. Executive Reconciliation Summary
| Metric | Count / Value |
| :--- | :--- |
| **Total Raw Ingestion Lines** | `6 records` |
| **Corrupted / Malformed Rows Filtered** | `3 rows` |
| **Duplicate Invoices Deduplicated** | `1 duplicates` |
| **Clean Reconciled Invoices** | `2 valid transactions` |
| **Total Reconciled Transaction Volume** | **`$3,500.50 USD`** |
| **Reconciliation Status** | `100% RECONCILED & AUDITED` |

---

## 2. Anomaly Detection & Filtered Rows
### A. Corrupted / Broken / Negative Rows
- **Line 3**: `BROKEN_ROW,Corrupted Data,N/A,BROKEN,INVALID` — *Corrupted/Missing required fields (BROKEN)*
- **Line 5**: `INV-003,Bad Row,2026-11-03,-150.00,ANOMALY` — *Negative anomalous currency amount '$-150.00'*
- **Line 6**: `INV-004,Null Value,2026-11-04,NaN,INVALID` — *Corrupted/Missing required fields (NaN)*

### B. Duplicate Invoices Purged
- **Line 7**: Duplicate `INV-001` (Acme Corp) purged.

---

## 3. Clean Reconciled Back-Office Ledger
| Invoice ID | Vendor Name | Date (ISO) | Amount (USD) | Status |
| :--- | :--- | :---: | :---: | :---: |
| `INV-001` | Acme Corp | 2026-11-01 | **$1,000.00** | `PAID` |
| `INV-002` | Beta LLC | 2026-11-02 | **$2,500.50** | `PENDING` |

---

## 4. Back-Office Audit Sign-Off
- **Integrity Check**: Recomputed sums match line-by-line itemization.
- **Reports Exported To**: `projects/reports/`, `C:\Users\amaan\Documents\ARRAX_Projects\reports\`, and `ARRAX_Completed/`.
- **Audit Hash**: Entry appended to cryptographic SHA-256 chain in `traces/audit_trail.jsonl`.

*Autonomously processed by ARRAX v6.0 Back-Office Operator.*
