#!/usr/bin/env python3
"""Step 2: keep the labels that name a factory in Korea, tidy the names, write data/products.json."""
import collections, datetime, json, pathlib, re
from names import ABROAD_OK, SILENT, brand, fmt, product

ROOT = pathlib.Path(__file__).resolve().parent
WORK = ROOT.parent / "work"
MINERAL = {"ZINC OXIDE", "TITANIUM DIOXIDE"}
FILTERS = {"AVOBENZONE", "ENSULIZOLE", "HOMOSALATE", "OCTINOXATE", "OCTISALATE", "OCTOCRYLENE", "OXYBENZONE", "BEMOTRIZINOL"} | MINERAL
ALIAS = {"ETHYLHEXYL SALICYLATE": "OCTISALATE"}


def main():
    reg = json.loads((ROOT / "registry.json").read_text())
    korea = {s["duns"] for c in reg["companies"] for s in c["sites"]}
    abroad = {s["duns"] for c in reg["abroad"] for s in c["sites"]}
    site_of = {d: (d, d) for d in korea | abroad}
    labels = {x["setid"]: x for x in json.loads((WORK / "labels.json").read_text()) if "error" not in x}
    today = datetime.date.today().strftime("%Y%m%d")
    groups, skipped = {}, collections.Counter()
    for r in json.loads((WORK / "listings.json").read_text()):
        x = labels.get(r["setid"])
        if not x:
            continue
        sites = sorted({site_of[g["duns"]][1] for g in x["orgs"] if g["duns"] in site_of and "manufacture" in g["ops"]
                        and (not g["ops"]["manufacture"] or r["ndc"] in g["ops"]["manufacture"])})
        if not sites:
            continue
        if not (r["category"] or "").startswith("OTC MONOGRAPH") or r["kind"] != "HUMAN OTC DRUG":
            skipped["not a monograph sunscreen"] += 1
            continue
        if r["end"] and r["end"] < today:
            skipped["listing ended"] += 1
            continue
        act = sorted({ALIAS.get(a[0].upper(), a[0].upper()) for a in r["actives"]} & FILTERS)
        if r["form"] == "PATCH" or not act:
            skipped["not a sunscreen"] += 1
            continue
        b = brand(x["labeler"], r["brand"])
        if not set(sites) & korea and b not in ABROAD_OK:
            continue
        if not b:
            raise SystemExit(f"no brand rule for {x['labeler']!r} / {r['brand']!r}")
        others = sorted({g["name"] for g in x["orgs"] if "manufacture" in g["ops"] and g["duns"] not in site_of})
        key = (b, product(r["brand"]).lower())
        g = groups.setdefault(key, dict(brand=b, name=product(r["brand"]), formats=[], actives=set(), labels={}))
        f = fmt(r["form"], f'{r["brand"]} {product(r["brand"])}')
        if f not in g["formats"]:
            g["formats"].append(f)
        g["actives"] |= set(act)
        lab = g["labels"].setdefault(r["setid"], dict(setid=r["setid"], date=x["effective"], labeler=x["labeler"], sites=set(), others=others, spf=None))
        m = re.search(r"SPF ?(\d+)", f'{r["brand"]} {x["title"]}', re.I)
        lab["spf"] = lab["spf"] or (int(m.group(1)) if m else None)
        lab["sites"] |= set(sites)
    out = []
    for g in groups.values():
        labs = sorted(g["labels"].values(), key=lambda l: l["date"], reverse=True)
        for l in labs:
            l["sites"] = sorted(l["sites"])
        a = g["actives"]
        g["type"] = "Mineral" if a <= MINERAL else ("Mineral and chemical" if a & MINERAL else "Chemical")
        g["actives"] = sorted(a)
        g["labels"] = labs
        g["sites"] = sorted({s for l in labs for s in l["sites"]})
        out.append(g)
    # Labels that name no manufacturer: count them for brands we show, and list the brands we can't place.
    unnamed, silent = collections.defaultdict(set), collections.defaultdict(set)
    known = {g["brand"] for g in out}
    for r in json.loads((WORK / "listings.json").read_text()):
        x = labels.get(r["setid"])
        if not x or any("manufacture" in g["ops"] for g in x["orgs"]) or not (r["category"] or "").startswith("OTC MONOGRAPH") or (r["end"] and r["end"] < today):
            continue
        b = brand(x["labeler"], r["brand"])
        if b in known:
            unnamed[b].add(r["setid"])
        for name, pat in SILENT:
            if re.search(pat, f'{r["brand"]} {x["labeler"]}', re.I):
                silent[name].add(r["setid"])
    out.sort(key=lambda g: (g["brand"].lower(), g["name"].lower()))
    meta = dict(read=datetime.date.today().isoformat(), scanned=len(labels), named=sum(any("manufacture" in g["ops"] for g in x["orgs"]) for x in labels.values()),
                labels=len({l["setid"] for g in out for l in g["labels"] if set(l["sites"]) & korea}), products=sum(bool(set(g["sites"]) & korea) for g in out), brands=len({g["brand"] for g in out if set(g["sites"]) & korea}),
                abroad_only=sorted({g["brand"] for g in out} - {g["brand"] for g in out if set(g["sites"]) & korea}))
    extra = dict(unnamed={k: len(v) for k, v in sorted(unnamed.items())}, silent=[[n, len(silent[n])] for n, _ in SILENT if silent[n]])
    (ROOT / "products.json").write_text(json.dumps(dict(meta=meta, **extra, products=out), ensure_ascii=False, indent=1))
    print(meta, dict(skipped), extra)
    return out


if __name__ == "__main__":
    for g in main():
        print(g["brand"], "|", g["name"], "|", ",".join(g["formats"]), "|", g["type"], "|", len(g["labels"]), "|", ",".join(s[-3:] for s in g["sites"]))
