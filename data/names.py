"""Turn raw FDA listing names into readable brand and product names.

BRANDS: (labeler pattern, listing-name pattern, brand shown). First match wins. When neither the listing
name nor the label states a consumer brand, the labeler's own company name is shown instead.
"""
import re

BRANDS = [
    (r"Founders|ENGLEWOOD", r"^anua", "Anua"), (r"BENOW", r"", "numbuzin"), (r"TIRTIR|COSMAX USA", r"^tirtir", "TIRTIR"),
    (r"Melixir", r"", "Melixir"), (r"ARSN", r"", "Baloom"),
    (r"", r"^missha", "Missha"), (r"ABSORBLAB", r"", "celimax"), (r"ABT ASIA", r"", "Bombee"),
    (r"^Adapt", r"^fully", "Fully"), (r"^Adapt", r"^obge", "OBgE"), (r"ADMTMAX", r"", "d'Alba"),
    (r"Aekyung", r"", "AGE20's"), (r"Asia Master", r"axis", "AXIS-Y"), (r"ATOMY", r"", "Atomy"),
    (r"BAREUNPLAN", r"", "DewyVita"), (r"BEAUTYINSIDE", r"", "Esfolio"), (r"Beautyselection", r"", "Biodance"),
    (r"BETTER INVENTION", r"", "Mistine"), (r"BLUEZONWIDE", r"", "OrgaPlus"), (r"BONNE", r"", "Touch in Sol"),
    (r"BR PHARM", r"", "Vitaran"), (r"CELINA", r"", "Minicell"), (r"Cellarkbio", r"", "PRVWORA"),
    (r"Olive Young", r"bring green", "Bring Green"), (r"CLIO", r"goodal", "Goodal"), (r"Cosmocos", r"", "Danahan"),
    (r"DEAR U", r"", "Bubble and Co"), (r"Dermaesthetics", r"", "Dermaesthetics"), (r"DEWYTREE", r"", "Dewytree"),
    (r"DFS", r"haruharu", "Haruharu Wonder"), (r"DONGDONG", r"", "Lebelage"), (r"EADEM", r"", "Eadem"),
    (r"Enhance B", r"", "Dr.Rosa"), (r"Enprani", r"holika", "Holika Holika"), (r"ENS KOREA", r"", "Whamisa"),
    (r"ESTEE LAUDER", r"", "Estée Lauder"), (r"Eva Claire", r"", "Eva Claire"), (r"FEELFREE", r"", "Solmed"),
    (r"Firstmarket", r"", "Mania Holic"),
    (r"", r"babience", "Babience"), (r"", r"^belif", "belif"), (r"", r"^gangnam", "Gangnam Glow"),
    (r"", r"^isa knox", "Isa Knox"), (r"", r"^o ?hui", "O HUI"), (r"", r"^thefaceshop", "The Face Shop"),
    (r"", r"^dominas", "Dominas"), (r"", r"^sum ?37", "su:m37°"), (r"AVON|LG H", r"^avon|^anew|^beyond glow", "Avon"),
    (r"Forest Avenue", r"", "Menokin"), (r"FOURCOMPANY", r"", "Abib"), (r"GOWOONSESANG", r"", "Dr.G"),
    (r"GPNY", r"jmsolution", "JMsolution"), (r"Hankook", r"", "TONEfit SUN"), (r"Have & Be", r"", "Dr.Jart+"),
    (r"Hugel", r"", "Wellage"), (r"Inel", r"", "IPKN"), (r"Innisfree", r"", "innisfree"), (r"ISNTREE", r"", "Isntree"),
    (r"IUNIK", r"", "iUNIK"), (r"Jellycup", r"", "Puttisu"), (r"Jungsaemmool", r"", "Jungsaemmool"),
    (r"KONAD", r"", "Tibena"), (r"KOREATECH", r"", "Kahi"), (r"KSISTERS", r"", "Jung Beauty"),
    (r"KW ABSC", r"", "CLE"), (r"LAP USA", r"", "Lapcos"), (r"Leegeehaam", r"", "Dr.Ceuracle"),
    (r"LIFE WITH", r"", "P.CALM"), (r"Liz Corp", r"", "Liz Corporation"), (r"MACROMOTION", r"", "Macromotion"),
    (r"MAGNIF", r"", "UV Defense me."), (r"MANTONG", r"", "Tosowoong"), (r"MAX HUBER", r"", "La Mer"), (r"Meebak", r"", "Meebak"),
    (r"MIDHA", r"", "Midha"), (r"Moments", r"beplain", "beplain"), (r"MONOGLOT", r"", "Elroel"),
    (r"NAMIN", r"", "Stellar Bloom"), (r"NATURE REPUBLIC", r"", "Nature Republic"), (r"NeoPharm", r"", "Derma:B"),
    (r"Olive International", r"", "Sungboon Editor"), (r"ONEAND", r"", "heimish"), (r"Oracle", r"", "Dr.Oracle"),
    (r"PERENNEBELL", r"", "Some By Mi"), (r"PFD", r"", "Mizon"), (r"Pharmaresearch", r"", "Rejuran"),
    (r"PICTON", r"", "Tocobo"), (r"Proso", r"", "NIDA"), (r"RBGROUP", r"", "RBGROUP"),
    (r"Revlon", r"elizabeth arden", "Elizabeth Arden"), (r"SEORIN", r"", "Round Lab"),
    (r"SKINIDEA", r"", "Medi-Peel"), (r"skinnplus", r"", "skinnplus"), (r"Sundoesmatter", r"", "Sun Does Matter"),
    (r"THANK YOU FARMER", r"", "Thank You Farmer"), (r"Torriden", r"", "Torriden"), (r"UCL", r"", "Accoje"),
    (r"WELCOS", r"", "Frudia"), (r"Wintech", r"", "BaseLife"), (r"Youngwon", r"", "Medifordear"),
]

# Brand text to cut from the front of a listing name once the brand has its own column.
STRIP = (r"^(anua|numbuzin 9|tirtir|baloom|missha|celimax|bombee|fully|obge|d'?alba|age20s|axis-y|atomy|dewyvita|esfolio|biodance|mistine|orgaplus|"
         r"touch in sol|vitaran|minicell|prvwora|bring green|goodal|danahan|bubble and co|dewytree|"
         r"haruharu wonder|lebelage|eadem|dr\.? ?rosa|holika holika|whamisa|estee lauder|eva claire|solmed|mania holic|"
         r"babience|belif|gangnam glow|isa knox|o ?hui|thefaceshop|dominas|sum ?37|avon|menokin|abib|dr\.g|jmsolution|"
         r"tonefitsun|dr\.jart|wellage|ipkn|innisfree|isntree|jungsaemmool|tibena|kahi|cle|lapcos|"
         r"dr\.ceuracle|p\.calm|uv defense me\.|tosowoong|la mer|midha|beplain|elroel|stellar bloom|derma ?b|sungboon editor|"
         r"heimish|dr\.oracle|some by mi|mizon|rejuran|tocobo|nida|elizabeth arden|round lab|mdp|sun does matter|"
         r"thank ?you farmer|accoje|frudia|baselife|medifordear)\b[\s:.-]*")

# Shades of one product are one product. Applied before title-casing.
SHADES = [
    (r"^(signature essence )(cover )?(pact )?intense cover( mini)?\b.*$", r"signature essence cover pact intense cover\4"),
    (r"^(m perfect cover bb)\b.*$", r"\1"), (r"^(snail repair intensive bb)\b.*$", r"\1"),
    (r"^(essential skin nuder (?:longwear )?cushion)\b.*$", r"\1"), (r"^(ccc)\b.*$", r"\1 cream"),
    (r"^(premium beauty balm)\b.*$", r"\1"), (r"^(ultimate cover cc cushion compact)\b.*$", r"\1"),
    (r"^(cushion cc total cover)\b.*$", r"\1"), (r"^(dewy tinted sunscreen glow tube)\b.*$", r"\1"),
    (r"^(moist and firm beauty balm)\b.*$", r"\1"), (r"^(v10 hyal lip sun protector)\b.*$", r"\1"),
    (r"^(ultra pure sun ex)\b.*$", r"\1 stick"), (r"^(sun bouncy glow lip balm)\b.*$", r"\1"), (r"^(365 bb sunscreen)\b.*$", r"\1"), (r"\s*twin pack$", ""), (r"\s*pack of 2$", ""),
    (r"^(.*)\b(?:sun )?screen ?lotion 50g$", r"\1sunscreen lotion"),
]

FIX = {  # listing name (lower case, brand removed) -> cleaned name
    "glow dewy hdrating sunscreen": "Glow Dewy Hydrating Sunscreen", "derma calming sun": "Derma Calming Sun Stick",
    "sun": "Sun Stick", "airy sun stick smooting bar": "Airy Sun Stick Smoothing Bar",
    "urban shade invisible smoothing pore sunstic sun stick": "Urban Shade Invisible Smoothing Pore Sun Stick",
    "uv sun ultra shield sun sunscreen lotion": "UV Sun Ultra Shield Sunscreen Lotion", "photoage guard": "PhotoAge Guard",
    "airy fit sun sticks": "Airy Fit Sun Stick", "peptide 9 bio sun pro": "Peptide 9 Bio Sun Stick Pro",
    "birch juice moisturizing uvlock": "Birch Juice Moisturizing UVLOCK Sunscreen",
    "sun project moisture": "Sun Project Moisture Sun Cream", "sun project moisture sun": "Sun Project Moisture Sun Cream",
    "sun project soothing": "Sun Project Soothing Sun", "sun project rice tinted mineral sunscreen": "Sun Project Rice Tinted Mineral Sun Cream",
    "puttisu": "Sun Cushion", "nad bio super defense glow sunscreen": "No.9 NAD Bio Super Defense Glow Sunscreen", "uv defense face sunscreen": "UV Defense Face Crystal Sunscreen Stick",
    "uv defense face mineral": "UV Defense Face Mineral Sunscreen Lotion", "uv defense face moisturizer": "UV Defense Face Moisturizer Sunscreen",
    "dive in 5d hyaluronic acid sun serum": "Dive In 5D Hyaluronic Acid Sun Serum", "dive in 5d hyaluronic acid sunscreen": "Dive In 5D Hyaluronic Acid Sunscreen",
    "every day real sun stick uv": "Every Day Real Sun Stick", "always real sun block uv": "Always Real Sun Block",
    "serve and prime sunscreen": "Serve & Prime Sunscreen Stick", "eight hour hydraplay": "Eight Hour HydraPlay",
    "begins by jungsaemmool blue chamomile hyaluronic acid airy sun stick": "BeginS Blue Chamomile Hyaluronic Acid Airy Sun Stick",
    "begins by jungsaemmool blue chamomile hyaluronic acid aqua sunscreen": "BeginS Blue Chamomile Hyaluronic Acid Aqua Sunscreen",
    "cicapair soothing color correcting treatment cica complex": "Cicapair Soothing Color Correcting Treatment",
    "no poreblem airbrushed primer": "No Poreblem Airbrushed Primer",
    "beta-glucan mild sunscreen": "Beta-Glucan Mild Sunscreen", "california aloe fresh pow dery sun": "California Aloe Fresh Powdery Sun Stick",
    "camo drops": "Cicapair Tiger Grass Camo Drops", "sunscreen": "Sunscreen",
    "cicapair soothing color correcting treatment cica complex broad spectrum spf 40": "Cicapair Color Correcting Treatment",
    "cicapair tiger grass color correcting treatment": "Cicapair Color Correcting Treatment",
    "ultimate suncare": "Ultimate Suncare", "every sun day ultra-sheer priming sunscreen stick": "Every Sun Day Ultra-Sheer Priming Sunscreen Stick",
}
# Korean brands seen only on sunscreen labels that name no manufacturer at all.
SILENT = [("COSRX", r"cosrx"), ("SKIN1004", r"skin1004"), ("Purito", r"purito"), ("Etude", r"etude"), ("Laneige", r"laneige"),
          ("Sulwhasoo", r"sulwhasoo"), ("Hera", r"\bhera\b"), ("IOPE", r"\biope\b"), ("Medicube", r"medicube"), ("AprilSkin", r"aprilskin"),
          ("Cell Fusion C", r"cell fusion c"), ("ma:nyo", r"manyo"), ("Goongbe", r"goongbe"), ("KraveBeauty", r"krave"), ("Espoir", r"espoir"),
          ("Neogen", r"neogen"), ("Scinic", r"scinic")]
# Brands whose labels also come from the overseas plants in registry.json.
ABROAD_OK = {"Anua", "numbuzin", "TIRTIR", "Melixir", "Baloom", "Dr.Jart+", "Isa Knox", "O HUI"}
SMALL = {"and", "in", "of", "the", "by", "for", "to", "with"}
KEEP = {"365": "365", "pa": "", "nad": "NAD", "pdrn": "PDRN", "spf": "SPF", "uv": "UV", "bb": "BB", "cc": "CC", "ccc": "CCC", "egf": "EGF", "fgf": "FGF", "dna": "DNA",
        "r.e.d": "R.E.D", "v10": "V10", "uvlock": "UVLOCK", "ex": "EX", "5d": "5D", "rx": "RX", "v.3": "V.3", "s7": "S7",
        "lxnew": "LXNEW", "bbegins": "BeginS"}


def brand(labeler, listing):
    for lp, np, name in BRANDS:
        if re.search(lp, labeler or "", re.I) and re.search(np, listing or "", re.I):
            return name
    return None


def product(listing):
    s = re.sub(r"\s+", " ", listing or "").strip()
    s = re.sub(STRIP, "", s, flags=re.I).strip() or s
    low = s.lower()
    low = re.sub(r"\bbroad spectrum\b|\bspf ?\d+\b\+?( plus)?", "", low)
    low = re.sub(r"\s+", " ", low).strip(" -.,")
    for a, b in SHADES:
        low = re.sub(a, b, low)
    low = re.sub(r"\bsun ?screen\b", "sunscreen", low)
    low = re.sub(r"\bsun ?stick\b", "sun stick", low)
    low = re.sub(r"\bsun ?cream\b", "sun cream", low)
    low = re.sub(r"\bsun ?gel\b", "sun gel", low)
    low = re.sub(r"sunscreen sunscreen", "sunscreen", low).strip(" -.,")
    if low in FIX:
        return FIX[low]
    out = []
    for i, w in enumerate(low.split(" ")):
        out.append(KEEP.get(w) or (w if (w in SMALL and i) else "-".join(p[:1].upper() + p[1:] for p in w.split("-"))))
    return " ".join(out)


def fmt(form, listing):
    n = (listing or "").lower()
    if "cushion" in n or " pact" in n or form == "SPONGE":
        return "Cushion"
    if form == "STICK" or "stick" in n:
        return "Stick"
    if re.search(r"\blip\b", n) or form == "LIPSTICK":
        return "Lip"
    if form == "SPRAY" or re.search(r"\bmist\b", n):
        return "Mist"
    if form == "POWDER" or "powder" in n.split():
        return "Powder"
    if re.search(r"\bbb\b|beauty balm|\bcc\b|\bccc\b|color correcting|camo drops|foundation|primer", n) and "sunscreen" not in n:
        return "Makeup base"
    return "Cream or lotion"
