#!/usr/bin/env python3
"""Rebuild every generated file from data/raw/. Works offline.

Usage:
    python3 scripts/build_atlas.py          # write outputs
    python3 scripts/build_atlas.py --check  # fail if outputs are out of date
"""

from __future__ import annotations

import csv
import io
import json
import sys
from collections import Counter, defaultdict

from common import RAW, ROOT, SEP, UNRESOLVABLE_RANKS, Checklist, read_csv, read_json, split
from docs_builder import build_docs
from geometry import lighten
from schema import COUNTRY_FIELDS, COUNTED_STATUS, DESIGNATION_FIELDS, EVIDENCE_FIELDS, TABLES, TAXA_FIELDS, VOCAB

NATIVE = {"native", "endemic"}
FOREIGN = {"introduced", "not_native", "cultivated"}
BASIS_ORDER = ["statutory", "executive_instrument", "administrative", "unspecified"]
STATUS_ORDER = ["designated", "recognised", "reported"]
RULE_TEXT = {
    "species_endemic": "Endemic under the species-level rule",
    "species_native": "Native under the species-level rule",
    "genus_native": "Native under the genus-level rule",
    "introduced_only": "Introduced",
    "absent": "Not native",
    "no_wild_range": "Cultivated",
    "horticultural": "Cultivated",
    "doubtful_only": "Unresolved",
    "no_range_data": "Unresolved",
    "rank_too_broad": "Unresolved",
}


class Crosswalk:
    def __init__(self, rows):
        self.names, self.members, self.parts = {}, defaultdict(set), defaultdict(set)
        self.regions = defaultdict(dict)
        for row in rows:
            code, country = row["region_code"], row["country_code"]
            self.names[code] = row["region_name"]
            self.parts[code].add(country)
            self.regions[country][code] = row["relation"]
            if row["relation"] != "excluded":
                self.members[code].add(country)

    def of(self, country):
        return {code for code, rel in self.regions[country].items() if rel != "excluded"}

    def label(self, codes):
        return sorted(self.names[code] for code in codes)


ARTICLED = {"Bahamas", "Central African Republic", "Comoros", "Czech Republic", "Democratic Republic of the Congo",
            "Dominican Republic", "Gambia", "Maldives", "Marshall Islands", "Netherlands", "Philippines",
            "Republic of the Congo", "Solomon Islands", "United Arab Emirates", "United Kingdom", "United States"}


def full_name(row):
    return f"{row['taxon_name']} {row['taxon_authors']}".strip()


def powo(row):
    return f"https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:{row['powo_id']}" if row["powo_id"] else ""


def ranges(checklist, taxon_id):
    """Split WCVP rows into native, introduced and doubtful region codes."""
    native, introduced, doubtful = set(), set(), set()
    for row in checklist.distribution.get(taxon_id, []):
        code = row["area_code_l3"]
        if not code:
            continue
        if row["location_doubtful"] == "1":
            doubtful.add(code)
        elif row["introduced"] == "1":
            introduced.add(code)
        else:
            native.add(code)
    return native, introduced, doubtful


def listing(names, limit=4):
    names = list(names)
    if not names:
        return ""
    if len(names) > limit:
        return f"{', '.join(names[:limit])} and {len(names) - limit} more"
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def assess(checklist, crosswalk, taxon, country, country_name):
    """Apply the nativity rules to one accepted taxon in one country."""
    name = taxon["taxon_name"]
    plain = country_name
    if country_name in ARTICLED:
        country_name = "the " + country_name
    is_genus = taxon["taxon_rank"] == "Genus"
    native, introduced, doubtful = ranges(checklist, taxon["plant_name_id"])
    here = crosswalk.of(country)
    out = {"native_regions": crosswalk.label(native), "shared_region_only": False,
           "genus_species_native": None, "genus_species_introduced": None}

    if is_genus:
        n_native = n_intro = 0
        for member in checklist.members.get(taxon["genus"], []):
            m_native, m_intro, _ = ranges(checklist, member)
            if m_native & here:
                n_native += 1
            elif m_intro & here:
                n_intro += 1
        out.update(genus_species_native=n_native, genus_species_introduced=n_intro)

    if native & here:
        evidence, hits = "native", native & here
    elif introduced & here:
        evidence, hits = "introduced", introduced & here
    elif doubtful & here:
        evidence, hits = "doubtful", doubtful & here
    else:
        evidence, hits = "absent", set()
    out.update(evidence_here=evidence, regions_here=crosswalk.label(hits))
    where = listing(out["regions_here"])
    paren = f" ({where})" if where and where != plain else ""
    elsewhere = f"Native range: {taxon['geographic_area'] or listing(out['native_regions'])}."

    if not native:
        if taxon["taxon_status"] == "Artificial Hybrid" or "cultigen" in taxon["geographic_area"]:
            status, rule = "cultivated", "no_wild_range"
            text = f"WCVP gives {name} no wild native range, so it is treated as a plant of cultivation."
        else:
            status, rule = "unresolved", "no_range_data"
            text = f"WCVP gives no native range for {name}."
    elif evidence == "native":
        shared = all(crosswalk.regions[country][code] == "shared" for code in hits)
        out["shared_region_only"] = shared
        if is_genus:
            status, rule = "native", "genus_native"
            count = out["genus_species_native"]
            text = f"At least one species in the genus {name} is native to {country_name}"
            text += (f" ({count} in total; {where})." if paren else f" ({count} in total).") if count > 1 else f"{paren}."
        elif all(crosswalk.parts[code] == {country} for code in native):
            status, rule = "endemic", "species_endemic"
            text = f"The whole native range of {name} ({where}) lies inside {country_name}."
        else:
            status, rule = "native", "species_native"
            text = f"{name} is native to {country_name}{paren}."
        if shared:
            text += f" {'This region is' if len(hits) == 1 else 'These regions are'} shared with other territories, so presence inside {country_name} itself is assumed."
    elif evidence == "introduced":
        status, rule = "introduced", "introduced_only"
        text = f"{name} occurs in {country_name}{paren} only as an introduced plant. {elsewhere}"
    elif evidence == "doubtful":
        status, rule = "unresolved", "doubtful_only"
        text = f"WCVP flags the presence of {name} in {where} as doubtful."
    else:
        status, rule = "not_native", "absent"
        text = f"WCVP has no record of {name} in {country_name}, so it is treated as not native. {elsewhere}"
    text = text.replace("..", ".")
    out.update(nativity_status=status, nativity_rule=rule, biogeographical_interpretation=text)
    return out


def assess_unlisted(row):
    out = {"native_regions": [], "regions_here": [], "evidence_here": "not_in_wcvp", "shared_region_only": False,
           "genus_species_native": None, "genus_species_introduced": None}
    if row["taxon_rank"] == "tribe":
        out.update(nativity_status="unresolved", nativity_rule="rank_too_broad",
                   biogeographical_interpretation=f"{row['scientific_name']} is too broad to assign a single native range.")
    else:
        out.update(nativity_status="cultivated", nativity_rule="horticultural",
                   biogeographical_interpretation=f"{row['scientific_name']} is a plant of cultivation with no wild native range.")
    return out


def interpretation(row, matched, accepted):
    text = row["taxonomic_interpretation"]
    if accepted is None:
        return text
    if not text:
        target = f"the genus {accepted['taxon_name']}" if accepted["taxon_rank"] == "Genus" else row["scientific_name"]
        text = f"The designation refers to {target}."
    if matched["plant_name_id"] != accepted["plant_name_id"]:
        text += f" WCVP lists {full_name(matched)} as {matched['taxon_status'].lower()} and places it under {full_name(accepted)}."
    return text


def combine(statuses):
    """Combine record-level nativity into one country-level class."""
    statuses = list(statuses)
    if not statuses:
        return "not_applicable"
    scored = {s for s in statuses if s != "unresolved"}
    if not scored:
        return "unresolved"
    if scored & NATIVE and scored & FOREIGN:
        return "mixed"
    if scored == {"endemic"}:
        return "endemic"
    if scored <= NATIVE:
        return "native"
    return "cultivated" if scored == {"cultivated"} else "not_native"


def mixed_basis(records):
    if combine(r["nativity_status"] for r in records) != "mixed":
        return ""
    groups = defaultdict(list)
    for r in records:
        groups[r["designation_id"]].append(r["nativity_status"])
    combined = {combine(v) for v in groups.values()}
    within = "mixed" in combined
    between = bool(combined & NATIVE) and bool(combined & FOREIGN)
    return "both" if within and between else "within_designation" if within else "between_designations"


# ---------------------------------------------------------------- build

def load():
    return {
        "release": read_json(RAW / "release.json"),
        "countries": read_csv(RAW / "countries.csv"),
        "designations": read_csv(RAW / "designations.csv"),
        "sources": read_csv(RAW / "sources.csv"),
        "crosswalk": read_csv(RAW / "region_crosswalk.csv"),
        "checklist": Checklist(),
    }


def compute(raw):
    checklist, crosswalk = raw["checklist"], Crosswalk(raw["crosswalk"])
    sources = {s["source_id"]: s for s in raw["sources"]}
    names = {c["country_code"]: c["country"] for c in raw["countries"]}
    records, taxa, evidence = [], {}, []

    for row in raw["designations"]:
        country = row["country_code"]
        source = sources[row["source_id"]]
        matched = accepted = None
        rec = {f[0]: row.get(f[0], "") for f in DESIGNATION_FIELDS}
        rec.update(country=names[country], source_title=source["title"], evidence_type=source["evidence_type"],
                   supporting_source_ids=split(row["supporting_source_ids"]))
        if row["taxon_rank"] in UNRESOLVABLE_RANKS:
            rec.update(assess_unlisted(row))
        else:
            matched, accepted = checklist.match(row["scientific_name"], row["name_authority_hint"])
            tid = accepted["plant_name_id"]
            taxa[tid] = accepted
            rec.update(matched_name=full_name(matched), matched_status=matched["taxon_status"],
                       accepted_taxon=accepted["taxon_name"], taxonomic_authority=accepted["taxon_authors"],
                       wcvp_id=tid, family=accepted["family"], powo_url=powo(accepted),
                       wcvp_range=accepted["geographic_area"])
            rec.update(assess(checklist, crosswalk, accepted, country, names[country]))
            dist = defaultdict(list)
            for d in checklist.distribution.get(tid, []):
                dist[d["area_code_l3"]].append(d)
            for code, relation in sorted(crosswalk.regions[country].items()):
                for d in dist.get(code) or [{}]:
                    evidence.append({
                        "record_id": row["record_id"], "wcvp_id": tid, "plant_locality_id": d.get("plant_locality_id", ""),
                        "region_code": code, "region_name": crosswalk.names[code], "relation": relation,
                        "introduced": d.get("introduced", ""), "extinct": d.get("extinct", ""),
                        "location_doubtful": d.get("location_doubtful", ""),
                        "used": bool(d) and relation != "excluded" and d["location_doubtful"] == "0"
                        and (rec["evidence_here"] != "native" or d["introduced"] == "0"),
                    })
        rec["taxonomic_interpretation"] = interpretation(row, matched, accepted)
        if row["alternative_taxon"]:
            _, alt = checklist.match(row["alternative_taxon"])
            taxa[alt["plant_name_id"]] = alt
            rec["alternative_nativity"] = assess(checklist, crosswalk, alt, country, names[country])["nativity_status"]
        records.append(rec)

    countries = []
    for row in raw["countries"]:
        code = row["country_code"]
        counted = [r for r in records if r["country_code"] == code and r["official_status"] in COUNTED_STATUS]
        bases = {r["designation_basis"] for r in counted}
        present = {r["official_status"] for r in counted}
        c = {f[0]: row.get(f[0], "") for f in COUNTRY_FIELDS}
        c.update(
            official_status=next((status for status in STATUS_ORDER if status in present), row["recorded_status"]),
            evidence_type=sources[row["source_id"]]["evidence_type"],
            supporting_source_ids=split(row["supporting_source_ids"]),
            counted_designations=len({r["designation_id"] for r in counted}),
            counted_records=len(counted),
            has_designated_flower=any(r["designation_type"] == "flower" and r["official_status"] == "designated" for r in counted),
            strongest_basis=next((b for b in BASIS_ORDER if b in bases), ""),
            counted_emblems=[f"{r['plant_name']} ({r['accepted_taxon'] or r['scientific_name']})" for r in counted],
            country_nativity=combine(r["nativity_status"] for r in counted),
            mixed_basis=mixed_basis(counted),
            botanical_regions=sorted(crosswalk.of(code)),
        )
        countries.append(c)

    taxa_rows = []
    for tid, t in sorted(taxa.items(), key=lambda item: item[1]["taxon_name"]):
        syn = sorted({full_name(s) for s in checklist.synonyms.get(tid, [])})
        taxa_rows.append({"wcvp_id": tid, "accepted_taxon": t["taxon_name"], "taxonomic_authority": t["taxon_authors"],
                          "first_published": t["first_published"].strip("()"), "wcvp_rank": t["taxon_rank"],
                          "wcvp_status": t["taxon_status"], "family": t["family"], "hybrid_formula": t["hybrid_formula"],
                          "ipni_id": t["ipni_id"], "powo_url": powo(t), "synonym_count": len(syn), "synonyms": syn})

    counted = [r for r in records if r["official_status"] in COUNTED_STATUS]
    designated = [r for r in counted if r["official_status"] == "designated"]
    recognised = [r for r in counted if r["official_status"] == "recognised"]
    reported = [r for r in counted if r["official_status"] == "reported"]
    documents_read = designated + recognised
    tally = lambda rows, field, vocab: {k: sum(r[field] == k for r in rows) for k in VOCAB[vocab]}

    def unique_taxa(rows):
        seen, out = set(), []
        for row in rows:
            key = (row["country_code"], row["wcvp_id"] or row["scientific_name"])
            if key in seen:
                continue
            seen.add(key)
            out.append(row)
        return out

    def native_count(rows):
        return sum(r["nativity_status"] in NATIVE for r in rows)

    designated_unique = unique_taxa(designated)
    documents_unique = unique_taxa(documents_read)
    reported_unique = unique_taxa(reported)
    designated_species = [r for r in designated if r["taxon_rank"] == "species"]
    documents_species = [r for r in documents_read if r["taxon_rank"] == "species"]
    summary = {
        "countries": len(countries),
        "entity_type": tally(countries, "entity_type", "entity_type"),
        "official_status": tally(countries, "official_status", "official_status"),
        "country_nativity": tally(countries, "country_nativity", "country_nativity"),
        "mixed_basis": tally(countries, "mixed_basis", "mixed_basis"),
        "countries_with_designated_flower": sum(c["has_designated_flower"] for c in countries),
        "counted_designations": len({r["designation_id"] for r in counted}),
        "counted_records": len(counted),
        "other_records": len(records) - len(counted),
        "record_nativity": tally(counted, "nativity_status", "nativity_status"),
        "record_basis": tally(counted, "designation_basis", "designation_basis"),
        "record_type": tally(counted, "designation_type", "designation_type"),
        "record_status": {k: sum(r["official_status"] == k for r in counted) for k in COUNTED_STATUS},
        "genus_records": sum(r["taxon_rank"] == "genus" for r in counted),
        "shared_region_records": sum(r["shared_region_only"] for r in counted),
        "audit": {
            "designated_records": len(designated),
            "recognised_records": len(recognised),
            "reported_records": len(reported),
            "designated_countries": sum(c["official_status"] == "designated" for c in countries),
            "designated_countries_instrument": sum(
                c["official_status"] == "designated" and any(
                    r["country_code"] == c["country_code"] and r["evidence_type"] != "government_page" for r in designated)
                for c in countries),
            "designated_countries_page_only": sum(
                c["official_status"] == "designated" and all(
                    r["evidence_type"] == "government_page" for r in designated if r["country_code"] == c["country_code"])
                for c in countries),
            "recognised_countries": sum(c["official_status"] == "recognised" for c in countries),
            "reported_countries": sum(c["official_status"] == "reported" for c in countries),
            "designated_native_records": native_count(designated),
            "designated_unique_taxa": len(designated_unique),
            "designated_unique_native": native_count(designated_unique),
            "designated_species_records": len(designated_species),
            "designated_species_native": native_count(designated_species),
            "documents_read_records": len(documents_read),
            "documents_read_unique_taxa": len(documents_unique),
            "documents_read_unique_native": native_count(documents_unique),
            "documents_read_species_records": len(documents_species),
            "documents_read_species_native": native_count(documents_species),
            "reported_unique_taxa": len(reported_unique),
            "reported_unique_native": native_count(reported_unique),
            "repeated_country_taxon_records": len(counted) - len(unique_taxa(counted)),
        },
    }
    return {"release": raw["release"], "summary": summary,
            "countries": countries, "designations": records, "taxa": taxa_rows, "evidence": evidence,
            "sources": raw["sources"], "crosswalk": raw["crosswalk"]}


def cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return SEP.join(value) if isinstance(value, list) else value


def to_csv(rows, fields):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(fields)
    writer.writerows([cell(row[f]) for f in fields] for row in rows)
    return buffer.getvalue()


def to_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def render(result):
    keys = dict(zip(TABLES, ["countries", "designations", "taxa", "evidence"]))
    files = {path: to_csv(result[keys[path]], [f[0] for f in fields]) for path, (_, fields) in TABLES.items()}
    files["data/processed/data_dictionary.csv"] = to_csv(
        [{"table": path, "field": f, "layer": layer, "type": kind, "required": req, "definition": text}
         for path, (_, fields) in TABLES.items() for f, layer, kind, req, text in fields],
        ["table", "field", "layer", "type", "required", "definition"])
    files["data/processed/summary.json"] = to_json(result["summary"])
    files["data/processed/atlas.json"] = to_json({
        **{k: result[k] for k in ("release", "summary", "countries", "designations", "taxa", "sources")},
        "vocabularies": VOCAB, "rule_labels": RULE_TEXT})
    files.update(build_docs(result))
    return files


def main(argv):
    files = render(compute(load()))
    files["data/processed/countries.geojson"] = lighten(read_json(RAW / "geo" / "countries.geojson"))
    if "--check" in argv:
        stale = [p for p, text in files.items() if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != text]
        if stale:
            sys.exit("Out of date: " + ", ".join(stale))
        print(f"All {len(files)} generated files match a fresh build.")
        return
    for path, text in files.items():
        (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / path).write_text(text, encoding="utf-8")
    print(json.dumps(json.loads(files["data/processed/summary.json"]), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
