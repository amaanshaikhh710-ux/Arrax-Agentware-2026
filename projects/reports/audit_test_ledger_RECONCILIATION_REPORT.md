# ARRAX v6.0 Back-Office Ledger Reconciliation Report
**Track**: `Track 6: Open Track — Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator`  
**Run ID**: `run_20261127_154440_a7b895`  
**Reconciliation Timestamp**: `2026-11-27 15:44:40`  
**Input Source**: `audit_test_ledger.csv` (`C:\Users\amaan\ARRAX-AI-DESKTOP-ASSISTANT\traces\test_tmp_reconcile\audit_test_ledger.csv`)  
**Clean Output**: `cleaned_audit_test_ledger.csv`  

---

## 1. Executive Reconciliation Summary
| Metric | Count / Value |
| :--- | :--- |
| **Total Raw Ingestion Lines** | `5 records` |
| **Corrupted / Malformed Rows Filtered** | `2 rows` |
| **Duplicate Invoices Deduplicated** | `1 duplicates` |
| **Clean Reconciled Invoices** | `2 valid transactions` |
| **Total Reconciled Transaction Volume** | **`$2,000.00 USD`** |
| **Reconciliation Status** | `100% RECONCILED & AUDITED` |

---

## 2. Anomaly Detection & Filtered Rows
### A. Corrupted / Broken / Negative Rows
- **Line 3**: `CORRUPTED_ROW,Bad Line,NaN,NULL,INVALID` — *Corrupted/Missing required fields (NULL)*
- **Line 5**: `INV-103,Negative Anomaly,2026-11-12,-300.00,ANOMALY` — *Negative anomalous currency amount '$-300.00'*

### B. Duplicate Invoices Purged
- **Line 6**: Duplicate `INV-101` (Apex Tech) purged.

---

## 3. Clean Reconciled Back-Office Ledger
| Invoice ID | Vendor Name | Date (ISO) | Amount (USD) | Status |
| :--- | :--- | :---: | :---: | :---: |
| `INV-101` | Apex Tech | 2026-11-10 | **$1,200.00** | `PAID` |
| `INV-102` | Starlight | 2026-11-11 | **$800.00** | `PENDING` |

---

## 4. Back-Office Audit Sign-Off
- **Integrity Check**: Recomputed sums match line-by-line itemization.
- **Reports Exported To**: `projects/reports/`, `C:\Users\amaan\Documents\ARRAX_Projects\reports\`, and `ARRAX_Completed/`.
- **Audit Hash**: Entry appended to cryptographic SHA-256 chain in `traces/audit_trail.jsonl`.

*Autonomously processed by ARRAX v6.0 Back-Office Operator.*
