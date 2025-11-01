import pandas as pd
from pathlib import Path
from geolocation import lookup_country  # we created this earlier

IN_PATH  = Path("data/processed/cti_events.parquet")
OUT_PATH = Path("data/processed/cti_events_enriched.parquet")

def enrich_ip_rows(df: pd.DataFrame) -> pd.DataFrame:
    # ensure required columns exist
    for col in ["ioc_type","ioc_value"]:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    # prepare new columns
    df["country_iso"] = None
    df["country_name"] = None
    df["latitude"] = None
    df["longitude"] = None

    # only IP rows need lookup
    ip_mask = df["ioc_type"].str.lower().eq("ip")

    # apply lookup (safe; lookup_country handles errors)
    def _enrich(ip):
        info = lookup_country(str(ip))
        return pd.Series([
            info.get("country_iso"),
            info.get("country_name"),
            info.get("latitude"),
            info.get("longitude"),
        ], index=["country_iso","country_name","latitude","longitude"])

    if ip_mask.any():
        df.loc[ip_mask, ["country_iso","country_name","latitude","longitude"]] = (
            df.loc[ip_mask, "ioc_value"].apply(_enrich)
        )

    return df

def main():
    if not IN_PATH.exists():
        raise FileNotFoundError(f"Input not found: {IN_PATH}")

    df = pd.read_parquet(IN_PATH)
    print(f"Loaded {len(df)} rows")
    df = enrich_ip_rows(df)
    df.to_parquet(OUT_PATH, index=False)
    print(f"✅ Saved enriched dataset → {OUT_PATH}")

    # quick preview
    ip_preview = df[df["ioc_type"].str.lower().eq("ip")][
        ["ioc_value","country_iso","country_name","latitude","longitude"]
    ].head(10)
    print("\nSample enriched IPs:\n", ip_preview.to_string(index=False))

if __name__ == "__main__":
    main()
