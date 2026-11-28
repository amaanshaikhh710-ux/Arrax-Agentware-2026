# ARRAX v6.0 Back-Office Ledger Reconciliation Report
**Track**: `Track 6: Open Track — Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator`  
**Run ID**: `run_20261128_164015_e35d5a`  
**Reconciliation Timestamp**: `2026-11-28 16:40:15`  
**Input Source**: `financial_audit.csv` (`C:\Users\amaan\AppData\Local\Temp\pytest-of-amaan\pytest-35\test_windows1252_encoding_and_0\financial_audit.csv`)  
**Clean Output**: `cleaned_financial_audit.csv`  

---

## 1. Executive Reconciliation Summary
| Metric | Count / Value |
| :--- | :--- |
| **Total Raw Ingestion Lines** | `3 records` |
| **Corrupted / Malformed Rows Filtered** | `0 rows` |
| **Duplicate Invoices Deduplicated** | `0 duplicates` |
| **Clean Reconciled Invoices** | `2 valid transactions` |
| **Total Reconciled Transaction Volume** | **`$3,500.00 USD`** |
| **Reconciliation Status** | `100% RECONCILED & AUDITED` |

---

## 2. Anomaly Detection & Filtered Rows
### A. Corrupted / Broken / Negative Rows
- None

### B. Duplicate Invoices Purged
- None

---

## 3. Clean Reconciled Back-Office Ledger
| Invoice ID | Vendor Name | Date (ISO) | Amount (USD) | Status |
| :--- | :--- | :---: | :---: | :---: |
| `INV-101` | Vendor Alpha | 2026-11-01 | **$1,500.00** | `PAID` |
| `INV-102` | Vendor Beta | 2026-11-02 | **$2,000.00** | `PAID` |

---

## 4. Back-Office Audit Sign-Off
- **Integrity Check**: Recomputed sums match line-by-line itemization.
- **Reports Exported To**: `projects/reports/`, `C:\Users\amaan\Documents\ARRAX_Projects\reports\`, and `ARRAX_Completed/`.
- **Audit Hash**: Entry appended to cryptographic SHA-256 chain in `traces/audit_trail.jsonl`.

*Autonomously processed by ARRAX v6.0 Back-Office Operator.*
