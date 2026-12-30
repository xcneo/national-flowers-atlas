#!/usr/bin/env python3
"""Check that every resolvable scientific name matches one WCVP taxon."""

from __future__ import annotations

import re
import sys

from common import RAW, UNRESOLVABLE_RANKS, Checklist, read_csv

GENUS = re.compile(r"^[A-Z][a-z]+$")
SPECIES = re.compile(r"^[A-Z][a-z]+ (× )?[a-z-]+( (subsp|var|f)\. [a-z-]+)?$")


def check(designations, checklist):
    errors, renamed = [], set()
    for d in designations:
        key, name, rank = d["record_id"], d["scientific_name"], d["taxon_rank"]
        todo = [] if rank in UNRESOLVABLE_RANKS else [(name, d["name_authority_hint"], rank)]
        if d["alternative_taxon"]:
            alt = d["alternative_taxon"]
            todo.append((alt, "", "genus" if GENUS.match(alt) else "species"))
        if rank in UNRESOLVABLE_RANKS and not d["taxonomic_interpretation"]:
            errors.append(f"{key}: explain why {name} is not resolved")
        for n, hint, expected in todo:
            if not (GENUS if expected == "genus" else SPECIES).match(n):
                errors.append(f"{key}: {n!r} is not a well-formed {expected} name")
                continue
            try:
                matched, accepted = checklist.match(n, hint)
            except ValueError as exc:
                errors.append(f"{key}: {exc}")
                continue
            if (accepted["taxon_rank"] == "Genus") != (expected == "genus"):
                errors.append(f"{key}: {n} resolves to rank {accepted['taxon_rank']}")
            if accepted["taxon_status"] not in ("Accepted", "Artificial Hybrid"):
                errors.append(f"{key}: {n} resolves to a name with status {accepted['taxon_status']}")
            if matched is not accepted:
                renamed.add(f"{n} -> {accepted['taxon_name']}")
    return errors, sorted(renamed)


def main():
    designations = read_csv(RAW / "designations.csv")
    errors, renamed = check(designations, Checklist())
    for line in renamed:
        print("resolved", line)
    for e in errors:
        print("ERROR", e)
    print(f"{len(errors)} errors." if errors else f"All names in {len(designations)} records are valid; {len(renamed)} resolve to another accepted name.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
