from pathlib import Path
import pandas as pd

IN_PATH  = Path("data/processed/cti_events_final.parquet")
OUT_PATH = Path("data/processed/cti_events_final.csv")

def main():
    if not IN_PATH.exists():
        raise FileNotFoundError(f"Missing: {IN_PATH}. Run src/run_pipeline.py first.")
    df = pd.read_parquet(IN_PATH)
    # Keep a friendly column order for quick reviews
    cols = [c for c in [
        "event_time","feed","ioc_type","ioc_value","severity","score",
        "threat_score","high_priority","country_iso","country_name",
        "latitude","longitude","description","pulse_name","pulse_author",
        "ioc_type_raw","pulse_tags","indicator_tags","indicator_refs"
    ] if c in df.columns]
    df = df[cols]
    df.to_csv(OUT_PATH, index=False)
    print(f"✅ Wrote {len(df)} rows → {OUT_PATH}")

if __name__ == "__main__":
    main()
