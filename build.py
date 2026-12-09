#!/usr/bin/env python3
"""Φτιάχνει το site από το content.json.

Σελίδες: αρχική, /<slug>/ για κάθε οδηγό, /kategoria/<slug>/ για κάθε κατηγορία, 404.html,
sitemap.xml, robots.txt, feed.xml. Η πρώτη γλώσσα του `languages` είναι στο /, οι υπόλοιπες στο /<lang>/.
Τρέξε: python3 build.py   (μόνο τυπική βιβλιοθήκη Python)
"""
import html
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(ROOT, "content.json"), encoding="utf-8"))
NAME = C["name"]            # το όνομα του site: αλλάζει μόνο εδώ, στο content.json
SITE = C["site"].rstrip("/")
LANGS = C["languages"]
PUBLIC = C.get("public", False)               # false: noindex παντού, robots.txt κλειστό, ταινία «δοκιμαστική έκδοση»
AFFILIATE = C.get("affiliate_enabled", False)  # false: οι θέσεις affiliate δεν εμφανίζονται καθόλου
CATS = {c["slug"]: c for c in C["categories"]}
GUIDES = C["guides"]
SHELF_CAT = {"sun": "ilios", "b3": "systatika", "baby": "moro"}  # προϊόν του ραφιού → κατηγορία (αν λείπει οδηγός)

e = lambda s: html.escape(str(s), quote=True)
prefix = lambda l: "/" if l == LANGS[0] else f"/{l}/"
home_url = prefix
guide_url = lambda l, slug: f"{prefix(l)}{slug}/"
cat_url = lambda l, slug: f"{prefix(l)}kategoria/{slug}/"
T = lambda l: C["ui"][l]
fmt = lambda s, **kw: s.replace("{name}", NAME).format(**kw) if kw else s.replace("{name}", NAME)


def inline(s):
    """Κείμενο → HTML. Επιτρέπει μόνο **έντονα**."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e(s))


def live(l):
    """Οι δημοσιευμένοι οδηγοί (όχι πρόχειροι) που υπάρχουν στη γλώσσα l, νεότεροι πρώτα."""
    gs = [g for g in GUIDES if not g.get("draft") and l in g["i18n"]]
    return sorted(gs, key=lambda g: g["published"], reverse=True)


def words(t):
    parts = [t["lead"], t.get("from_counter", "")]
    for s in t["sections"]:
        parts.append(s["h"])
        for b in s["blocks"]:
            parts += [b.get("p", "")] + b.get("ul", []) + [c for r in b.get("table", {}).get("rows", []) for c in r]
    return len(" ".join(parts).split())


def minutes(t):
    return max(2, math.ceil(words(t) / 180) + 1)


def date_el(d):
    y, m, dd = d.split("-")
    return f"{int(dd)}/{int(m)}/{y}"


LOGO = ('<svg width="26" height="30" viewBox="0 0 26 30" aria-hidden="true"><rect x="8" y="1" width="10" height="5" rx="1.5" fill="currentColor"/>'
        '<rect x="3" y="6" width="20" height="23" rx="5" fill="var(--amb)"/><rect x="6" y="13" width="14" height="9" rx="1.5" fill="#fff"/></svg>')
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 26 30"><rect x="8" y="1" width="10" height="5" rx="1.5" fill="#1c1814"/>'
           '<rect x="3" y="6" width="20" height="23" rx="5" fill="#b4600f"/><rect x="6" y="13" width="14" height="9" rx="1.5" fill="#fff"/></svg>\n')

CSS = """
:root{--bg:#fff;--ink:#1c1814;--mute:#5d544b;--amb:#b4600f;--amb2:#fbeedd;--line:#e7ddd1;--ok:#1f7a5c;--card:#fffaf4;color-scheme:light}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#15110d;--ink:#f3ece4;--mute:#b9ad9f;--amb:#e08a35;--amb2:#2a1d10;--line:#3a2e22;--ok:#5cc49d;--card:#1d1712;color-scheme:dark}}
:root[data-theme=dark]{--bg:#15110d;--ink:#f3ece4;--mute:#b9ad9f;--amb:#e08a35;--amb2:#2a1d10;--line:#3a2e22;--ok:#5cc49d;--card:#1d1712;color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:80px;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 Commissioner,"Segoe UI",Arial,sans-serif;overflow-x:clip}
h1,h2,h3{line-height:1.08;letter-spacing:-.02em;text-wrap:balance;margin:0}
a{color:var(--amb)}
.band{padding:clamp(28px,4vw,60px) max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:999px;background:var(--amb);color:#fff;text-decoration:none;font-weight:700}
a:focus-visible,button:focus-visible{outline:3px solid var(--ok);outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
.demo{background:var(--amb2);color:var(--ink);font-size:14px;padding:8px max(5vw,16px);text-align:center}
.demo.draft{background:#b4600f;color:#fff;font-weight:700}
header{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.nav{display:flex;flex-wrap:wrap;align-items:center;gap:4px 20px;padding:10px max(5vw,16px);max-width:1340px;margin:0 auto}
.logo{display:flex;align-items:center;gap:10px;font-weight:800;font-size:22px;color:var(--ink);text-decoration:none;margin-right:auto}
.nav a.l{color:var(--ink);text-decoration:none;font-weight:500;padding:8px 0}
.nav a.l:hover{color:var(--amb)}
.tg{width:40px;height:40px;border-radius:50%;border:1px solid var(--line);background:none;color:var(--ink);display:grid;place-items:center;cursor:pointer;padding:0}
.tg svg{width:20px;height:20px}
@media(max-width:520px){.nav{gap:2px 14px}.nav a.l{font-size:15px}.logo{flex-basis:calc(100% - 52px)}}
h2{font-size:clamp(28px,3.4vw,38px);font-weight:800}
.hero{padding-bottom:0}
.hero h1{font-size:clamp(32px,5.2vw,54px);font-weight:800;max-width:17ch}
.hero p{color:var(--mute);font-size:clamp(17px,1.6vw,19px);max-width:60ch;margin:14px 0 0}
.shelf{margin-top:clamp(18px,3vw,34px);border-radius:22px;overflow:hidden;background:linear-gradient(180deg,var(--amb2),color-mix(in srgb,var(--amb2) 60%,var(--bg)))}
.shelf svg{display:block;width:100%;height:auto}
.shelf text{font-family:Commissioner,Arial,sans-serif}
.shelf a:hover .pr,.shelf a:focus .pr{transform:translateY(-6px)}
.pr{transition:transform .25s ease}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin-top:22px}
.card{display:flex;flex-direction:column;gap:10px;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;text-decoration:none;color:var(--ink)}
.card:hover{border-color:var(--amb)}
.card .k{font-size:14px;color:var(--amb);font-weight:700}
.card h3{font-size:22px}
.card p{margin:0;color:var(--mute)}
.card .m{margin-top:auto;font-size:14px;color:var(--mute)}
@media(max-width:900px){.grid{grid-template-columns:minmax(0,1fr)}}
.soon{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px;padding:0;list-style:none}
.soon li{border:1px dashed var(--line);border-radius:999px;padding:8px 14px;font-size:15px;color:var(--mute)}
.cats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-top:22px}
.cat{display:block;background:var(--amb2);border-radius:16px;padding:18px;color:var(--ink);text-decoration:none;border:1px solid transparent}
.cat:hover{border-color:var(--amb)}
.cat b{display:block;font-size:19px}
.cat span{color:var(--mute);font-size:15px}
@media(max-width:800px){.cats{grid-template-columns:repeat(2,minmax(0,1fr))}}
.how{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:clamp(20px,4vw,56px);align-items:start;background:var(--card);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.how ul{margin:0;padding:0;list-style:none;display:grid;gap:14px}
.how li{padding-left:30px;position:relative}
.how li::before{content:"";position:absolute;left:0;top:5px;width:18px;height:18px;border-radius:50%;background:var(--ok)}
@media(max-width:800px){.how{grid-template-columns:minmax(0,1fr)}}
.art{max-width:760px;margin:0 auto}
.art .k{color:var(--amb);font-weight:700;font-size:15px}
.art .k a{text-decoration:none}
.art h1{font-size:clamp(30px,4.6vw,48px);font-weight:800;margin:8px 0 12px}
.art .lead{font-size:19px;color:var(--mute);margin:0 0 8px}
.art .by{font-size:14px;color:var(--mute);margin-bottom:24px}
.art h2{font-size:26px;margin:34px 0 10px}
.art ul{padding-left:22px}
.art li{margin-bottom:6px}
.box{border-radius:16px;padding:18px 20px;margin:22px 0}
.box>b:first-child{display:block;margin-bottom:4px}
.box p{margin:0 0 8px}.box p:last-child{margin:0}
.box ul{margin:6px 0 0}
.box.ok{background:color-mix(in srgb,var(--ok) 12%,var(--bg));border-left:5px solid var(--ok)}
.box.me{border:2px dashed var(--amb);background:var(--amb2)}
.box.aff{border:2px dashed var(--line);background:var(--card)}
.box.aff small{display:block;color:var(--mute);margin-bottom:6px}
.tbl{overflow-x:auto}
table{border-collapse:collapse;width:100%;margin:10px 0}
th,td{border-bottom:1px solid var(--line);padding:10px 8px;text-align:left;vertical-align:top}
td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.src{font-size:15px;color:var(--mute);border-top:1px solid var(--line);margin-top:34px;padding-top:14px}
.src ol{padding-left:22px;margin:6px 0 0}
.src li{margin-bottom:4px;overflow-wrap:anywhere}
.back{display:inline-block;margin-bottom:18px;font-weight:700;text-decoration:none}
footer{background:#1c1814;color:#e9dfd3;font-size:15px}
footer .wrap{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:24px}
footer a{color:#f3b36b}
footer p{margin:6px 0 0}
footer ul{list-style:none;padding:0;margin:6px 0 0;display:flex;flex-wrap:wrap;gap:6px 16px}
@media(max-width:800px){footer .wrap{grid-template-columns:minmax(0,1fr)}}
"""

THEME_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/>'
              '<path d="M12 3a9 9 0 0 1 0 18Z" fill="currentColor"/></svg>')
# Τρέχει πριν φανεί η σελίδα, ώστε να μη «αναβοσβήνει» το θέμα
THEME_HEAD = "<script>try{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}catch(e){}</script>"
THEME_JS = ("<script>document.querySelector('.tg').addEventListener('click',function(){var r=document.documentElement,"
            "d=r.dataset.theme||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'),n=d==='dark'?'light':'dark';"
            "r.dataset.theme=n;try{localStorage.setItem('theme',n)}catch(e){}})</script>")


def head(l, title, desc, path, ld, noindex=False, og_type="website"):
    url = SITE + path
    robots = '<meta name="robots" content="noindex">' if (noindex or not PUBLIC) else ""
    alts = ""
    if len(LANGS) > 1 and path:
        alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{SITE}{p}">' for x, p in path_alts(path))
    lds = "".join(f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **x}, ensure_ascii=False)}</script>' for x in ld)
    return f"""<!DOCTYPE html>
<html lang="{l}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}<link rel="canonical" href="{url}">{alts}
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{e(NAME)}"><meta property="og:locale" content="{T(l)['locale']}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}"><meta name="twitter:image" content="{SITE}/og.png">
<meta name="theme-color" content="#b4600f">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{e(NAME)}" href="{SITE}/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Commissioner:wght@400;500;700;800&display=swap" rel="stylesheet">
{THEME_HEAD}
<style>{CSS}</style>
{lds}
</head>
<body>
"""


ALT_PATHS = {}  # path → [(lang, path)] για τα hreflang, γεμίζει στο main()


def path_alts(path):
    return ALT_PATHS.get(path, [])


def bar(l, banner=""):
    t = T(l)
    p = prefix(l)
    demo = "" if PUBLIC else f'<div class="demo">{e(t["preview_banner"])}</div>'
    return f"""{banner}{demo}<header><nav class="nav" aria-label="{e(t['menu'])}">
<a class="logo" href="{p}">{LOGO}{e(NAME)}</a>
<a class="l" href="{p}#odigoi">{e(t['nav_guides'])}</a><a class="l" href="{p}#kategories">{e(t['nav_categories'])}</a><a class="l" href="{p}#pos">{e(t['nav_how'])}</a>
<button class="tg" type="button" aria-label="{e(t['theme'])}" title="{e(t['theme'])}">{THEME_ICON}</button>
</nav></header>
"""


def footer(l):
    t = T(l)
    aff = f" {e(t['affiliate_footer'])}" if AFFILIATE else ""
    cats = "".join(f'<li><a href="{cat_url(l, s)}">{e(c["i18n"][l]["name"])}</a></li>' for s, c in CATS.items())
    langs = ""
    if len(LANGS) > 1:
        langs = "<ul>" + "".join(f'<li><a href="{prefix(x)}" lang="{x}">{x.upper()}</a></li>' for x in LANGS) + "</ul>"
    return f"""<footer class="band"><div class="wrap">
<div><b style="font-size:20px;color:#fff">{e(NAME)}</b><p>{e(t['footer_about'])} {e(t['disclaimer'])}{aff}</p><p>{e(t['updated_label'])}: {date_el(C['updated'])}</p></div>
<div><b style="color:#fff">{e(t['categories_h'])}</b><ul>{cats}</ul><ul><li><a href="/feed.xml">{e(t['feed'])}</a></li></ul>{langs}</div>
</div></footer>
{THEME_JS}
</body>
</html>
"""


def card(l, g):
    t, c = g["i18n"][l], CATS[g["category"]]["i18n"][l]
    return (f'<a class="card" href="{guide_url(l, g["slug"])}"><span class="k">{e(c["name"])}</span><h3>{e(t["h1"])}</h3>'
            f'<p>{e(t["card"])}</p><span class="m">{e(T(l)["minutes"].format(n=minutes(t)))} · {e(T(l)["with_sources"])}</span></a>')


def shelf(l):
    t = T(l)
    lab = t["shelf_labels"]
    href = {}
    for k, cat in SHELF_CAT.items():
        g = next((g for g in live(l) if g.get("shelf") == k), None)
        href[k] = guide_url(l, g["slug"]) if g else cat_url(l, cat)
    aria = {k: (next((g["i18n"][l]["h1"] for g in live(l) if g.get("shelf") == k), CATS[SHELF_CAT[k]]["i18n"][l]["name"])) for k in SHELF_CAT}
    cn = {k: CATS[c]["i18n"][l]["name"] for k, c in SHELF_CAT.items()}
    return f"""<div class="shelf">
<svg viewBox="0 0 1200 380" role="img" aria-labelledby="shT"><title id="shT">{e(t['shelf_title'])}</title>
<defs><linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#8a4508"/><stop offset=".45" stop-color="#c46d16"/><stop offset="1" stop-color="#7a3c07"/></linearGradient>
<linearGradient id="tb" x1="0" x2="1"><stop offset="0" stop-color="#e9e2d8"/><stop offset=".5" stop-color="#ffffff"/><stop offset="1" stop-color="#d9cfc2"/></linearGradient>
<linearGradient id="tn" x1="0" x2="1"><stop offset="0" stop-color="#b9c4cc"/><stop offset=".5" stop-color="#eef2f5"/><stop offset="1" stop-color="#a7b3bc"/></linearGradient></defs>
<rect x="0" y="318" width="1200" height="62" fill="#6b4a2c"/><rect x="0" y="318" width="1200" height="10" fill="#8b6542"/><rect x="0" y="328" width="1200" height="8" fill="#000" opacity=".12"/>
<ellipse cx="300" cy="320" rx="120" ry="10" fill="#000" opacity=".14"/><ellipse cx="610" cy="320" rx="70" ry="9" fill="#000" opacity=".14"/><ellipse cx="900" cy="320" rx="130" ry="11" fill="#000" opacity=".14"/>
<a href="{href['sun']}" aria-label="{e(aria['sun'])}"><g class="pr">
<path d="M215 318 L215 120 Q215 104 231 100 L369 100 Q385 104 385 120 L385 318 Z" fill="url(#tb)"/><rect x="200" y="300" width="200" height="22" rx="4" fill="#f08a2a"/><path d="M222 86 L378 86 L385 100 L215 100 Z" fill="#d9cfc2"/>
<circle cx="300" cy="165" r="30" fill="#f6b335"/><g stroke="#f6b335" stroke-width="6" stroke-linecap="round"><line x1="300" y1="118" x2="300" y2="126"/><line x1="300" y1="204" x2="300" y2="212"/><line x1="253" y1="165" x2="261" y2="165"/><line x1="339" y1="165" x2="347" y2="165"/></g>
<text x="300" y="242" text-anchor="middle" font-size="34" font-weight="800" fill="#1c1814">SPF 50</text><text x="300" y="270" text-anchor="middle" font-size="17" fill="#5d544b">{e(lab['sun'])}</text>
<circle cx="350" cy="285" r="13" fill="none" stroke="#1c1814" stroke-width="2"/><text x="350" y="290" text-anchor="middle" font-size="10" font-weight="700" fill="#1c1814">UVA</text></g></a>
<a href="{href['b3']}" aria-label="{e(aria['b3'])}"><g class="pr">
<rect x="593" y="96" width="34" height="56" rx="8" fill="#1c1814"/><rect x="600" y="150" width="20" height="16" fill="#2c2620"/>
<path d="M560 318 L560 200 Q560 166 594 166 L626 166 Q660 166 660 200 L660 318 Z" fill="url(#gl)"/><rect x="568" y="214" width="84" height="74" rx="4" fill="#fff"/>
<text x="610" y="250" text-anchor="middle" font-size="30" font-weight="800" fill="#1c1814">B3</text><text x="610" y="274" text-anchor="middle" font-size="13" fill="#5d544b">{e(lab['b3'])}</text>
<rect x="566" y="176" width="8" height="120" rx="4" fill="#fff" opacity=".25"/></g></a>
<a href="{href['baby']}" aria-label="{e(aria['baby'])}"><g class="pr">
<rect x="780" y="208" width="240" height="110" rx="16" fill="url(#tn)"/><rect x="770" y="186" width="260" height="34" rx="12" fill="#7fb7d8"/><rect x="770" y="186" width="260" height="10" rx="5" fill="#fff" opacity=".35"/>
<rect x="812" y="234" width="176" height="64" rx="6" fill="#fff"/><text x="900" y="262" text-anchor="middle" font-size="21" font-weight="800" fill="#1c1814">{e(lab['baby'])}</text><text x="900" y="285" text-anchor="middle" font-size="14" fill="#5d544b">{e(lab['baby2'])}</text>
<circle cx="1000" cy="176" r="18" fill="#f6c9d6"/><circle cx="993" cy="172" r="2.4" fill="#1c1814"/><circle cx="1007" cy="172" r="2.4" fill="#1c1814"/><path d="M993 181 Q1000 187 1007 181" stroke="#1c1814" stroke-width="2" fill="none"/></g></a>
<text x="300" y="360" text-anchor="middle" font-size="18" font-weight="700" fill="#fff">{e(cn['sun'])}</text><text x="610" y="360" text-anchor="middle" font-size="18" font-weight="700" fill="#fff">{e(cn['b3'])}</text><text x="900" y="360" text-anchor="middle" font-size="18" font-weight="700" fill="#fff">{e(cn['baby'])}</text>
</svg></div>"""


def home(l):
    t = T(l)
    gs = live(l)
    done = {g["slug"] for g in gs}
    soon = [p["i18n"][l] for p in C["planned"] if p["slug"] not in done and l in p["i18n"]]
    soon_html = (f'<p style="margin:30px 0 0;font-weight:700">{e(t["soon_h"])}</p><ul class="soon">'
                 + "".join(f"<li>{e(s)}</li>" for s in soon) + "</ul>") if soon else ""
    cats = "".join(f'<a class="cat" href="{cat_url(l, s)}"><b>{e(c["i18n"][l]["name"])}</b><span>{e(c["i18n"][l]["blurb"])}</span></a>' for s, c in CATS.items())
    how = "".join(f"<li><b>{e(a)}</b> {e(b)}</li>" for a, b in t["how"])
    title, desc = fmt(t["home_title"]), t["home_description"]
    ld = [{"@type": "WebSite", "name": NAME, "url": SITE + home_url(l), "inLanguage": l, "description": desc}]
    return head(l, title, desc, home_url(l), ld) + bar(l) + f"""<main>
<section class="band hero"><div class="wrap">
<h1>{e(t['hero_h1'])}</h1>
<p>{e(t['hero_p'])}</p>
{shelf(l)}
</div></section>
<section class="band" id="odigoi"><div class="wrap">
<h2>{e(t['guides_h'])}</h2>
<div class="grid">{''.join(card(l, g) for g in gs)}</div>
{soon_html}
</div></section>
<section class="band" id="kategories" style="padding-top:0"><div class="wrap">
<h2>{e(t['categories_h'])}</h2>
<div class="cats">{cats}</div>
</div></section>
<section class="band how" id="pos"><div><h2>{e(t['how_h'])}</h2><p style="color:var(--mute)">{e(t['how_p'])}</p></div>
<ul>{how}</ul></section>
</main>
""" + footer(l)


def blocks(bs):
    out = []
    for b in bs:
        if "p" in b:
            out.append(f"<p>{inline(b['p'])}</p>")
        if "ul" in b:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in b["ul"]) + "</ul>")
        if "table" in b:
            tb, num = b["table"], set(b["table"].get("num", []))
            th = "".join(f"<th>{inline(x)}</th>" for x in tb["head"])
            rows = "".join("<tr>" + "".join(f'<td{" class=n" if i in num else ""}>{inline(x)}</td>' for i, x in enumerate(r)) + "</tr>" for r in tb["rows"])
            out.append(f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>')
    return "".join(out)


def affiliate(l, slot):
    """Μόνο αν affiliate_enabled: true ΚΑΙ η θέση έχει προϊόντα. Αλλιώς τίποτα."""
    if not AFFILIATE or not slot.get("items"):
        return ""
    t = T(l)
    items = "".join(f'<li><a href="{e(i["url"])}" rel="sponsored nofollow noopener" target="_blank">{e(i["name"])}</a>'
                    + (f' ({e(i["shop"])})' if i.get("shop") else "") + "</li>" for i in slot["items"])
    return f'<div class="box aff"><b>{e(t["affiliate_h"])}</b><small>{e(t["affiliate_note"])}</small><ul>{items}</ul></div>'


def guide_page(l, g):
    t, ui = g["i18n"][l], T(l)
    cat = CATS[g["category"]]["i18n"][l]
    path = guide_url(l, g["slug"])
    slots = {}
    for s in t.get("affiliate_slots", []):
        slots.setdefault(s.get("after", len(t["sections"])), []).append(s)
    body = []
    for i, s in enumerate(t["sections"], 1):
        body.append(f"<h2>{e(s['h'])}</h2>{blocks(s['blocks'])}")
        body += [affiliate(l, x) for x in slots.get(i, [])]
    fc = t.get("from_counter", "").strip()
    if fc:  # κενό → δεν εμφανίζεται
        paras = "".join(f"<p>{inline(p)}</p>" for p in re.split(r"\n\s*\n", fc))
        body.append(f'<div class="box me"><b>{e(ui["from_counter_h"])}</b>{paras}</div>')
    w = t["when_to_ask"]
    wbody = (f"<p>{inline(w['text'])}</p>" if w.get("text") else "") + ("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in w["items"]) + "</ul>" if w.get("items") else "")
    body.append(f'<div class="box ok"><b>{e(w["h"])}</b>{wbody}</div>')
    srcs = "".join(f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["name"])}</a></li>' for s in g["sources"])
    body.append(f'<section class="src"><b>{e(ui["sources_h"])}</b><ol>{srcs}</ol></section>')
    draft = g.get("draft", False)
    banner = f'<div class="demo draft">{e(ui["draft_banner"])}</div>' if draft else ""
    upd = f' · {e(ui["updated_label"])}: <time datetime="{g["updated"]}">{date_el(g["updated"])}</time>'
    ld = [{"@type": "Article", "headline": t["h1"], "description": t["description"], "inLanguage": l,
           "datePublished": g["published"], "dateModified": g["updated"], "mainEntityOfPage": SITE + path,
           "image": f"{SITE}/og.png", "articleSection": cat["name"],
           "author": {"@type": "Organization", "name": NAME, "url": SITE + home_url(l)},
           "publisher": {"@type": "Organization", "name": NAME, "url": SITE + home_url(l), "logo": {"@type": "ImageObject", "url": f"{SITE}/og.png"}}},
          {"@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": NAME, "item": SITE + home_url(l)},
              {"@type": "ListItem", "position": 2, "name": cat["name"], "item": SITE + cat_url(l, g["category"])},
              {"@type": "ListItem", "position": 3, "name": t["h1"], "item": SITE + path}]}]
    return head(l, f"{t['title']} | {NAME}", t["description"], path, ld, noindex=draft, og_type="article") + bar(l, banner) + f"""<main><article class="band"><div class="art">
<a class="back" href="{home_url(l)}#odigoi">{e(ui['all_guides'])}</a>
<div class="k"><a href="{cat_url(l, g['category'])}">{e(cat['name'])}</a> · {e(ui['minutes'].format(n=minutes(t)))}</div>
<h1>{e(t['h1'])}</h1>
<p class="lead">{e(t['lead'])}</p>
<div class="by">{e(ui['byline'])}{upd}</div>
{''.join(body)}
</div></article></main>
""" + footer(l)


def category_page(l, slug):
    t, c = T(l), CATS[slug]["i18n"][l]
    gs = [g for g in live(l) if g["category"] == slug]
    soon = [p["i18n"][l] for p in C["planned"] if p["category"] == slug and p["slug"] not in {g["slug"] for g in gs} and l in p["i18n"]]
    listing = f'<div class="grid">{"".join(card(l, g) for g in gs)}</div>' if gs else f'<p>{e(t["category_empty"])}</p>'
    soon_html = (f'<p style="margin:30px 0 0;font-weight:700">{e(t["soon_h"])}</p><ul class="soon">'
                 + "".join(f"<li>{e(s)}</li>" for s in soon) + "</ul>") if soon else ""
    path = cat_url(l, slug)
    ld = [{"@type": "CollectionPage", "name": c["name"], "description": c["description"], "url": SITE + path, "inLanguage": l}]
    return head(l, f"{t['category_title'].format(cat=c['name'])} | {NAME}", c["description"], path, ld) + bar(l) + f"""<main><section class="band"><div class="wrap">
<a class="back" href="{home_url(l)}#kategories">← {e(NAME)}</a>
<h1 style="font-size:clamp(32px,4.6vw,48px);font-weight:800">{e(c['name'])}</h1>
<p style="color:var(--mute);font-size:18px;max-width:60ch">{e(c['description'])}</p>
{listing}
{soon_html}
</div></section></main>
""" + footer(l)


def not_found():
    l = LANGS[0]
    t = T(l)
    return head(l, f"{t['nf_title']} | {NAME}", t["nf_p"], "/404.html", [], noindex=True) + bar(l) + f"""<main><section class="band"><div class="wrap" style="max-width:760px">
<h1 style="font-size:clamp(32px,4.6vw,48px);font-weight:800">{e(t['nf_title'])}</h1>
<p style="color:var(--mute);font-size:18px">{e(t['nf_p'])}</p>
<a class="btn" href="{home_url(l)}">{e(t['nf_btn'])}</a>
</div></section></main>
""" + footer(l)


def feed():
    l = LANGS[0]
    t = T(l)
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
<title>{e(NAME)}</title><link>{SITE}/</link><description>{e(t['home_description'])}</description><language>{l}</language>
<lastBuildDate>{now}</lastBuildDate><atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
</channel></rss>
"""


def write(rel, text):
    f = os.path.join(ROOT, *rel.strip("/").split("/"))
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def check():
    """Γρήγοροι έλεγχοι πριν το build: σταματά αν κάτι λείπει."""
    errs = []
    slugs = [g["slug"] for g in GUIDES]
    if len(slugs) != len(set(slugs)):
        errs.append("διπλό slug οδηγού")
    for g in GUIDES:
        if g["category"] not in CATS:
            errs.append(f"{g['slug']}: άγνωστη κατηγορία {g['category']}")
        if len(g.get("sources", [])) < 3:
            errs.append(f"{g['slug']}: λιγότερες από 3 πηγές")
        for l, t in g["i18n"].items():
            for k in ("title", "description", "h1", "card", "lead", "sections", "when_to_ask"):
                if not t.get(k):
                    errs.append(f"{g['slug']}/{l}: λείπει το {k}")
            if len(t.get("description", "")) > 160:
                errs.append(f"{g['slug']}/{l}: description {len(t['description'])} χαρακτήρες (όριο 160)")
    if errs:
        raise SystemExit("Σφάλματα στο content.json:\n- " + "\n- ".join(errs))


def main():
    check()
    write("favicon.svg", FAVICON)
    urls = []  # (path, lastmod)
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
            if not g.get("draft"):
                urls.append((guide_url(l, g["slug"]), g["updated"]))
    write("404.html", not_found())
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{SITE}{p}</loc><lastmod>{d}</lastmod></url>" for p, d in urls]
    write("sitemap.xml", "\n".join(sm + ["</urlset>\n"]))
    write("robots.txt", ("User-agent: *\nAllow: /\n" if PUBLIC else "User-agent: *\nDisallow: /\n") + f"\nSitemap: {SITE}/sitemap.xml\n")
    write("feed.xml", feed())
    n = sum(1 for g in GUIDES if not g.get("draft"))
    print(f"OK: {', '.join(LANGS)} · {n} οδηγοί, {len(GUIDES) - n} πρόχειροι · public={PUBLIC} · affiliate={AFFILIATE}")


def fill_alts():
    for g in GUIDES:
        ls = [l for l in LANGS if l in g["i18n"]]
        for l in ls:
            ALT_PATHS[guide_url(l, g["slug"])] = [(x, guide_url(x, g["slug"])) for x in ls]
    for l in LANGS:
        ALT_PATHS[home_url(l)] = [(x, home_url(x)) for x in LANGS]
        for s in CATS:
            ALT_PATHS[cat_url(l, s)] = [(x, cat_url(x, s)) for x in LANGS]


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # ελληνικά και στην κονσόλα των Windows
        sys.stderr.reconfigure(encoding="utf-8")
    fill_alts()
    main()
