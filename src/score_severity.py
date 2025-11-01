from pathlib import Path
import pandas as pd
import numpy as np

IN_PATH  = Path("data/processed/cti_events_enriched.parquet")  # from previous step
OUT_PATH = Path("data/processed/cti_events_final.parquet")

# CVSS-based buckets (for cve rows that already have a score)
def cvss_to_severity(score: float) -> str:
    if pd.isna(score):
        return None
    if score >= 9.0: return "Critical"
    if score >= 7.0: return "High"
    if score >= 4.0: return "Medium"
    if score >= 0.1: return "Low"
    return "Low"

def ensure_severity(row) -> str:
    # If already present (e.g., CVE), respect it;
    # else infer simple defaults by indicator type.
    if pd.notna(row.get("severity")) and str(row["severity"]).strip():
        return row["severity"]

    ioc_type = str(row.get("ioc_type", "")).lower()
    if ioc_type in {"ip","url"}:
        return "High"      # conservative default for active infra indicators
    if ioc_type in {"domain"}:
        return "Medium"
    if ioc_type in {"hash"}:
        return "High"      # known malware artifact -> important
    if ioc_type in {"cve"}:
        # try using score if present
        s = row.get("score")
        sev = cvss_to_severity(s) if pd.notna(s) else None
        return sev or "Medium"
    return "Medium"

def compute_threat_score(row) -> float:
    """
    A tiny, transparent scoring:
      base by severity + small boosts for certain types.
    """
    sev = str(row.get("severity","Medium")).title()
    base = {"Low": 25, "Medium": 50, "High": 75, "Critical": 90}.get(sev, 50)

    t = str(row.get("ioc_type","")).lower()
    # type boosts
    if t in {"ip","url"}:
        base += 5
    if t == "hash":
        base += 3

    # if we have CVSS score for CVEs, blend it in
    if t == "cve" and pd.notna(row.get("score")):
        base = max(base, float(row["score"]) * 10.0)  # map 0-10 -> 0-100

    # clamp to [0, 100]
    return float(min(100, max(0, base)))

def main():
    if not IN_PATH.exists():
        raise FileNotFoundError(f"Missing input: {IN_PATH}")

    df = pd.read_parquet(IN_PATH)
    if df.empty:
        raise SystemExit("No rows to score.")

    # Normalize known columns
    for c in ["severity","ioc_type","feed"]:
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip()

    # Fill/standardize severity
    df["severity"] = df.apply(ensure_severity, axis=1)

    # Compute a numeric threat score (0–100)
    df["threat_score"] = df.apply(compute_threat_score, axis=1).round(1)

    # Convenience boolean for dashboards/alerts
    df["high_priority"] = df["threat_score"] >= 80

    # Basic de-dupe (same feed/value within 7 days)
    # Uses event_time if present
    if "event_time" in df.columns:
        df["event_date"] = pd.to_datetime(df["event_time"], errors="coerce").dt.date
        df = df.sort_values(["ioc_value","feed","event_time"], ascending=[True, True, False])
        df = df.drop_duplicates(subset=["ioc_value","feed","event_date"], keep="first")
        df = df.drop(columns=["event_date"])

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_PATH, index=False)
    print(f"✅ Saved {len(df)} rows → {OUT_PATH}")

    # Tiny preview
    cols = ["event_time","feed","ioc_type","ioc_value","severity","score","threat_score","high_priority"]
    print(df[cols].head(8).to_string(index=False))

if __name__ == "__main__":
    main()
