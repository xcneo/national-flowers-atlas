# National Plants Atlas

An interactive map of national plant emblems, including flowers, trees, fruits, and other named plants. Two questions are kept separate:

1. Has a government actually designated this plant?
2. Is the plant native to that country?

## Open the map

The page loads local JSON, so it needs a small web server:

```bash
python3 -m http.server 8765
```

Then open `http://127.0.0.1:8765`.

Hover or click a country, or use the country finder for small states that are hard to hit on the world map.

The same folder can be published with GitHub Pages. No build step is required after `data/atlas.json` exists.

## Method

- Official status is reserved for a constitution, statute, decree, or government agency page.
- The 2013 NUS compilation *Official Biological Emblems of the World*, based on government replies, is the baseline for older designations and for countries that reported having none.
- Flower updates checked for this release include the Romanian peony law of 2022, Mongolia's Government Resolution No. 355 of 2014, Paraguay's Law 7380 of 2024, the Tajik presidential decree of October 2026, and agency pages for Singapore, Bhutan, Malta, South Africa, Bangladesh, Mexico, and the United States.
- Other plant emblems added from later instruments include Canada's maple proclamation, the United States oak statute, Paraguay's lapacho law, and Portugal's cork-oak resolution.
- Wikipedia's lists of national flowers and national trees were used as a comparison, not as a source.
- Public votes, including Sweden in 2021, Israel in 2013, and the Dutch daisy vote in 2023, are not treated as statutes.
- Nativity comes from Kew's World Checklist of Vascular Plants, accessed through GBIF. That checklist is the backbone of Plants of the World Online.
- A species is native or introduced according to the checklist. A cultivated hybrid or garden class is scored as cultivated. A genus-level emblem is native if at least one species of that genus is native in the country. A country is mixed when some official emblems are native and others are not.
- Every mapped record has one overall status. The 198 records are 82 official, 58 with no official emblem found, 47 unconfirmed, 3 public votes, 7 conflicting, and 1 widely cited.
- Wikipedia links are for further reading. They are not the authority for a designation.

## Rebuild the data

```bash
python3 scripts/build_atlas.py
```

## What this release does not claim

A full re-reading of every national gazette was not possible here. Where the only support is the 2013 government-correspondence study, the country panel says so. Unconfirmed countries are left unconfirmed rather than filled from popular lists. A widely associated flower can still appear in the panel, labelled as not official.
