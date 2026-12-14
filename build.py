#!/usr/bin/env python3
"""
build.py: φτιάχνει όλες τις σελίδες του site από το content.json.

Τρέξε:  python3 build.py      (θέλει μόνο την Python, τίποτα άλλο)

Τι φτιάχνει:
  - την αρχική, /<slug>/ για κάθε οδηγό, /kategoria/<slug>/ για κάθε κατηγορία,
    /cookies/ και 404.html
  - sitemap.xml και robots.txt για τις μηχανές αναζήτησης, feed.xml για το RSS
  - _headers, με τις ρυθμίσεις προστασίας που στέλνει το Cloudflare σε κάθε επισκέπτη

Τα κείμενα ΔΕΝ είναι εδώ. Είναι στο content.json.
Τα χρώματα και η κίνηση είναι στον φάκελο emfanisi/ (δες το README.md).

Με ποια σειρά διαβάζεται: 1. ρυθμίσεις, 2. μικρά εργαλεία, 3. κομμάτια που έχουν όλες
οι σελίδες, 4. οι σελίδες, 5. τα αρχεία για μηχανές, 6. έλεγχοι, 7. η εκτέλεση.
"""
import base64
import hashlib
import html
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime

# ---------------------------------------------------------------- 1. Ρυθμίσεις

ROOT = os.path.dirname(os.path.abspath(__file__))  # ο φάκελος όπου βρίσκεται αυτό το αρχείο
with open(os.path.join(ROOT, "content.json"), encoding="utf-8") as fh:
    C = json.load(fh)
NAME = C["name"]            # το όνομα του site: αλλάζει μόνο στο content.json
SITE = C["site"].rstrip("/")
LANGS = C["languages"]
PUBLIC = C.get("public", False)               # False: noindex παντού, κλειστό robots.txt, ταινία «δοκιμαστική έκδοση»
AFFILIATE = C.get("affiliate_enabled", False)  # False: οι θέσεις affiliate δεν εμφανίζονται καθόλου
CATS = {c["slug"]: c for c in C["categories"]}
GUIDES = C["guides"]

# Τα τρία προϊόντα του 3D ραφιού στην αρχική, με τη σειρά τους από πάνω προς τα κάτω.
# Ο οδηγός που έχει "shelf": "sun" ανοίγει από το αντηλιακό. Αν κανένας οδηγός δεν έχει
# ένα προϊόν, το προϊόν ανοίγει την κατηγορία που γράφει εδώ.
SHELF_CAT = {"sun": "ilios", "b3": "systatika", "baby": "moro"}

# Φάκελοι που υπάρχουν ήδη. Κανένας οδηγός δεν μπορεί να έχει τέτοιο slug.
RESERVED = {"assets", "rafia", "emfanisi", "tools", "kategoria", "cookies"} | set(LANGS)

# ---------------------------------------------------------------- 2. Μικρά εργαλεία


def e(s):
    """Κάνει ένα κείμενο ασφαλές για HTML: π.χ. το < γίνεται &lt; και δεν περνά για εντολή."""
    return html.escape(str(s), quote=True)


def inline(s):
    """Κείμενο → HTML. Η μόνη μορφοποίηση που επιτρέπεται είναι τα **έντονα**."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e(s))


# Διευθύνσεις. Η πρώτη γλώσσα είναι στο /, οι επόμενες στο /en/, /it/ κλπ.
def home_url(l):
    return "/" if l == LANGS[0] else f"/{l}/"


def guide_url(l, slug):
    return f"{home_url(l)}{slug}/"


def cat_url(l, slug):
    return f"{home_url(l)}kategoria/{slug}/"


def cookies_url(l):
    return f"{home_url(l)}cookies/"


def T(l):
    """Τα σταθερά κείμενα του site (μενού, υποσέλιδο κλπ.) στη γλώσσα l."""
    return C["ui"][l]


def live(l):
    """Οι δημοσιευμένοι οδηγοί (όχι πρόχειροι) που υπάρχουν στη γλώσσα l, νεότεροι πρώτα."""
    gs = [g for g in GUIDES if not g.get("draft") and l in g["i18n"]]
    return sorted(gs, key=lambda g: g["published"], reverse=True)


def minutes(t):
    """Πόσα λεπτά θέλει ένας οδηγός για να διαβαστεί: περίπου 180 λέξεις το λεπτό."""
    parts = [t["lead"], t.get("from_counter", "")]
    for s in t["sections"]:
        parts.append(s["h"])
        for b in s["blocks"]:
            parts += [b.get("p", "")] + b.get("ul", []) + [c for r in b.get("table", {}).get("rows", []) for c in r]
    return max(2, math.ceil(len(" ".join(parts).split()) / 180) + 1)


def date_el(d):
    """2026-12-09 → 9/12/2026"""
    y, m, dd = d.split("-")
    return f"{int(dd)}/{int(m)}/{y}"


def picture(g):
    """Η εικόνα του ραφιού για έναν οδηγό, χωρίς κατάληξη.

    Αν υπάρχει εικόνα με το slug του οδηγού, παίρνει αυτήν. Αλλιώς παίρνει την ουδέτερη
    εικόνα της κατηγορίας του. Έτσι ένας νέος οδηγός έχει πάντα εικόνα, χωρίς να κάνει κανείς κάτι.
    """
    own = os.path.exists(os.path.join(ROOT, "rafia", g["slug"] + ".webp"))
    return "/rafia/" + (g["slug"] if own else g["category"])


# ---------------------------------------------------------------- 3. Κομμάτια που έχουν όλες οι σελίδες

# Το μπουκαλάκι του λογοτύπου: καπάκι, σώμα, ετικέτα. Το καπάκι παίρνει το χρώμα του κειμένου (currentColor).
LOGO = ('<svg viewBox="0 0 26 30" aria-hidden="true"><rect x="8" y="1" width="10" height="5" rx="1.5" fill="currentColor"/>'
        '<rect x="3" y="6" width="20" height="23" rx="5" fill="#e08a35"/><rect x="6" y="13" width="14" height="9" rx="1.5" fill="#fff"/></svg>')
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 30"><rect x="8" y="1" width="10" height="5" rx="1.5" fill="#1c1814"/>'
           '<rect x="3" y="6" width="20" height="23" rx="5" fill="#b4600f"/><rect x="6" y="13" width="14" height="9" rx="1.5" fill="#fff"/></svg>\n')
THEME_ICON = ('<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7.5" fill="none" stroke="currentColor" stroke-width="2"/>'
              '<path d="M10 2.5a7.5 7.5 0 0 1 0 15z" fill="currentColor"/></svg>')

# Τρέχει πριν φανεί η σελίδα, ώστε να μην «αναβοσβήνει» το θέμα. Είναι το μόνο script μέσα στο HTML.
THEME_HEAD = "try{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}catch(e){}"

ALT_PATHS = {}  # διεύθυνση → [(γλώσσα, διεύθυνση)], για να ξέρει η Google τις μεταφράσεις. Γεμίζει στο τέλος.


def head(l, title, desc, path, ld=(), noindex=False, og_type="website", css="", script="theme"):
    """Η αρχή κάθε σελίδας: τίτλος, περιγραφή, στοιχεία για Google και κοινωνικά δίκτυα, CSS και JavaScript.

    css:    ποιο επιπλέον αρχείο εμφάνισης θέλει η σελίδα (odigos ή katigoria)
    script: main = η αρχική με το 3D, theme = μόνο το κουμπί για το θέμα
    """
    url = SITE + path
    robots = '<meta name="robots" content="noindex">\n' if (noindex or not PUBLIC) else ""
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{SITE}{p}">\n' for x, p in ALT_PATHS.get(path, [])) if len(LANGS) > 1 else ""
    # JSON-LD: τα ίδια στοιχεία σε μορφή που διαβάζει η Google. Το < γράφεται αλλιώς, για να μην
    # μπορεί ένα κείμενο να κλείσει το script και να βάλει δικό του κώδικα στη σελίδα.
    lds = "".join('<script type="application/ld+json">'
                  + json.dumps({"@context": "https://schema.org", **x}, ensure_ascii=False).replace("<", "\\u003c")
                  + "</script>\n" for x in ld)
    more_css = f'<link rel="stylesheet" href="/assets/{css}.css">\n' if css else ""
    return f"""<!DOCTYPE html>
<html lang="{l}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}<link rel="canonical" href="{url}">
{alts}<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{e(NAME)}">
<meta property="og:locale" content="{T(l)['locale']}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{SITE}/og.png">
<meta name="theme-color" content="#092820">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{e(NAME)}" href="{SITE}/feed.xml">
<script>{THEME_HEAD}</script>
<link rel="preload" href="/assets/commissioner-greek-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/style.css">
{more_css}<script type="module" src="/assets/{script}.js"></script>
{lds}</head>
<body>
"""


def top(l, banner=""):
    """Το μενού. Από πάνω του μπαίνει ταινία στα πρόχειρα και στη δοκιμαστική έκδοση."""
    t, p = T(l), home_url(l)
    banners = [x for x in (banner, "" if PUBLIC else t["preview_banner"]) if x]
    return "".join(f'<p class="banner">{e(x)}</p>\n' for x in banners) + f"""<header class="top">
<nav aria-label="{e(t['menu'])}">
<a class="logo" href="{p}">{LOGO}{e(NAME)}</a>
<a href="{p}#odigoi">{e(t['nav_guides'])}</a>
<a href="{p}#kategories">{e(t['nav_categories'])}</a>
<a href="{p}#pos">{e(t['nav_how'])}</a>
<button class="theme" type="button" aria-label="{e(t['theme'])}">{THEME_ICON}</button>
</nav>
</header>
"""


def footer(l):
    """Το υποσέλιδο."""
    t = T(l)
    aff = f" {e(t['affiliate_footer'])}" if AFFILIATE else ""
    links = [(cat_url(l, s), c["i18n"][l]["name"]) for s, c in CATS.items()]
    links += [("/feed.xml", t["feed"]), (cookies_url(l), t["cookies"]["title"])]
    if len(LANGS) > 1:
        links += [(home_url(x), x.upper()) for x in LANGS]
    items = "".join(f'<li><a href="{u}">{e(n)}</a></li>\n' for u, n in links)
    return f"""<footer>
<div class="band">
<div>
<b>{e(NAME)}</b>
<p>{e(t['footer_about'])} {e(t['disclaimer'])}{aff}</p>
<p>{e(t['updated_label'])}: {date_el(C['updated'])}</p>
</div>
<ul>
{items}</ul>
</div>
</footer>
</body>
</html>
"""


def info(l, g, with_cat=True):
    """Η μικρή γραμμή κάτω από έναν οδηγό, π.χ. «Ήλιος · 3 λεπτά · με πηγές»."""
    cat = CATS[g["category"]]["i18n"][l]["name"] + " · " if with_cat else ""
    return e(f'{cat}{T(l)["minutes"].format(n=minutes(g["i18n"][l]))} · {T(l)["with_sources"]}')


def drawers(l, skip=None):
    """Τα συρτάρια των κατηγοριών. Στη σελίδα μιας κατηγορίας λείπει η ίδια (skip)."""
    out = ""
    for s, c in CATS.items():
        if s != skip:
            x = c["i18n"][l]
            out += f'<a class="drawer" href="{cat_url(l, s)}"><span class="tag"><b>{e(x["name"])}</b>{e(x["blurb"])}</span></a>\n'
    return f'<div class="drawers">\n{out}</div>'


def soon(l, cat=None):
    """Η λίστα «Έρχονται»: θέματα του planned που δεν έχουν δημοσιευτεί. Με cat, μόνο μιας κατηγορίας."""
    done = {g["slug"] for g in live(l)}
    items = [p["i18n"][l] for p in C["planned"]
             if p["slug"] not in done and l in p["i18n"] and cat in (None, p["category"])]
    if not items:
        return ""
    return (f'<section class="band soon">\n<h2>{e(T(l)["soon_h"])}</h2>\n<ul>\n'
            + "".join(f"<li>{e(x)}</li>\n" for x in items) + "</ul>\n</section>\n")


def tiles(l, guides, heading, anchor):
    """Οδηγοί σε δύο στήλες, με εικόνα και τίτλο."""
    if not guides:
        return ""
    out = "".join(f'<a href="{guide_url(l, g["slug"])}"><img src="{picture(g)}-kentro.webp" alt="" width="1456" height="740" loading="lazy">'
                  f'{e(g["i18n"][l]["h1"])}</a>\n' for g in guides)
    return f'<section class="band others" aria-labelledby="{anchor}">\n<h2 id="{anchor}">{e(heading)}</h2>\n<div>\n{out}</div>\n</section>\n'


# ---------------------------------------------------------------- 4. Οι σελίδες


def shelf_step(l, product, anchor):
    """Ένα βήμα του 3D ραφιού στην αρχική. Επιστρέφει το HTML και τον οδηγό που έδειξε (ή None)."""
    t = T(l)
    g = next((g for g in live(l) if g.get("shelf") == product), None)
    if g:
        x = g["i18n"][l]
        title, text, url, button, small = x["h1"], x["card"], guide_url(l, g["slug"]), t["read_btn"], f"<small>{info(l, g)}</small>\n"
    else:
        cat = CATS[SHELF_CAT[product]]["i18n"][l]
        title, text, url, button, small = cat["name"], cat["description"], cat_url(l, SHELF_CAT[product]), t["hero_btn"], ""
    return f"""<section class="step"{anchor} data-product="{product}">
<div class="panel">
<h2>{e(title)}</h2>
<p>{e(text)}</p>
<a class="button" href="{url}">{e(button)}</a>
{small}</div>
</section>
""", g


def home(l):
    """Η αρχική: το 3D ράφι, οι υπόλοιποι οδηγοί, τα συρτάρια, τι έρχεται και πώς γράφονται."""
    t = T(l)
    steps, shown = "", []
    for i, product in enumerate(SHELF_CAT):
        step, g = shelf_step(l, product, ' id="odigoi"' if i == 0 else "")
        steps += step
        shown.append(g)
    # Το ράφι έχει θέση για τρεις οδηγούς. Οι υπόλοιποι μπαίνουν από κάτω, οι νεότεροι πρώτοι.
    rest = [g for g in live(l) if g not in shown]
    how = "".join(f"<dt>{e(a.rstrip('.'))}</dt>\n<dd>{e(b)}</dd>\n" for a, b in t["how"])
    title, desc = t["home_title"].replace("{name}", NAME), t["home_description"]
    ld = [{"@type": "WebSite", "name": NAME, "url": SITE + home_url(l), "inLanguage": l, "description": desc}]
    return head(l, title, desc, home_url(l), ld, script="main") + top(l) + f"""<main>
<!-- Η σκηνή: ο καμβάς μένει ακίνητος και τα βήματα (.step) περνούν από μπροστά του. -->
<div class="stage" id="arxi">
<div class="backdrop" aria-hidden="true"><canvas></canvas></div>
<section class="step first">
<div class="panel">
<h1>{e(t['hero_h1'])}</h1>
<p>{e(t['hero_p'])}</p>
<a class="button" href="#odigoi">{e(t['hero_btn'])}</a>
</div>
</section>
{steps}</div>
{tiles(l, rest, t['more_guides_h'], 'perissoteroi')}<section class="band" id="kategories">
<h2>{e(t['categories_h'])}</h2>
{drawers(l)}
</section>
{soon(l)}<section class="how" id="pos">
<div class="band">
<div>
<h2>{e(t['how_h'])}</h2>
<p>{e(t['how_p'])}</p>
</div>
<dl>
{how}</dl>
</div>
</section>
</main>
""" + footer(l)


def blocks(bs):
    """Τα κομμάτια μιας ενότητας (παράγραφοι, λίστες, πίνακες) σε HTML."""
    out = []
    for b in bs:
        if "p" in b:
            out.append(f"<p>{inline(b['p'])}</p>")
        if "ul" in b:
            out.append("<ul>\n" + "".join(f"<li>{inline(x)}</li>\n" for x in b["ul"]) + "</ul>")
        if "table" in b:
            # num: ποιες στήλες έχουν αριθμούς (0 = η πρώτη). Αυτές γράφονται με μεγάλα ψηφία.
            tb, num = b["table"], set(b["table"].get("num", []))
            th = "".join(f"<th>{inline(x)}</th>" for x in tb["head"])
            rows = "".join("<tr>" + "".join(f'<td{" class=n" if i in num else ""}>{inline(x)}</td>' for i, x in enumerate(r)) + "</tr>\n" for r in tb["rows"])
            out.append(f'<div class="tbl"><table>\n<thead><tr>{th}</tr></thead>\n<tbody>\n{rows}</tbody>\n</table></div>')
    return "\n".join(out)


def part(title, body, kind=""):
    """Μια ενότητα οδηγού: τίτλος αριστερά, περιεχόμενο δεξιά. Το kind της δίνει ξεχωριστή εμφάνιση."""
    return f'<section class="part{" " + kind if kind else ""}">\n<h2>{e(title)}</h2>\n<div>\n{body}\n</div>\n</section>\n'


def affiliate(l, slot):
    """Μόνο αν affiliate_enabled: true ΚΑΙ η θέση έχει προϊόντα. Αλλιώς τίποτα."""
    if not AFFILIATE or not slot.get("items"):
        return ""
    t = T(l)
    items = "".join(f'<li><a href="{e(i["url"])}" rel="sponsored nofollow noopener" target="_blank">{e(i["name"])}</a>'
                    + (f' ({e(i["shop"])})' if i.get("shop") else "") + "</li>\n" for i in slot["items"])
    return part(t["affiliate_h"], f'<p>{e(t["affiliate_note"])}</p>\n<ul>\n{items}</ul>', "affiliate")


def guide_page(l, g):
    """Η σελίδα ενός οδηγού."""
    t, ui = g["i18n"][l], T(l)
    cat = CATS[g["category"]]["i18n"][l]
    path = guide_url(l, g["slug"])
    draft = g.get("draft", False)

    # Σε ποια ενότητα ακολουθεί θέση affiliate.
    slots = {}
    for s in t.get("affiliate_slots", []):
        slots.setdefault(s.get("after", len(t["sections"])), []).append(s)

    body = ""
    for i, s in enumerate(t["sections"], 1):
        body += part(s["h"], blocks(s["blocks"]))
        body += "".join(affiliate(l, x) for x in slots.get(i, []))

    # «Από τον πάγκο»: το γράφει μόνο η συγγραφέας. Όσο είναι κενό, δεν εμφανίζεται.
    counter = t.get("from_counter", "").strip()
    if counter:
        body += part(ui["from_counter_h"], "\n".join(f"<p>{inline(p)}</p>" for p in re.split(r"\n\s*\n", counter)), "counter")

    w = t["when_to_ask"]
    body += part(w["h"], blocks([{k: v} for k, v in (("p", w.get("text")), ("ul", w.get("items"))) if v]), "doctor")
    sources = "".join(f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["name"])}</a></li>\n' for s in g["sources"])
    body += part(ui["sources_h"], f"<ol>\n{sources}</ol>", "sources")

    # Δύο ακόμα οδηγοί στο τέλος: πρώτα όσοι είναι στην ίδια κατηγορία, μετά οι νεότεροι.
    others = sorted((x for x in live(l) if x is not g), key=lambda x: x["category"] != g["category"])[:2]

    author = {"@type": "Organization", "name": NAME, "url": SITE + home_url(l)}
    ld = [{"@type": "Article", "headline": t["h1"], "description": t["description"], "inLanguage": l,
           "datePublished": g["published"], "dateModified": g["updated"], "mainEntityOfPage": SITE + path,
           "image": f"{SITE}/og.png", "articleSection": cat["name"], "author": author,
           "publisher": {**author, "logo": {"@type": "ImageObject", "url": f"{SITE}/og.png"}}},
          {"@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": NAME, "item": SITE + home_url(l)},
              {"@type": "ListItem", "position": 2, "name": cat["name"], "item": SITE + cat_url(l, g["category"])},
              {"@type": "ListItem", "position": 3, "name": t["h1"], "item": SITE + path}]}]
    return (head(l, f"{t['title']} | {NAME}", t["description"], path, ld, noindex=draft, og_type="article", css="odigos")
            + top(l, ui["draft_banner"] if draft else "") + f"""<main>
<article>
<header class="cover">
<picture>
<source media="(min-width: 1101px)" srcset="{picture(g)}.webp" width="1920" height="740">
<img src="{picture(g)}-kentro.webp" alt="" width="1456" height="740" fetchpriority="high">
</picture>
<div class="cover-text">
<a class="back" href="{home_url(l)}#odigoi">{e(ui['all_guides'])}</a>
<h1>{e(t['h1'])}</h1>
<p>{e(t['lead'])}</p>
<small><a href="{cat_url(l, g['category'])}">{e(cat['name'])}</a> · {e(ui['minutes'].format(n=minutes(t)))}<br>
{e(ui['byline'])} · {e(ui['updated_label'])}: <time datetime="{g['updated']}">{date_el(g['updated'])}</time></small>
</div>
</header>
<div class="band parts">
{body}</div>
</article>
{tiles(l, others, ui['others_h'], 'alloi')}</main>
""" + footer(l))


def drawer_front(back_url, back, title, text):
    """Το μεγάλο συρτάρι με την ετικέτα, στην αρχή κάθε κατηγορίας και στη σελίδα 404."""
    return f"""<div class="front">
<a class="back" href="{back_url}">{e(back)}</a>
<div class="tag">
<h1>{e(title)}</h1>
<p>{e(text)}</p>
</div>
</div>
"""


def category_page(l, slug):
    """Η σελίδα μιας κατηγορίας."""
    t, c, path = T(l), CATS[slug]["i18n"][l], cat_url(l, slug)
    entries = "".join(f"""<a class="entry" href="{guide_url(l, g['slug'])}">
<img src="{picture(g)}-kentro.webp" alt="" width="1456" height="740">
<div>
<h2>{e(g['i18n'][l]['h1'])}</h2>
<p>{e(g['i18n'][l]['card'])}</p>
<small>{info(l, g, with_cat=False)}</small>
</div>
</a>
""" for g in live(l) if g["category"] == slug) or f'<p class="empty">{e(t["category_empty"])}</p>\n'
    ld = [{"@type": "CollectionPage", "name": c["name"], "description": c["description"], "url": SITE + path, "inLanguage": l}]
    return (head(l, f"{t['category_title'].format(cat=c['name'])} | {NAME}", c["description"], path, ld, css="katigoria")
            + top(l) + "<main>\n" + drawer_front(home_url(l) + "#kategories", t["all_categories"], c["name"], c["description"])
            + f"""<section class="band entries" aria-label="{e(t['nav_guides'])}">
{entries}</section>
{soon(l, slug)}<section class="band more" aria-labelledby="alles">
<h2 id="alles">{e(t['other_categories_h'])}</h2>
{drawers(l, skip=slug)}
</section>
</main>
""" + footer(l))


def cookies_page(l):
    """Η σελίδα «Cookies και προσωπικά δεδομένα». Το κείμενό της είναι στο content.json, ui → cookies.

    ΠΡΟΣΟΧΗ: αν μπουν στατιστικά, διαφημίσεις ή φόρμες, το κείμενο πρέπει να αλλάξει πριν δημοσιευτούν.
    """
    t = T(l)
    c = t["cookies"]
    paras = "\n".join(f"<p>{inline(p)}</p>" for p in c["text"])
    return head(l, f"{c['title']} | {NAME}", c["description"], cookies_url(l), css="odigos") + top(l) + f"""<main>
<article class="band plain">
<h1>{e(c['title'])}</h1>
{paras}
</article>
</main>
""" + footer(l)


def not_found():
    """Η σελίδα που βγαίνει όταν μια διεύθυνση δεν υπάρχει."""
    l = LANGS[0]
    t = T(l)
    return (head(l, f"{t['nf_title']} | {NAME}", t["nf_p"], "/404.html", noindex=True, css="katigoria") + top(l) + "<main>\n"
            + drawer_front(home_url(l), "← " + t["nf_btn"], t["nf_title"], t["nf_p"])
            + f'<section class="band more">\n<h2>{e(t["categories_h"])}</h2>\n{drawers(l)}\n</section>\n</main>\n' + footer(l))


# ---------------------------------------------------------------- 5. Αρχεία για μηχανές


def feed():
    """Το RSS: όποιος το παρακολουθεί μαθαίνει κάθε νέο οδηγό."""
    l = LANGS[0]
    items = []
    for g in live(l):
        x = g["i18n"][l]
        d = datetime.fromisoformat(g["published"]).replace(hour=8, tzinfo=timezone.utc)
        u = SITE + guide_url(l, g["slug"])
        items.append(f"<item><title>{e(x['h1'])}</title><link>{u}</link><guid isPermaLink=\"true\">{u}</guid>"
                     f"<pubDate>{format_datetime(d)}</pubDate><category>{e(CATS[g['category']]['i18n'][l]['name'])}</category>"
                     f"<description>{e(x['description'])}</description></item>")
    now = format_datetime(datetime.fromisoformat(C["updated"]).replace(hour=8, tzinfo=timezone.utc))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>{e(NAME)}</title><link>{SITE}/</link><description>{e(T(l)['home_description'])}</description><language>{l}</language>
<lastBuildDate>{now}</lastBuildDate><atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
</channel></rss>
"""


def headers():
    """Το αρχείο _headers: κανόνες προστασίας που το Cloudflare στέλνει μαζί με κάθε σελίδα.

    Content-Security-Policy = από πού επιτρέπεται να φορτώσει κάτι η σελίδα. Εδώ: μόνο από το ίδιο το site.
      script-src      το sha256 είναι το «αποτύπωμα» του μικρού script στο head. Μόνο αυτό τρέχει.
      frame-ancestors 'none' = κανένα άλλο site δεν μπορεί να ανοίξει το δικό μας μέσα του.
    X-Frame-Options   το ίδιο με το frame-ancestors, για παλιούς browser.
    Permissions-Policy  η σελίδα δεν μπορεί να ζητήσει κάμερα, μικρόφωνο ή τοποθεσία.

    Αν κάποτε μπει κάτι από άλλο site (π.χ. στατιστικά), θα μπλοκαριστεί μέχρι να προστεθεί εδώ.
    """
    mark = base64.b64encode(hashlib.sha256(THEME_HEAD.encode()).digest()).decode()
    csp = "; ".join([
        "default-src 'none'", f"script-src 'self' 'sha256-{mark}'", "style-src 'self'", "font-src 'self'",
        "img-src 'self' data:", "connect-src 'self'", "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"])
    return f"""/*
  Content-Security-Policy: {csp}
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()
"""


# ---------------------------------------------------------------- 6. Έλεγχοι


def check():
    """Γρήγοροι έλεγχοι πριν φτιαχτεί οτιδήποτε: σταματά με μήνυμα αν κάτι λείπει."""
    errs = []
    slugs = [g["slug"] for g in GUIDES]
    if len(slugs) != len(set(slugs)):
        errs.append("διπλό slug οδηγού")
    for c in CATS:
        if not os.path.exists(os.path.join(ROOT, "rafia", c + ".webp")):
            errs.append(f"κατηγορία {c}: λείπει η εικόνα rafia/{c}.webp")
    for g in GUIDES:
        if not re.fullmatch(r"[a-z0-9-]+", g["slug"]) or g["slug"] in RESERVED or g["slug"] in CATS:
            errs.append(f"{g['slug']}: το slug θέλει μόνο μικρά λατινικά, αριθμούς και παύλες, και να μην είναι όνομα φακέλου ή κατηγορίας")
        if g["category"] not in CATS:
            errs.append(f"{g['slug']}: άγνωστη κατηγορία {g['category']}")
        if len(g.get("sources", [])) < 3:
            errs.append(f"{g['slug']}: λιγότερες από 3 πηγές")
        for s in g.get("sources", []):
            if not s["url"].startswith("https://"):
                errs.append(f"{g['slug']}: η πηγή «{s['name']}» δεν ξεκινά από https://")
        for l, t in g["i18n"].items():
            for k in ("title", "description", "h1", "card", "lead", "sections", "when_to_ask"):
                if not t.get(k):
                    errs.append(f"{g['slug']}/{l}: λείπει το {k}")
            if len(t.get("description", "")) > 160:
                errs.append(f"{g['slug']}/{l}: description {len(t['description'])} χαρακτήρες (όριο 160)")
    if errs:
        raise SystemExit("Σφάλματα στο content.json:\n- " + "\n- ".join(errs))


# ---------------------------------------------------------------- 7. Εκτέλεση


def write(rel, text):
    """Γράφει ένα αρχείο μέσα στον φάκελο του site και φτιάχνει τους φακέλους που λείπουν."""
    f = os.path.join(ROOT, *rel.strip("/").split("/"))
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def fill_alts():
    """Σημειώνει ποιες σελίδες είναι η ίδια σελίδα σε άλλη γλώσσα."""
    for g in GUIDES:
        ls = [l for l in LANGS if l in g["i18n"]]
        for l in ls:
            ALT_PATHS[guide_url(l, g["slug"])] = [(x, guide_url(x, g["slug"])) for x in ls]
    for l in LANGS:
        ALT_PATHS[home_url(l)] = [(x, home_url(x)) for x in LANGS]
        ALT_PATHS[cookies_url(l)] = [(x, cookies_url(x)) for x in LANGS]
        for s in CATS:
            ALT_PATHS[cat_url(l, s)] = [(x, cat_url(x, s)) for x in LANGS]


def main():
    check()
    fill_alts()
    write("favicon.svg", FAVICON)
    urls = []  # (διεύθυνση, πότε άλλαξε), για το sitemap
    for l in LANGS:
        write(home_url(l) + "index.html", home(l))
        urls.append((home_url(l), C["updated"]))
        for s in CATS:
            write(cat_url(l, s) + "index.html", category_page(l, s))
            dates = [g["updated"] for g in live(l) if g["category"] == s] or [C["updated"]]
            urls.append((cat_url(l, s), max(dates)))
        for g in GUIDES:
            if l not in g["i18n"]:
                continue
            write(guide_url(l, g["slug"]) + "index.html", guide_page(l, g))
            if not g.get("draft"):  # τα πρόχειρα δεν μπαίνουν στο sitemap
                urls.append((guide_url(l, g["slug"]), g["updated"]))
        write(cookies_url(l) + "index.html", cookies_page(l))
        urls.append((cookies_url(l), T(l)["cookies"]["updated"]))
    write("404.html", not_found())
    write("_headers", headers())
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{SITE}{p}</loc><lastmod>{d}</lastmod></url>" for p, d in urls]
    write("sitemap.xml", "\n".join(sm + ["</urlset>\n"]))
    write("robots.txt", ("User-agent: *\nAllow: /\n" if PUBLIC else "User-agent: *\nDisallow: /\n") + f"\nSitemap: {SITE}/sitemap.xml\n")
    write("feed.xml", feed())
    n = sum(1 for g in GUIDES if not g.get("draft"))
    print(f"OK: {', '.join(LANGS)} · {n} οδηγοί, {len(GUIDES) - n} πρόχειροι · public={PUBLIC} · affiliate={AFFILIATE}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # ελληνικά και στην κονσόλα των Windows
        sys.stderr.reconfigure(encoding="utf-8")
    main()
