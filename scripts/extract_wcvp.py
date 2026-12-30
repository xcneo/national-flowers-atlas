#!/usr/bin/env python3
"""Copy the WCVP rows the atlas needs out of Kew's full download.

Rows are copied unchanged, in WCVP's own pipe-separated format. This step is
only needed to refresh the checklist or after adding a new scientific name.
The normal build reads the extract in data/raw/wcvp/.

Usage:
    curl -L -o wcvp.zip https://sftp.kew.org/pub/data-repositories/WCVP/wcvp.zip
    unzip wcvp.zip -d wcvp
    python3 scripts/extract_wcvp.py wcvp
"""

from __future__ import annotations

import sys
from pathlib import Path

from common import RAW, UNRESOLVABLE_RANKS, name_key, read_csv

OUT = RAW / "wcvp"


def rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        header = handle.readline()
        yield header.rstrip("\r\n").split("|"), header
        for line in handle:
            yield line.rstrip("\r\n").split("|"), line


def main(source: Path):
    wanted = set()
    for row in read_csv(RAW / "designations.csv"):
        if row["taxon_rank"] not in UNRESOLVABLE_RANKS:
            wanted.add(name_key(row["scientific_name"]))
        if row["alternative_taxon"]:
            wanted.add(name_key(row["alternative_taxon"]))

    names_path = source / "wcvp_names.csv"
    stream = rows(names_path)
    header, header_line = next(stream)
    col = {name: i for i, name in enumerate(header)}
    i_id, i_acc, i_name = col["plant_name_id"], col["accepted_plant_name_id"], col["taxon_name"]
    i_rank, i_status, i_genus = col["taxon_rank"], col["taxon_status"], col["genus"]

    # Pass 1: every name that matches a wanted name, and the taxon it points to.
    targets, genera = set(), set()
    for f, _ in stream:
        if name_key(f[i_name]) in wanted:
            targets.add(f[i_acc] or f[i_id])
            if f[i_rank] == "Genus" and f[i_status] == "Accepted":
                genera.add(f[i_genus])

    # Pass 2: those taxa, all their synonyms, and the species inside wanted genera.
    kept, scored = [], set(targets)
    stream = rows(names_path)
    next(stream)
    for f, line in stream:
        member = f[i_genus] in genera and f[i_rank] == "Species" and f[i_status] == "Accepted"
        if member:
            scored.add(f[i_id])
        if member or f[i_id] in targets or f[i_acc] in targets:
            kept.append(line)

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "wcvp_names.csv", "w", encoding="utf-8", newline="") as handle:
        handle.write(header_line)
        handle.writelines(kept)

    stream = rows(source / "wcvp_distribution.csv")
    header, header_line = next(stream)
    i_id = header.index("plant_name_id")
    count = 0
    with open(OUT / "wcvp_distribution.csv", "w", encoding="utf-8", newline="") as handle:
        handle.write(header_line)
        for f, line in stream:
            if f[i_id] in scored:
                handle.write(line)
                count += 1
    print(f"Kept {len(kept)} name rows and {count} distribution rows.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
