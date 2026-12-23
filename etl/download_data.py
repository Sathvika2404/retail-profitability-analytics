"""Download and verify the SQLBI Contoso V2 (100K orders) CSV release.

Source : https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data
License: MIT (c) 2024 SQLBI — see DATA_LICENSE.md

The archive is verified against a pinned SHA-256 before extraction, so every
run of the pipeline starts from byte-identical source data.

Usage:  python etl/download_data.py
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

import py7zr

URL = "https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/download/ready-to-use-data/csv-100k.7z"
SHA256 = "f05a4a9010e6bb0f52845e7850cc114b5cd8df24dec623b475f74c702057944b"
EXPECTED_FILES = {"currencyexchange.csv", "customer.csv", "date.csv", "orderrows.csv",
                  "orders.csv", "product.csv", "sales.csv", "store.csv"}

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    if EXPECTED_FILES <= {p.name for p in RAW.glob("*.csv")}:
        print(f"Raw data already present in {RAW}")
        return 0
    archive = RAW / "csv-100k.7z"
    if not archive.exists():
        print(f"Downloading {URL}")
        urllib.request.urlretrieve(URL, archive)
    digest = sha256(archive)
    if digest != SHA256:
        archive.unlink()
        print(f"Checksum mismatch: expected {SHA256}, got {digest}. Archive deleted.", file=sys.stderr)
        return 1
    with py7zr.SevenZipFile(archive) as z:
        names = set(z.getnames())
        unexpected = names - EXPECTED_FILES
        if unexpected:
            print(f"Unexpected files in archive: {sorted(unexpected)}", file=sys.stderr)
            return 1
        z.extractall(path=RAW)
    archive.unlink()
    print(f"Verified and extracted {len(names)} files to {RAW}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
