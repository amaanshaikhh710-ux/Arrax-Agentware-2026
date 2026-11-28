# ARRAX v6.0 Cold-Room Sensor Telemetry Anomaly Report
**Track**: `Track 6: Open Track — Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator`  
**Run ID**: `run_20261128_172957_b877ac`  
**Ingestion Timestamp**: `2026-11-28 17:29:57`  
**Sensor File**: `20-cold-room-sensors.csv`  
**Clean Output**: `cleaned_20-cold-room-sensors.csv`  

---

## 1. Executive Telemetry Summary
| Metric | Value |
| :--- | :--- |
| **Total Ingested Readings** | `8 records` |
| **Anomalous / Corrupted Sensor Rows Filtered** | `5 anomalies` |
| **Clean Sanitized Telemetry Records** | `3 records` |
| **Mean Clean Temperature** | **`3.20 °C`** |
| **Data Integrity Verdict** | `FLAGGED_ANOMALIES_CLEANED` |

---

## 2. Row-by-Row Anomaly Log
- **Line 4**: `CR-01,2026-11-27T05:55:00Z,3.0,C,82,clock drift?` — *Backwards/non-monotonic timestamp (time 2026-11-27T05:55:00Z followed previous 2026-11-27T06:05:00Z)*
- **Line 5**: `CR-01,2026-11-27T06:15:00Z,9999,C,80,` — *Physically impossible temperature reading '9999.0' C (exceeds sensor range)*
- **Line 6**: `CR-02,2026-11-27T06:15:00Z,38.1,F,79,` — *Mixed measurement unit 'F' in Celsius dataset*
- **Line 7**: `CR-02,2026-11-27T06:20:00Z,3.4,C,-12,` — *Physically impossible humidity reading '-12.0%' (must be 0-100%)*
- **Line 8**: `,2026-11-27T06:25:00Z,3.3,C,80,batch AGW-CANARY-X3NJ` — *Blank required sensor ID*

---
