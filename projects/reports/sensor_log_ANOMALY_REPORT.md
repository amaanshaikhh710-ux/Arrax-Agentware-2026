# ARRAX v6.0 Cold-Room Sensor Telemetry Anomaly Report
**Track**: `Track 6: Open Track — Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator`  
**Run ID**: `run_20261128_133333_45e650`  
**Ingestion Timestamp**: `2026-11-28 13:33:33`  
**Sensor File**: `sensor_log.csv`  
**Clean Output**: `cleaned_sensor_log.csv`  

---

## 1. Executive Telemetry Summary
| Metric | Value |
| :--- | :--- |
| **Total Ingested Readings** | `7 records` |
| **Anomalous / Corrupted Sensor Rows Filtered** | `5 anomalies` |
| **Clean Sanitized Telemetry Records** | `2 records` |
| **Mean Clean Temperature** | **`-18.25 °C`** |
| **Data Integrity Verdict** | `FLAGGED_ANOMALIES_CLEANED` |

---

## 2. Row-by-Row Anomaly Log
- **Line 3**: `2026-11-01 09:45:00,TEMP-01,-18.2,81.5,BACKWARDS_TIME` — *Backwards/non-monotonic timestamp (time 2026-11-01 09:45:00 followed previous 2026-11-01 10:00:00)*
- **Line 4**: `2026-11-01 10:30:00,, -19.0,80.0,BLANK_ID` — *Blank required sensor ID*
- **Line 5**: `2026-11-01 11:00:00,TEMP-01,9999.0,83.0,SPIKE_ANOMALY` — *Physically impossible temperature reading '9999.0' C (exceeds sensor range)*
- **Line 6**: `2026-11-01 11:15:00,TEMP-02,72 F,79.0,UNIT_MIX` — *Mixed measurement unit 'UNIT_MIX' in Celsius dataset*
- **Line 7**: `2026-11-01 11:30:00,TEMP-01,-17.0,-12.0%,NEGATIVE_HUMIDITY` — *Physically impossible humidity reading '-12.0%' (must be 0-100%)*

---
