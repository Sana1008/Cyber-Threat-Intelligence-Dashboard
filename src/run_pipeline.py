import subprocess
import sys

def run(step, cmd):
    print(f"\n=== {step} ===")
    try:
        subprocess.check_call([sys.executable, *cmd])
    except subprocess.CalledProcessError as e:
        print(f"❌ {step} failed: {e}")
        sys.exit(1)

def main():
    run("Fetch NVD (last 7 days)", ["src/fetch_nvd.py"])
    run("Fetch OTX indicators", ["src/fetch_otx.py"])
    run("Enrich IPs with GeoLite2", ["src/enrich_ips.py"])
    run("Score severity & produce final", ["src/score_severity.py"])
    print("\n✅ Pipeline complete. Final file: data/processed/cti_events_final.parquet")

if __name__ == "__main__":
    main()
