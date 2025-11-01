from pathlib import Path
import geoip2.database

# path to your mmdb
MMDB_PATH = Path("data/reference/geoip/GeoLite2-City.mmdb")

_reader = None

def _get_reader():
    global _reader
    if _reader is None:
        if not MMDB_PATH.exists():
            raise FileNotFoundError(f"GeoLite2 DB not found at {MMDB_PATH}")
        _reader = geoip2.database.Reader(str(MMDB_PATH))
    return _reader

def lookup_country(ip: str) -> dict:
    """
    Return a dict with country info for an IP.
    Safe to call in a loop; keeps a single reader open.
    """
    try:
        r = _get_reader().city(ip)
        return {
            "country_iso": r.country.iso_code,
            "country_name": r.country.name,
            "latitude": r.location.latitude,
            "longitude": r.location.longitude,
        }
    except Exception:
        # invalid/private IP, or not found
        return {"country_iso": None, "country_name": None, "latitude": None, "longitude": None}
