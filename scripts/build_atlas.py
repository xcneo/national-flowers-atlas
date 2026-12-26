#!/usr/bin/env python3
"""Build atlas.json: designations plus Kew/WCVP nativity checks via GBIF."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from plants import PLANTS
from records import NONE_OR_POPULAR, RECORDS
from tdwg_iso import build_tdwg_index
from un_members import EXTRA_POLITIES, UN_MEMBERS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = DATA / "wcvp-cache.json"
WCVP = "f382f0ce-323a-4091-bb9f-add557f3a9a2"
UA = {"User-Agent": "national-flowers-atlas/1.0 (research; local build)"}

COMMON_NAMES = {
    "BOL": "Bolivia",
    "BRN": "Brunei",
    "COD": "Democratic Republic of the Congo",
    "COG": "Republic of the Congo",
    "CIV": "Côte d'Ivoire",
    "CZE": "Czechia",
    "GBR": "United Kingdom",
    "IRN": "Iran",
    "KOR": "South Korea",
    "LAO": "Laos",
    "FSM": "Micronesia",
    "MDA": "Moldova",
    "NLD": "Netherlands",
    "PRK": "North Korea",
    "RUS": "Russia",
    "SYR": "Syria",
    "TWN": "Taiwan",
    "TZA": "Tanzania",
    "USA": "United States",
    "VEN": "Venezuela",
    "VNM": "Vietnam",
    "PSE": "Palestine",
    "VAT": "Vatican City",
}


STATUS_LABEL = {
    "official": "Official national plant emblem",
    "national_plant": "Official national plant",
    "public_vote": "Public vote, not a statute",
    "conflicting": "Official sources disagree",
    "widely_cited": "Widely cited, not verified as official",
    "none": "No official national plant emblem found",
    "unconfirmed": "Designation not confirmed",
}

FLOWER_STATUS_LABEL = {
    "official": "Official national flower",
    "national_plant": "Official national plant",
    "public_vote": "Public vote, not a statute",
    "conflicting": "Official sources disagree",
    "widely_cited": "Widely cited, not verified as official",
    "none": "No official national flower found",
    "unconfirmed": "Flower designation not confirmed",
}

KIND_LABEL = {
    "flower": "National flower",
    "tree": "National tree",
    "plant": "National plant",
    "fruit": "National fruit",
    "crop": "National crop",
}


def get_json(url: str, retries: int = 4):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last = exc
            time.sleep(0.6 * (attempt + 1))
    raise RuntimeError(f"GET failed {url}: {last}")


def load_cache():
    if CACHE.exists():
        return json.loads(CACHE.read_text())
    return {}


def save_cache(cache):
    CACHE.write_text(json.dumps(cache))


def canonical(name: str) -> str:
    cleaned = name.replace("×", " ").replace(" x ", " ")
    parts = cleaned.split()
    if len(parts) == 1:
        return parts[0].lower()
    return " ".join(parts[:2]).lower()


def accepted_key(name: str, cache: dict):
    key = f"wcvp:{name}"
    if key in cache:
        return cache[key]
    query = urllib.parse.urlencode({"q": name, "datasetKey": WCVP, "limit": 100})
    data = get_json(f"https://api.gbif.org/v1/species/search?{query}")
    wanted = canonical(name)
    chosen = None
    synonym = None
    for item in data.get("results", []):
        sci = item.get("canonicalName") or item.get("scientificName") or ""
        if canonical(sci) != wanted:
            continue
        rank = item.get("rank")
        status = item.get("taxonomicStatus")
        if status == "ACCEPTED" and rank in {"SPECIES", "GENUS"}:
            chosen = item
            break
        if synonym is None and status == "SYNONYM" and rank == "SPECIES":
            synonym = item
    if chosen is None:
        chosen = synonym
    if chosen and chosen.get("taxonomicStatus") == "SYNONYM" and chosen.get("acceptedKey"):
        accepted = get_json(f"https://api.gbif.org/v1/species/{chosen['acceptedKey']}")
        result = {
            "usageKey": accepted.get("key"),
            "scientificName": accepted.get("scientificName"),
            "rank": accepted.get("rank"),
            "status": accepted.get("taxonomicStatus"),
            "declared": chosen.get("scientificName"),
            "synonym": True,
        }
    elif chosen:
        result = {
            "usageKey": chosen.get("key"),
            "scientificName": chosen.get("scientificName"),
            "rank": chosen.get("rank"),
            "status": chosen.get("taxonomicStatus"),
            "declared": chosen.get("scientificName"),
            "synonym": False,
        }
    else:
        result = {"usageKey": None, "scientificName": name, "rank": None, "status": None, "synonym": False}
    cache[key] = result
    time.sleep(0.12)
    return result


def distributions(taxon_key: int, cache: dict):
    key = f"dist:{taxon_key}"
    if key in cache:
        return cache[key]
    data = get_json(
        f"https://api.gbif.org/v1/species/{taxon_key}/distributions?limit=1000"
    )
    rows = []
    for item in data.get("results", []):
        source = item.get("source") or ""
        location = item.get("locationId") or ""
        if "World Checklist of Vascular Plants" not in source and not location.upper().startswith("TDWG:"):
            continue
        code = location.split(":")[-1].upper() if location.upper().startswith("TDWG:") else None
        if not code:
            continue
        rows.append(
            {
                "tdwg": code,
                "locality": item.get("locality"),
                "introduced": item.get("establishmentMeans") == "INTRODUCED",
            }
        )
    cache[key] = rows
    time.sleep(0.12)
    return rows


def genus_species(genus_key: int, cache: dict):
    key = f"children:{genus_key}"
    if key in cache:
        return cache[key]
    species = []
    offset = 0
    while True:
        data = get_json(
            f"https://api.gbif.org/v1/species/{genus_key}/children?limit=100&offset={offset}"
        )
        for item in data.get("results", []):
            if item.get("rank") == "SPECIES" and item.get("taxonomicStatus") == "ACCEPTED":
                species.append(item["key"])
        if data.get("endOfRecords", True):
            break
        offset += 100
        if offset > 400:
            break
    cache[key] = species
    time.sleep(0.12)
    return species


def iso_set(rows, tdwg_index, introduced=False):
    codes = set()
    localities = []
    for row in rows:
        if bool(row["introduced"]) != introduced:
            continue
        if not introduced and row["introduced"]:
            continue
        if row["tdwg"]:
            codes.update(tdwg_index.get(row["tdwg"], []))
        if row["locality"]:
            localities.append(row["locality"])
    return codes, localities


def assess_taxon(scientific: str, rank: str, iso3: str, tdwg_index, cache):
    if rank in {"hybrid", "cultivar group", "group"} or "×" in scientific or " x " in scientific.lower():
        return {
            "nativity": "cultivated",
            "detail": "A cultivated hybrid or horticultural class, not a wild native species.",
            "native_regions": [],
            "introduced_here": False,
            "checklist_name": scientific,
            "checklist_url": None,
        }

    match = accepted_key(scientific, cache)
    taxon_key = match.get("usageKey")
    if not taxon_key:
        return {
            "nativity": "unresolved",
            "detail": "No accepted Kew checklist match was found for this name.",
            "native_regions": [],
            "introduced_here": False,
            "checklist_name": scientific,
            "checklist_url": None,
        }

    checklist_url = f"https://www.gbif.org/species/{taxon_key}"
    accepted_name = match.get("scientificName") or scientific
    if "×" in accepted_name:
        return {
            "nativity": "cultivated",
            "detail": f"Kew's checklist treats this name as the hybrid {accepted_name}, not a wild native species.",
            "native_regions": [],
            "introduced_here": False,
            "checklist_name": accepted_name,
            "checklist_url": checklist_url,
        }
    if match.get("synonym"):
        synonym_note = f" Kew's checklist treats the declared name as a synonym of {accepted_name}."
    else:
        synonym_note = ""
    native_codes = set()
    introduced_codes = set()
    native_regions = []

    if rank == "genus" or match.get("rank") == "GENUS":
        children = genus_species(taxon_key, cache)
        # Cap genus scans so a large genus cannot stall the build.
        for child in children[:80]:
            rows = distributions(child, cache)
            codes, regions = iso_set(rows, tdwg_index, introduced=False)
            intro, _ = iso_set(rows, tdwg_index, introduced=True)
            native_codes.update(codes)
            introduced_codes.update(intro)
            if iso3 in codes:
                native_regions.extend(regions[:4])
                break
        if iso3 not in native_codes:
            for child in children[:80]:
                rows = distributions(child, cache)
                codes, regions = iso_set(rows, tdwg_index, introduced=False)
                native_codes.update(codes)
                native_regions.extend(regions[:2])
    else:
        rows = distributions(taxon_key, cache)
        native_codes, native_regions = iso_set(rows, tdwg_index, introduced=False)
        introduced_codes, _ = iso_set(rows, tdwg_index, introduced=True)

    native_here = iso3 in native_codes
    introduced_here = iso3 in introduced_codes and not native_here
    if native_here:
        nativity = "native"
        detail = "Kew's World Checklist records this taxon as native in at least one botanical region of this country." + synonym_note
    elif introduced_here:
        nativity = "introduced"
        detail = "Kew's World Checklist records this taxon as introduced, not native, in this country." + synonym_note
    elif native_codes:
        nativity = "not_native"
        detail = "Kew's World Checklist does not record this taxon as native in this country." + synonym_note
    else:
        nativity = "unresolved"
        detail = "The checklist match did not yield a usable native range." + synonym_note

    # Endemic if every mapped native ISO code is this country.
    endemic = (
        rank != "genus"
        and match.get("rank") != "GENUS"
        and native_here
        and native_codes
        and native_codes <= {iso3}
    )
    if endemic:
        nativity = "endemic"
        detail = "Kew's World Checklist records the native range only inside this country." + synonym_note

    return {
        "nativity": nativity,
        "detail": detail,
        "native_regions": sorted(set(native_regions))[:12],
        "introduced_here": introduced_here,
        "checklist_name": match.get("scientificName") or scientific,
        "checklist_url": checklist_url,
        "native_country_count": len(native_codes),
    }


def combine_nativity(parts):
    ranks = [part["nativity"] for part in parts]
    if not ranks:
        return "not_applicable"
    if all(rank in {"native", "endemic"} for rank in ranks):
        return "endemic" if all(rank == "endemic" for rank in ranks) else "native"
    if any(rank in {"introduced", "not_native", "cultivated"} for rank in ranks) and any(
        rank in {"native", "endemic"} for rank in ranks
    ):
        return "mixed"
    if any(rank == "cultivated" for rank in ranks):
        return "cultivated"
    if any(rank in {"introduced", "not_native"} for rank in ranks):
        return "not_native"
    return "unresolved"


def wiki_country(name: str) -> str:
    return "https://en.wikipedia.org/wiki/" + urllib.parse.quote(name.replace(" ", "_"))


def main():
    iso = json.loads((DATA / "iso.json").read_text())
    tdwg = json.loads((DATA / "tdwg-level3.geojson").read_text())
    tdwg_index, unmatched = build_tdwg_index(tdwg, iso)
    if unmatched:
        print("Unmatched TDWG regions:", unmatched)

    cache = load_cache()
    by_iso = {row["iso3"]: row for row in RECORDS}
    plants_by_iso = {}
    for plant in PLANTS:
        plants_by_iso.setdefault(plant["iso3"], []).append(plant)
    iso_names = {row["alpha-3"]: row["name"] for row in iso}

    countries = []
    targets = sorted(UN_MEMBERS | EXTRA_POLITIES)
    for iso3 in targets:
        if iso3 in by_iso:
            row = dict(by_iso[iso3])
        elif iso3 in NONE_OR_POPULAR:
            status, popular, notes = NONE_OR_POPULAR[iso3]
            row = {
                "iso3": iso3,
                "name": COMMON_NAMES.get(iso3, iso_names.get(iso3, iso3)),
                "status": status,
                "flowers": [],
                "adopted": None,
                "source": {
                    "title": "Lim, Tan & Tan, Official Biological Emblems of the World (NUS, 2013), Appendix 2",
                    "url": "https://www.science.nus.edu.sg/wp-content/uploads/sites/11/2024/02/bioemblems_world.pdf",
                    "kind": "scholarly compilation of government replies",
                },
                "notes": notes,
                "wikipedia": None,
                "popular": None,
            }
            if popular:
                row["popular"] = {
                    "common": popular[0],
                    "scientific": popular[1],
                    "rank": popular[2],
                }
        else:
            row = {
                "iso3": iso3,
                "name": COMMON_NAMES.get(iso3, iso_names.get(iso3, iso3)),
                "status": "unconfirmed",
                "flowers": [],
                "adopted": None,
                "source": None,
                "notes": "Not resolved in this release.",
                "wikipedia": None,
                "popular": None,
            }

        assessed = []
        for item in row["flowers"]:
            result = assess_taxon(
                item["scientific"], item["rank"], iso3, tdwg_index, cache
            )
            assessed.append({**item, "kind": "flower" if row["status"] != "national_plant" else "plant", **result})
        row["flowers"] = assessed

        plants = []
        for item in plants_by_iso.get(iso3, []):
            result = assess_taxon(
                item["scientific"], item["rank"], iso3, tdwg_index, cache
            )
            plants.append({**item, **result})
        row["plants"] = plants

        official_emblems = []
        if row["status"] in {"official", "national_plant"} and assessed:
            official_emblems.extend(assessed)
        official_emblems.extend(plants)
        row["emblems"] = official_emblems
        row["nativity"] = combine_nativity(official_emblems)
        row["flower_status"] = row["status"]
        row["flower_status_label"] = FLOWER_STATUS_LABEL[row["status"]]
        if plants or row["status"] in {"official", "national_plant"}:
            row["status"] = "official"

        if row.get("popular"):
            popular = row["popular"]
            row["popular"] = {
                **popular,
                **assess_taxon(
                    popular["scientific"], popular["rank"], iso3, tdwg_index, cache
                ),
            }

        row["status_label"] = STATUS_LABEL[row["status"]]
        row["wikipedia_country"] = wiki_country(row["name"])
        if row.get("wikipedia") and "wikipedia.org" not in row["wikipedia"]:
            row["wikipedia"] = None
        countries.append(row)
        save_cache(cache)
        print(iso3, row["status"], row["nativity"], flush=True)

    summary = {
        "countries": len(countries),
        "official": sum(1 for c in countries if c["status"] == "official"),
        "official_flowers": sum(1 for c in countries if c.get("flower_status") == "official"),
        "national_plant": sum(1 for c in countries if c.get("flower_status") == "national_plant"),
        "none": sum(1 for c in countries if c["status"] == "none"),
        "unconfirmed": sum(1 for c in countries if c["status"] == "unconfirmed"),
        "public_vote": sum(1 for c in countries if c["status"] == "public_vote"),
        "conflicting": sum(1 for c in countries if c["status"] == "conflicting"),
        "widely_cited": sum(1 for c in countries if c["status"] == "widely_cited"),
        "official_native": sum(
            1
            for c in countries
            if c["status"] == "official" and c["nativity"] in {"native", "endemic"}
        ),
        "official_not_native": sum(
            1
            for c in countries
            if c["status"] == "official"
            and c["nativity"] in {"not_native", "cultivated", "mixed"}
        ),
        "associated": sum(
            1
            for c in countries
            if c.get("flower_status") != "official" and c.get("popular")
        ),
        "trees": sum(1 for c in countries if any(p["kind"] == "tree" for p in c.get("plants", []))),
    }

    atlas = {
        "title": "National Plants Atlas",
        "generated": time.strftime("%Y-%m-%d"),
        "nativity_source": {
            "title": "World Checklist of Vascular Plants, via GBIF",
            "url": "https://doi.org/10.15468/6h8ucr",
            "note": "WCVP is the taxonomic backbone of Kew's Plants of the World Online. A taxon is treated as native when the checklist lists it as native in a botanical country that falls inside the political country.",
        },
        "summary": summary,
        "countries": countries,
    }
    (DATA / "atlas.json").write_text(json.dumps(atlas, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
