#!/usr/bin/env python3
"""English (Phase 2) pages for GeoSciPlot: /en/ and /en/about/.

The Chinese gallery keeps its existing URLs and UI. This module only adds an
English landing page and an English About page that reuse the same stylesheet,
theme tokens and static assets. All visible copy is English; the UI string and
tag vocabulary lives in ../i18n/en.json so later English gallery pages can
reuse it.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
import html
import json
import re
import time
from urllib.parse import quote

from site_common import ROOT, SITE_URL, asset_ver, esc, doi_bare
from colorlab_en import translate_colorlab_js, assert_no_visible_cjk

SITE = ROOT / "site"
I18N_EN = ROOT / "i18n" / "en.json"


def load_en() -> dict:
    return json.loads(I18N_EN.read_text(encoding="utf-8"))


def _json_ld(obj: dict) -> str:
    return ("<script type=\"application/ld+json\">"
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
            + "</script>")


_AUTHOR_EN = {
    "@type": "Person",
    "@id": "https://www.zbhgis.com/about#person",
    "name": "ZBHGIS",
    "alternateName": "ZBHGIS Geoscience",
    "url": "https://www.zbhgis.com/en/about",
    "image": "https://www.zbhgis.com/avatar.jpg",
    "description": "Independent developer and geospatial researcher building open browser tools for remote sensing, GIS, procedural graphics, and ecology.",
    "knowsAbout": [
        "Remote sensing", "GIS", "Python", "Java", "AI agents", "Geoscience",
        "ENVI", "SNAP", "Sentinel", "Landsat", "ArcGIS", "ArcPy",
        "Google Earth Engine", "MaxEnt", "Biodiversity", "Geospatial visualization",
        "Machine learning", "Deep learning", "Next.js", "FastAPI",
    ],
    "sameAs": [
        "https://github.com/zbhgis",
        "https://zbhgis.github.io",
        "https://zbhgis.blog.csdn.net",
    ],
    "owns": [
        {"@type": "WebSite", "@id": "https://www.zbhgis.com/en#website", "name": "ZBHGIS", "url": "https://www.zbhgis.com/en"},
        {"@type": "WebSite", "@id": "https://www.zbhgis.com/#website", "name": "ZBHGIS", "url": "https://www.zbhgis.com/"},
        {"@type": "WebSite", "@id": "https://article.zbhgis.com/#website", "name": "ZBHGIS Articles", "url": "https://article.zbhgis.com/"},
        {"@type": "WebSite", "@id": "https://geosciplot.zbhgis.com/#website", "name": "GeoSciPlot", "url": "https://geosciplot.zbhgis.com/"},
        {"@type": "WebSite", "@id": "https://macrobiodiv.zbhgis.com/#website", "name": "MacroBiodiv", "url": "https://macrobiodiv.zbhgis.com/"},
        {"@type": "WebSite", "@id": "https://works.zbhgis.com/#website", "name": "HAN — Work", "url": "https://works.zbhgis.com/"},
    ],
}


def _icon(name: str) -> str:
    """Small inline icons in the same stroke style as the Chinese navigation."""
    p = ('viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"')
    if name == "home":
        return (f'<svg class="mnav-ico" {p}><path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
                '<path d="M9 22V12h6v10"/></svg>')
    if name == "article":
        return (f'<svg class="mnav-ico" {p}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
                '<path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/></svg>')
    if name == "tools":
        return (f'<svg class="mnav-ico" {p}><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77'
                'a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>')
    if name == "about":
        return (f'<svg class="mnav-ico" {p}><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
                '<circle cx="12" cy="7" r="4"/></svg>')
    if name == "menu":
        return (f'<svg {p}><path d="M4 7h16M4 12h16M4 17h16"/></svg>')
    if name == "github":
        return ('<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">'
                '<path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 '
                '0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13'
                '-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66'
                '.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15'
                '-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 '
                '2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 '
                '2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 '
                '2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>')
    return ""


def _en_shell(cfg: dict, en: dict, *, title: str, desc: str, path: str, body: str,
              active: str = "", head_extra: str = "", zh_path: str = "",
              body_class: str = "en-page", scripts: str = "",
              og_image: str = "", og_image_alt: str = "", og_type: str = "website",
              og_image_dims: tuple[int, int] | None = None,
              robots: str = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1",
              canonical: bool = True) -> str:
    """Standalone English page shell (same visual language, no Chinese copy)."""
    nav = en["nav"]
    site = en["site"]
    url = SITE_URL + path
    zh_path = zh_path or {"/en/": "/", "/en/about/": "/about/", "/en/guide/": "/guide/",
                          "/en/color-lab/": "/color-lab/"}.get(path, "")
    zh_href = zh_path or "/"
    alternates = ""
    if zh_path:
        alternates = (
            f'\n<link rel="alternate" hreflang="en" href="{esc(url)}">'
            f'\n<link rel="alternate" hreflang="zh-CN" href="{esc(SITE_URL + zh_path)}">'
            f'\n<link rel="alternate" hreflang="x-default" href="{esc(SITE_URL + zh_path)}">'
        )
    logo = f'{SITE_URL}/assets/logo.png?v={asset_ver("logo.png")}'
    og_img = og_image or logo
    og_img_alt = og_image_alt or title
    og_dims = ""
    if og_image_dims and og_image_dims[0] and og_image_dims[1]:
        og_dims = (f'\n<meta property="og:image:width" content="{int(og_image_dims[0])}">'
                   f'\n<meta property="og:image:height" content="{int(og_image_dims[1])}">')
    locale_alt = '\n<meta property="og:locale:alternate" content="zh_CN">' if zh_path else ""
    canonical_tag = f'<link rel="canonical" href="{esc(url)}">' if canonical else ""
    logo_sm = f'/assets/logo-sm.png?v={asset_ver("logo-sm.png")}'
    favicon = f'/assets/favicon.png?v={asset_ver("favicon.png")}'
    css = f'/assets/style.css?v={asset_ver("style.css")}'
    motion = f'/assets/motion.js?v={asset_ver("motion.js")}'
    home_attr = ' data-active="true" aria-current="page"' if active == "home" else ' data-active="false"'
    lib_attr = ' data-active="true" aria-current="page"' if active in ("library", "figure") else ' data-active="false"'
    guide_attr = ' data-active="true" aria-current="page"' if active in ("guide", "guide-post") else ' data-active="false"'
    color_attr = ' data-active="true" aria-current="page"' if active == "colorlab" else ' data-active="false"'
    about_attr = ' data-active="true" aria-current="page"' if active == "about" else ' data-active="false"'
    more_items = (
        f'<li><a href="https://www.zbhgis.com/en" target="_blank" rel="noopener">{_icon("home")}{esc(nav["more_main"])}</a></li>'
        f'<li><a href="https://article.zbhgis.com/en/" target="_blank" rel="noopener">{_icon("article")}{esc(nav["more_articles"])}</a></li>'
        f'<li><a href="https://www.zbhgis.com/en/tools" target="_blank" rel="noopener">{_icon("tools")}{esc(nav["more_tools"])}</a></li>'
        f'<li><a href="https://www.zbhgis.com/en/about" target="_blank" rel="noopener">{_icon("about")}{esc(nav["more_about"])}</a></li>'
    )
    header = f"""<a class="skip" href="#main">{esc(nav["skip"])}</a>
<header class="mnav">
<nav class="mnav-in" aria-label="Primary">
<a class="mnav-brand" href="/en/" title="{esc(site["title"])} — {esc(site["subtitle"])}" aria-label="{esc(site["title"])} home"><img src="{esc(logo_sm)}" alt="" width="26" height="26">{esc(site["title"])}</a>
<ul class="mnav-links">
<li><a class="mnav-link"{home_attr} href="/en/">{esc(nav["home"])}</a></li>
<li><a class="mnav-link"{lib_attr} href="/en/figures/">{esc(nav.get("library", "Figures"))}</a></li>
<li><a class="mnav-link"{color_attr} href="/en/color-lab/">{esc(nav.get("colorlab", "Colour Lab"))}</a></li>
<li><a class="mnav-link"{guide_attr} href="/en/guide/">{esc(nav.get("guide", "Guides"))}</a></li>
<li><a class="mnav-link"{about_attr} href="/en/about/">{esc(nav["about"])}</a></li>
<li><a class="mnav-link" href="https://www.zbhgis.com/en" target="_blank" rel="noopener">{esc(nav["main"])}</a></li>
<li><a class="mnav-link" href="{esc(zh_href)}" hreflang="zh-CN" lang="zh-CN">{esc(nav["language_zh"])}</a></li>
<li class="mnav-more" data-open="false"><button type="button" class="mnav-link mnav-more-trigger" aria-haspopup="true" aria-expanded="false">{esc(nav["more"])}<svg class="mnav-more-caret" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M6 9l6 6 6-6"/></svg></button><ul class="mnav-dd mnav-more-dd">{more_items}</ul></li>
</ul>
<details class="mnav-m">
<summary class="mnav-icon" title="{esc(nav["menu"])}" aria-label="{esc(nav["menu"])}">{_icon("menu")}</summary>
<ul class="mnav-dd">
<li><a href="/en/">{esc(nav["home"])}</a></li>
<li><a href="/en/figures/">{esc(nav.get("library", "Figures"))}</a></li>
<li><a href="/en/color-lab/">{esc(nav.get("colorlab", "Colour Lab"))}</a></li>
<li><a href="/en/guide/">{esc(nav.get("guide", "Guides"))}</a></li>
<li><a href="/en/about/">{esc(nav["about"])}</a></li>
<li><a href="{esc(zh_href)}" hreflang="zh-CN" lang="zh-CN">{esc(nav["language_zh"])}</a></li>
<li class="mnav-dd-sep" role="separator"></li>
<li><a href="https://www.zbhgis.com/en" target="_blank" rel="noopener">{esc(nav["more_main"])}</a></li>
<li><a href="https://article.zbhgis.com/en/" target="_blank" rel="noopener">{esc(nav["more_articles"])}</a></li>
<li><a href="https://www.zbhgis.com/en/tools" target="_blank" rel="noopener">{esc(nav["more_tools"])}</a></li>
<li><a href="https://www.zbhgis.com/en/about" target="_blank" rel="noopener">{esc(nav["more_about"])}</a></li>
</ul>
</details>
</nav>
</header>"""
    fab = f"""<div class="fab">
<a class="tbtn" href="/en/search/" title="Search the site" aria-label="Search the site"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="7" cy="7" r="4.2"/><path d="M10.2 10.2 14 14"/></svg></a>
<a class="tbtn" href="/en/" title="{esc(nav["home"])}" aria-label="{esc(nav["home"])}"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 8 8 3l5.5 5M4 7v6h8V7"/></svg></a>
<a class="tbtn" href="https://github.com/{esc(cfg.get("owner") or "zbhgis")}/{esc(cfg["repo"])}" target="_blank" rel="noopener" title="{esc(nav["github"])}" aria-label="{esc(nav["github"])}">{_icon("github")}</a>
<button type="button" class="tbtn tbtn-fs" id="fsBtn" title="{esc(nav["font"])}" aria-label="{esc(nav["font"])}">A</button>
<button type="button" class="tbtn" id="themeBtn" title="{esc(nav["theme"])}" aria-label="{esc(nav["theme"])}"><svg class="ic-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="3.6"/><path stroke-linecap="round" d="M12 2.8v2.2m0 14v2.2M21.2 12H19M5 12H2.8m14.5 6.2-1.6-1.6M8.3 8.3 6.7 6.7m10.8 0-1.6 1.6M8.3 15.7l-1.6 1.6"/></svg><svg class="ic-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.354 15.354A9 9 0 0 1 8.646 3.646 9.003 9.003 0 0 0 12 21a9.003 9.003 0 0 0 8.354-5.646z"/></svg></button>
<button type="button" class="tbtn" id="topBtn" title="{esc(nav["top"])}" aria-label="{esc(nav["top"])}"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 13.5v-9M4.5 8 8 4.5 11.5 8"/></svg></button>
</div>"""
    footer = f"""<footer class="site">
  <span>{esc(site["footer"])}</span>
  <span><a href="https://github.com/{esc(cfg.get("owner") or "zbhgis")}/{esc(cfg["repo"])}" rel="noopener">{esc(nav["github"])}</a> · {esc(site["footer_note"])}</span>
</footer>"""
    script = """<script>
(function(){
  var root=document.documentElement;
  var m=document.querySelector(".mnav-more");
  if(m){
    var b=m.querySelector(".mnav-more-trigger");
    function set(open){m.setAttribute("data-open",open?"true":"false");m.classList.toggle("open",open);b.setAttribute("aria-expanded",open?"true":"false");}
    b.addEventListener("click",function(e){e.stopPropagation();set(m.getAttribute("data-open")!=="true");});
    document.addEventListener("click",function(e){if(!m.contains(e.target))set(false);});
    document.addEventListener("keydown",function(e){if(e.key==="Escape")set(false);});
  }
  var tb=document.getElementById("themeBtn");
  if(tb) tb.addEventListener("click",function(){
    var cur=root.getAttribute("data-theme")||"dark";
    var next=cur==="light"?"dark":"light";
    root.setAttribute("data-theme",next);
    try{localStorage.setItem("gsp-theme",next);}catch(e){}
  });
  var fb=document.getElementById("fsBtn");
  if(fb){
    if(root.getAttribute("data-fs")==="lg") fb.classList.add("on");
    fb.addEventListener("click",function(){
      var on=root.getAttribute("data-fs")!=="lg";
      if(on){root.setAttribute("data-fs","lg");fb.classList.add("on");}
      else{root.removeAttribute("data-fs");fb.classList.remove("on");}
      try{localStorage.setItem("gsp-fs",on?"lg":"");}catch(e){}
    });
  }
  var top=document.getElementById("topBtn");
  if(top){
    var sync=function(){top.classList.toggle("show",window.scrollY>600);};
    window.addEventListener("scroll",sync,{passive:true});sync();
    top.addEventListener("click",function(){window.scrollTo({top:0,behavior:"smooth"});});
  }
})();
</script>"""
    return f"""<!doctype html>
<html lang="en" data-rstyle="plain">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{esc(robots)}">
{canonical_tag}{alternates}
<meta property="og:site_name" content="{esc(site["title"])}">
<meta property="og:type" content="{esc(og_type)}">
<meta property="og:locale" content="en_US">{locale_alt}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(og_img)}">{og_dims}
<meta property="og:image:alt" content="{esc(og_img_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_img)}">
<meta name="twitter:image:alt" content="{esc(og_img_alt)}">
<link rel="alternate" type="text/plain" href="{SITE_URL}/llms-en.txt" title="llms-en.txt">
<link rel="alternate" type="text/plain" href="{SITE_URL}/llms.txt" title="llms.txt">
<link rel="alternate" type="text/plain" href="{SITE_URL}/llms-full.txt" title="llms-full.txt">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="dns-prefetch" href="https://raw.githubusercontent.com">
<link rel="stylesheet" href="{esc(css)}">
<link rel="icon" type="image/png" href="{esc(favicon)}">
<script>try{{var t=localStorage.getItem("gsp-theme");if(t)document.documentElement.setAttribute("data-theme",t);var f=localStorage.getItem("gsp-fs");if(f)document.documentElement.setAttribute("data-fs",f);document.documentElement.setAttribute("data-rstyle","plain");}}catch(e){{}}</script>
{head_extra}
</head>
<body class="{esc(body_class)}">
{header}
{fab}
<div class="wrap" id="main" tabindex="-1">
{body}
{footer}
</div>
<script defer src="{motion}"></script>
{scripts}
{script}
</body>
</html>
"""


def _tag_en(en: dict, tag: str) -> str:
    return str(en.get("tags", {}).get(str(tag), "")).strip()


def tag_slug(label: str) -> str:
    """Stable ASCII slug for an English tag label (used in /en/figures/?scope=...)."""
    s = re.sub(r"[^a-z0-9]+", "-", str(label).lower()).strip("-")
    return s or "other"


def doi_url(doi: str) -> str:
    """Resolve a source DOI value to a safe link (some legacy records store a URL)."""
    d = str(doi or "").strip()
    if not d:
        return ""
    if d.startswith(("http://", "https://")):
        return d
    return "https://doi.org/" + d


def _fx_ticker(pairs: list[tuple[str, int]], head: str = "ARCHIVE / STYLE INDEX") -> str:
    """Decorative index marquee for the English landing page (aria-hidden, not indexed)."""
    if not pairs:
        return ""
    cells = "".join(
        f'<span class="fx-ticker-item">{esc(label)}<i>{count}</i></span>'
        f'<span class="fx-ticker-dot" aria-hidden="true"></span>'
        for label, count in pairs
    )
    group = f'<span class="fx-ticker-group">{cells}</span>'
    return (f'<div class="fx-ticker" aria-hidden="true"><span class="fx-ticker-head">{esc(head)}</span>'
            f'<div class="fx-ticker-view"><div class="fx-ticker-track">{group}{group}</div></div></div>\n')


def _full_gallery_chips(en: dict, values: Counter, key: str) -> str:
    def chip_btn(name: str, n: int) -> str:
        return (f'<button type="button" class="chip" data-v="{esc(name)}" aria-pressed="false">'
                f'{esc(_tag_en(en, name) or "Other")}<i class="n">{n}</i></button>')

    acts = (
        '<button type="button" class="chip chip-act" data-act="all">All</button>'
        '<button type="button" class="chip chip-act" data-act="invert">Invert</button>'
        '<button type="button" class="chip chip-act" data-act="strict" data-on="false" aria-pressed="false" '
        'title="Strict mode: every tag carried by a figure must be selected; figures with any unselected tag are excluded">Strict</button>'
    )
    rows = ["".join(chip_btn(name, n) for name, n in
                    sorted(values.items(), key=lambda kv: (-kv[1], str(kv[0])))), acts]
    inner = "".join(
        f'  <div class="chips-row{" chips-act-row" if i == len(rows) - 1 else ""}">\n    '
        + "\n    ".join([r] if isinstance(r, str) else r) + '\n  </div>\n'
        for i, r in enumerate(rows)
    )
    # rows[0] is one assembled string; wrap it into the same two-level layout as pages.chips.
    inner = (f'  <div class="chips-row">\n    ' + rows[0] + '\n  </div>\n'
             f'  <div class="chips-row chips-act-row">\n    {acts}\n  </div>\n')
    return f'<div class="chips" data-key="{key}">\n{inner}</div>'


def _full_gallery_card(en: dict, item: dict, img_base: str) -> str:
    scope = [str(t) for t in (item.get("scope") or [])]
    style = [str(t) for t in (item.get("style") or [])]
    raw_tags = scope + style
    labels = [(_tag_en(en, t) or "Other") for t in raw_tags]
    cap = " · ".join(labels) if labels else "—"
    w, h = int(item.get("width") or 0), int(item.get("height") or 0)
    dims = f' width="{w}" height="{h}"' if w and h else ""
    thumb = str(item.get("thumb") or "")
    src = f' src="{esc(img_base + "/" + thumb)}"' if thumb else ""
    badges = ("".join(f'<i class="sc">{esc(_tag_en(en, t) or "Other")}</i>' for t in scope)
              + "".join(f'<i>{esc(_tag_en(en, t) or "Other")}</i>' for t in style)) or '<i class="none">—</i>'
    return f"""  <a class="card" href="/en/figure/{esc(item['id'])}/" data-id="{esc(item['id'])}" title="{esc(cap)}">
    <span class="c-covbox"><img{src} data-rel="{esc(item.get('thumb'))}"{dims} alt="{esc(cap)}" loading="lazy"></span>
    <span class="cap"><span class="tags">{badges}</span></span>
  </a>"""


def _full_gallery_body(en: dict, cfg: dict, items: list[dict], img_base: str) -> str:
    scope_counter = Counter(str(t) for it in items for t in (it.get("scope") or []))
    style_counter = Counter(str(t) for it in items for t in (it.get("style") or []))
    ordered = sorted(items, key=lambda it: (str(it.get("added") or ""), str(it.get("id") or "")), reverse=True)
    first_page = ordered[:30]
    site = en["site"]
    home = en["home"]
    logo = f"/assets/logo-sm.png?v={asset_ver('logo-sm.png')}"
    repo = f"https://github.com/{cfg.get('owner') or 'zbhgis'}/{cfg['repo']}"
    ticker_pairs = [(_tag_en(en, t) or "Other", n) for t, n in style_counter.most_common(8)]
    ticker = _fx_ticker(ticker_pairs, "ARCHIVE / STYLE INDEX")

    def chips(values: Counter, key: str) -> str:
        return _full_gallery_chips(en, values, key)

    pg_ico_l = ('<svg class="ico ico-l" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
                'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<path d="M10 3 5 8l5 5"/></svg>')
    pg_ico_r = ('<svg class="ico ico-r" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
                'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<path d="M6 3l5 5-5 5"/></svg>')
    cards = "\n".join(_full_gallery_card(en, it, img_base) for it in first_page)
    return f"""<header class="site">
  <p class="kicker">TOOLS · GEOSCIPLOT</p>
  <h1><img class="logo" src="{esc(logo)}" alt="GeoSciPlot logo">{esc(site["title"])}</h1>
  <a class="gh-note" href="{esc(repo)}" rel="noopener" target="_blank" title="View the image source files on GitHub">
    <span>Images are stored on <b>GitHub</b>; GitHub access is required to view them (open the repository).</span></a>
  <p class="lede">{esc(home["lede"])}</p>
</header>

{ticker}
<div class="toolbar">
  <span class="searchbox"><svg class="sic" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="7" cy="7" r="4.2"/><path d="M10.2 10.2 14 14"/></svg><input id="q" class="search" type="search" placeholder="Search id / DOI / tag keyword…" autocomplete="off"><button id="qBtn" type="button" title="Search" aria-label="Search">Search</button></span>
  <select id="perpage" aria-label="Items per page">
    <option value="20">20 per page</option>
    <option value="30" selected>30 per page</option>
    <option value="50">50 per page</option>
  </select>
  <button id="filterBtn" class="reset" aria-expanded="true" aria-controls="filters">Filters ▴</button>
  <button id="reset" class="reset">Reset filters</button>
</div>

<div id="filters">
<div class="fgroup"><span class="flabel">Colour</span><span class="colorbox"><input type="color" id="f-color" value="#ffffff" aria-label="Pick a filter colour" title="Pick a filter colour"><input id="f-colorhex" class="hexinp" placeholder="e.g. 1F4E79" maxlength="7" spellcheck="false" autocomplete="off"><button id="f-colorclear" class="reset" type="button" title="Clear colour filter" hidden>×</button></span> <span class="flabel" style="min-width:auto">Tolerance</span><input type="range" id="f-tol" class="tolrange" min="0" max="150" value="60" aria-label="Colour tolerance (RGB distance)"><span id="f-tolval">60</span> <span class="flabel" style="min-width:auto">Share ≥</span><input type="range" id="f-minpct" class="tolrange" min="0" max="100" value="0" aria-label="Minimum share of the matched colour"><span id="f-minpctval">0%</span></div>
<div class="fgroup"><span class="flabel">Scope</span>{chips(scope_counter, "scope")}</div>
<div class="fgroup"><span class="flabel">Style</span>{chips(style_counter, "style")}</div>
<div class="fgroup"><span class="flabel">Uploaded</span><input type="date" id="f-from" class="dateinp">
 <span class="flabel" style="min-width:auto">to</span>
<input type="date" id="f-to" class="dateinp">
 <span class="flabel" style="min-width:auto;margin-left:18px">Sort</span>
 <span class="sorter" id="sortseg" role="group" aria-label="Sort" style="vertical-align:middle"><button type="button" data-sort="added" aria-pressed="true" title="Upload date new → old"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v8M4.8 7.3 8 10.5l3.2-3.2M3 13.5h10"/></svg><span>Newest</span></button><button type="button" data-sort="added_asc" aria-pressed="false" title="Upload date old → new"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 13.5v-8M4.8 8.7 8 5.5l3.2 3.2M3 2.5h10"/></svg><span>Oldest</span></button><button type="button" data-sort="color" aria-pressed="false" title="Sort by closeness to the selected colour (pick a colour first)"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="5.2"/><path d="M8 1.2v2.4M8 12.4v2.4M1.2 8h2.4M12.4 8h2.4"/></svg><span>Closest</span></button><button type="button" data-sort="random" aria-pressed="false" title="Random order"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 4.5h2.2c3.2 0 4.6 7 7.6 7H14M2 11.5h2.2c1.3 0 2.2-.9 3-2M8.8 6.5c.8-1.1 1.7-2 3-2H14M12.3 3l1.7 1.5L12.3 6M12.3 10l1.7 1.5-1.7 1.5"/></svg><span>Random</span></button></span></div>
</div>

<div class="grid" id="grid">
{cards}
</div>
<p class="empty" id="empty" role="status">No figures match the current filters</p>

<div class="pgbar">
  <button id="prev" type="button" title="Previous page">{pg_ico_l}Previous</button>
  <span id="pgnums"></span>
  <button id="next" type="button" title="Next page">Next{pg_ico_r}</button>
  <span class="info" id="pageinfo" role="status">{max(1, -(-len(items) // 30))} pages</span>
</div>

<script>window.GALLERY_PAGE = 30;</script>"""


def build_full_gallery_page(cfg: dict, items: list[dict], img_base: str, sources: list[dict],
                            path: str = "/en/", active: str = "home", minify_js=None) -> str:
    """Localized homepage using the same interactive gallery template as Chinese /."""
    from gallery_intl import write_intl_gallery_js

    en = load_en()
    site = en["site"]
    ordered = sorted(items, key=lambda it: (str(it.get("added") or ""), str(it.get("id") or "")), reverse=True)
    write_intl_gallery_js(SITE, "en", minify_js)
    body = _full_gallery_body(en, cfg, items, img_base)
    is_figures = path.rstrip("/").endswith("/figures")
    title = ("Figure Gallery — Earth-Science Figure Reference | " + cfg.get("title", "GeoSciPlot")
             if is_figures else site["title_tag"])
    desc = site["meta_description"] if not is_figures else f"Browse all {len(items)} figures in GeoSciPlot — search by DOI, scope, style, colour and upload date."

    ld_site = {
        "@context": "https://schema.org", "@type": "WebSite",
        "@id": SITE_URL + "/en/#website" if not is_figures else SITE_URL + "/#website",
        "name": cfg.get("title", "GeoSciPlot"),
        "alternateName": "Earth-science figure reference gallery",
        "url": SITE_URL + path,
        "description": site["meta_description"],
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": "https://www.zbhgis.com/#website",
                     "name": "zbhgis", "url": "https://www.zbhgis.com/en"},
        "publisher": _AUTHOR_EN,
    }
    list_items = []
    for i, it in enumerate(ordered):
        tags = [_tag_en(en, t) for t in ((it.get("scope") or []) + (it.get("style") or []))]
        tags = [t for t in tags if t]
        list_items.append({"@type": "ListItem", "position": i + 1,
                           "name": " · ".join(tags) or f'Geoscience figure {it["id"]}',
                           "url": f'{SITE_URL}/en/figure/{it["id"]}/'})
    ld_col = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "@id": SITE_URL + path + "#page",
        "name": "All figures in GeoSciPlot" if not is_figures else "GeoSciPlot figure gallery",
        "description": desc, "url": SITE_URL + path, "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website",
                     "name": "GeoSciPlot", "url": SITE_URL + "/"},
        "hasPart": {"@type": "ItemList", "name": "All figures in GeoSciPlot",
                    "numberOfItems": len(ordered), "itemListElement": list_items},
    }
    cfg_json = json.dumps({"tags": en["tags"], "imgBase": img_base},
                          ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    scripts = (
        f'<script>window.GSP_EN = {cfg_json};</script>\n'
        f'<script src="/assets/gallery-data.js?v={asset_ver("gallery-data.js")}"></script>\n'
        f'<script defer src="/assets/gallery.en.js?v={asset_ver("gallery.en.js")}"></script>'
    )
    return _en_shell(cfg, en, title=title, desc=desc, path=path, body=body,
                     active=active, body_class="", head_extra=_json_ld(ld_site) + _json_ld(ld_col),
                     scripts=scripts)


def build_home(cfg: dict, items: list[dict], img_base: str, sources: list[dict]) -> str:
    en = load_en()
    site = en["site"]
    home = en["home"]
    ordered = sorted(items, key=lambda it: (str(it.get("added") or ""), str(it.get("id") or "")), reverse=True)
    sample = ordered[:12]
    latest = str(ordered[0].get("added") or "") if ordered else ""

    def tag_html(it: dict) -> tuple[str, str]:
        sc = [_tag_en(en, t) or "Scope" for t in (it.get("scope") or [])]
        st = [_tag_en(en, t) or "Style" for t in (it.get("style") or [])]
        tags = sc + st
        html = ("".join(f'<i class="sc">{esc(t)}</i>' for t in sc)
                + "".join(f"<i>{esc(t)}</i>" for t in st))
        return html, " · ".join(tags)

    cards = []
    for it in sample:
        tags_html, tags_text = tag_html(it)
        w, h = int(it.get("width") or 0), int(it.get("height") or 0)
        dims = f' width="{w}" height="{h}"' if w and h else ""
        thumb = str(it.get("thumb") or "")
        src = f'{img_base}/{thumb}' if thumb else ""
        alt = tags_text or f'Geoscience figure {it["id"]}'
        doi = doi_bare(it.get("doi")) if it.get("doi") else ""
        doi_link = (f'<a href="{esc(doi_url(doi))}" target="_blank" rel="noopener">DOI ↗</a>'
                    if doi else "")
        meta = f'{esc(str(it.get("added") or ""))}'
        if w and h:
            meta += f' · {w}×{h}'
        cards.append(
            f'<article class="en-fig"><a class="card" href="/en/figure/{esc(it["id"])}/" data-id="{esc(it["id"])}" title="{esc(tags_text)}">'
            f'<span class="c-covbox"><img src="{esc(src)}" data-rel="{esc(thumb)}" data-try="1"{dims} alt="{esc(alt)}" loading="lazy"></span>'
            f'<span class="cap"><span class="tags">{tags_html}</span></span></a>'
            f'<div class="en-fig-meta"><span>{esc(meta)}</span>{doi_link}</div></article>'
        )
    fig_grid = "\n".join(cards)
    bases = [img_base] + [s["base"] for s in sources if s.get("base") and s.get("base") != img_base]
    fallback_script = ("<script>(function(){var B=" + json.dumps(bases) +
                       ";document.addEventListener('error',function(e){var i=e.target;if(!i||i.tagName!=='IMG'||!i.dataset.rel)return;"
                       "var n=parseInt(i.dataset.try||'1',10);if(n>=B.length){i.style.opacity='.25';return;}"
                       "i.dataset.try=String(n+1);i.src=B[n]+'/'+i.dataset.rel;},true);})();</script>")

    def chips(counter: Counter, kind: str) -> str:
        vals = sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0])))
        out = []
        for tag, n in vals:
            label = _tag_en(en, tag) or "Other"
            href = "/en/figures/?" + ("scope=" if kind == "scope" else "style=") + quote(tag_slug(label), safe="")
            cls = "en-chip scope" if kind == "scope" else "en-chip"
            out.append(f'<a class="{cls}" href="{esc(href)}">{esc(label)}<b>{n}</b></a>')
        return "".join(out)

    scope_counter = Counter(str(t) for it in items for t in (it.get("scope") or []))
    style_counter = Counter(str(t) for it in items for t in (it.get("style") or []))
    n_scopes = len(scope_counter)
    n_styles = len(style_counter)
    home_logo = "/assets/logo-sm.png?v=" + asset_ver("logo-sm.png")

    body = f"""<header class="site en-hero">
  <p class="kicker">{esc(home["kicker"])}</p>
  <h1 class="home-title"><img class="logo" src="{esc(home_logo)}" alt="GeoSciPlot logo">{esc(home["title"])}</h1>
  <p class="lede">{esc(home["lede"])}</p>
  <div class="en-actions">
    <a class="en-btn primary" href="/en/figures/">{esc(home["cta_primary"])}<span class="arr">→</span></a>
    <a class="en-btn" href="/en/statistics/">Archive Statistics<span class="arr">→</span></a>
    <a class="en-btn" href="/en/about/">{esc(home["cta_secondary"])}<span class="arr">→</span></a>
  </div>
  <ul class="en-stats">
    <li><b>{len(items)}</b><span>{esc(home["stat_1_label"])}</span></li>
    <li><b>{n_scopes}</b><span>{esc(home["stat_2_label"])}</span></li>
    <li><b>{n_styles}</b><span>{esc(home["stat_3_label"])}</span></li>
    <li><b>100%</b><span>{esc(home["stat_4_label"])}</span></li>
  </ul>
  <p style="margin:14px 0 0;font-family:var(--mono);font-size:var(--fs-xs);color:var(--faint)">{esc(home["updated"])} {esc(latest)}</p>
</header>

{_fx_ticker([(_tag_en(en, t) or "Other", n) for t, n in style_counter.most_common(8)], "ARCHIVE / STYLE INDEX")}
<section class="en-section" id="figures" aria-labelledby="recent-h">
  <div class="en-sec-head">
    <div><h2 id="recent-h">{esc(home["recent_title"])}</h2></div>
    <p>{esc(home["recent_desc"])}</p>
  </div>
  <div class="en-figs">
{fig_grid}
  </div>
  <p style="margin:22px 0 0"><a class="en-sec-link" href="/en/figures/">{esc(home["recent_link"])}</a></p>
</section>
{fallback_script}

<section class="en-section" id="browse" aria-labelledby="browse-h">
  <div class="en-sec-head">
    <div><h2 id="browse-h">{esc(home["taxonomy_title"])}</h2></div>
    <p>{esc(home["taxonomy_desc"])}</p>
  </div>
  <h3 class="en-subhead">{esc(home["scope_heading"])}</h3>
  <div class="en-chips">{chips(scope_counter, "scope")}</div>
  <h3 class="en-subhead">{esc(home["style_heading"])}</h3>
  <div class="en-chips">{chips(style_counter, "style")}</div>
</section>

<section class="en-section" id="design" aria-labelledby="design-h">
  <div class="en-sec-head">
    <div><h2 id="design-h">{esc(home["features_title"])}</h2></div>
    <p>{esc(home["features_desc"])}</p>
  </div>
  <div class="en-features">
    <article class="en-feature"><span class="n">{esc(home["feature_1_no"])}</span><h3>{esc(home["feature_1_title"])}</h3><p>{esc(home["feature_1_text"])}</p></article>
    <article class="en-feature"><span class="n">{esc(home["feature_2_no"])}</span><h3>{esc(home["feature_2_title"])}</h3><p>{esc(home["feature_2_text"])}</p></article>
    <article class="en-feature"><span class="n">{esc(home["feature_3_no"])}</span><h3>{esc(home["feature_3_title"])}</h3><p>{esc(home["feature_3_text"])}</p><a href="/en/about/">{esc(home["feature_3_link"])}</a></article>
  </div>
</section>"""

    # JSON-LD: English WebSite + CollectionPage/ItemList (all figures, English glosses only).
    ld_site = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": SITE_URL + "/#website",
        "name": cfg.get("title", "GeoSciPlot"),
        "alternateName": "Earth-science figure reference gallery",
        "url": SITE_URL + "/",
        "description": site["meta_description"],
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": "https://www.zbhgis.com/#website",
                     "name": "zbhgis", "url": "https://www.zbhgis.com/en"},
        "publisher": _AUTHOR_EN,
    }
    list_items = []
    for i, it in enumerate(ordered):
        tags = [_tag_en(en, t) for t in ((it.get("scope") or []) + (it.get("style") or []))]
        tags = [t for t in tags if t]
        list_items.append({"@type": "ListItem", "position": i + 1,
                           "name": " · ".join(tags) or f'Geoscience figure {it["id"]}',
                           "url": f'{SITE_URL}/en/figure/{it["id"]}/'})
    ld_col = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "@id": SITE_URL + "/en/#page",
        "name": "GeoSciPlot — selected figures",
        "description": site["home_description"],
        "url": SITE_URL + "/en/",
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website",
                     "name": "GeoSciPlot", "url": SITE_URL + "/"},
        "hasPart": {"@type": "ItemList", "name": "All figures in GeoSciPlot",
                    "numberOfItems": len(ordered), "itemListElement": list_items},
    }
    head = _json_ld(ld_site) + _json_ld(ld_col)
    return _en_shell(cfg, en, title=site["title_tag"], desc=site["meta_description"],
                     path="/en/", body=body, active="home", head_extra=head)


def build_about(cfg: dict) -> str:
    en = load_en()
    site = en["site"]
    about = en["about"]
    src = ROOT / "content" / "about.en.md"
    doc = ""
    if src.exists():
        try:
            from render_md import parse_md
            _, doc, _, _ = parse_md(src.read_text(encoding="utf-8"))
        except ImportError:
            print("· English About: scripts/render_md.py missing, body skipped")
    # Drop the duplicated first H1, matching the Chinese About builder.
    doc = re.sub(r'<h2 id="doc-1" class="md-h1">.*?</h2>\n*', "", doc, count=1)
    updated = time.strftime("%Y-%m-%d", time.localtime(src.stat().st_mtime)) if src.exists() else ""
    body = f"""<header class="site en-hero en-about-hero">
  <p class="kicker">{esc(about["kicker"])}</p>
  <h1 class="spage-title">{esc(about["title"])}</h1>
  <p class="lede">{esc(about["lede"])}</p>
</header>
<div class="about-wrap">
<article class="about-body">{doc}</article>
<p class="en-updated">Last updated {esc(updated)}</p>
</div>"""
    ld_about = {
        "@context": "https://schema.org", "@type": "AboutPage",
        "name": "About GeoSciPlot",
        "url": SITE_URL + "/en/about/",
        "description": site["about_description"],
        "inLanguage": "en",
        "mainEntity": _AUTHOR_EN,
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website",
                     "name": "GeoSciPlot", "url": SITE_URL + "/"},
    }
    ld_bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
            {"@type": "ListItem", "position": 2, "name": "About", "item": SITE_URL + "/en/about/"},
        ],
    }
    return _en_shell(cfg, en, title=f'{about["title"]} — {site["subtitle"]}',
                     desc=site["about_description"], path="/en/about/", body=body,
                     active="about", head_extra=_json_ld(ld_about) + _json_ld(ld_bc))


def _img_bases(img_base: str, sources: list[dict]) -> list[str]:
    return [img_base] + [s["base"] for s in sources if s.get("base") and s.get("base") != img_base]


def _fallback_script(img_base: str, sources: list[dict]) -> str:
    bases = _img_bases(img_base, sources)
    return ("<script>(function(){var B=" + json.dumps(bases) +
            ";document.addEventListener('error',function(e){var i=e.target;if(!i||i.tagName!=='IMG'||!i.dataset.rel)return;"
            "var n=parseInt(i.dataset.try||'1',10);if(n>=B.length){i.style.opacity='.25';return;}"
            "i.dataset.try=String(n+1);i.src=B[n]+'/'+i.dataset.rel;},true);})();</script>")


def _fig_tags_en(en: dict, it: dict) -> list[str]:
    raw = list(it.get("scope") or []) + list(it.get("style") or [])
    return [_tag_en(en, t) or "Other" for t in raw]


def _fig_tags_html(en: dict, it: dict) -> str:
    sc = "".join(f'<i class="sc">{esc(_tag_en(en, t) or "Other")}</i>' for t in (it.get("scope") or []))
    st = "".join(f'<i>{esc(_tag_en(en, t) or "Other")}</i>' for t in (it.get("style") or []))
    return sc + st


def _fig_card_html(en: dict, it: dict, img_base: str) -> str:
    tid = str(it["id"])
    tags_html = _fig_tags_html(en, it)
    tags_text = " · ".join(_fig_tags_en(en, it)) or f"Geoscience figure {tid}"
    w, h = int(it.get("width") or 0), int(it.get("height") or 0)
    dims = f' width="{w}" height="{h}"' if w and h else ""
    thumb = str(it.get("thumb") or "")
    src = f"{img_base}/{thumb}" if thumb else ""
    doi = doi_bare(it.get("doi")) if it.get("doi") else ""
    doi_link = (f'<a href="{esc(doi_url(doi))}" target="_blank" rel="noopener">DOI ↗</a>'
                if doi else "")
    meta = str(it.get("added") or "") + (f" · {w}×{h}" if w and h else "")
    img = (f'<span class="c-covbox"><img src="{esc(src)}" data-rel="{esc(thumb)}" data-try="1"{dims} '
           f'alt="{esc(tags_text)}" loading="lazy"></span>') if src else ""
    return (f'<article class="en-fig"><a class="card" href="/en/figure/{esc(tid)}/" data-id="{esc(tid)}" title="{esc(tags_text)}">'
            f'{img}<span class="cap"><span class="tags">{tags_html}</span></span></a>'
            f'<div class="en-fig-meta"><span>{esc(meta)}</span>{doi_link}</div></article>')


def build_gallery(cfg: dict, items: list[dict], img_base: str, sources: list[dict]) -> str:
    en = load_en()
    site = en["site"]
    lib = en["library"]
    ordered = sorted(items, key=lambda it: (str(it.get("added") or ""), str(it.get("id") or "")), reverse=True)
    initial = "\n".join(_fig_card_html(en, it, img_base) for it in ordered[:24])
    body = f"""<header class="site en-lib-hero">
  <p class="kicker">{esc(lib["kicker"])}</p>
  <h1 class="spage-title">{esc(lib["title"])}</h1>
  <p class="lede">{esc(lib["lede"])}</p>
</header>
<section class="en-lib" aria-labelledby="en-fig-tools-title">
  <h2 id="en-fig-tools-title" class="skip">{esc(lib["search"])}</h2>
  <div class="en-lib-tools" role="search">
    <div class="en-field en-field-q"><label for="enFigSearch">{esc(lib["search"])}</label>
      <input id="enFigSearch" type="search" placeholder="{esc(lib["search_placeholder"])}" autocomplete="off" spellcheck="false"></div>
    <div class="en-field"><label for="enFigScope">{esc(lib["scope"])}</label><select id="enFigScope"><option value="">{esc(lib["all"])}</option></select></div>
    <div class="en-field"><label for="enFigStyle">{esc(lib["style"])}</label><select id="enFigStyle"><option value="">{esc(lib["all"])}</option></select></div>
    <div class="en-field"><label for="enFigColor">{esc(lib["color"])}</label>
      <input id="enFigColor" type="text" value="#D01C8B" placeholder="{esc(lib["color_placeholder"])}" maxlength="7" autocomplete="off" spellcheck="false" aria-label="HEX colour"></div>
    <div class="en-field"><label for="enFigSort">{esc(lib["sort"])}</label><select id="enFigSort">
      <option value="newest">{esc(lib["newest"])}</option><option value="oldest">{esc(lib["oldest"])}</option>
      <option value="largest">{esc(lib["largest"])}</option><option value="smallest">{esc(lib["smallest"])}</option>
      <option value="color">{esc(lib["color_sort"])}</option><option value="random">{esc(lib["random"])}</option></select></div>
    <button type="button" id="enFigReset" class="en-btn en-lib-reset">{esc(lib["reset"])}</button>
  </div>
  <p class="en-lib-count" id="enFigCount" aria-live="polite">{len(items)} {esc(lib["figures"])}</p>
  <div id="enFigGrid" class="en-figs en-lib-grid">{initial}</div>
  <nav id="enFigPager" class="en-pager" aria-label="Pagination"></nav>
  <p class="en-source-note">{esc(en["figure"]["copyright"])}</p>
</section>"""
    ld_col = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "@id": SITE_URL + "/en/figures/#page",
        "name": "GeoSciPlot — English figure gallery",
        "description": site["home_description"],
        "url": SITE_URL + "/en/figures/",
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website", "name": cfg.get("title", "GeoSciPlot"), "url": SITE_URL + "/"},
        "mainEntity": {
            "@type": "ItemList", "name": "All figures in GeoSciPlot (English)",
            "numberOfItems": len(ordered),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1,
                 "name": " · ".join(_fig_tags_en(en, it)) or f"Geoscience figure {it['id']}",
                 "url": f"{SITE_URL}/en/figure/{it['id']}/"}
                for i, it in enumerate(ordered)
            ],
        },
    }
    ld_bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
            {"@type": "ListItem", "position": 2, "name": "Gallery", "item": SITE_URL + "/en/figures/"},
        ],
    }
    cfg_json = json.dumps({
        "tags": en["tags"], "library": lib, "figure": en["figure"], "imgBase": img_base,
    }, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    scripts = (
        _fallback_script(img_base, sources) + "\n"
        f'<script>window.GSP_EN = {cfg_json};</script>\n'
        f'<script src="/assets/gallery-data.js?v={asset_ver("gallery-data.js")}"></script>'
    )
    return _en_shell(cfg, en,
                     title=f'Figure Gallery — Earth-Science Figure Reference | {cfg.get("title", "GeoSciPlot")}',
                     desc=lib["lede"], path="/en/figures/", body=body, active="library",
                     head_extra=_json_ld(ld_col) + _json_ld(ld_bc), scripts=scripts)


def _related_figures(items: list[dict], cur: dict, n: int = 6) -> list[dict]:
    cid = cur.get("id")
    csc = set(cur.get("scope") or [])
    cst = set(cur.get("style") or [])
    scored = []
    for it in items:
        if it.get("id") == cid:
            continue
        score = 2 * len(csc & set(it.get("scope") or [])) + len(cst & set(it.get("style") or []))
        if score <= 0:
            continue
        scored.append((score, str(it.get("added") or ""), str(it.get("id") or ""), it))
    scored.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    return [x[3] for x in scored[:n]]


def build_figure_detail(cfg: dict, it: dict, items: list[dict], img_base: str, sources: list[dict]) -> str:
    en = load_en()
    fig = en["figure"]
    fid = str(it["id"])
    scopes = list(it.get("scope") or [])
    styles = list(it.get("style") or [])
    scopes_en = [_tag_en(en, t) or "Other" for t in scopes]
    styles_en = [_tag_en(en, t) or "Other" for t in styles]
    tags_en = scopes_en + styles_en
    tags_text = ", ".join(tags_en)
    added = str(it.get("added") or "")
    w, h = int(it.get("width") or 0), int(it.get("height") or 0)
    dims = f"{w}×{h} px" if w and h else ""
    doi = doi_bare(it.get("doi")) if it.get("doi") else ""
    thumb = str(it.get("thumb") or "")
    full = str(it.get("full") or "")
    full_src = f"{img_base}/{full}" if full else (f"{img_base}/{thumb}" if thumb else "")
    thumb_src = f"{img_base}/{thumb}" if thumb else full_src
    alt = tags_text or f"Geoscience figure {fid}"
    desc = (f"Geoscience figure #{fid} tagged {tags_text}. Added {added}."
            + (f" Source DOI: {doi}." if doi else "")
            + " Inspect panel layout, composition and dominant colours in GeoSciPlot.") if tags_text else (
            f"Geoscience figure #{fid} in the GeoSciPlot reference gallery, added {added}.")
    if len(desc) > 158:
        desc = desc[:155].rsplit(" ", 1)[0] + "…"

    chips = []
    for t, label in zip(scopes, scopes_en):
        chips.append(f'<a class="en-kw" href="/en/figures/?scope={esc(tag_slug(label))}">{esc(label)}</a>')
    for t, label in zip(styles, styles_en):
        chips.append(f'<a class="en-kw" href="/en/figures/?style={esc(tag_slug(label))}">{esc(label)}</a>')

    rows = []
    def row(label, val, raw=False):
        if not val:
            return
        rows.append(f'<div class="en-meta-row"><dt>{esc(label)}</dt><dd>{val if raw else esc(val)}</dd></div>')
    row(fig["added"], added)
    row(fig["dimensions"], dims)
    row(fig["scope"], ", ".join(scopes_en))
    row(fig["style"], ", ".join(styles_en))
    row(fig["figure_id"], fid)
    row(fig["doi"], f'<a href="{esc(doi_url(doi))}" target="_blank" rel="noopener">{esc(doi)} ↗</a>' if doi else "", raw=True)

    colors = [c for c in (it.get("colors") or []) if re.match(r"^#[0-9A-Fa-f]{6}$", str(c.get("hex", "")))]
    pal = "".join(
        f'<div class="en-color"><span class="en-swatch" style="background:{esc(c["hex"])}"></span>'
        f'<span class="en-color-meta"><b>{esc(c["hex"].upper())}</b><i>{float(c.get("pct") or 0):.1f}%</i></span></div>'
        for c in colors[:10]
    )

    rel = _related_figures(items, it, 6)
    rel_html = ""
    if rel:
        cards = []
        for r in rel:
            rthumb = str(r.get("thumb") or "")
            rsrc = f"{img_base}/{rthumb}" if rthumb else ""
            rw, rh = int(r.get("width") or 0), int(r.get("height") or 0)
            rdims = f' width="{rw}" height="{rh}"' if rw and rh else ""
            rtags = " · ".join(_fig_tags_en(en, r)) or f"Figure {r['id']}"
            cards.append(
                f'<a class="en-rel" href="/en/figure/{esc(r["id"])}/">'
                + (f'<img src="{esc(rsrc)}" data-rel="{esc(rthumb)}" data-try="1"{rdims} alt="{esc(rtags)}" loading="lazy">' if rsrc else "")
                + f'<span>{esc(rtags)}</span></a>'
            )
        rel_html = (f'<section class="en-record-sec"><h2>{esc(fig["related"])}</h2>'
                    f'<div class="en-rel-grid">{"".join(cards)}</div></section>')

    actions = []
    if doi:
        actions.append(f'<a class="en-btn primary" href="{esc(doi_url(doi))}" target="_blank" rel="noopener">{esc(fig["open_doi"])}</a>')
    if full_src:
        actions.append(f'<a class="en-btn" href="{esc(full_src)}" target="_blank" rel="noopener">{esc(fig["open_image"])}</a>')
    actions.append('<a class="en-btn" href="/en/figures/">' + esc(fig["back"]) + "</a>")

    body = f"""<article class="en-record">
  <header class="en-record-head">
    <p class="kicker">{esc(fig["kicker"])}</p>
    <p class="en-record-back"><a href="/en/figures/">{esc(fig["back"])}</a></p>
    <h1>Geoscience figure {esc(fid)}</h1>
    <div class="en-kws en-record-tags">{''.join(chips)}</div>
    <div class="en-actions">{''.join(actions)}</div>
  </header>
  <div class="en-record-grid">
    <figure class="en-record-figure">
      <img src="{esc(full_src)}" data-rel="{esc(full)}" data-try="1"{(f' width="{w}" height="{h}"' if w and h else '')} alt="{esc(alt)}" loading="eager">
      <figcaption>{esc(' · '.join(x for x in [added, dims] if x))}</figcaption>
    </figure>
    <div class="en-record-body">
      <section class="en-record-sec"><h2>{esc(fig["metadata"])}</h2><dl class="en-meta">{''.join(rows)}</dl></section>
      {f'<section class="en-record-sec"><h2>{esc(fig["palette"])}</h2><div class="en-palette">{pal}</div></section>' if pal else ''}
      {rel_html}
      <p class="en-source-note">{esc(fig["copyright"])}</p>
    </div>
  </div>
</article>"""

    ld_img = {
        "@context": "https://schema.org", "@type": "ImageObject",
        "url": f"{SITE_URL}/en/figure/{fid}/",
        "contentUrl": full_src or None,
        "thumbnailUrl": thumb_src or None,
        "name": f"Geoscience figure {fid}" + (f" — {tags_text}" if tags_text else ""),
        "description": desc,
        "width": w or None,
        "height": h or None,
        "datePublished": added or None,
        "keywords": ", ".join(tags_en) or None,
        "inLanguage": "en",
        "isBasedOn": doi_url(doi) if doi else None,
        "isPartOf": {"@type": "CollectionPage", "name": "GeoSciPlot", "url": SITE_URL + "/en/figures/"},
        "publisher": _AUTHOR_EN,
    }
    ld_img = {k: v for k, v in ld_img.items() if v is not None}
    ld_bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
            {"@type": "ListItem", "position": 2, "name": "Gallery", "item": SITE_URL + "/en/figures/"},
            {"@type": "ListItem", "position": 3, "name": f"Geoscience figure {fid}", "item": f"{SITE_URL}/en/figure/{fid}/"},
        ],
    }
    # 最多 2 个标签，保证 <title> 不超过 ~65 字符；放不下时回落到 1 个标签或仅图号。
    fig_suffix = f"Figure {fid} | GeoSciPlot"
    title_tag = fig_suffix
    for n in (2, 1):
        if len(tags_en) >= n:
            cand = f"{' · '.join(tags_en[:n])} — {fig_suffix}"
            if len(cand) <= 65:
                title_tag = cand
                break
    scripts = _fallback_script(img_base, sources)
    og_full = full_src if full_src.startswith(("http://", "https://")) else (SITE_URL + full_src if full_src else "")
    return _en_shell(cfg, en, title=title_tag, desc=desc,
                     path=f"/en/figure/{fid}/", body=body, active="figure",
                     zh_path=f"/{fid}/",
                     og_type="article", og_image=og_full, og_image_alt=alt,
                     og_image_dims=(w, h) if w and h else None,
                     head_extra=_json_ld(ld_img) + _json_ld(ld_bc), scripts=scripts)


_G_ICO_LEFT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>'
_G_ICO_RIGHT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18l6-6-6-6"/></svg>'
_G_ICO_DOC = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg>'
_G_ICO_CLOCK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
_G_ICO_USER = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/></svg>'
_G_IMG_RE = re.compile(r'<p class="wk-img"><img src="([^"]+)" alt="([^"]*)" loading="lazy"></p>')


def _rewrite_guide_images_en(doc: str, mapping: dict, img_base: str) -> str:
    if not mapping:
        return doc

    def rep(m: re.Match) -> str:
        raw = html.unescape(m.group(1))
        rec = mapping.get(raw)
        if not rec:
            return m.group(0)
        disp, full = rec.get("disp", ""), rec.get("full", "")
        if not disp:
            return m.group(0)
        wh = (f' width="{int(rec["width"])}" height="{int(rec["height"])}"'
              if rec.get("width") and rec.get("height") else "")
        return (f'<p class="wk-img"><img src="{img_base}/{disp}" data-rel="{disp}"'
                f' data-lightbox-src="{img_base}/{full}"{wh} alt="{m.group(2)}"'
                f' loading="lazy" decoding="async"></p>')

    return _G_IMG_RE.sub(rep, doc)


def build_guide_en(cfg: dict, en: dict, img_base: str) -> list[str]:
    """English mapping guides (/en/guide/ + /en/guide/<slug>/) built from
    translated Markdown in content/en/guide/."""
    import shutil
    from render_md import parse_md

    src = ROOT / "content" / "en" / "guide"
    if not src.is_dir():
        return []
    mapping = {}
    gm_path = ROOT / "meta" / "guide_images.json"
    if gm_path.is_file():
        try:
            mapping = json.loads(gm_path.read_text(encoding="utf-8")).get("items") or {}
        except Exception:
            mapping = {}
    posts = []
    for md in sorted(src.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        # English guides cite GeoSciPlot figure records; keep readers on the
        # English record pages instead of the Chinese /<id>/ routes.
        text = re.sub(r"https://geosciplot\.zbhgis\.com/([0-9a-f]{10})/?",
                      r"https://geosciplot.zbhgis.com/en/figure/\1/", text)
        meta, doc, toc, plain = parse_md(text)
        doc = (doc.replace('title="切换高亮"', 'title="Toggle highlight"')
                  .replace('title="折叠/展开"', 'title="Collapse / expand"')
                  .replace('title="复制"', 'title="Copy"'))
        title = str(meta.get("title") or "").strip()
        if not title:
            title = next((txt for lv, hid, txt in toc if hid == "doc-1"), md.stem)
        slug = str(meta.get("slug") or "").strip() or md.stem
        date = str(meta.get("date") or "")[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            date = ""
        summary = str(meta.get("summary") or "").strip()
        doc = _rewrite_guide_images_en(doc, mapping, img_base)
        doc = re.sub(r'<h2 id="doc-1" class="md-h1">.*?</h2>\n*', "", doc, count=1)
        toc = [t for t in toc if t[1] != "doc-1"]
        if not summary:
            for p in re.findall(r"<p>(.*?)</p>", doc, re.S):
                t = html.unescape(re.sub(r"<[^>]+>", "", p)).strip()
                if len(t) >= 30:
                    summary = t[:160] + ("…" if len(t) > 160 else "")
                    break
        try:
            month = datetime.strptime(date[:7], "%Y-%m").strftime("%B %Y")
        except Exception:
            month = ""
        first_img = re.search(r'<p class="wk-img"><img src="([^"]+)"', doc)
        posts.append({
            "slug": slug, "title": title, "date": date, "month": month,
            "doc": doc, "toc": toc, "words": len(plain),
            "reading": max(1, -(-len(plain) // 200)), "summary": summary,
            "og_image": html.unescape(first_img.group(1)) if first_img else "",
        })
    if not posts:
        return []
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)

    def side_nav(cur: str) -> str:
        rows = "".join(
            f'<a class="wk-side-link" data-active="{str(q["slug"] == cur).lower()}" '
            f'href="../{q["slug"]}/">{esc(q["title"])}</a>' for q in posts)
        return (f'<aside class="wk-side"><div class="wk-side-in"><nav class="wk-side-nav">'
                f'<div class="wk-side-hd">Guides</div>{rows}</nav></div></aside>')

    def pn_cell(pn: dict | None, to_next: bool) -> str:
        if not pn:
            return '<span class="wk-pn-empty" aria-hidden="true"></span>'
        cls = "wk-pn wk-pn-to-next" if to_next else "wk-pn"
        ico, lbl = ((_G_ICO_RIGHT, "Next guide") if to_next else (_G_ICO_LEFT, "Previous guide"))
        return (f'<a class="{cls}" href="../{pn["slug"]}/"><span class="wk-pn-dir">'
                f'{lbl}{ico}</span><span class="wk-pn-ttl">{esc(pn["title"])}</span></a>')

    scripts = (
        f'<script defer src="/assets/image-lightbox.js?v={asset_ver("image-lightbox.js")}"></script>\n'
        f'<script defer src="/assets/article-toc.js?v={asset_ver("article-toc.js")}"></script>'
    )
    guide_root = SITE / "en" / "guide"
    shutil.rmtree(guide_root, ignore_errors=True)
    guide_root.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(posts):
        prev_p = posts[i - 1] if i > 0 else None
        next_p = posts[i + 1] if i + 1 < len(posts) else None
        toc_rows = "".join(
            f'<a class="wk-toc-link" data-lv="{lv}" href="#{hid}">{esc(txt)}</a>'
            for lv, hid, txt in p["toc"])
        body = f"""<div class="wk-shell">
{side_nav(p["slug"])}
<div class="wk-main"><article>
<h1 class="wk-deco wk-h1">{esc(p["title"])}</h1>
<div class="wk-tagsrow"><span class="wk-tag">{esc(p["month"])}</span></div>
<div class="wk-meta"><a href="https://github.com/zbhgis" target="_blank" rel="noopener" title="Author on GitHub">{_G_ICO_USER}ZBHGIS</a><span>{_G_ICO_DOC}{p["words"]} words</span><span>{_G_ICO_CLOCK}about {p["reading"]} min read</span></div>
<div class="wk-dates"><span>Published <time datetime="{esc(p["date"])}">{esc(p["date"])}</time></span></div>
<div class="wk-content">{p["doc"]}</div>
<nav class="wk-prevnext" aria-label="Guide navigation">{pn_cell(prev_p, False)}{pn_cell(next_p, True)}</nav>
</article></div>
<aside class="wk-toc"><div class="wk-toc-in"><h4 class="wk-side-hd">On this page</h4><nav>{toc_rows}</nav></div></aside>
</div>"""
        ld_w = {
            "@context": "https://schema.org", "@type": "BlogPosting",
            "@id": SITE_URL + f"/en/guide/{p['slug']}/#article",
            "headline": p["title"], "description": p["summary"] or None,
            "datePublished": p["date"] or None, "dateModified": p["date"] or None,
            "inLanguage": "en",
            "url": SITE_URL + f"/en/guide/{p['slug']}/",
            "mainEntityOfPage": {"@type": "WebPage", "@id": SITE_URL + f"/en/guide/{p['slug']}/"},
            "author": _AUTHOR_EN,
            "publisher": {"@type": "Organization", "name": cfg.get("title", "GeoSciPlot"), "url": SITE_URL,
                          "logo": {"@type": "ImageObject", "url": SITE_URL + "/assets/logo.png"},
                          "founder": _AUTHOR_EN},
            "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website",
                         "name": cfg.get("title", "GeoSciPlot"), "url": SITE_URL + "/"},
            "image": p["og_image"] or None,
            "articleSection": "Mapping Guides",
            "keywords": "geoscience, cartography, map projection, scientific figure, map design, Python",
        }
        ld_w = {k: v for k, v in ld_w.items() if v is not None}
        ld_bc = {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
                {"@type": "ListItem", "position": 2, "name": "Guides", "item": SITE_URL + "/en/guide/"},
                {"@type": "ListItem", "position": 3, "name": p["title"], "item": SITE_URL + f"/en/guide/{p['slug']}/"},
            ],
        }
        d = guide_root / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(
            _en_shell(cfg, en, title=f'{p["title"]} — GeoSciPlot Guides',
                      desc=p["summary"] or p["title"], path=f"/en/guide/{p['slug']}/",
                      body=body, active="guide-post", zh_path=f"/guide/{p['slug']}/",
                      og_type="article", og_image=p["og_image"] or "",
                      og_image_alt=p["title"],
                      head_extra=_json_ld(ld_w) + _json_ld(ld_bc), scripts=scripts),
            encoding="utf-8")

    groups: dict[str, dict] = {}
    for p in posts:
        key = p["date"][:7] or "0000-00"
        groups.setdefault(key, {"label": p["month"] or p["date"][:7] or "Undated", "items": []})
        groups[key]["items"].append(p)
    ordered = sorted(groups.items(), key=lambda kv: kv[0], reverse=True)
    chips = "".join(
        f'<a class="wk-btn" href="#m-{key}">{esc(g["label"])} <span class="n">{len(g["items"])}</span></a>'
        for key, g in ordered)
    sections = ""
    for key, g in ordered:
        rows = ""
        for p in g["items"]:
            rows += (f'<a class="wk-line" href="{p["slug"]}/"><span class="wk-line-in">'
                     f'<span class="wk-line-main"><h3 class="wk-line-ttl">{esc(p["title"])}</h3>'
                     f'<p class="wk-line-sum">{esc(p["summary"])}</p></span>'
                     f'<span class="wk-line-side"><span class="wk-line-tags">'
                     f'<span class="wk-tag">{esc(p["month"])}</span></span>'
                     f'<span class="wk-line-date">{esc(p["date"])}</span></span></span></a>')
        sections += (f'<section class="wk-group" id="m-{key}">'
                     f'<div class="wk-label"><span>{esc(g["label"])}</span>'
                     f'<span class="wk-label-right">{len(g["items"])} guides</span></div>{rows}</section>')
    n_guide = len(posts)
    body = f"""<header class="site">
  <p class="kicker">GEOSCIPLOT · GUIDES</p>
  <h1 class="spage-title">Mapping Guides</h1>
  <p class="lede">Practical notes on scientific map-making, map projections and publication-ready figures — {n_guide} guides in English.</p>
</header>

<div class="wk-quicknav">{chips}</div>
<div class="wk-groups">{sections}</div>"""
    col = {
        "@context": "https://schema.org", "@type": "CollectionPage",
        "@id": SITE_URL + "/en/guide/#page", "name": "GeoSciPlot Mapping Guides",
        "headline": "Mapping Guides — GeoSciPlot", "url": SITE_URL + "/en/guide/",
        "description": f"Practical notes on scientific map-making, map projections and publication-ready figures — {n_guide} guides in English.",
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website",
                     "name": cfg.get("title", "GeoSciPlot"), "url": SITE_URL + "/"},
        "hasPart": {"@type": "ItemList", "name": "Mapping Guides", "numberOfItems": n_guide,
                    "itemListElement": [
                        {"@type": "ListItem", "position": j + 1, "name": p["title"],
                         "url": SITE_URL + f"/en/guide/{p['slug']}/"} for j, p in enumerate(posts)]},
    }
    bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
            {"@type": "ListItem", "position": 2, "name": "Guides", "item": SITE_URL + "/en/guide/"},
        ],
    }
    (guide_root / "index.html").write_text(
        _en_shell(cfg, en, title=f"Mapping Guides — Geoscience Figure Design | {en['site']['title']}",
                  desc=f"Practical notes on scientific map-making, map projections and publication-ready figures — {n_guide} guides in English.",
                  path="/en/guide/", body=body, active="guide", zh_path="/guide/",
                  head_extra=_json_ld(col) + _json_ld(bc)),
        encoding="utf-8")
    print(f"· English mapping guides: /en/guide/ + {n_guide} guides")
    return [f"/en/guide/{p['slug']}/" for p in posts]


def build_search_en(cfg: dict, items: list[dict]) -> str:
    """English figure search page (/en/search/), noindex like /search/."""
    en = load_en()
    payload = []
    for it in items:
        scopes = [_tag_en(en, t) or "Other" for t in (it.get("scope") or [])]
        styles = [_tag_en(en, t) or "Other" for t in (it.get("style") or [])]
        payload.append({
            "i": str(it.get("id") or ""),
            "d": doi_bare(it.get("doi") or ""),
            "s": scopes,
            "t": styles,
            "m": str(it.get("added") or ""),
        })
    data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = f"""<header class="site en-hero">
  <p class="kicker">GEOSCIPLOT · SEARCH</p>
  <h1 class="spage-title">Search the Figure Archive</h1>
  <p class="lede">Search all {len(items)} archived geoscience figures by DOI, geographic scope, chart style or archive date.</p>
</header>
<section class="en-section" aria-label="Figure search">
  <form class="en-search-form" role="search" onsubmit="return false">
    <label class="sr-only" for="enSearchQ">Search figures</label>
    <input id="enSearchQ" class="search" type="search" placeholder="Search DOI, scope, style, date…" autocomplete="off">
  </form>
  <p class="en-lib-count" id="enSearchCount" aria-live="polite">Start typing to search the archive.</p>
  <div class="en-record-grid" id="enSearchResults"></div>
</section>
<script>
(function(){{
  var data = {data_json};
  var q = document.getElementById('enSearchQ');
  var count = document.getElementById('enSearchCount');
  var box = document.getElementById('enSearchResults');
  if (!q || !box) return;
  function esc(s){{ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){{ return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]; }}); }}
  function run(){{
    var terms = q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);
    var hits = terms.length ? data.filter(function(p){{
      var hay = [p.i, p.d, p.m, (p.s || []).join(' '), (p.t || []).join(' ')].join(' ').toLowerCase();
      return terms.every(function(t){{ return hay.indexOf(t) >= 0; }});
    }}) : [];
    if (!terms.length) {{ count.textContent = 'Start typing to search the archive.'; box.innerHTML = ''; return; }}
    count.textContent = hits.length + ' result' + (hits.length === 1 ? '' : 's');
    box.innerHTML = hits.slice(0, 60).map(function(p){{
      return '<a class="en-record" href="/en/figure/' + encodeURIComponent(p.i) + '/">' +
        '<p class="en-record-meta">' + esc(p.m) + '</p><h3>' + esc(p.d || ('Figure ' + p.i)) + '</h3>' +
        '<p class="en-record-authors">' + esc((p.s || []).join(' · ')) + ' · ' + esc((p.t || []).join(' · ')) + '</p></a>';
    }}).join('') + (hits.length > 60 ? '<p class="en-source-note">Showing the first 60 results; refine your query to narrow them down.</p>' : '');
  }}
  q.addEventListener('input', run);
  run();
}})();
</script>"""
    return _en_shell(cfg, en,
                     title="Search — GeoSciPlot",
                     desc=f"Search all {len(items)} archived geoscience figures by DOI, geographic scope, chart style or date.",
                     path="/en/search/", body=body, active="figures",
                     robots="noindex, follow", canonical=False)


def build_stats_en(cfg: dict, items: list[dict]) -> str:
    """Static English archive statistics (/en/statistics/)."""
    en = load_en()
    scope_ct = Counter(str(t) for it in items for t in (it.get("scope") or []))
    style_ct = Counter(str(t) for it in items for t in (it.get("style") or []))
    month_ct = Counter(str(it.get("added") or "")[:7] for it in items if it.get("added"))
    prefix_ct = Counter()
    for it in items:
        doi = doi_bare(it.get("doi") or "")
        if doi.startswith("10.") and "/" in doi:
            prefix_ct[doi.split("/", 1)[0]] += 1
    color_ct = Counter(str(c).lower() for it in items for c in (it.get("colors") or []) if c)

    def tag_chips(counter, kind):
        rows = sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0])))
        out = []
        for tag, n in rows:
            label = _tag_en(en, tag) or "Other"
            href = "/en/figures/?" + ("scope=" if kind == "scope" else "style=") + quote(tag_slug(label), safe="")
            out.append(f'<a class="en-chip{" scope" if kind == "scope" else ""}" href="{esc(href)}">{esc(label)}<b>{n}</b></a>')
        return "".join(out)

    month_rows = sorted(month_ct.items(), key=lambda kv: kv[0], reverse=True)
    month_html = "".join(f'<span class="en-chip" style="cursor:default">{esc(m)}<b>{n}</b></span>' for m, n in month_rows)
    prefix_html = "".join(
        f'<span class="en-chip" style="cursor:default">{esc("https://doi.org/" + k)}<b>{n}</b></span>'
        for k, n in sorted(prefix_ct.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    )
    color_html = "".join(
        f'<span class="en-chip" style="cursor:default"><i style="display:inline-block;width:11px;height:11px;'
        f'border-radius:2px;background:#{esc(c)};margin-right:6px;vertical-align:-1px"></i>#{esc(c)}<b>{n}</b></span>'
        for c, n in sorted(color_ct.items(), key=lambda kv: (-kv[1], kv[0]))[:24]
    )
    body = f"""<header class="site en-hero">
  <p class="kicker">GEOSCIPLOT · STATISTICS</p>
  <h1 class="spage-title">Archive Statistics</h1>
  <p class="lede">A quantitative overview of the GeoSciPlot figure archive: {len(items)} published geoscience figures across {len(scope_ct)} geographic scopes and {len(style_ct)} chart styles.</p>
</header>

<section class="en-section" aria-labelledby="st-overview">
  <div class="en-sec-head"><div><h2 id="st-overview">Overview</h2></div>
    <p>Counts are computed from the archive metadata at build time.</p></div>
  <div class="st-hero">
    <div class="st-tile st-tc1"><b>{len(items)}</b><span>figures</span></div>
    <div class="st-tile st-tc2"><b>{len(scope_ct)}</b><span>geographic scopes</span></div>
    <div class="st-tile st-tc3"><b>{len(style_ct)}</b><span>chart styles</span></div>
    <div class="st-tile st-tc4"><b>{len(month_ct)}</b><span>archive months</span></div>
  </div>
</section>

<section class="en-section" aria-labelledby="st-scopes">
  <div class="en-sec-head"><div><h2 id="st-scopes">Geographic scopes</h2></div>
    <p>Click a scope to filter the English figure gallery.</p></div>
  <div class="en-chips">{tag_chips(scope_ct, "scope")}</div>
</section>

<section class="en-section" aria-labelledby="st-styles">
  <div class="en-sec-head"><div><h2 id="st-styles">Chart styles</h2></div></div>
  <div class="en-chips">{tag_chips(style_ct, "style")}</div>
</section>

<section class="en-section" aria-labelledby="st-months">
  <div class="en-sec-head"><div><h2 id="st-months">Archive timeline</h2></div>
    <p>Figures grouped by the month they were added to GeoSciPlot.</p></div>
  <div class="en-chips">{month_html}</div>
</section>

<section class="en-section" aria-labelledby="st-colors">
  <div class="en-sec-head"><div><h2 id="st-colors">Most used colours</h2></div>
    <p>Frequencies extracted from the colour palettes of all archived figures.</p></div>
  <div class="en-chips">{color_html}</div>
</section>

<section class="en-section" aria-labelledby="st-prefixes">
  <div class="en-sec-head"><div><h2 id="st-prefixes">Top DOI prefixes</h2></div>
    <p>Publishers and journals represented most often in the archive.</p></div>
  <div class="en-chips">{prefix_html}</div>
</section>

<p class="en-source-note">Looking for a specific map or chart? <a href="/en/figures/">Browse the English figure gallery</a> or read the <a href="/en/guide/">cartography guides</a>.</p>"""
    ld = {
        "@context": "https://schema.org", "@type": "WebPage",
        "@id": SITE_URL + "/en/statistics/#webpage", "url": SITE_URL + "/en/statistics/",
        "name": "Archive Statistics — GeoSciPlot",
        "description": f"Statistics for {len(items)} published geoscience figures: geographic scopes, chart styles, timeline, colours and DOI prefixes.",
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website", "name": cfg.get("title", "GeoSciPlot"), "url": SITE_URL + "/"},
    }
    bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
            {"@type": "ListItem", "position": 2, "name": "Statistics", "item": SITE_URL + "/en/statistics/"},
        ],
    }
    return _en_shell(cfg, en,
                     title="Archive Statistics — GeoSciPlot",
                     desc=f"Statistics for {len(items)} published geoscience figures: scopes, chart styles, timeline, colours and DOI prefixes.",
                     path="/en/statistics/", body=body, active="figures",
                     zh_path="/statistics/", head_extra=_json_ld(ld) + _json_ld(bc))


def build_colorlab_en(cfg: dict, sources: list[dict], active: int = 0, minify_js=None) -> str:
    """English Colour Lab (/en/color-lab/): browser-only palette inspector."""
    en = load_en()
    js_src = (ROOT / "assets_src" / "color-lab.js").read_text(encoding="utf-8")
    js_en = translate_colorlab_js(js_src)
    if minify_js is not None:
        js_en = minify_js(js_en)
    assert_no_visible_cjk(js_en)
    assets = SITE / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "color-lab.en.js").write_text(js_en, encoding="utf-8", newline="")

    cl_desc = ("Crop a scientific figure to list its dominant colours as HEX/RGB codes, "
               "replace a chosen colour with a new one, and preview protanopia, deuteranopia, "
               "tritanopia or achromatopsia simulations. Runs entirely in the browser and exports PNG.")
    body = """<header class="site en-hero">
  <p class="kicker">GEOSCIPLOT · COLOUR LAB</p>
  <h1 class="spage-title">Colour Lab</h1>
  <p class="lede">Crop a region to rank its dominant colours, replace a chosen colour, and preview colour-vision simulations — all locally in your browser, with a downloadable PNG.</p>
</header>

<div class="clayout">
  <section class="cl-stage-col">
    <div class="cl-toolbar">
      <span class="searchbox"><input id="cl-id" class="search" type="search" placeholder="Figure ID: c29fd21ed1" autocomplete="off"><button id="cl-load" type="button">Load</button></span>
      <button id="cl-random" class="cl-btn" type="button">Random figure</button>
    </div>
    <div class="cl-meta" id="cl-meta" hidden></div>
    <div class="cl-stage" id="cl-stage">
      <canvas id="cl-canvas" width="0" height="0"></canvas>
      <div class="cl-overlay" id="cl-overlay"><div class="cl-selbox" id="cl-selbox"></div></div>
      <p class="cl-placeholder" id="cl-placeholder">Enter a figure id to load the original image</p>
      <i class="cl-grip" id="cl-grip" title="Drag to resize the display (40%–100%)" aria-hidden="true"></i>
      <div class="cl-loading" id="cl-loading" hidden><span class="cl-spin"></span>Loading…</div>
    </div>
    <div class="cl-stagebar">
      <span class="cl-group">
        <button id="cl-selmode" class="cl-btn" type="button" aria-pressed="false" title="Turn on to drag a region for colour statistics; when off, click the canvas to open the magnifier">Start selection</button>
        <span id="cl-selinfo"></span>
        <button id="cl-clearsel" class="cl-btn" type="button" disabled>Clear selection</button>
      </span>
      <span class="cl-group">
        <label class="cl-check"><input type="checkbox" id="cl-highlight"> Highlight pixels to be replaced</label>
        <label class="cl-check" title="Colour of the highlight overlay"><input type="color" id="cl-hlcolor" value="#FF4081"> Highlight colour</label>
      </span>
      <span class="cl-group">
        <span class="cl-cb"><label for="cl-cbtype">Colour-vision simulation</label><select id="cl-cbtype" title="Changes the preview display only, not pixel values; approximates colour-vision deficiency with dichromatic matrices"><option value="">None</option><option value="prot" title="Protanopia: missing red cones; red, green and orange colours are confused">Protanopia</option><option value="deut" title="Deuteranopia: missing green cones; the most common colour-vision deficiency">Deuteranopia</option><option value="trit" title="Tritanopia: missing blue cones; blue/green and yellow/red are confused">Tritanopia</option><option value="achroma" title="Achromatopsia: only lightness differences remain">Achromatopsia</option></select><input type="range" id="cl-cbstrength" class="tolrange" min="10" max="100" step="5" value="100" aria-label="Colour-vision simulation strength" title="Simulation strength: 100% = full dichromacy; lower values approximate partial deficiencies"><span class="mono" id="cl-cbstrengthval">100%</span></span>
      </span>
    </div>
    <p class="cl-status" id="cl-status"></p>
  </section>

  <aside class="cl-panel">
    <section>
      <h3>Dominant colours · current region</h3>
      <div class="cl-row"><label>Count</label><input type="range" id="cl-count" min="4" max="20" step="1" value="8" aria-label="Number of dominant colours"><span class="mono" id="cl-countval">8</span></div>
      <div class="cl-palette" id="cl-palette"><p class="cl-note">Colours are counted automatically after loading an image</p></div>
      <div class="cl-blacklist" id="cl-blacklist" hidden>
        <div class="cl-bl-head"><span>Blacklist · excluded from colour counts</span><button id="cl-blclear" class="cl-btn cl-mini" type="button">Clear</button></div>
        <div class="cl-bl-chips" id="cl-blchips"></div>
      </div>
    </section>
    <section>
      <h3>Replace colour</h3>
      <div class="cl-row"><label>Target colour</label><span class="cl-target"><span class="cl-chip" id="cl-target-chip"></span><span class="mono" id="cl-target-hex">None</span></span></div>
      <div class="cl-row"><label>New colour</label><input type="color" id="cl-newcolor" value="#df5235"></div>
      <div class="cl-row"><label>Tolerance</label><input type="range" id="cl-tol" min="0" max="150" value="60"><span class="mono" id="cl-tolval">60</span></div>
      <div class="cl-row"><label>Scope</label><select id="cl-scope"><option value="sel">Selected region</option><option value="all">Whole image</option></select></div>
      <div class="cl-actions"><button id="cl-replace" class="cl-btn cl-primary" type="button" disabled>Replace colour</button></div>
    </section>
    <section>
      <h3>Result</h3>
      <div class="cl-actions">
        <button id="cl-undo" class="cl-btn" type="button" disabled>Undo last step</button>
        <button id="cl-resetimg" class="cl-btn" type="button">Restore original</button>
        <button id="cl-cbapply" class="cl-btn" type="button" disabled title="Bake the current colour-vision simulation into the image pixels (undoable); the downloadable PNG will be the simulated image">Bake simulation</button>
        <button id="cl-download" class="cl-btn cl-primary" type="button" disabled>Download PNG</button>
      </div>
    </section>
  </aside>
</div>

<div class="cl-zoom" id="cl-zoom" hidden>
  <div class="cl-zoom-bar">
    <span class="mono" id="cl-zoom-pct">100%</span>
    <button id="cl-zoom-out" class="cl-btn" type="button" title="Zoom out">−</button>
    <button id="cl-zoom-in" class="cl-btn" type="button" title="Zoom in">＋</button>
    <button id="cl-zoom-fit" class="cl-btn" type="button">Fit to window</button>
    <button id="cl-zoom-one" class="cl-btn" type="button">1:1</button>
    <span class="cl-zoom-tip">Scroll to zoom · drag to pan · Esc to close</span>
    <button id="cl-zoom-close" class="cl-btn cl-primary" type="button">Close</button>
  </div>
  <div class="cl-zoom-view" id="cl-zoom-view"><canvas id="cl-zoom-canvas" width="0" height="0"></canvas></div>
</div>"""

    ld_app = {
        "@context": "https://schema.org", "@type": "WebApplication",
        "@id": SITE_URL + "/en/color-lab/#app",
        "name": "Colour Lab · " + cfg.get("title", "GeoSciPlot"),
        "url": SITE_URL + "/en/color-lab/",
        "description": cl_desc,
        "applicationCategory": "DesignApplication",
        "operatingSystem": "Any modern web browser",
        "browserRequirements": "Requires JavaScript",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "isAccessibleForFree": True,
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": SITE_URL + "/#website",
                     "name": cfg.get("title", "GeoSciPlot"), "url": SITE_URL + "/"},
        "publisher": _AUTHOR_EN,
    }
    ld_bc = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "GeoSciPlot", "item": SITE_URL + "/en/"},
            {"@type": "ListItem", "position": 2, "name": "Colour Lab", "item": SITE_URL + "/en/color-lab/"},
        ],
    }
    cfg_json = json.dumps({"sources": [s["base"] for s in sources], "active": int(active)},
                          ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    tags_json = json.dumps(en.get("tags", {}), ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    scripts = (
        f'<script>window.GALLERY = {cfg_json}; window.COLORLAB_TAGS = {tags_json};</script>\n'
        f'<script src="/assets/gallery-data.js?v={asset_ver("gallery-data.js")}"></script>\n'
        f'<script src="/assets/color-lab.en.js?v={asset_ver("color-lab.en.js")}"></script>'
    )
    return _en_shell(cfg, en,
                     title="Colour Lab — Colour Extractor & Simulator | GeoSciPlot",
                     desc=cl_desc,
                     path="/en/color-lab/", body=body, active="colorlab",
                     zh_path="/color-lab/",
                     head_extra=_json_ld(ld_app) + _json_ld(ld_bc),
                     scripts=scripts)


def build_404_en(cfg: dict, en: dict) -> str:
    """English 404 page (/en/404.html); root 404.html hands /en/* misses here."""
    body = """<div style="text-align:center;padding:72px 24px 24px">
  <p class="kicker">404 · Not Found</p>
  <h1 style="font-size:clamp(36px,6vw,56px);margin:16px 0 12px">Page not found</h1>
  <p style="color:var(--dim);margin:0">The address may have changed or never existed.</p>
  <p style="margin-top:28px;display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><a class="btn-inline" href="/en/">Back to gallery home</a><a class="btn-inline" href="/en/search/">Search figures</a></p>
</div>"""
    return _en_shell(cfg, en, title="Page not found | GeoSciPlot", desc="The requested page could not be found.",
                     path="/en/404.html", body=body, robots="noindex, follow", canonical=False)


def build_en_pages(cfg: dict, items: list[dict], img_base: str, sources: list[dict],
                   active: int = 0, minify_js=None) -> None:
    """Write English pages: /en/, /en/about/, /en/figures/ and /en/figure/<id>/."""
    import shutil
    en = load_en()
    en_dir = SITE / "en"
    about_dir = en_dir / "about"
    figures_dir = en_dir / "figures"
    colorlab_dir = en_dir / "color-lab"
    about_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    colorlab_dir.mkdir(parents=True, exist_ok=True)
    (en_dir / "index.html").write_text(
        build_full_gallery_page(cfg, items, img_base, sources, path="/en/", active="home", minify_js=minify_js),
        encoding="utf-8")
    (about_dir / "index.html").write_text(build_about(cfg), encoding="utf-8")
    (figures_dir / "index.html").write_text(
        build_full_gallery_page(cfg, items, img_base, sources, path="/en/figures/", active="library", minify_js=minify_js),
        encoding="utf-8")
    (colorlab_dir / "index.html").write_text(build_colorlab_en(cfg, sources, active, minify_js), encoding="utf-8")
    guide_urls = build_guide_en(cfg, en, img_base)
    stats_dir = en_dir / "statistics"
    stats_dir.mkdir(parents=True, exist_ok=True)
    (stats_dir / "index.html").write_text(build_stats_en(cfg, items), encoding="utf-8")
    search_dir = en_dir / "search"
    search_dir.mkdir(parents=True, exist_ok=True)
    (search_dir / "index.html").write_text(build_search_en(cfg, items), encoding="utf-8")
    (en_dir / "404.html").write_text(build_404_en(cfg, en), encoding="utf-8")
    detail_root = en_dir / "figure"
    shutil.rmtree(detail_root, ignore_errors=True)
    for it in items:
        d = detail_root / str(it["id"])
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_figure_detail(cfg, it, items, img_base, sources), encoding="utf-8")
    unmapped = sorted({str(t) for it in items for t in (list(it.get("scope") or []) + list(it.get("style") or []))
                       if not _tag_en(en, t)})
    if unmapped:
        print("! English pages: unmapped tags kept as generic label: " + ", ".join(unmapped))
    print(f"· English pages: /en/ + /en/about/ + /en/figures/ + {len(items)} figure records")
