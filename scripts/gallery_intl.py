#!/usr/bin/env python3
"""Generate localized copies of gallery.js for the en/es/fr full-gallery pages.

The Chinese gallery script is the single behavioural source.  Localized copies
are produced mechanically: hard-coded UI strings are replaced by L10N lookups,
tag labels are translated through the same GSP_EN.tags dictionary used by the
figure pages, and card links point to /<locale>/figure/<id>/.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets_src" / "gallery.js"
SITE = ROOT / "site"

L10N = {
    "en": {
        "img_fail": "Image failed to load (source temporarily unavailable)",
        "views": "views",
        "first": "First visit",
        "theme_light": "Switch to light mode",
        "theme_dark": "Switch to dark mode",
        "fs_lg": "Font size: large (click to reset)",
        "fs_std": "Font size: standard (click to enlarge)",
        "search_hint": "Enter an id / DOI / tag keyword to search; separate multiple terms with spaces (all must match)",
        "found": "Found {a} / {b} figures",
        "not_found": "No figures found for “{q}”",
        "figure": "Figure",
        "no_image": "No image",
        "copied": "Copied",
        "page_title": "Page {n}",
        "pages": "{n} pages",
        "count_filtered": "Showing {a} / {b} figures",
        "count_total": "{n} figures",
        "strict_on": "Strict mode on: every tag carried by a figure in this group must be selected (click to turn off)",
        "strict_off": "Strict mode: every tag carried by a figure in this group must be selected; figures with any unselected tag are excluded",
        "strict_prefix": "Strict · ",
        "uploaded": "Uploaded",
        "search_word": "Search",
        "color_word": "Colour",
        "share_ge": "share ≥",
        "filters_open": "Filters ▴",
        "filters_closed": "Filters ▾",
        "filter_active": "Current filters: ",
        "filter_toggle": "Show or hide filter controls",
    },
    "es": {
        "img_fail": "Error al cargar la imagen (fuente temporalmente no disponible)",
        "views": "vistas",
        "first": "Primera visita",
        "theme_light": "Cambiar a modo claro",
        "theme_dark": "Cambiar a modo oscuro",
        "fs_lg": "Tamaño de letra: grande (clic para restablecer)",
        "fs_std": "Tamaño de letra: estándar (clic para ampliar)",
        "search_hint": "Introduce un id / DOI / palabra clave de etiqueta; separa varios términos con espacios (deben coincidir todos)",
        "found": "Encontradas {a} / {b} figuras",
        "not_found": "No se encontraron figuras para «{q}»",
        "figure": "Figura",
        "no_image": "Sin imagen",
        "copied": "Copiado",
        "page_title": "Página {n}",
        "pages": "{n} páginas",
        "count_filtered": "Mostrando {a} / {b} figuras",
        "count_total": "{n} figuras",
        "strict_on": "Modo estricto activado: todas las etiquetas de una figura de este grupo deben estar seleccionadas (clic para desactivar)",
        "strict_off": "Modo estricto: todas las etiquetas de una figura de este grupo deben estar seleccionadas; se excluyen las figuras con alguna etiqueta sin seleccionar",
        "strict_prefix": "Estricto · ",
        "uploaded": "Subido",
        "search_word": "Buscar",
        "color_word": "Color",
        "share_ge": "proporción ≥",
        "filters_open": "Filtros ▴",
        "filters_closed": "Filtros ▾",
        "filter_active": "Filtros activos: ",
        "filter_toggle": "Mostrar u ocultar los controles de filtro",
    },
    "fr": {
        "img_fail": "Échec du chargement de l’image (source temporairement indisponible)",
        "views": "vues",
        "first": "Première visite",
        "theme_light": "Passer en mode clair",
        "theme_dark": "Passer en mode sombre",
        "fs_lg": "Taille de police : grande (cliquer pour réinitialiser)",
        "fs_std": "Taille de police : standard (cliquer pour agrandir)",
        "search_hint": "Saisissez un id / DOI / mot-clé d’étiquette ; séparez plusieurs termes par des espaces (tous doivent correspondre)",
        "found": "{a} / {b} figures trouvées",
        "not_found": "Aucune figure trouvée pour « {q} »",
        "figure": "Figure",
        "no_image": "Aucune image",
        "copied": "Copié",
        "page_title": "Page {n}",
        "pages": "{n} pages",
        "count_filtered": "Affichage de {a} / {b} figures",
        "count_total": "{n} figures",
        "strict_on": "Mode strict activé : toutes les étiquettes d’une figure de ce groupe doivent être sélectionnées (cliquer pour désactiver)",
        "strict_off": "Mode strict : toutes les étiquettes d’une figure de ce groupe doivent être sélectionnées ; les figures portant une étiquette non sélectionnée sont exclues",
        "strict_prefix": "Strict · ",
        "uploaded": "Ajouté",
        "search_word": "Rechercher",
        "color_word": "Couleur",
        "share_ge": "part ≥",
        "filters_open": "Filtres ▴",
        "filters_closed": "Filtres ▾",
        "filter_active": "Filtres actifs : ",
        "filter_toggle": "Afficher ou masquer les filtres",
    },
}

# (old, new) pairs applied to the Chinese source.  Each must occur exactly once
# in the executable code (comments are not touched).
REPL = [
    (
        '  var CFG = window.GALLERY, ITEMS = window.GALLERY_DATA || [], PAGE = window.GALLERY_PAGE || 30;\n  if (!CFG) return;\n',
        '  var CFG = window.GALLERY, ITEMS = window.GALLERY_DATA || [], PAGE = window.GALLERY_PAGE || 30;\n'
        '  if (!CFG) return;\n'
        '  var __L10N__;\n'
        '  var TAGS = (window.GSP_EN && window.GSP_EN.tags) || {};\n'
        '  var FIG_BASE = "__FIG_BASE__";\n'
        '  function T(k) { return __L10N__[k] || k; }\n'
        '  function F(k, a, b) { var s = T(k); if (a !== undefined) s = s.replace("{a}", String(a)); if (b !== undefined) s = s.replace("{b}", String(b)); return s; }\n'
        '  function tagLabel(t) { return TAGS[t] || t; }\n'
        '  function tagList(sel) { var shown = sel.slice(0, 3).map(tagLabel).join(", "); return sel.length > 3 ? shown + " +" + (sel.length - 3) : shown; }\n',
    ),
    # Make the home/pass search index include translated tag labels.
    (
        '    it.se = parts.join(" ").toLowerCase();\n  });\n',
        '    it.se = parts.join(" ").toLowerCase();\n  });\n'
        '  ITEMS.forEach(function (it) {\n'
        '    var extra = (it.sc || []).concat(it.st || []).map(tagLabel).join(" ");\n'
        '    if (extra) it.se = ((it.se || "") + " " + extra).toLowerCase();\n'
        '  });\n',
    ),
    ('ph.textContent = "图片加载失败（图源暂时不可用）";', 'ph.textContent = T("img_fail");'),
    ('viewsEl.textContent = n ? n + " 次" : "首次";', 'viewsEl.textContent = n ? n + " " + T("views") : T("first");'),
    ('themeBtn.title = dark ? "切换为浅色模式" : "切换为深色模式";', 'themeBtn.title = dark ? T("theme_light") : T("theme_dark");'),
    ('fsBtn.title = fsOn ? "字号：放大（点击还原）" : "字号：标准（点击放大）";', 'fsBtn.title = fsOn ? T("fs_lg") : T("fs_std");'),
    (
        "sCount.textContent = \"找到 \" + hits.length + \" / \" + ITEMS.length + \" 张\";",
        "sCount.textContent = F(\"found\", hits.length, ITEMS.length);",
    ),
    (
        "sList.innerHTML = '<p class=\"spage-hint\">输入 id / DOI / 标签关键词开始检索；多个词用空格分隔（需同时命中）</p>';",
        "sList.innerHTML = '<p class=\"spage-hint\">' + escHtml(T(\"search_hint\")) + '</p>';",
    ),
    (
        "sList.innerHTML = '<p class=\"spage-empty\" role=\"status\">未找到与 “' + escHtml(raw) + '” 相关的图片</p>';",
        "sList.innerHTML = '<p class=\"spage-empty\" role=\"status\">' + escHtml(T(\"not_found\").replace(\"{q}\", raw)) + '</p>';",
    ),
    (
        "alt=\"图 ' + escHtml(it.id) + '\"></span>'",
        "alt=\"' + escHtml(T(\"figure\")) + ' ' + escHtml(it.id) + '\"></span>'",
    ),
    (": '<span class=\"sres-media sres-noimg\">无图</span>';", ": '<span class=\"sres-media sres-noimg\">' + escHtml(T(\"no_image\")) + '</span>';"),
    ("hl(\"图 \" + it.id, tokens)", "hl(T(\"figure\") + \" \" + it.id, tokens)"),
    ('pctEl.textContent = "已复制";', 'pctEl.textContent = T("copied");'),
    ("+ ' title=\"第 ' + i + ' 页\">' + i + '</button>';", "+ ' title=\"' + T(\"page_title\").replace(\"{n}\", String(i)) + '\">' + i + '</button>';"),
    ('a.href = it.id + "/";', 'a.href = FIG_BASE + it.id + "/";'),
    ('img.alt = "图 " + it.id;', 'img.alt = T("figure") + " " + it.id;'),
    ('bd.textContent = tg[bi];', 'bd.textContent = tagLabel(tg[bi]);'),
    ('a.title = it.sub || "";', 'a.title = tg.map(tagLabel).join(" · ");'),
    ('if (info) info.textContent = "共 " + pages + " 页";', 'if (info) info.textContent = T("pages").replace("{n}", String(pages));'),
    (
        'count.textContent = filtered ? "匹配 " + list.length + " / " + ITEMS.length + " 张"\n                                   : "共 " + ITEMS.length + " 张";',
        'count.textContent = filtered ? F("count_filtered", list.length, ITEMS.length)\n                                   : T("count_total").replace("{n}", String(ITEMS.length));',
    ),
    (
        '        b.title = state[strictKey]\n          ? "严格模式开：图片携带的该组每个标签都必须被选中（点击关闭）"\n          : "严格模式：图片携带的该组每个标签都必须被选中，带任一未选中标签的图会被排除";',
        '        b.title = state[strictKey] ? T("strict_on") : T("strict_off");',
    ),
    (
        '    [["scope", "范围"], ["style", "样式"]].forEach(function (g) {\n'
        '      var sel = state[g[0]];\n'
        '      if (sel) {\n'
        '        parts.push(g[1] + " " + (state[g[0] + "Strict"] ? "严格 · " : "")\n'
        '          + (sel.length <= 3 ? sel.join("、") : sel.slice(0, 3).join("、") + " 等 " + sel.length + " 项"));\n'
        '      }\n'
        '    });\n'
        '    if (state.from || state.to) parts.push("上传 " + (state.from || "…") + " ~ " + (state.to || "…"));\n'
        '    if (state.q) parts.push("搜索 " + state.q);\n'
        '    if (state.color) parts.push("颜色 " + state.color + " ±" + state.tol\n'
        '      + (state.minpct > 0 ? " · 占比≥" + state.minpct + "%" : ""));',
        '    [["scope", "scope"], ["style", "style"]].forEach(function (g) {\n'
        '      var sel = state[g[0]];\n'
        '      if (sel) {\n'
        '        parts.push(T(g[1]) + " " + (state[g[0] + "Strict"] ? T("strict_prefix") : "") + tagList(sel));\n'
        '      }\n'
        '    });\n'
        '    if (state.from || state.to) parts.push(T("uploaded") + " " + (state.from || "…") + " ~ " + (state.to || "…"));\n'
        '    if (state.q) parts.push(T("search_word") + " " + state.q);\n'
        '    if (state.color) parts.push(T("color_word") + " " + state.color + " ±" + state.tol\n'
        '      + (state.minpct > 0 ? " · " + T("share_ge") + state.minpct + "%" : ""));',
    ),
    (
        '    filterBtn.textContent = (open ? "筛选 ▴" : "筛选 ▾") + (list.length ? " · " + list.length : "");',
        '    filterBtn.textContent = (open ? T("filters_open") : T("filters_closed")) + (list.length ? " · " + list.length : "");',
    ),
    (
        '    filterBtn.title = list.length ? "当前筛选：" + list.join(" / ") : "展开或收起筛选条件";',
        '    filterBtn.title = list.length ? T("filter_active") + list.join(" / ") : T("filter_toggle");',
    ),
    ('if (info) info.textContent = "共 " + pages0 + " 页";', 'if (info) info.textContent = T("pages").replace("{n}", String(pages0));'),
    ('if (tgAll.length) meta.push(hl(tgAll.join(" · "), tokens));', 'if (tgAll.length) meta.push(hl(tgAll.map(tagLabel).join(" · "), tokens));'),
]


def build_intl_gallery_source(src: str, loc: str) -> str:
    if loc not in L10N:
        raise ValueError(loc)
    out = src
    for old, new in REPL:
        if old not in out:
            raise RuntimeError(f"[gallery_intl:{loc}] source snippet missing: {old[:80]!r}")
        out = out.replace(old, new, 1)
    # Inject the literal dictionary and figure route base.  JSON is safe inside JS.
    l10n_js = json.dumps(L10N[loc], ensure_ascii=False)
    out = out.replace("var __L10N__;", "var __L10N__ = " + l10n_js + ";", 1)
    out = out.replace("__FIG_BASE__", f"/{loc}/figure/", 1)
    return out


def write_intl_gallery_js(site: Path, loc: str, minify_js=None) -> Path:
    """Write site/assets/gallery.<loc>.js using the current gallery config line."""
    base = (site / "assets" / "gallery.js").read_text(encoding="utf-8")
    cfg_line = base.split("\n", 1)[0]
    if not cfg_line.startswith("window.GALLERY = "):
        raise RuntimeError("unexpected gallery.js header")
    src = build_intl_gallery_source(SRC.read_text(encoding="utf-8"), loc)
    js = cfg_line + "\n" + (minify_js(src) if minify_js else src)
    dst = site / "assets" / f"gallery.{loc}.js"
    dst.write_text(js, encoding="utf-8", newline="")
    with gzip.open(str(dst) + ".gz", "wb", compresslevel=9) as f:
        f.write(js.encode("utf-8"))
    return dst


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_site  # type: ignore
    for locale in ("en", "es", "fr"):
        p = write_intl_gallery_js(SITE, locale, build_site.minify_js)
        print(locale, p.stat().st_size)
