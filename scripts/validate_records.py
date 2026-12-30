#!/usr/bin/env python3
"""Check the inputs and outputs of the atlas. Exits non-zero on any error."""

from __future__ import annotations

import re
import sys
from collections import Counter
from urllib.parse import urlparse

from build_atlas import compute, load, render
from common import RAW, ROOT, read_csv, read_json, split
from geometry import feature_code
from schema import OFFICIAL_EVIDENCE, RECORD_STATUS, TABLES, VOCAB

CODE = re.compile(r"^[A-Z]{3}$")
DATE = re.compile(r"^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")


def valid_url(url):
    parts = urlparse(url)
    return parts.scheme in ("http", "https") and "." in parts.netloc and not re.search(r"\s", url)


def duplicates(values):
    return sorted(str(v) for v, n in Counter(values).items() if n > 1)


def check_inputs(raw):
    errors = []
    err = errors.append
    sources = {s["source_id"]: s for s in raw["sources"]}
    codes = [c["country_code"] for c in raw["countries"]]

    for label, values in [("country_code", codes), ("source_id", [s["source_id"] for s in raw["sources"]]),
                          ("record_id", [d["record_id"] for d in raw["designations"]])]:
        errors += [f"Duplicate {label}: {v}" for v in duplicates(values)]
    errors += [f"Duplicate designation: {v}" for v in duplicates(
        (d["country_code"], d["designation_type"], d["scientific_name"].lower()) for d in raw["designations"])]
    errors += [f"Duplicate crosswalk row: {v}" for v in duplicates((x["region_code"], x["country_code"]) for x in raw["crosswalk"])]

    for s in raw["sources"]:
        if not valid_url(s["url"]):
            err(f"{s['source_id']}: invalid URL {s['url']!r}")
        if s["evidence_type"] not in VOCAB["evidence_type"]:
            err(f"{s['source_id']}: unknown evidence_type {s['evidence_type']!r}")

    members = sum(c["entity_type"] == "un_member" for c in raw["countries"])
    if members != 193:
        err(f"Expected 193 UN members, found {members}")
    mapped = {x["country_code"] for x in raw["crosswalk"] if x["relation"] != "excluded"}

    def check_refs(row, key):
        for field in ("source_id", "identification_source_id"):
            if row.get(field) and row[field] not in sources:
                err(f"{key}: unknown source {row[field]}")
        errors.extend(f"{key}: unknown source {s}" for s in split(row["supporting_source_ids"]) if s not in sources)
        if row["source_id"] not in sources:
            err(f"{key}: missing primary source")
        if not valid_url(row["source_url"]):
            err(f"{key}: invalid URL {row['source_url']!r}")

    official = {d["country_code"] for d in raw["designations"] if d["official_status"] == "official"}
    for c in raw["countries"]:
        code, status = c["country_code"], c["recorded_status"]
        check_refs(c, code)
        if not CODE.match(code):
            err(f"Bad country code {code!r}")
        if code not in mapped:
            err(f"{code}: no botanical region")
        if status not in VOCAB["official_status"]:
            err(f"{code}: needs exactly one valid status, found {status!r}")
        if (status == "official") != (code in official):
            err(f"{code}: status {status!r} disagrees with its designation records")
        if status not in ("official", "none") and not (c["uncertainty_reason"] and c["status_explanation"]):
            err(f"{code}: {status} status needs an explanation")
        if status in ("public_vote", "widely_cited") and not any(
                d["country_code"] == code and d["official_status"] == status for d in raw["designations"]):
            err(f"{code}: no {status} record")

    groups = {}
    for d in raw["designations"]:
        key = d["record_id"]
        check_refs(d, key)
        if d["country_code"] not in codes:
            err(f"{key}: unknown country code {d['country_code']!r}")
        if not d["designation_id"].startswith(d["country_code"] + "-") or not key.startswith(d["designation_id"] + "-"):
            err(f"{key}: identifiers are inconsistent")
        signature = (d["designation_type"], d["official_status"], d["source_id"])
        if groups.setdefault(d["designation_id"], signature) != signature:
            err(f"{key}: records in one designation disagree")
        for field in ("designation_type", "designation_basis", "taxon_rank", "identification_basis"):
            if d[field] not in VOCAB[field]:
                err(f"{key}: invalid {field} {d[field]!r}")
        if d["official_status"] not in RECORD_STATUS:
            err(f"{key}: invalid official_status {d['official_status']!r}")
        if d["official_status"] == "official":
            if sources.get(d["source_id"], {}).get("evidence_type") not in OFFICIAL_EVIDENCE:
                err(f"{key}: official status rests on insufficient evidence")
            if d["designation_basis"] == "unofficial":
                err(f"{key}: official record has an unofficial basis")
            if (d["designation_basis"] == "unspecified") != (d["source_id"] == "lim2013"):
                err(f"{key}: unspecified basis must match a Lim et al. (2013) source")
        if d["official_status"] in ("public_vote", "widely_cited") and d["designation_basis"] != "unofficial":
            err(f"{key}: unofficial record has an official basis")
        if d["adopted_date"] and not DATE.match(d["adopted_date"]):
            err(f"{key}: bad date {d['adopted_date']!r}")

    regions = {}
    for x in raw["crosswalk"]:
        if not CODE.match(x["country_code"]) or not CODE.match(x["region_code"]):
            err(f"Bad crosswalk code in {x['region_code']}/{x['country_code']}")
        if x["relation"] not in VOCAB["relation"]:
            err(f"{x['region_code']}: invalid relation")
        if x["relation"] != "excluded":
            regions.setdefault(x["region_code"], []).append(x["relation"])
    for code, rels in regions.items():
        if set(rels) != {"within" if len(rels) == 1 else "shared"}:
            err(f"{code}: relation does not match the number of territories")
    used = {d["area_code_l3"] for rows in raw["checklist"].distribution.values() for d in rows} - {""}
    errors += [f"WCVP region {c} is missing from the crosswalk" for c in sorted(used - {x["region_code"] for x in raw["crosswalk"]})]
    return errors


def check_table(path, fields, rows):
    errors = []
    if rows and list(rows[0]) != [f[0] for f in fields]:
        return [f"{path}: columns differ from the data dictionary"]
    for i, row in enumerate(rows, 2):
        for field, _, kind, required, _ in fields:
            value = row[field]
            if not value:
                if required:
                    errors.append(f"{path}:{i}: {field} is empty")
                continue
            ok = (value in VOCAB[kind] if kind in VOCAB else
                  valid_url(value) if kind == "url" else
                  value in ("true", "false") if kind == "bool" else
                  value.isdigit() if kind == "int" else
                  bool(CODE.match(value)) if kind == "code" else True)
            if not ok:
                errors.append(f"{path}:{i}: invalid {field} {value!r}")
    return errors


def check_counts(countries, summary, records):
    """Recount independently from the published CSV files."""
    errors = []
    if len(countries) != summary["countries"]:
        errors.append("Country total does not match summary.json")
    for field in ("official_status", "country_nativity", "entity_type"):
        counted = Counter(c[field] for c in countries)
        if dict(counted) != {k: v for k, v in summary[field].items() if v}:
            errors.append(f"{field} counts do not match summary.json")
    official = [r for r in records if r["official_status"] == "official"]
    for key, field in (("record_nativity", "nativity_status"), ("record_basis", "designation_basis"), ("record_type", "designation_type")):
        if dict(Counter(r[field] for r in official)) != {k: v for k, v in summary[key].items() if v}:
            errors.append(f"{key} counts do not match summary.json")
    totals = {
        "official_records": len(official),
        "other_records": len(records) - len(official),
        "official_designations": len({r["designation_id"] for r in official}),
        "countries_with_official_flower": len({r["country_code"] for r in official if r["designation_type"] == "flower"}),
        "countries_reported_by_lim_only": len({r["country_code"] for r in official} - {r["country_code"] for r in official if r["designation_basis"] != "unspecified"}),
        "genus_records": sum(r["taxon_rank"] == "genus" for r in official),
        "shared_region_records": sum(r["shared_region_only"] == "true" for r in official),
    }
    errors += [f"{k} does not match summary.json" for k, v in totals.items() if summary[k] != v]
    return errors


def main():
    raw = load()
    errors = check_inputs(raw)
    if not errors:
        for path, (_, fields) in TABLES.items():
            errors += check_table(path, fields, read_csv(ROOT / path))
        errors += check_counts(read_csv(ROOT / "data/country_records.csv"), read_json(ROOT / "data/processed/summary.json"),
                               read_csv(ROOT / "data/processed/designations.csv"))
        outlines = {feature_code(f["properties"]) for f in read_json(RAW / "geo/countries.geojson")["features"]}
        errors += [f"{c['country_code']}: no map outline" for c in raw["countries"] if c["country_code"] not in outlines]
        errors += [f"{p} differs from a fresh build" for p, text in render(compute(raw)).items()
                   if (ROOT / p).read_text(encoding="utf-8") != text]
    for e in errors:
        print("ERROR", e)
    print(f"{len(errors)} errors." if errors else "All record checks passed.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
