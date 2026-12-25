#!/usr/bin/env python3
"""Step 1: list every US sunscreen-type OTC product, then read who manufactures it.

openFDA NDC directory  -> which labels exist (labeler, brand name, SPL set id)
DailyMed SPL documents -> the establishments each label names, and what each one does

Writes work/listings.json and work/labels.json. Run from anywhere: python3 data/pull.py
"""
import html, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

WORK = pathlib.Path(__file__).resolve().parent.parent / "work"
WORK.mkdir(exist_ok=True)

# Every UV filter allowed in US sunscreens (21 CFR M020) that the NDC directory uses as a name.
FILTERS = ["avobenzone", "cinoxate", "dioxybenzone", "ensulizole", "homosalate", "meradimate", "octinoxate",
           "octisalate", "octocrylene", "oxybenzone", "padimate o", "sulisobenzone", "titanium dioxide",
           "zinc oxide", "bemotrizinol"]


def get(url, tries=4, limit=None, until=None):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                if until is None:
                    return r.read().decode("utf-8", "ignore")
                buf = b""
                while until not in buf:
                    chunk = r.read(16384)
                    if not chunk:
                        break
                    buf += chunk
                return buf.decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:
            err = e
        time.sleep(1.5 * (i + 1))
    raise err


def listings():
    rows = {}
    for f in FILTERS:
        skip = 0
        while True:
            q = f'active_ingredients.name:"{f}"'
            t = get("https://api.fda.gov/drug/ndc.json?search=" + urllib.parse.quote(q) + f"&limit=1000&skip={skip}")
            if t is None:
                break
            d = json.loads(t)
            for r in d["results"]:
                sid = (r.get("openfda", {}).get("spl_set_id") or [None])[0]
                rows[(r["product_ndc"], sid)] = dict(
                    ndc=r["product_ndc"], brand=r.get("brand_name"), labeler=r.get("labeler_name"), setid=sid,
                    category=r.get("marketing_category"), start=r.get("marketing_start_date"),
                    end=r.get("marketing_end_date"), form=r.get("dosage_form"), kind=r.get("product_type"),
                    actives=[(a.get("name"), a.get("strength")) for a in r.get("active_ingredients", [])])
            total = d["meta"]["results"]["total"]
            skip += 1000
            if skip >= total:
                break
            time.sleep(0.4)
        print(f, "ok", len(rows), flush=True)
    return list(rows.values())


ORG = re.compile(r'<assignedOrganization>(.*?)(?=<assignedOrganization>|$)', re.S)


def label(setid):
    try:
        t = get(f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{setid}.xml", until=b"</author>")
    except Exception as e:
        return dict(setid=setid, error=str(e)[:80])
    if not t:
        return dict(setid=setid, error="404")
    a, b = t.find("<author>"), t.find("</author>")
    if a < 0 or b < 0:
        return dict(setid=setid, error="no author block")
    seg = t[a:b]
    clean = lambda s: re.sub(r"\s+", " ", html.unescape(s)).strip()
    rep = re.search(r"<representedOrganization>.*?<name>([^<]*)</name>", seg, re.S)
    rid = re.search(r'<representedOrganization>\s*<id[^>]*extension="(\d+)"', seg)
    orgs = []
    for m in ORG.finditer(seg):
        s = m.group(1)
        n = re.search(r"<name>([^<]*)</name>", s)
        d = re.search(r'<id[^>]*root="1\.3\.6\.1\.4\.1\.519\.1"[^>]*extension="(\d+)"|<id[^>]*extension="(\d+)"[^>]*root="1\.3\.6\.1\.4\.1\.519\.1"', s)
        ops = {}
        for act in re.findall(r"<actDefinition>(.*?)</actDefinition>", s, re.S):
            o = re.search(r'<code [^>]*displayName="([^"]+)"', act)
            if o:
                ops.setdefault(o.group(1).lower(), []).extend(
                    re.findall(r'<code code="([\d-]+)" codeSystem="2\.16\.840\.1\.113883\.6\.69"', act))
        orgs.append(dict(duns=(d.group(1) or d.group(2)) if d else None, name=clean(n.group(1)) if n else "", ops=ops))
    ti = re.search(r"<title>(.*?)</title>", t, re.S)
    eff = re.search(r'<effectiveTime value="(\d+)"', t)
    ver = re.search(r'<versionNumber value="(\d+)"', t)
    return dict(setid=setid, labeler=clean(rep.group(1)) if rep else None, labeler_duns=rid.group(1) if rid else None,
                orgs=orgs, title=clean(re.sub(r"<[^>]+>", " ", ti.group(1))) if ti else "",
                effective=eff.group(1) if eff else None, version=ver.group(1) if ver else None)


def main():
    t0 = time.time()
    rows = listings()
    (WORK / "listings.json").write_text(json.dumps(rows))
    ids = sorted({r["setid"] for r in rows if r["setid"]})
    done = {}
    cache = WORK / "labels.json"
    if cache.exists() and "--fresh" not in sys.argv:
        done = {x["setid"]: x for x in json.loads(cache.read_text()) if "error" not in x}
    todo = [i for i in ids if i not in done]
    print(len(rows), "listings", len(ids), "labels", len(todo), "to read", flush=True)
    with ThreadPoolExecutor(6) as ex:
        for k, x in enumerate(ex.map(label, todo)):
            done[x["setid"]] = x
            if k % 500 == 499:
                cache.write_text(json.dumps(list(done.values()), ensure_ascii=False))
                print(k + 1, round(time.time() - t0), "s", flush=True)
    out = [done[i] for i in ids if i in done]
    cache.write_text(json.dumps(out, ensure_ascii=False))
    print("labels", len(out), "errors", sum("error" in x for x in out), round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
