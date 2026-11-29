"""Download the OPSD 60-minute time series (version 2020-10-06) and verify its SHA-256.

Usage (from repo root, venv active):  python src/ingestion/download_opsd.py
Raw data goes to data/raw/opsd/ (git-ignored).
"""
import hashlib
import json
import urllib.request
from pathlib import Path

VERSION = "2020-10-06"
BASE = f"https://data.open-power-system-data.org/time_series/{VERSION}"
OUT = Path("data/raw/opsd")
CSV = "time_series_60min_singleindex.csv"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "datapackage.json"
    urllib.request.urlretrieve(f"{BASE}/datapackage.json", meta)
    dp = json.loads(meta.read_text(encoding="utf-8"))
    res = next(r for r in dp["resources"] if r["path"] == CSV)
    target = OUT / CSV
    if not target.exists():
        urllib.request.urlretrieve(f"{BASE}/{CSV}", target)
    actual = sha256(target)
    ok = actual.lower() == res["hash"].lower()
    print(f"sha256 {'OK' if ok else 'MISMATCH'}: {actual}")
    if not ok:
        raise SystemExit("Checksum mismatch - do not use this file.")


if __name__ == "__main__":
    main()
