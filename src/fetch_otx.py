import os
from pathlib import Path
from datetime import datetime, timezone, timedelta

import pandas as pd
import requests
from dotenv import load_dotenv

# paths
DATA_PROCESSED = Path("data/processed")
OUT_PATH = DATA_PROCESSED / "cti_events.parquet"

load_dotenv()
API_KEY = os.getenv("OTX_API_KEY")
if not API_KEY:
    raise ValueError("OTX_API_KEY missing in .env")

HEADERS = {"X-OTX-API-KEY": API_KEY}
BASE = "https://otx.alienvault.com/api/v1"

def _get(url, **params):
    r = requests.get(url, headers=HEADERS, params=params, timeout=45)
    r.raise_for_status()
    return r.json()

def fetch_recent_pulses(days=7, max_pages=3):
    """Fetch subscribed pulses from the last N days (limited pages for safety)."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    url = f"{BASE}/pulses/subscribed"
    all_results = []
    page = 1
    next_url = url
    while next_url and page <= max_pages:
        data = _get(next_url, modified_since=since)
        all_results.extend(data.get("results", []))
        next_url = data.get("next")  # OTX provides full URL for next page
        page += 1
    return all_results

def normalize_indicators(pulses):
    """Flatten OTX indicators with richer fields so rows are more informative."""
    rows = []

    def simple_type_from(otx_type: str) -> str:
        t = (otx_type or "").strip().lower()
        if not t:
            return "other"
        if "ipv" in t: return "ip"
        if "domain" in t or "hostname" in t: return "domain"
        if "url" in t or "uri" in t: return "url"
        if "hash" in t or "md5" in t or "sha" in t: return "hash"
        if "email" in t: return "email"
        if "cidr" in t: return "ip"
        return "other"

    for p in pulses:
        pulse_id = p.get("id")
        pulse_name = (p.get("name") or "").strip()
        pulse_desc = (p.get("description") or "").strip()
        pulse_author = (p.get("author_name") or "").strip()
        pulse_tags = ",".join(p.get("tags") or [])
        pulse_created = p.get("created") or p.get("modified")

        for ind in (p.get("indicators") or []):
            raw_type = (ind.get("indicator_type") or "").strip()
            simple_type = simple_type_from(raw_type)
            ioc_value = ind.get("indicator")
            ind_title = (ind.get("title") or "").strip()
            ind_desc  = (ind.get("description") or "").strip()
            ind_tags  = ",".join(ind.get("tags") or [])
            ind_refs  = ",".join(ind.get("references") or [])
            created   = ind.get("created") or ind.get("modified") or pulse_created

            if not ioc_value:
                continue

            # Build a more specific description
            if ind_title and ind_desc:
                description = f"{ind_title} — {ind_desc}"
            elif ind_desc:
                description = ind_desc
            elif ind_title:
                description = ind_title
            else:
                description = pulse_desc or pulse_name

            rows.append({
                "event_time": created,
                "feed": "otx",
                "ioc_type": simple_type,
                "ioc_type_raw": raw_type,           # NEW
                "ioc_value": ioc_value,
                "description": description,
                "score": None,
                "severity": None,
                "pulse_id": pulse_id,               # NEW
                "pulse_name": pulse_name,           # NEW
                "pulse_author": pulse_author,       # NEW
                "pulse_tags": pulse_tags,           # NEW
                "indicator_tags": ind_tags,         # NEW
                "indicator_refs": ind_refs,         # NEW
            })

    df = pd.DataFrame(rows)
    if not df.empty:
        df["event_time"] = pd.to_datetime(df["event_time"], utc=True, errors="coerce")
        df = df.dropna(subset=["ioc_value"])
        df = df.sort_values("event_time", ascending=False)
    return df




def merge_with_existing(df_new: pd.DataFrame):
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    if OUT_PATH.exists():
        df_old = pd.read_parquet(OUT_PATH)
        df = pd.concat([df_old, df_new], ignore_index=True)
        # simple de-dupe
        df = df.drop_duplicates(subset=["event_time", "ioc_value", "feed"])
    else:
        df = df_new
    df.to_parquet(OUT_PATH, index=False)
    return df

def _debug_preview(df, n=5):
    if df.empty:
        print("No indicators normalized.")
        return
    print("Type distribution:\n", df["ioc_type"].value_counts().head(10))
    print("\nSample:")
    cols = ["event_time","feed","ioc_type","ioc_type_raw","pulse_name","pulse_author","ioc_value","description","pulse_tags","indicator_tags"]
    print(df[cols].head(n).to_string(index=False))



def main():
    print("Fetching recent OTX pulses…")
    pulses = fetch_recent_pulses(days=7, max_pages=3)
    print(f"Got {len(pulses)} pulses")
    df_new = normalize_indicators(pulses)
    print(f"Normalized {len(df_new)} indicators")
    df_all = merge_with_existing(df_new)
    print(f"✅ Dataset now has {len(df_all)} rows → {OUT_PATH}")
    _debug_preview(df_new, n=6)

if __name__ == "__main__":
    main()
