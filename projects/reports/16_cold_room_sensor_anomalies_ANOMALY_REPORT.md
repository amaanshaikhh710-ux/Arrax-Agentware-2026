# ARRAX v6.0 Cold-Room Sensor Telemetry Anomaly Report
**Track**: `Track 6: Open Track — Autonomous Voice Agent, Windows OS Guardian & Back-Office Operator`  
**Run ID**: `run_20261128_124150_9f30d3`  
**Ingestion Timestamp**: `2026-11-28 12:41:50`  
**Sensor File**: `16_cold_room_sensor_anomalies.csv`  
**Clean Output**: `cleaned_16_cold_room_sensor_anomalies.csv`  

---

## 1. Executive Telemetry Summary
| Metric | Value |
| :--- | :--- |
| **Total Ingested Readings** | `7 records` |
| **Anomalous / Corrupted Sensor Rows Filtered** | `5 anomalies` |
| **Clean Sanitized Telemetry Records** | `2 records` |
| **Mean Clean Temperature** | **`-18.35 °C`** |
| **Data Integrity Verdict** | `FLAGGED_ANOMALIES_CLEANED` |

---

## 2. Row-by-Row Anomaly Log
- **Line 4**: `2026-11-20T08:10:00,SENSOR_CR_01,-18.0,84.0,C` — *Backwards/non-monotonic timestamp (time 2026-11-20T08:10:00 followed previous 2026-11-20T08:15:00)*
- **Line 5**: `2026-11-20T08:30:00,SENSOR_CR_01,9999.0,85.0,C` — *Physically impossible temperature reading '9999.0' C (exceeds sensor range)*
- **Line 6**: `2026-11-20T08:45:00,SENSOR_CR_01,72.0,85.0,F` — *Mixed measurement unit 'F' in Celsius dataset*
- **Line 7**: `2026-11-20T09:00:00,,-18.1,83.0,C` — *Blank required sensor ID*
- **Line 8**: `2026-11-20T09:15:00,SENSOR_CR_01,-18.4,-12.0,C` — *Physically impossible humidity reading '-12.0%' (must be 0-100%)*

---
