#!/usr/bin/env python3
"""Step 3: render docs/ (served by GitHub Pages) from data/products.json and data/registry.json."""
import collections, datetime, html, json, math, pathlib, re, shutil

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs"
GSC_FILE = "google3022b68cdad9128c.html"
FORM = "https://docs.google.com/forms/d/e/1FAIpQLSfUyXYRmevss0ueIvum-C89_7ILdpngIl90TN7ZtGY676cp5Q/viewform"
BASE = "https://byungwoongyoo.github.io/k-beauty-factory-map"
REPO = "https://github.com/ByungwoongYoo/k-beauty-factory-map"
SITE = "K-Beauty Factory Map"

DATA = json.loads((ROOT / "data/products.json").read_text())
REG = json.loads((ROOT / "data/registry.json").read_text())
META, PRODUCTS = DATA["meta"], DATA["products"]
FORMATS = ["Cream or lotion", "Stick", "Cushion", "Makeup base", "Mist", "Lip", "Powder"]
COUNTED = {"Cream or lotion": ("cream or lotion", "creams or lotions"), "Stick": ("stick",), "Cushion": ("cushion",), "Makeup base": ("makeup base",),
           "Mist": ("mist",), "Lip": ("lip product",), "Powder": ("powder",)}
TYPE = {"Mineral": "Mineral filters", "Chemical": "Chemical filters", "Mineral and chemical": "Mineral and chemical filters"}

e = lambda s: html.escape(str(s), quote=True)
nb = lambda s: f'<span class="nb">{e(s)}</span>'
address = lambda s: ", ".join(nb(x) for x in s.split(", "))


def human(d, short=False):
    d = d.replace("-", "")
    t = datetime.date(int(d[:4]), int(d[4:6]), int(d[6:8]))
    return (t.strftime("%b %Y") if short else t.strftime("%-d %B %Y")).replace(" ", "\u00a0")


def slug(s):
    s = s.lower().replace("é", "e").replace("°", "").replace("+", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def join(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def plural(n, one, many=None):
    return f"{n:,} {one if n == 1 else (many or one + 's')}"


# ---------------------------------------------------------------- index the data
SITES, COMPANY = {}, {}
for region in ("companies", "abroad"):
    for c in REG[region]:
        c["korea"] = region == "companies"
        COMPANY[c["slug"]] = c
        for s in c["sites"]:
            s["company"] = c["slug"]
            SITES[s["duns"]] = s

BRANDS = collections.OrderedDict()
for p in PRODUCTS:
    p["companies"] = sorted({SITES[s]["company"] for s in p["sites"]}, key=lambda k: (not COMPANY[k]["korea"], k))
    BRANDS.setdefault(p["brand"], []).append(p)
BRANDS = collections.OrderedDict(sorted(BRANDS.items(), key=lambda kv: kv[0].lower()))


def brand_companies(b):
    n = collections.Counter(c for p in BRANDS[b] for c in p["companies"])
    return sorted(n, key=lambda c: (not COMPANY[c]["korea"], -n[c], c))


F_PRODUCTS = {c: [p for p in PRODUCTS if c in p["companies"]] for c in COMPANY}
F_BRANDS = {c: sorted({p["brand"] for p in ps}, key=str.lower) for c, ps in F_PRODUCTS.items()}
KOREAN = sorted((c for c in COMPANY if COMPANY[c]["korea"] and F_PRODUCTS[c]), key=lambda c: (-len(F_BRANDS[c]), -len(F_PRODUCTS[c]), c))
F_PAGES = [c for c in KOREAN if len(F_BRANDS[c]) >= 3]
B_PAGES = [b for b in BRANDS if len(BRANDS[b]) >= 2 or len(brand_companies(b)) >= 2]


def factory_link(c, up=""):
    name = e(COMPANY[c]["name"])
    if c in F_PAGES:
        return f'<a href="{up}factories/{c}.html">{name}</a>'
    if COMPANY[c]["korea"]:
        return f'<a href="{up}factories/#{c}">{name}</a>'
    return f'<a href="{up}#abroad">{name}</a>'


def brand_link(b, up=""):
    return f'<a class="nb" href="{up}brands/{slug(b)}.html">{e(b)}</a>' if b in B_PAGES else nb(b)


def label_url(setid):
    return f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={setid}"


def where(sites):
    t = list(dict.fromkeys(s["town"] for s in sites))
    return t[0] if len(t) == 1 else join(x.split(",")[0] for x in t)


def plants(duns_list):
    """'Kolmar Korea, Sejong and Gwanjeong 2 plants; Cosmax'"""
    by = collections.OrderedDict()
    for d in duns_list:
        by.setdefault(SITES[d]["company"], []).append(SITES[d].get("short"))
    out = []
    for c, shorts in by.items():
        shorts = [x.replace(" plant", "") for x in shorts if x]
        out.append(COMPANY[c]["name"] + (f", {join(shorts)} plant{'s' if len(shorts) > 1 else ''}" if shorts else ""))
    return "; ".join(out)


def some(xs, keep):
    """First few items, then 'and N more'."""
    xs = list(xs)
    return ", ".join(xs[:keep]) + f" and {len(xs) - keep} more" if len(xs) > keep + 1 else join(xs)


# ---------------------------------------------------------------- page shell
def page(path, title, desc, body, up="", ld=None, extra="", read=None):
    url = f"{BASE}/{path}".replace("/index.html", "/")
    crumbs = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    here = lambda k: ' aria-current="page"' if path.startswith(k) and k else ""
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{SITE}">
<meta name="theme-color" content="#bfe0ff">
<link rel="icon" href="{up}assets/icon.svg" type="image/svg+xml">
<link rel="preload" href="{up}assets/fonts/sofia-sans-extra-condensed-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/site.css">
{crumbs}
</head>
<body>
<div class="crimp"><div class="wrap"><span>Labels read {human(read or META['read'])}</span></div></div>
<header class="top"><div class="wrap"><a class="mark" href="{up or './'}">{SITE}</a><nav aria-label="Main"><a href="{up or './'}#brands">Brands</a><a href="{up}factories/"{here('factories/')}>Factories</a><a href="{up}check-a-label.html"{here('check')}>Check a label yourself</a><a href="{up}find-a-factory.html"{here('find')}>Find a factory</a></nav></div></header>
<main>
{body}
</main>
<footer><div class="wrap"><p>Built from public US government records: <a href="https://open.fda.gov/data/ndc/">FDA drug listings</a>, <a href="https://dailymed.nlm.nih.gov/">DailyMed labels</a> and the <a href="{REG['source']}">FDA establishment register</a>. This site isn't connected to the FDA, or to any brand or factory named here. A listing isn't FDA approval.</p><p>Something wrong or out of date? <a class="nb" href="{REPO}/issues">Tell us on GitHub</a>.</p></div></footer>
{extra}
</body>
</html>
"""
    parts = re.split(r"(<script.*?</script>|<[^>]+>)", doc, flags=re.S)
    doc = "".join(x if x.startswith("<") else re.sub(r"(?<=\w)(?:'|&#x27;)(?=\w|\s|$)", "\u2019", x) for x in parts)
    dest = OUT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding="utf-8")
    return url


# ---------------------------------------------------------------- pieces
def ask(up="", text="Want one of these factories for your own product?"):
    return (f'<section class="wrap block"><div class="ask-us"><div><h2>{text}</h2><p>Tell us what you want to make. We ask Korean factories in Korean and write back to you in English.</p></div>'
            f'<a class="button" href="{up}find-a-factory.html">Find a factory</a></div></section>')


def outline_map(up="", only=None, w=600):
    """South Korea's mainland outline with one dot per town, sized by how many brands its factories make."""
    polys = json.loads((ROOT / "data/korea_outline.json").read_text())
    lon0, lon1, lat0, lat1 = 125.9, 129.75, 34.2, 38.65
    k = math.cos(math.radians(36.4))
    sc = w / ((lon1 - lon0) * k)
    h = (lat1 - lat0) * sc
    xy = lambda lon, lat: ((lon - lon0) * k * sc, (lat1 - lat) * sc)
    d = ""
    for r in polys:
        if not all(lat0 - .1 < b < lat1 + .1 and lon0 - .1 < a < lon1 + .1 for a, b in r):
            continue
        pts, last = [], None
        for a, b in r:
            x, y = xy(a, b)
            if last is None or math.hypot(x - last[0], y - last[1]) > 1.6:
                pts.append(f"{x:.0f} {y:.0f}")
                last = (x, y)
        if len(pts) > 3:
            d += "M" + "L".join(pts) + "Z"
    spots = collections.OrderedDict()
    for c in only or KOREAN:
        for s in COMPANY[c]["sites"]:
            ps = {p["brand"] for p in PRODUCTS if s["duns"] in p["sites"]}
            t = spots.setdefault(s["town"].split(",")[0], dict(lat=[], lon=[], brands=set(), who=[]))
            t["lat"].append(s["lat"]); t["lon"].append(s["lon"]); t["brands"] |= ps
            if COMPANY[c]["name"] not in t["who"]:
                t["who"].append(COMPANY[c]["name"])
    dots = names = ""
    left = {"Incheon", "Cheongyang", "Seocheon", "Dangjin", "Bucheon", "Hwaseong"}
    shift = {"Bucheon": -6, "Incheon": 5, "Seongnam": -5, "Wonju": 7}
    for town, t in sorted(spots.items(), key=lambda kv: -len(kv[1]["brands"])):
        x, y = xy(sum(t["lon"]) / len(t["lon"]), sum(t["lat"]) / len(t["lat"]))
        r = 4 + 3 * math.sqrt(len(t["brands"]))
        dots += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}"><title>{e(town)}: {e(join(t["who"]))}, {plural(len(t["brands"]), "brand")}</title></circle>'
        lx, anchor = (x - r - 5, "end") if town in left else (x + r + 5, "start")
        names += f'<text x="{lx:.1f}" y="{y + 5 + shift.get(town, 0):.1f}" text-anchor="{anchor}">{e(town)}</text>'
    return (f'<svg class="map" viewBox="-40 0 {w + 50:.0f} {h:.0f}" role="img" aria-label="Map of South Korea showing the towns where the factories are">'
            f'<path d="{d}"/><g class="dots">{dots}</g><g class="names">{names}</g></svg>')


def product_table(ps, up, show="factory"):
    rows = ""
    for p in ps:
        last = p["labels"][0]
        spf = sorted({l["spf"] for l in p["labels"] if l["spf"]})
        fact = "<br>".join(dict.fromkeys(factory_link(SITES[s]["company"], up) for s in p["sites"]))
        first = f'<th scope="row">{e(p["name"])}</th>'
        mid = f'<td data-h="Factory"><span>{fact}</span></td>' if show == "factory" else f'<td data-h="Brand">{brand_link(p["brand"], up)}</td>'
        if show != "factory":
            first, mid = f'<th scope="row">{brand_link(p["brand"], up)}</th>', f'<td data-h="Product">{e(p["name"])}</td>'
        rows += (f'<tr>{first}{mid}<td data-h="Type">{e(p["formats"][0])}{", SPF " + join(map(str, spf)) if spf else ""}</td>'
                 f'<td data-h="US filters">{e(TYPE[p["type"]].replace(" filters", ""))}</td>'
                 f'<td data-h="Label"><a href="{label_url(last["setid"])}">{human(last["date"], True)}</a></td></tr>')
    a, b = ("Product", "Factory on the label") if show == "factory" else ("Brand", "Product")
    return f'<table class="list"><thead><tr><th scope="col">{a}</th><th scope="col">{b}</th><th scope="col">Type</th><th scope="col">US filters</th><th scope="col">Newest label</th></tr></thead><tbody>{rows}</tbody></table>'


# ---------------------------------------------------------------- pages
def home():
    n_k = len(KOREAN)
    rows, facts = "", {}
    for b, ps in BRANDS.items():
        cs = brand_companies(b)
        fm = [f for f in FORMATS if any(f in p["formats"] for p in ps)]
        words = " ".join([b] + [p["name"] for p in ps] + [COMPANY[c]["name"] for c in cs]).lower()
        facts[b] = [[COMPANY[c]["name"], where([s for s in COMPANY[c]["sites"] if any(s["duns"] in p["sites"] for p in ps)]),
                     [p["name"] for p in ps if c in p["companies"]]] for c in cs]
        rows += (f'<tr data-f="{e("|".join(fm))}" data-q="{e(words)}" data-b="{e(b)}"><th scope="row">{brand_link(b)}</th>'
                 f'<td data-h="Factory"><span>{"<br>".join(factory_link(c) for c in cs)}</span></td>'
                 f'<td data-h="Where"><span>{"<br>".join(e(t) for t in dict.fromkeys(x[1] for x in facts[b]))}</span></td>'
                 f'<td data-h="Products">{len(ps)}</td><td data-h="Types">{e(", ".join(fm))}</td></tr>')
    chips = "".join(f'<button type="button" data-f="{e(f)}" aria-pressed="false">{e(f)}</button>' for f in FORMATS if any(f in p["formats"] for p in PRODUCTS))
    picks = "".join(f'<button type="button" data-pick="{e(b)}">{e(b)}</button>' for b in ("Round Lab", "Missha", "Tocobo", "Anua", "COSRX"))

    # brand by factory matrix of formats
    top = [c for c in KOREAN if len(F_BRANDS[c]) >= 3]
    cols = [f for f in FORMATS if any(f in p["formats"] for c in top for p in F_PRODUCTS[c])]
    count = lambda c, f: len({p["brand"] for p in F_PRODUCTS[c] if f in p["formats"]})
    big = max(count(c, f) for c in top for f in cols)
    m = "".join("<tr><th scope='row'>" + factory_link(c) + "</th>" + "".join(
        (lambda n: f'<td><span style="--s:{math.sqrt(n / big):.2f}">{n}</span></td>' if n else '<td class="none"><span>0</span></td>')(count(c, f)) for f in cols) + "</tr>" for c in top)
    matrix = f'<div class="scroll"><table class="matrix"><thead><tr><th scope="col">Factory</th>{"".join(f"<th scope=col>{e(f)}</th>" for f in cols)}</tr></thead><tbody>{m}</tbody></table></div>'

    ab = ""
    for p in PRODUCTS:
        for c in p["companies"]:
            if not COMPANY[c]["korea"] and p["brand"] != "Dr.Jart+":
                s = COMPANY[c]["sites"][0]
                lab = next(l for l in p["labels"] if s["duns"] in l["sites"])
                ab += f'<tr><th scope="row">{brand_link(p["brand"])}</th><td data-h="Product">{e(p["name"])}</td><td data-h="Factory">{e(COMPANY[c]["name"])}</td><td data-h="Where">{e(s["town"])}</td><td data-h="Label"><a href="{label_url(lab["setid"])}">{human(lab["date"], True)}</a></td></tr>'
    silent = [n for n, _ in DATA["silent"]]
    payload = json.dumps(dict(facts=facts, silent=silent), ensure_ascii=False).replace("</", "<\\/")

    body = f"""
<section class="hero"><div class="wrap">
<div class="ask">
<h1>Which factory makes your Korean sunscreen?</h1>
<p>In the US, sunscreen is a drug, so brands file each label with the government. About half name the factory. We read {META['scanned']:,} labels and found {META['brands']} brands made by {n_k} companies in Korea.</p>
<form class="find" role="search" onsubmit="return false"><label for="q">Brand or product</label><input id="q" type="search" autocomplete="off" spellcheck="false" placeholder="Round Lab"></form>
<div class="picks" aria-label="Examples">{picks}</div>
</div>
<div class="facts" id="facts" aria-live="polite"></div>
</div></section>

<section class="wrap block" id="brands">
<div class="head"><h2>Brands and their factories</h2><p id="count">{plural(len(BRANDS), 'brand')}</p></div>
<div class="chips" role="group" aria-label="Show one type">{chips}</div>
<table class="list brands"><thead><tr><th scope="col">Brand</th><th scope="col">Factory on the label</th><th scope="col">Where</th><th scope="col">Products</th><th scope="col">Types</th></tr></thead><tbody id="rows">{rows}</tbody></table>
<div class="none-found" id="none" hidden></div>
<button class="more" id="more" type="button" hidden>Show all {len(BRANDS)} brands</button>
</section>

<section class="wrap block" id="bemotrizinol">
<h2>New in the US: bemotrizinol</h2>
<p>The FDA added this filter in June 2026. {bemt_home()} <a class="go" href="{BEMT_PAGE}">See the label{'' if len(bemt_new()) == 1 else 's'}</a>.</p>
</section>

<section class="wrap block split" id="map">
<div><h2>Where they are</h2><p>Each dot is a town. The bigger the dot, the more brands its factories make. Addresses come from the FDA's own register of drug factories, checked on {human(REG['checked'])}.</p><p><a class="go" href="factories/">See all {n_k} companies and addresses</a></p></div>
{outline_map()}
</section>

<section class="wrap block" id="types">
<h2>What each factory already makes for the US</h2>
<p class="sub">Number of brands per type. Useful if you're looking for a manufacturer with a stick, cushion or mist already on US labels.</p>
{matrix}
</section>
{ask()}

<section class="wrap block" id="abroad">
<h2>Korean brand, North American factory</h2>
<p class="sub">These labels name a plant in the US rather than Korea. Several Dr.Jart+ products are also listed from HK Kolmar in Barrie, Canada, next to their Korean plants.</p>
<table class="list"><thead><tr><th scope="col">Brand</th><th scope="col">Product</th><th scope="col">Factory on the label</th><th scope="col">Where</th><th scope="col">Label</th></tr></thead><tbody>{ab}</tbody></table>
</section>

<section class="wrap block limits">
<h2>What a label can't tell you</h2>
<dl>
<div><dt>Anything without sunscreen</dt><dd>Toners, serums and ordinary creams aren't drugs in the US, so they aren't in these records.</dd></div>
<div><dt>The version sold in Korea</dt><dd>A US sunscreen can use a different formula, and possibly a different factory, from the one sold at home.</dd></div>
<div><dt>Factories nobody named</dt><dd>{e(join(silent))} have sunscreen labels on file that don't name a manufacturer.</dd></div>
<div><dt>Changes since the label was filed</dt><dd>Brands move factories. Every row links to the label it came from, with its date.</dd></div>
</dl>
</section>
<script type="application/json" id="data">{payload}</script>
"""
    page("index.html", "Which factory makes your Korean sunscreen? | " + SITE,
         f"Look up the factory behind {META['brands']} K-beauty sunscreen brands, from Round Lab to Missha, using the labels brands file with the US government.",
         body, ld={"@context": "https://schema.org", "@type": "Dataset", "name": "Factories named on US labels of Korean sunscreens",
                   "description": f"Brand, product, factory and town for {META['products']} sunscreen products made in Korea, read from {META['labels']} US drug labels.",
                   "url": BASE + "/", "dateModified": META["read"], "isAccessibleForFree": True,
                   "creator": {"@type": "Person", "name": "Byungwoong Yoo"},
                   "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + "/factories.csv"}},
         extra='<script src="assets/site.js"></script>')


def factories_index():
    items = ""
    for c in KOREAN:
        co, ps, bs = COMPANY[c], F_PRODUCTS[c], F_BRANDS[c]
        fm = [f for f in FORMATS if any(f in p["formats"] for p in ps)]
        used = [s for s in co["sites"] if any(s["duns"] in p["sites"] for p in ps)]
        addr = "".join(f'<li>{address(s["address"])}</li>' for s in used)
        cut = len(bs) > 9
        shown = [brand_link(b, "../") for b in (bs[:8] if cut else bs)]
        more = f' and <a class="nb" href="{c}.html">{len(bs) - 8} more</a>' if cut else ""
        head = f'<a href="{c}.html">{e(co["name"])}</a>' if c in F_PAGES else e(co["name"])
        items += (f'<li id="{c}"><h2>{head}</h2><div><p>{plural(len(bs), "brand")}, {plural(len(ps), "product")}. Types: {e(join(fm).lower())}.</p>'
                  f'<p>{", ".join(shown)}{more}</p></div><ul class="addr">{addr}</ul></li>')
    body = f"""
<section class="hero small"><div class="wrap"><div class="ask"><h1>Korean factories behind US sunscreens</h1>
<p>{len(KOREAN)} companies in Korea are named as the manufacturer on current US sunscreen labels. Addresses are from the FDA's register of drug factories, checked on {human(REG['checked'])}.</p></div></div></section>
<section class="wrap block"><ol class="companies">{items}</ol></section>
{ask("../")}
<section class="wrap block split"><div><h2>On the map</h2><p>Dots mark the town, not the exact building. A bigger dot means more brands.</p></div>{outline_map()}</section>
"""
    page("factories/index.html", f"Korean sunscreen manufacturers: {len(KOREAN)} factories named on US labels",
         f"Cosmax, Kolmar Korea, reBom and {len(KOREAN) - 3} more: addresses, brands and product types for every Korean company named as manufacturer on a US sunscreen label.", body, up="../")


def factory_page(c):
    co, ps, bs = COMPANY[c], F_PRODUCTS[c], F_BRANDS[c]
    used = [s for s in co["sites"] if any(s["duns"] in p["sites"] for p in ps)]
    fm = collections.Counter(p["formats"][0] for p in ps)
    kinds = join(plural(n, *COUNTED[f]) for f, n in fm.most_common())
    ty = collections.Counter(p["type"] for p in ps)
    how = {"Chemical": "chemical filters only", "Mineral": "mineral filters only", "Mineral and chemical": "both kinds"}
    filters = (f"All use {how[ps[0]['type']]}." if len(ty) == 1 and len(ps) > 1 else f"Of these, {join(f'{n} use' + ('s' if n == 1 else '') + ' ' + how[t] for t, n in ty.most_common())}." if len(ps) > 1 else "")
    sites = "".join(
        f'<tr><th scope="row">{e(s["registered"])}</th><td data-h="Address"><span>{address(s["address"])}</span></td>'
        f'<td data-h="Brands">{len({p["brand"] for p in ps if s["duns"] in p["sites"]})}</td><td data-h="Registered until">{human(s["until"])}</td></tr>' for s in used)
    also = ""
    if c == "cosmax":
        also = "<p>Cosmax USA in New Jersey is a separate plant and isn't counted here.</p>"
    if c == "kolmar-korea":
        also = "<p>HK Kolmar's plants in Canada and Pennsylvania are separate and aren't counted here.</p>"
    if c == "englewood-lab-korea":
        also = "<p>Englewood Lab, Inc. in New Jersey is a separate plant and isn't counted here.</p>"
    lead = f"{co['name']} is named as the manufacturer of {plural(len(ps), 'sunscreen product')} from {plural(len(bs), 'brand')} on current US labels."
    body = f"""
<section class="hero small"><div class="wrap"><div class="ask"><h1>Sunscreens made by {nb(co['name'])}</h1><p>{e(lead)}</p></div></div></section>
<section class="wrap block"><h2>Brands on its labels</h2><p class="names">{", ".join(brand_link(b, '../') for b in bs)}</p>
<p>That covers {e(kinds)}. {e(filters)}</p>{also}</section>
<section class="wrap block"><h2>{'Plants' if len(used) > 1 else 'Plant'}</h2>
<table class="list"><thead><tr><th scope="col">Registered name</th><th scope="col">Address</th><th scope="col">Brands</th><th scope="col">Registered until</th></tr></thead><tbody>{sites}</tbody></table></section>
<section class="wrap block"><h2>Products</h2>{product_table(ps, '../', 'brand')}</section>
{ask("../", "Making your own sunscreen in Korea?")}
<section class="wrap block"><p>Only products with US sunscreen filters appear in these records. {e(co['name'])} may make many other cosmetics that don't. <a href="../factories/">See the other factories</a>.</p></section>
"""
    page(f"factories/{c}.html", f"{co['name']}: {plural(len(bs), 'sunscreen brand')} it makes, from US labels",
         f"{lead} Includes {join(bs[:4])}. Plant address, product types and links to each label.", body, up="../")


def brand_page(b):
    ps, cs = BRANDS[b], brand_companies(b)
    ks = [c for c in cs if COMPANY[c]["korea"]]
    names = join(COMPANY[c]["name"] for c in cs)
    if len(cs) == 1:
        t = join(dict.fromkeys(SITES[s]["town"] for p in ps for s in p["sites"]))
        lead = f"US labels for {b} sunscreens name {names} in {t.replace(', ', ', ')} as the manufacturer."
    else:
        lead = f"US labels for {b} sunscreens name {[0, 1, 'two', 'three', 'four'][len(cs)]} manufacturers: {names}."
    parts = ""
    for c in cs:
        mine = [p for p in ps if c in p["companies"]]
        used = [s for s in COMPANY[c]["sites"] if any(s["duns"] in p["sites"] for p in mine)]
        others = [x for x in F_BRANDS[c] if x != b]
        same = ""
        if COMPANY[c]["korea"]:
            same = f'<p>Labels from {some([brand_link(x, "../") for x in others], 7)} name it too.</p>' if others else "<p>No other brand’s label in these records names it.</p>"
        parts += (f'<li><h3>{factory_link(c, "../")}</h3><div><p>{plural(len(mine), "product")}: {e(some([p["name"] for p in mine], 4))}.</p>{same}</div>'
                  f'<ul class="addr">{"".join(f"<li>{address(s["address"])}</li>" for s in used)}</ul></li>')
    rows = "".join(
        f'<tr><th scope="row">{e(p["name"])}</th><td data-h="SPF">{l["spf"] or "not stated"}</td><td data-h="Plant">{e(plants(l["sites"]))}{(" with " + e(join(l["others"]))) if l["others"] else ""}</td>'
        f'<td data-h="Filed by">{e(l["labeler"])}</td><td data-h="Label"><a href="{label_url(l["setid"])}">{human(l["date"])}</a></td></tr>'
        for p in ps for l in sorted(p["labels"], key=lambda l: l["date"], reverse=True)[:6])
    cut = sum(max(0, len(p["labels"]) - 6) for p in ps)
    note = f"<p class='after'>{plural(cut, 'more label')} for other shades of the same products {'is' if cut == 1 else 'are'} not shown.</p>" if cut else ""
    un = DATA["unnamed"].get(b)
    if un:
        note += f"<p class='after'>{plural(un, 'other current US label')} from {e(b)} {'does' if un == 1 else 'do'}n't name a manufacturer.</p>"
    if b == "Round Lab":
        note += f'<p class="after">One of the UVLOCK creams lists bemotrizinol, the filter the FDA added in 2026. <a href="../{BEMT_PAGE}">See which one</a>.</p>'
    body = f"""
<section class="hero small"><div class="wrap"><div class="ask"><h1>Who makes {nb(b)} sunscreen?</h1><p>{e(lead)}</p></div></div></section>
<section class="wrap block"><h2>{'Factories' if len(cs) > 1 else 'Factory'}</h2><ol class="companies">{parts}</ol></section>
<section class="wrap block"><h2>Products</h2>{product_table(ps, '../')}</section>
<section class="wrap block"><h2>The labels</h2><p class="sub">Read on {human(META['read'])}. The date is when the current version of the label took effect.</p>
<table class="list"><thead><tr><th scope="col">Product</th><th scope="col">SPF</th><th scope="col">Plant named</th><th scope="col">Label filed by</th><th scope="col">Official label</th></tr></thead><tbody>{rows}</tbody></table>{note}
<p class="after">This covers products sold in the US with sunscreen filters. {e(b)} products sold elsewhere, or without SPF, may come from other factories.</p></section>
"""
    page(f"brands/{slug(b)}.html", f"Who makes {b} sunscreen? The factory on its US label", f"{lead} See each product, the plant address and the official label.", body, up="../")


def check_page():
    ex = next(p for p in PRODUCTS if p["brand"] == "Round Lab" and len(p["companies"]) > 1)
    u = label_url(ex["labels"][0]["setid"])
    body = f"""
<section class="hero small"><div class="wrap"><div class="ask"><h1>Check any sunscreen's factory yourself</h1><p>It takes about a minute, and works for every brand that sells sunscreen in the US.</p></div></div></section>
<section class="wrap block prose">
<ol class="steps">
<li><h2>Search DailyMed</h2><p>Type the brand and the word sunscreen at <a href="https://dailymed.nlm.nih.gov/dailymed/">dailymed.nlm.nih.gov</a>, the US National Library of Medicine's label library.</p></li>
<li><h2>Open the last section of the label</h2><p>Scroll down to Ingredients and Appearance and click it. It stays closed until you do.</p></li>
<li><h2>Find the Establishment table</h2><p>It sits at the bottom of that section. Look for the row with the word manufacture. That's the factory. Rows that only say label, pack or analysis are other companies in the chain. <a href="{u}">This Round Lab label</a> is an example. No table means the label doesn’t name a factory.</p></li>
<li><h2>Look up the address</h2><p>Search the factory's name in the <a href="{REG['source']}">FDA establishment register</a> to see where it is and how long its registration runs.</p></li>
</ol>
<h2>How this site does it</h2>
<p>We take every current US listing that uses a sunscreen filter, open its label and read the companies marked as manufacturer. On {human(META['read'])} that was {META['scanned']:,} labels. {META['named']:,} of them name a manufacturer, and {META['labels']} name a plant we could place in Korea from its registered address.</p>
<p>We group shades of one product together, tidy the capital letters, and match company names to brand names by hand. Bulk ingredients, pain patches and listings that have ended are left out.</p>
<p>You can <a href="factories.csv">download the table as CSV</a> or read <a href="{REPO}">the code</a>.</p>
</section>
"""
    page("check-a-label.html", "How to find out which factory made a sunscreen", "Four steps to find the manufacturer on any US sunscreen label, using DailyMed and the FDA register.", body)


def find_page():
    n = len(KOREAN)
    body = f"""
<section class="hero small"><div class="wrap"><div class="ask"><h1>Find a factory in Korea for your sunscreen</h1>
<p>Tell us what you want to make. We ask Korean factories in Korean, then write back to you in English.</p>
<p><a class="button" href="{FORM}">Tell us about your product</a></p>
<p class="small-print"><span class="nb">Seven questions on a Google form.</span> <span class="nb">No account needed.</span></p></div></div></section>
<section class="wrap block"><h2>What you get back</h2>
<dl class="rows">
<div><dt>Up to three factories</dt><dd>We start from the {n} companies on this site and look further if none of them fits.</dd></div>
<div><dt>Their answers in English</dt><dd>Smallest order they accept, price, and how long it takes. If a factory doesn’t reply, we tell you that too.</dd></div>
<div><dt>Where each one stands with the FDA</dt><dd>Address, how long its registration runs, and which US sunscreen labels already name it.</dd></div>
</dl></section>
<section class="wrap block"><h2>What happens after you send it</h2>
<ol class="steps">
<li><h3>We reply by email within five working days</h3><p>We say whether we can help and ask about anything that’s missing.</p></li>
<li><h3>You decide</h3><p>We agree on the work and any cost by email before we contact a factory for you.</p></li>
<li><h3>We ask the factories</h3><p>You get their answers in one English document, with a contact address for each factory that replied.</p></li>
</ol></section>
<section class="wrap block limits"><h2>Cost and limits</h2>
<dl>
<div><dt>Asking is free</dt><dd>Nothing is charged through the form. We plan to charge $149 for each search later, and we’ll always tell you the price first.</dd></div>
<div><dt>We work by email</dt><dd>No phone or video calls, so you get everything in writing.</dd></div>
<div><dt>Who we are</dt><dd>A small independent project in Seoul. We’re not a factory, and no factory pays us to be listed or recommended.</dd></div>
<div><dt>What we can’t promise</dt><dd>A factory may turn down your order. We don’t test formulas, arrange shipping or give legal advice on selling sunscreen in your country.</dd></div>
<div><dt>Your details</dt><dd>Google Forms stores your answers for us. We use them only to reply to you, and we don’t give your name or email to a factory unless you agree. Reply to our email if you want them deleted.</dd></div>
</dl></section>
<section class="wrap block"><p><a class="button" href="{FORM}">Tell us about your product</a></p></section>
"""
    page("find-a-factory.html", "Find a sunscreen manufacturer in Korea for your brand", "Tell us what you want to make. We ask Korean sunscreen factories about minimum order, price and timing, and reply to you in English.", body)


BEMT_PAGE = "bemotrizinol-korean-sunscreens.html"


BEMT = json.loads((ROOT / "data/bemotrizinol.json").read_text())
BEMT_NAMES = json.loads((ROOT / "data/bemotrizinol_names.json").read_text())
ROUND_LAB_BEMT = "611c9682-d3ef-67e2-e063-6394a90a5056"
WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


def bemt_new():
    """Korean products with a label since the FDA's change: {(brand, product): [labels, newest first]}"""
    unknown = [l["setid"] for l in BEMT["labels"] if l["setid"] not in BEMT_NAMES]
    if unknown:
        raise SystemExit(f"Add these labels to data/bemotrizinol_names.json first: {unknown}")
    stale = [l["setid"] for l in BEMT["labels"] if BEMT_NAMES[l["setid"]][0].endswith("-old") and l["date"] >= "20260601"]
    if stale:
        raise SystemExit(f"These labels are sorted as old but were updated since June 2026. Sort them again: {stale}")
    out = collections.OrderedDict()
    for l in BEMT["labels"]:
        if BEMT_NAMES[l["setid"]][0] == "korea-new":
            out.setdefault(tuple(BEMT_NAMES[l["setid"]][1:]), []).append(l)
    return out


def bemt_home():
    new = bemt_new()
    brands = list(dict.fromkeys(b for b, _ in new))
    if len(new) == 1:
        return "We’ve found one Korean sunscreen label that lists it since then, for a new Round Lab UVLOCK cream."
    return f"We’ve found {WORDS[len(new)] if len(new) < 10 else len(new)} Korean sunscreens that list it on a US label since then, from {join(brand_link(b) for b in brands)}."


def bemt_page():
    """Which US labels list bemotrizinol, the filter the FDA added in June 2026."""
    d, names, new = BEMT, BEMT_NAMES, bemt_new()
    pct = lambda x: f"{x:g}%"
    share = lambda l: pct(next(a[2][4] for a in l["products"][0]["actives"] if a[1] == d["unii"]))
    makers = {"689135085": "STC Nara", "557795360": "Eyesome", "688276187": "LG Household &amp; Health Care"}
    maker = lambda l: factory_link(SITES[l["makers"][0][1]]["company"]) if l["makers"] and l["makers"][0][1] in SITES else makers.get(l["makers"][0][1], e(l["makers"][0][0])) if l["makers"] else "Not named"

    def group(k):
        out = collections.OrderedDict()
        for l in d["labels"]:
            if names[l["setid"]][0] == k:
                out.setdefault(tuple(names[l["setid"]][1:]), []).append(l)
        return out
    hit = next(l for l in d["labels"] if l["setid"] == ROUND_LAB_BEMT)
    old, others = group("korea-old"), group("other-new")
    start = hit["products"][0]["start"]
    link = lambda ls: f'<a href="{label_url(ls[0]["setid"])}">{human(ls[0]["date"])}</a>'

    def mix(l):
        acts = sorted(l["products"][0]["actives"], key=lambda a: (a[1] != d["unii"], a[0]))
        t = [f'<span class="nb">{e(a[0].lower())} {pct(a[2][4])}</span>' for a in acts]
        if acts[0][1] == d["unii"]:
            t[0] = f"<strong>{t[0]}</strong>"
        t[0] = re.sub(r'(<span class="nb">)(\w)', lambda m: m[1] + m[2].upper(), t[0], count=1)
        return ", ".join(t)
    spf = lambda l: re.search(r"SPF\s?(\d+)", l["products"][0]["name"], re.I)[1]
    versions = "".join(
        f'<tr><th scope="row">SPF {spf(l)}{" with bemotrizinol" if l is hit else ""}</th><td data-h="Active"><span>{mix(l)}</span></td>'
        f'<td data-h="Factory">{maker(l)}</td><td data-h="Label">{link([l])}</td></tr>' for l in [hit] + d["compare"])
    old_rows = "".join(
        f'<tr><th scope="row">{brand_link(b)}</th><td data-h="Product">{e(n)}</td><td data-h="Bemotrizinol">{share(ls[0])}</td><td data-h="Factory">{maker(ls[0])}</td><td data-h="Label">{link(ls)}</td></tr>'
        for (b, n), ls in old.items())
    other_rows = "".join(
        f'<tr><th scope="row">{nb(b)}</th><td data-h="Product">{e(n)}</td><td data-h="Bemotrizinol">{share(ls[0])}</td><td data-h="Label">{link(ls)}</td></tr>'
        for (b, n), ls in others.items())
    left = sum(names[l["setid"]][0] == "other-old" for l in d["labels"])
    store = names["_round_lab_store"]
    shop = '<a href="https://roundlab.com/products/birch-moisturizing-uv-sunscreen">Round Lab’s US store</a>'
    shop = (f"On {human(store['checked'])}, {shop} listed bemotrizinol for its SPF 50 cream." if store["lists_bemotrizinol"]
            else f"On {human(store['checked'])}, {shop} listed avobenzone, homosalate and octisalate for its SPF 50 cream.")
    n = len(new)
    if n == 1:
        sold = "Round Lab’s US store sells it." if store["lists_bemotrizinol"] else "We haven’t confirmed that any store sells it yet."
        lead = f"One so far, going by the labels. A new Birch Juice UVLOCK cream from {brand_link('Round Lab')} lists {share(hit)} bemotrizinol and names Cosmax as the factory. {sold}"
        desc = f"A Round Lab Birch Juice UVLOCK cream is the first Korean sunscreen we found with {share(hit)} bemotrizinol on a US label since the FDA added the filter. How to tell it from the older versions."
        found = ""
    else:
        count = (WORDS[n] if n < 10 else str(n))
        who = list(dict.fromkeys(b for b, _ in new))
        lead = f"{count.capitalize()} so far, going by the labels: {'from' if len(who) > 1 else 'all from'} {join(brand_link(b) for b in who)}. A label doesn’t show that a store sells the product yet."
        desc = f"{count.capitalize()} Korean sunscreens list bemotrizinol on a US label since the FDA added the filter in June 2026: {join(who)}. Factory, share and official label for each."
        rows = "".join(
            f'<tr><th scope="row">{brand_link(b)}</th><td data-h="Product">{e(p)}</td><td data-h="Bemotrizinol">{share(ls[0])}</td><td data-h="Factory">{maker(ls[0])}</td><td data-h="Label">{link(ls)}</td></tr>'
            for (b, p), ls in new.items())
        found = f"""
<section class="wrap block"><h2>Korean sunscreens that list it</h2>
<table class="list"><thead><tr><th scope="col">Brand</th><th scope="col">Product</th><th scope="col">Bemotrizinol</th><th scope="col">Factory on the label</th><th scope="col">Official label</th></tr></thead><tbody>{rows}</tbody></table></section>
"""
    body = f"""
<section class="hero small"><div class="wrap"><div class="ask"><h1>Which Korean sunscreens have bemotrizinol in the US?</h1>
<p>{lead}</p></div></div></section>
{found}
<section class="wrap block"><h2>Round Lab has three UVLOCK creams on file</h2>
<p>The names are almost the same, so read the Drug Facts panel on the box. If bemotrizinol isn’t among the active ingredients, it’s one of the other two. {shop}</p>
<table class="list"><thead><tr><th scope="col">Version</th><th scope="col">Active ingredients</th><th scope="col">Factory on the label</th><th scope="col">Official label</th></tr></thead><tbody>{versions}</tbody></table>
<p class="after">The label with bemotrizinol gives {human(start)} as the date its marketing starts.</p></section>

<section class="wrap block"><h2>Older labels from Korea that list it</h2>
<p>K-beauty used this filter long before the US allowed it. These labels were filed before June\u00a02026, some of them more than ten years ago. A label can stay on file after a product is gone, so don’t read this as a shopping list.</p>
<table class="list"><thead><tr><th scope="col">Brand</th><th scope="col">Product</th><th scope="col">Bemotrizinol</th><th scope="col">Factory on the label</th><th scope="col">Official label</th></tr></thead><tbody>{old_rows}</tbody></table></section>

<section class="wrap block"><h2>What changed in 2026</h2>
<dl class="rows">
<div><dt>What the FDA did</dt><dd>It added bemotrizinol to the sunscreen ingredients it allows, at up to 6%. The <a href="https://www.accessdata.fda.gov/drugsatfda_docs/omuf/Order/OTC000039_Final_Administrative_Order.pdf">order</a> came out in June and took effect on {human("20260809")}.</dd></div>
<div><dt>Other names for it</dt><dd>BEMT, Tinosorb S and Parsol Shield. Several of the Korean labels above write it out as <span class="nb">bis-ethylhexyloxyphenol</span> methoxyphenyl triazine.</dd></div>
<div><dt>The version sold in Korea</dt><dd>It can be a different formula under the same name. Check the ingredient list on the pack you’re buying.</dd></div>
<div><dt>What a label doesn’t prove</dt><dd>A filed label isn’t FDA approval, and it doesn’t show that the product is in stores.</dd></div>
</dl></section>

<section class="wrap block"><h2>Other brands with it on a US label</h2>
<p>We found {len(others)} more products with labels from August 2026 or later. Neutrogena and Aveeno use 6%, the most the FDA allows.</p>
<table class="list"><thead><tr><th scope="col">Brand</th><th scope="col">Product</th><th scope="col">Bemotrizinol</th><th scope="col">Official label</th></tr></thead><tbody>{other_rows}</tbody></table></section>
{ask("", "Making a bemotrizinol sunscreen in Korea?")}

<section class="wrap block"><h2>How we looked</h2>
<p>On {human(d["read"])} we searched DailyMed by the code the FDA gives this ingredient, which finds it under any name. That returned {len(d["labels"])} labels. {left} aren’t shown: they were filed before June\u00a02026, and they’re either from other countries or from a company we couldn’t place. You can see <a href="{REPO}/blob/main/data/bemotrizinol.json">all {len(d["labels"])} on GitHub</a>.</p></section>
"""
    page(BEMT_PAGE, "Korean sunscreens with bemotrizinol in the US: what the labels show",
         desc, body, read=d["read"])


def csv():
    q = lambda s: '"' + str(s).replace('"', '""') + '"'
    lines = ["brand,product,type,us_filters,spf,factory,plant_registered_name,town,country,label_filed_by,label_date,label_url"]
    for p in PRODUCTS:
        for l in p["labels"]:
            for s in l["sites"]:
                st, co = SITES[s], COMPANY[SITES[s]["company"]]
                country = "South Korea" if co["korea"] else ("Canada" if "Canada" in st["address"] else "United States")
                d = l["date"]
                lines.append(",".join(map(q, [p["brand"], p["name"], p["formats"][0], "; ".join(a.lower() for a in p["actives"]), l["spf"] or "", co["name"], st["registered"], st["town"], country, l["labeler"], f"{d[:4]}-{d[4:6]}-{d[6:]}", label_url(l["setid"])])))
    (OUT / "factories.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    home()
    factories_index()
    for c in F_PAGES:
        factory_page(c)
    for b in B_PAGES:
        brand_page(b)
    check_page()
    find_page()
    bemt_page()
    csv()
    urls = [""] + ["factories/"] + [f"factories/{c}.html" for c in F_PAGES] + [f"brands/{slug(b)}.html" for b in B_PAGES] + ["check-a-label.html", "find-a-factory.html", BEMT_PAGE]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
        f"<url><loc>{BASE}/{u}</loc><lastmod>{BEMT['read'] if u == BEMT_PAGE else META['read']}</lastmod></url>" for u in urls) + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    # Google Search Console ownership file. Keep it: deleting it drops the verified status.
    (OUT / GSC_FILE).write_text(f"google-site-verification: {GSC_FILE}")
    print(len(urls), "pages;", len(F_PAGES), "factories,", len(B_PAGES), "brands with a page;", len(BRANDS), "brands,", len(KOREAN), "Korean companies")


if __name__ == "__main__":
    main()
