"""Acquire the fixed 24-month Petrinex window and audit the actual CSV payloads."""
import argparse
import csv
import hashlib
import io
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "evidence"
HEADER = (OUT / "schema.csv").read_text().strip().split(",")
MONTHS = [f"{i//12}-{i%12+1:02}" for i in range(2024*12+10, 2026*12+10)]
BASE = "https://www.petrinex.gov.ab.ca/publicdata/API/Files/AB/Vol/{}/CSV"


def unpack(path, month):
    with ZipFile(path) as outer:
        nested, = outer.namelist()
        if nested.lower() != f"vol_{month}-ab.csv.zip":
            raise ValueError(f"Unexpected download for {month}: {nested}")
        with ZipFile(io.BytesIO(outer.read(nested))) as inner:
            name, = inner.namelist()
            if name.lower() != nested[:-4].lower():
                raise ValueError(name)
            return inner.read(name)  # zipfile verifies CRC on both reads


def inspect(data, month):
    rows = csv.reader(io.TextIOWrapper(io.BytesIO(data), encoding="cp1252", newline=""), strict=True)
    if next(rows) != HEADER:
        raise ValueError(f"Schema changed in {month}")
    counts = Counter()
    operators, wells, arc_wells = set(), set(), set()
    for n, row in enumerate(rows, 1):
        if not row:
            counts["blank"] += 1
            continue
        if len(row) != len(HEADER) or row[0] != month:
            raise ValueError(f"Unexpected row structure or month at {month} record {n}")
        if row[17] != "PROD" or row[18] not in ("GAS", "OIL"):
            continue
        counts[row[18]] += 1
        if row[21] != "WI" or not row[19].startswith("ABWI"):
            counts["other"] += 1
            continue
        wells.add(row[19])
        if row[1].strip():
            operators.add(row[1])
        if row[1] == "0G30":
            arc_wells.add(row[19])
            counts["arc"] += 1
        if row[25] == "***":
            counts["hours_masked"] += 1
    if not wells:
        raise ValueError(f"No well-linked production in {month}")
    return dict(month=month, csv_bytes=len(data), sha256_csv=hashlib.sha256(data).hexdigest(),
                raw_rows=n-counts["blank"], blank_lines=counts["blank"], oil_prod_rows=counts["OIL"], gas_prod_rows=counts["GAS"],
                outside_abwi_rows=counts["other"], well_ids=len(wells), operator_ids=len(operators),
                arc_well_ids=len(arc_wells), arc_rows=counts["arc"],
                masked_hours_rows=counts["hours_masked"], url=BASE.format(month))


def acquire(month, offline=False):
    path = RAW / (month + ".zip")
    if not path.exists() and not offline:
        temp = path.with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "240",
                        BASE.format(month), "-o", str(temp)], check=True)
        result = inspect(unpack(temp, month), month)
        temp.replace(path)
    else:
        result = inspect(unpack(path, month), month)
    print(month, result["raw_rows"], flush=True)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--offline", action="store_true", help="Use cached files only")
    args = p.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda m: acquire(m, args.offline), MONTHS))
    temp = OUT / "manifest.part"
    with temp.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    temp.replace(OUT / "manifest.csv")
    for key in ("raw_rows", "oil_prod_rows", "gas_prod_rows", "outside_abwi_rows", "arc_rows"):
        print(key, sum(r[key] for r in results))


if __name__ == "__main__":
    main()
