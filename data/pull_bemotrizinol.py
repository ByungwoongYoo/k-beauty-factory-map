#!/usr/bin/env python3
"""Read every US label that lists bemotrizinol as an active ingredient -> data/bemotrizinol.json

DailyMed is searched by the ingredient's UNII code, so labels that use another name for it
(bis-ethylhexyloxyphenol methoxyphenyl triazine) are found too. Unlike step 1 this also finds
labels whose listing has ended. Run from anywhere: python3 data/pull_bemotrizinol.py
"""
import datetime, json, pathlib, re, time, urllib.request
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
UNII = "PWZ1720CBH"
# Round Lab's two UVLOCK creams without it, for the comparison table
COMPARE = ["228dcd68-aaba-0451-e063-6394a90a8ad0", "4260e410-d2d5-71b4-e063-6294a90a05b8"]
API = "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls"
N = "{urn:hl7-org:v3}"


def get(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as ex:
            err = ex
            time.sleep(1.5 * (i + 1))
    raise err


def percent(q):
    """Strength as printed in the label data: (numerator, unit, denominator, unit, percent or None)."""
    n, d = q.find(N + "numerator"), q.find(N + "denominator")
    a, b = float(n.get("value")), float(d.get("value"))
    ua, ub = n.get("unit"), d.get("unit")
    g = {"g": 1, "mg": .001, "kg": 1000}.get(ua)
    m = {"g": 1, "mL": 1, "kg": 1000, "L": 1000, "mg": .001}.get(ub)
    if ua == ub or ub == "1":  # mL per mL, or "0.015 g per 1"
        g = m = 1
    pct = round(a * g / (b * m) * 100, 3) if g and m and b else None
    return [n.get("value"), ua, d.get("value"), ub, pct]


def read(setid, need=UNII):
    root = ET.fromstring(get(f"{API}/{setid}.xml"))
    out = dict(setid=setid, date=root.find(N + "effectiveTime").get("value"), version=root.find(N + "versionNumber").get("value"))
    author = root.find(N + "author")
    out["labeler"] = author.find(f"{N}assignedEntity/{N}representedOrganization/{N}name").text
    out["makers"] = []
    for ent in author.iter(N + "assignedEntity"):
        org = ent.find(N + "assignedOrganization")
        if org is None or org.find(N + "name") is None:
            continue
        ops = [c.get("displayName", "") for perf in ent.findall(N + "performance") for c in perf.iter(N + "code") if c.get("displayName")]
        if any("manufacture" in o.lower() for o in ops):
            i = org.find(N + "id")
            out["makers"].append([org.find(N + "name").text, i.get("extension") if i is not None else None])
    out["products"] = []
    for sub in root.iter(N + "subject"):
        mp = sub.find(f"{N}manufacturedProduct/{N}manufacturedProduct")
        if mp is None:
            continue
        acts = []
        for ing in mp.iter(N + "ingredient"):
            if not (ing.get("classCode") or "").startswith("ACT"):
                continue
            s = ing.find(N + "ingredientSubstance")
            acts.append([s.find(N + "name").text.strip(), s.find(N + "code").get("code"), percent(ing.find(N + "quantity"))])
        if not acts or need and not any(a[1] == need for a in acts):
            continue
        cat = start = end = None
        for m in sub.iter(N + "marketingAct"):
            t = m.find(N + "effectiveTime")
            lo, hi = t.find(N + "low"), t.find(N + "high")
            start = start or (lo.get("value") if lo is not None else None)
            end = end or (hi.get("value") if hi is not None else None)
        for ap in sub.iter(N + "approval"):
            cat = ap.find(N + "code").get("displayName")
        out["products"].append(dict(name=mp.find(N + "name").text.strip(), ndc=mp.find(N + "code").get("code"), category=cat, start=start, end=end, actives=acts))
    return out


def main():
    ids, pg = [], 1
    while True:
        d = json.loads(get(f"{API}.json?unii_code={UNII}&pagesize=100&page={pg}"))
        ids += [r["setid"] for r in d["data"]]
        if pg >= int(d["metadata"]["total_pages"]):
            break
        pg += 1
    labels = [read(i) for i in sorted(set(ids))]
    none = [l["setid"] for l in labels if not l["products"]]
    labels = sorted((l for l in labels if l["products"]), key=lambda l: l["date"], reverse=True)
    (HERE / "bemotrizinol.json").write_text(json.dumps(dict(read=(datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date().isoformat(), unii=UNII, labels=labels, compare=[read(i, None) for i in COMPARE]), ensure_ascii=False, indent=1) + "\n")
    print(len(ids), "labels found,", len(labels), "with it as an active;", "no active match:", none)


if __name__ == "__main__":
    main()
