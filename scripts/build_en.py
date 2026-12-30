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
import json
import re
import time
from urllib.parse import quote

from site_common import ROOT, SITE_URL, asset_ver, esc, doi_bare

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
    "alternateName": "浩瀚地学",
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
        {"@type": "WebSite", "@id": "https://www.zbhgis.com/#website", "name": "浩瀚地学", "url": "https://www.zbhgis.com/"},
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
              active: str = "", head_extra: str = "") -> str:
    """Standalone English page shell (same visual language, no Chinese copy)."""
    nav = en["nav"]
    site = en["site"]
    url = SITE_URL + path
    if path == "/en/":
        zh_path = "/"
    elif path == "/en/about/":
        zh_path = "/about/"
    else:
        zh_path = ""
    alternates = ""
    if zh_path:
        alternates = (
            f'\n<link rel="alternate" hreflang="en" href="{esc(url)}">'
            f'\n<link rel="alternate" hreflang="zh-CN" href="{esc(SITE_URL + zh_path)}">'
            f'\n<link rel="alternate" hreflang="x-default" href="{esc(SITE_URL + zh_path)}">'
        )
    logo = f'{SITE_URL}/assets/logo.png?v={asset_ver("logo.png")}'
    logo_sm = f'/assets/logo-sm.png?v={asset_ver("logo-sm.png")}'
    favicon = f'/assets/favicon.png?v={asset_ver("favicon.png")}'
    css = f'/assets/style.css?v={asset_ver("style.css")}'
    motion = f'/assets/motion.js?v={asset_ver("motion.js")}'
    home_attr = ' data-active="true" aria-current="page"' if active == "home" else ' data-active="false"'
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
<li><a class="mnav-link"{about_attr} href="/en/about/">{esc(nav["about"])}</a></li>
<li><a class="mnav-link" href="https://www.zbhgis.com/en" target="_blank" rel="noopener">{esc(nav["main"])}</a></li>
<li><a class="mnav-link" href="/" hreflang="zh-CN" lang="zh-CN">{esc(nav["language_zh"])}</a></li>
<li class="mnav-more" data-open="false"><button type="button" class="mnav-link mnav-more-trigger" aria-haspopup="true" aria-expanded="false">{esc(nav["more"])}<svg class="mnav-more-caret" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" d="M6 9l6 6 6-6"/></svg></button><ul class="mnav-dd mnav-more-dd">{more_items}</ul></li>
</ul>
<details class="mnav-m">
<summary class="mnav-icon" title="{esc(nav["menu"])}" aria-label="{esc(nav["menu"])}">{_icon("menu")}</summary>
<ul class="mnav-dd">
<li><a href="/en/">{esc(nav["home"])}</a></li>
<li><a href="/en/about/">{esc(nav["about"])}</a></li>
<li><a href="/" hreflang="zh-CN" lang="zh-CN">{esc(nav["language_zh"])}</a></li>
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
<button type="button" class="tbtn" id="themeBtn" title="{esc(nav["theme"])}" aria-label="{esc(nav["theme"])}"><svg class="ic-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="3.6"/><path stroke-linecap="round" d="M12 2.8v2.2m0 14v2.2M21.2 12H19M5 12H2.8m14.5 6.2-1.6-1.6M8.3 8.3 6.7 6.7m10.8 0-1.6 1.6M8.3 15.7l-1.6 1.6"/></svg><svg class="ic-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.354 15.354A9 9 0 0 1 8.646 3.646 9.003 9.003 0 0 0 12 21a9.003 9.003 0 0 0 8.354-5.646z"/></svg></button>
<button type="button" class="tbtn tbtn-fs" id="fsBtn" title="{esc(nav["font"])}" aria-label="{esc(nav["font"])}">A</button>
<a class="tbtn" href="https://github.com/{esc(cfg.get("owner") or "zbhgis")}/{esc(cfg["repo"])}" target="_blank" rel="noopener" title="{esc(nav["github"])}" aria-label="{esc(nav["github"])}">{_icon("github")}</a>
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
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<link rel="canonical" href="{esc(url)}">{alternates}
<meta property="og:site_name" content="{esc(site["title"])}">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_US">
<meta property="og:locale:alternate" content="zh_CN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(logo)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(logo)}">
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
<body class="en-page">
{header}
{fab}
<div class="wrap" id="main" tabindex="-1">
{body}
{footer}
</div>
<script defer src="{motion}"></script>
{script}
</body>
</html>
"""


def _tag_en(en: dict, tag: str) -> str:
    return str(en.get("tags", {}).get(str(tag), "")).strip()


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
        doi_link = (f'<a href="https://doi.org/{esc(doi)}" target="_blank" rel="noopener">DOI ↗</a>'
                    if doi else "")
        meta = f'{esc(str(it.get("added") or ""))}'
        if w and h:
            meta += f' · {w}×{h}'
        cards.append(
            f'<article class="en-fig"><a class="card" href="/{esc(it["id"])}/" data-id="{esc(it["id"])}" title="{esc(tags_text)}">'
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
            href = "/?" + ("scope=" if kind == "scope" else "style=") + quote(str(tag), safe="")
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
    <a class="en-btn primary" href="/">{esc(home["cta_primary"])}<span class="arr">→</span></a>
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
  <p style="margin:22px 0 0"><a class="en-sec-link" href="/">{esc(home["recent_link"])}</a></p>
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
                           "url": f'{SITE_URL}/{it["id"]}/'})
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


def build_en_pages(cfg: dict, items: list[dict], img_base: str, sources: list[dict]) -> None:
    """Write site/en/index.html and site/en/about/index.html."""
    en_dir = SITE / "en"
    about_dir = en_dir / "about"
    about_dir.mkdir(parents=True, exist_ok=True)
    (en_dir / "index.html").write_text(build_home(cfg, items, img_base, sources), encoding="utf-8")
    (about_dir / "index.html").write_text(build_about(cfg), encoding="utf-8")
    unmapped = sorted({str(t) for it in items for t in (list(it.get("scope") or []) + list(it.get("style") or []))
                       if not _tag_en(load_en(), t)})
    if unmapped:
        print("! English pages: unmapped tags kept as generic label: " + ", ".join(unmapped))
    print("· English pages: /en/ + /en/about/")
