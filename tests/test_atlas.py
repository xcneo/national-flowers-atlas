import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_atlas as b
import validate_records as v
import validate_taxonomy as t
from common import Checklist


def taxon(i, name, status="Accepted", accepted=None, author="L.", area="Somewhere"):
    rank = "Genus" if " " not in name else "Species"
    return {"plant_name_id": i, "taxon_name": name, "taxon_status": status, "accepted_plant_name_id": accepted or i,
            "taxon_authors": author, "taxon_rank": rank, "genus": name.split()[0], "geographic_area": area}


def dist(i, code, introduced="0", doubtful="0"):
    return {"plant_name_id": i, "area_code_l3": code, "introduced": introduced, "extinct": "0", "location_doubtful": doubtful}


class Rules(unittest.TestCase):
    crosswalk = b.Crosswalk([
        {"region_code": c, "region_name": c, "country_code": k, "relation": r}
        for c, k, r in [("AAA", "XXX", "within"), ("BBB", "YYY", "within"), ("SHR", "XXX", "shared"),
                        ("SHR", "YYY", "shared"), ("BBB", "ZZZ", "excluded")]])

    def score(self, rows, country="XXX", item=None, extra=()):
        item = item or taxon("1", "Aus bus")
        return b.assess(Checklist([item, *extra], rows), self.crosswalk, item, country, country)

    def test_species_rules(self):
        self.assertEqual(self.score([dist("1", "AAA")])["nativity_status"], "endemic")
        self.assertEqual(self.score([dist("1", "AAA"), dist("1", "BBB")])["nativity_status"], "native")
        self.assertEqual(self.score([dist("1", "AAA", "1"), dist("1", "BBB")])["nativity_status"], "introduced")
        self.assertEqual(self.score([dist("1", "BBB")])["nativity_status"], "not_native")
        self.assertEqual(self.score([dist("1", "AAA", doubtful="1"), dist("1", "BBB")])["nativity_status"], "unresolved")
        self.assertEqual(self.score([])["nativity_status"], "unresolved")

    def test_shared_and_excluded_regions(self):
        result = self.score([dist("1", "SHR")])
        self.assertEqual(result["nativity_status"], "native")
        self.assertTrue(result["shared_region_only"])
        self.assertEqual(self.score([dist("1", "BBB")], "ZZZ")["nativity_status"], "not_native")

    def test_hybrids(self):
        wild = taxon("1", "Aus × bus")
        self.assertEqual(self.score([dist("1", "AAA")], item=wild)["nativity_status"], "endemic")
        garden = taxon("1", "Aus × bus", "Artificial Hybrid", area="")
        self.assertEqual(self.score([], item=garden)["nativity_status"], "cultivated")

    def test_genus(self):
        result = self.score([dist("1", "AAA"), dist("2", "AAA"), dist("3", "AAA", "1")], item=taxon("1", "Aus"),
                            extra=[taxon("2", "Aus bus"), taxon("3", "Aus cus")])
        self.assertEqual((result["nativity_rule"], result["genus_species_native"], result["genus_species_introduced"]), ("genus_native", 1, 1))

    def test_matching(self):
        c = Checklist([taxon("1", "Aus bus"), taxon("2", "Aus cus"), taxon("3", "Old name", "Synonym", "1"),
                       taxon("4", "Old name", "Synonym", "2", "Sm.")], [])
        with self.assertRaises(ValueError):
            c.match("Old name")
        self.assertEqual(c.match("Old name", "Sm.")[1]["taxon_name"], "Aus cus")

    def test_combine(self):
        self.assertEqual(b.combine([]), "not_applicable")
        self.assertEqual(b.combine(["endemic", "native"]), "native")
        self.assertEqual(b.combine(["native", "unresolved"]), "native")
        self.assertEqual(b.combine(["native", "cultivated"]), "mixed")
        self.assertEqual(b.combine(["introduced", "cultivated"]), "not_native")
        rec = lambda d, s: {"designation_id": d, "nativity_status": s}
        self.assertEqual(b.mixed_basis([rec("1", "native"), rec("2", "introduced")]), "between_designations")
        self.assertEqual(b.mixed_basis([rec("1", "native"), rec("1", "introduced")]), "within_designation")


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = b.load()
        cls.result = b.compute(cls.raw)

    def broken(self, change):
        raw = {k: (val if k == "checklist" else copy.deepcopy(val)) for k, val in self.raw.items()}
        change(raw)
        return " ".join(v.check_inputs(raw))

    def test_inputs_valid(self):
        self.assertEqual(v.check_inputs(self.raw), [])
        self.assertEqual(t.check(self.raw["designations"], self.raw["checklist"])[0], [])

    def test_outputs_reproducible(self):
        for path, text in b.render(self.result).items():
            self.assertEqual((b.ROOT / path).read_text(encoding="utf-8"), text, path)

    def test_counts(self):
        s = self.result["summary"]
        self.assertEqual(s["countries"], 199)
        self.assertEqual(sum(s["official_status"].values()), s["countries"])
        self.assertEqual(sum(s["country_nativity"].values()), s["countries"])
        counted = s["official_status"]["designated"] + s["official_status"]["recognised"] + s["official_status"]["reported"]
        self.assertEqual(s["countries"] - s["country_nativity"]["not_applicable"], counted)
        self.assertEqual(s["record_status"]["reported"], s["audit"]["reported_records"])
        self.assertNotIn("official", s["official_status"])

    def test_detects_faults(self):
        self.assertIn("Duplicate designation", self.broken(lambda r: r["designations"].append(dict(r["designations"][0]))))
        self.assertIn("invalid URL", self.broken(lambda r: r["designations"][0].update(source_url="not a url")))
        self.assertIn("unknown country code", self.broken(lambda r: r["designations"][0].update(country_code="")))
        self.assertIn("exactly one valid status", self.broken(lambda r: r["countries"][0].update(recorded_status="none; official")))
        self.assertIn("needs an explanation", self.broken(lambda r: [c.update(status_explanation="") for c in r["countries"]]))
        row = dict(self.raw["designations"][0], scientific_name="Nonexistus fictus", taxon_rank="species")
        self.assertTrue(t.check([row], self.raw["checklist"])[0])


if __name__ == "__main__":
    unittest.main()
