"""Shared paths, file helpers and WCVP name matching."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
DOCS = ROOT / "docs"

# Ranks that WCVP does not cover, so no checklist match is expected.
UNRESOLVABLE_RANKS = {"grex", "cultivar_group", "tribe"}
SEP = "; "


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def read_wcvp(name):
    with open(RAW / "wcvp" / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="|", quoting=csv.QUOTE_NONE))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def name_key(name):
    """Compare names without regard to case, spacing or the hybrid sign."""
    return " ".join(name.replace("×", " ").lower().split())


def split(value):
    return [part.strip() for part in value.split(";") if part.strip()]


STATUS_ORDER = ["Accepted", "Artificial Hybrid", "Synonym", "Illegitimate", "Invalid", "Orthographic", "Misapplied"]


class Checklist:
    def __init__(self, names=None, distribution=None):
        names = read_wcvp("wcvp_names.csv") if names is None else names
        distribution = read_wcvp("wcvp_distribution.csv") if distribution is None else distribution
        self.by_id = {row["plant_name_id"]: row for row in names}
        self.by_key = defaultdict(list)
        self.synonyms = defaultdict(list)
        self.members = defaultdict(list)
        for row in names:
            self.by_key[name_key(row["taxon_name"])].append(row)
            accepted = row["accepted_plant_name_id"]
            if accepted and accepted != row["plant_name_id"]:
                self.synonyms[accepted].append(row)
            if row["taxon_rank"] == "Species" and row["taxon_status"] == "Accepted" and "×" not in row["taxon_name"]:
                self.members[row["genus"]].append(row["plant_name_id"])
        self.distribution = defaultdict(list)
        for row in distribution:
            self.distribution[row["plant_name_id"]].append(row)

    def match(self, name, authority=""):
        """Return (matched row, accepted row) or raise ValueError."""
        candidates = self.by_key.get(name_key(name), [])
        if authority:
            candidates = [row for row in candidates if row["taxon_authors"] == authority]
        candidates = [row for row in candidates if row["accepted_plant_name_id"] in self.by_id]
        if not candidates:
            raise ValueError(f"No WCVP match for {name!r}")
        rank = lambda row: STATUS_ORDER.index(row["taxon_status"]) if row["taxon_status"] in STATUS_ORDER else 99
        best = min(rank(row) for row in candidates)
        top = sorted((row for row in candidates if rank(row) == best), key=lambda row: int(row["plant_name_id"]))
        if len({row["accepted_plant_name_id"] for row in top}) > 1:
            options = ", ".join(f"{row['taxon_authors']} -> {self.by_id[row['accepted_plant_name_id']]['taxon_name']}" for row in top)
            raise ValueError(f"Ambiguous WCVP match for {name!r}: {options}. Set name_authority_hint.")
        return top[0], self.by_id[top[0]["accepted_plant_name_id"]]
