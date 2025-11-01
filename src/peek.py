import pandas as pd

df = pd.read_parquet("data/processed/cti_events.parquet")
print("Rows:", len(df))
print("Columns:", list(df.columns))
print(df.head(5)[["event_time","ioc_value","severity","score"]])
print("\nSeverity counts:\n", df["severity"].value_counts(dropna=False))
