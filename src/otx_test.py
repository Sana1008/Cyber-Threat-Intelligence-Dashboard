import os
import requests
from dotenv import load_dotenv

# --- Load the .env file ---
load_dotenv()

# --- Read the OTX key from environment ---
OTX_API_KEY = os.getenv("OTX_API_KEY")

if not OTX_API_KEY:
    raise ValueError("OTX_API_KEY not found. Make sure it's in your .env file.")

# --- Example: Get recent pulses (collections of indicators) ---
url = "https://otx.alienvault.com/api/v1/pulses/subscribed"
headers = {"X-OTX-API-KEY": OTX_API_KEY}

print("Fetching data from OTX...")
response = requests.get(url, headers=headers, timeout=30)

if response.status_code == 200:
    data = response.json()
    print(f"✅ Connected successfully! Found {len(data.get('results', []))} pulses.")
    # print a few indicator samples if available
    for pulse in data.get("results", [])[:3]:
        print("Pulse:", pulse.get("name"))
        indicators = pulse.get("indicators", [])
        for i in indicators[:3]:
            print(" -", i.get("indicator_type"), ":", i.get("indicator"))
else:
    print("❌ Error:", response.status_code, response.text)
