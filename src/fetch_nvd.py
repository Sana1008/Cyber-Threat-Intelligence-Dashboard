import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
from pathlib import Path

# --- Setup paths ---
DATA_RAW = Path("data/raw")
DATA_PROCESSED = Path("data/processed")

# --- Create folders if missing ---
DATA_RAW.mkdir(parents=True, exist_ok=True)
DATA_PROCESSED.mkdir(parents=True, exist_ok=True)

# --- Define date range (last 7 days) ---
end_date = datetime.now(timezone.utc)
start_date = end_date - timedelta(days=7)

start_iso = start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")
end_iso = end_date.strftime("%Y-%m-%dT%H:%M:%S.000Z")

# --- Fetch data from NVD API ---
url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?pubStartDate={start_iso}&pubEndDate={end_iso}"
print("Fetching data from NVD API...")
response = requests.get(url)
data = response.json()

# --- Extract useful fields ---
records = []
for item in data.get("vulnerabilities", []):
    cve = item.get("cve", {})
    cve_id = cve.get("id")
    published = cve.get("published")
    descriptions = cve.get("descriptions", [])
    desc = descriptions[0]["value"] if descriptions else None
    metrics = cve.get("metrics", {})
    cvss = None
    for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
        m = metrics.get(key, [])
        if m:
            cvss = m[0].get("cvssData", {})
            break
    severity = None
    score = None
    if cvss:
        severity = cvss.get("baseSeverity") or cvss.get("severity")
        score = cvss.get("baseScore")
    records.append({
        "event_time": published,
        "ioc_type": "cve",
        "ioc_value": cve_id,
        "description": desc,
        "severity": severity,
        "score": score,
        "feed": "nvd"
    })

# --- Convert to DataFrame ---
df = pd.DataFrame(records)
if not df.empty:
    df["event_time"] = pd.to_datetime(df["event_time"], errors="coerce")
    df = df.sort_values("event_time", ascending=False)
    out_path = DATA_PROCESSED / "cti_events.parquet"
    df.to_parquet(out_path, index=False)
    print(f"✅ Saved {len(df)} records to {out_path}")
else:
    print("No data found for this period.")