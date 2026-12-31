# National Plants Atlas

A sourced dataset and interactive map of national plant emblems (flowers, trees, fruits and crops) around the world. It keeps two questions apart:

1. Has a government designated this plant?
2. Is the plant native to that country?

## Designation, recognition and report

A record is `designated` only when a designating instrument was read, or a government page describing one was read. A government page that names a national plant, without an instrument, is `recognised`. Recognition is not designation. Lim et al. (2013) are a lead. Where that survey is still the only source read, the record is `reported`, not official. The headline count is the designated countries. Added together, the three classes are countries with a designation, recognition or report. Current counts are in [`data/processed/summary.json`](data/processed/summary.json). The short report is on the [Findings](findings.html) page.

## Use the data

| File | Contents |
|---|---|
| `data/country_records.csv` | One row per country |
| `data/processed/designations.csv` | One row per plant within a designation |
| `data/processed/atlas.json` | The full dataset as JSON |
| `data/processed/taxa.csv` | Accepted names, authorities and synonyms |
| `data/processed/nativity_evidence.csv` | Original checklist rows behind each result |

Read the [methodology](docs/methodology.md), [data dictionary](docs/data_dictionary.md), [sources](docs/sources.md) and [limitations](docs/limitations.md) before reusing the data.

## View the atlas

```bash
python3 -m http.server 8765
```

Then open <http://127.0.0.1:8765>. The site is split into Overview, Map, Case studies, Findings, Methods, Data and References. It is static and can be served by GitHub Pages from the repository root.

## Rebuild

Requires Python 3.9 or later and no extra packages. The build runs offline.

```bash
python3 scripts/build_atlas.py
python3 scripts/validate_records.py
python3 scripts/validate_taxonomy.py
python3 -m unittest discover tests
```

## Layout

```
data/raw/          curated inputs and the WCVP extract
data/processed/    generated outputs
scripts/           build, validation and extraction
docs/              generated documentation
tests/             unit and release tests
```

To change a record, edit the CSV files in `data/raw/` and rebuild. If you add a scientific name that is not in the extract, refresh it from Kew's download:

```bash
curl -L -o wcvp.zip https://sftp.kew.org/pub/data-repositories/WCVP/wcvp.zip
unzip wcvp.zip -d wcvp
python3 scripts/extract_wcvp.py wcvp
```

Then update the version details in `data/raw/release.json`.

## Citation

Neo Xuan Che (2026). National Plants Atlas (version 2.1.0) [Data set].

Please also cite Lim, Tan & Tan (2013) and the World Checklist of Vascular Plants. Full references, the source register and acknowledgements are on the [References](references.html) page and in [docs/sources.md](docs/sources.md).

## Licence

The original atlas material is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [LICENSE](LICENSE). Third-party material keeps its own terms.
