# K-Beauty Factory Map

Which factory makes your Korean sunscreen? In the US, sunscreen is regulated as a drug, so brands file each label with the government. About half of those labels name the manufacturer. This site reads them and lists the Korean brands with the factories behind them.

**Site:** https://byungwoongyoo.github.io/k-beauty-factory-map/
**Table:** https://byungwoongyoo.github.io/k-beauty-factory-map/factories.csv

## How it is built

```
python3 data/pull.py         # FDA drug listings + DailyMed labels -> work/
python3 data/build_data.py   # keep labels naming a plant in Korea -> data/products.json
python3 data/pull_bemotrizinol.py   # labels listing bemotrizinol -> data/bemotrizinol.json
python3 build.py             # render docs/ for GitHub Pages
```

- `data/registry.json` holds each plant's registered name and address, read from the FDA Drug Establishments Current Registration Site on the date shown in the file.
- `data/names.py` turns raw listing names into readable brand and product names. Brand names are matched by hand.
- `data/bemotrizinol_names.json` sorts the bemotrizinol labels by hand. The build stops if a new label isn't in it.

## What it does not cover

- Products without US sunscreen filters. Ordinary cosmetics are not in these records.
- Labels that name no manufacturer.
- The versions of these products sold outside the US.

A listing in FDA records is not FDA approval. This project is not connected to the FDA, or to any brand or factory named in it.

## Sources and licences

- [openFDA NDC directory](https://open.fda.gov/data/ndc/), [DailyMed](https://dailymed.nlm.nih.gov/) and the [FDA establishment register](https://www.accessdata.fda.gov/scripts/cder/drls/default.cfm).
- Map outline: Natural Earth, public domain, through the world-atlas package.
- Typeface: Sofia Sans, SIL Open Font License (`assets/fonts/OFL.txt`).
- Code: MIT.

Found a mistake? Please open an issue.
