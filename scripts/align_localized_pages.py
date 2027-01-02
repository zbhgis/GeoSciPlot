#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""让 GeoSciPlot 的 /en /es /fr 页面与中文模板保持同构、同交互、同资源量。

生成逻辑：中文页面是结构基线；本地化页保留自己的 <head>（标题/描述/canonical/hreflang/
JSON-LD）与页脚、右侧 rail，只把 <main> 内的模板换回中文同构并逐项翻译可见文案/链接。
覆盖：
  * /{loc}/statistics/  同构全站统计（stats-data.js + stats.js + 动态多语言词条）
  * /{loc}/search/      同构全站搜索（gallery-data.js + gallery.{loc}.js）
  * /{loc}/figure/<id>/ 同构图详情（灯箱、标签、配色复制、上一张/下一张）
  * /{loc}/guide/<slug>/ 补齐渲染样式切换按钮与本地化脚本（copy code / TOC / lightbox / gallery）
  * /{loc}/color-lab/   补齐 gallery.{loc}.js（与中文一致）、修正 fr 脚本语法错误

幂等：重复运行结果稳定；也可由 build_site.py 在 build_en_pages 之后调用。
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ASSETS = SITE / "assets"
LOCS = ("en", "es", "fr")

# ───────────────────────── 通用工具 ─────────────────────────

def rw(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if path.suffix == ".html":
        with gzip.open(str(path) + ".gz", "wb", compresslevel=9) as f:
            f.write(text.encode("utf-8"))


def asset_ver(name: str) -> str:
    p = ASSETS / name
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8]


def write_asset(name: str, text: str) -> None:
    p = ASSETS / name
    p.write_text(text, encoding="utf-8", newline="\n")
    with gzip.open(str(p) + ".gz", "wb", compresslevel=9) as f:
        f.write(text.encode("utf-8"))


def esc_attr(s: str) -> str:
    return (s.replace("&", "&amp;").replace('"', "&quot;")
            .replace("<", "&lt;").replace(">", "&gt;"))


def load_gsp_en(loc: str) -> dict:
    home = (SITE / loc / "index.html").read_text(encoding="utf-8")
    m = re.search(r"window\.GSP_EN\s*=\s*(\{.*?\})\s*;</script>", home, re.S)
    if not m:
        raise RuntimeError(f"GSP_EN not found in {loc}/index.html")
    return json.loads(m.group(1))


def strip_fab(html: str) -> str:
    """移除块首的 <div class="fab">...</div>（可能含嵌套 div）。"""
    start = html.find('<div class="fab">')
    if start < 0:
        return html
    i = start
    depth = 0
    token = re.compile(r"<div\b|</div\s*>")
    for m in token.finditer(html, start):
        if m.group(0).startswith("<div"):
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return html[:start] + html[m.end():]
    return html


def zh_content(path: Path) -> str:
    t = path.read_text(encoding="utf-8")
    i = t.find("<main")
    j = t.find("<footer", i)
    if i < 0 or j < 0:
        raise RuntimeError(f"main/footer not found in {path}")
    s = t[t.find(">", i) + 1:j]
    return strip_fab(s).strip()


def _normalize_main_wrapper(doc: str) -> str:
    """旧版英文静态页用 <div class="wrap" id="main"> 包裹正文，统一升级为 <main>。"""
    if "<main" in doc:
        return doc
    m = re.search(r'<div class="wrap" id="main"[^>]*>', doc)
    if not m:
        return doc
    doc = doc[:m.start()] + '<main class="wrap" id="main" tabindex="-1">' + doc[m.end():]
    f = doc.find("<footer", m.start())
    if f >= 0:
        fe = doc.find("</footer>", f)
        if fe >= 0:
            tail_start = fe + len("</footer>")
            close_m = re.match(r"\s*</div>", doc[tail_start:])
            if close_m:
                doc = doc[:tail_start] + "</main>" + doc[tail_start + close_m.end():]
    return doc


def replace_main_before_footer(doc: str, content: str) -> str:
    doc = _normalize_main_wrapper(doc)
    i = doc.find("<main")
    if i < 0:
        raise RuntimeError("main not found")
    k = doc.find(">", i) + 1
    f = doc.find("<footer", k)
    if f < 0:
        raise RuntimeError("footer not found")
    return doc[:k] + "\n" + content.strip() + "\n" + doc[f:]


def remove_body_en_page(doc: str) -> str:
    doc = re.sub(r'<body class="[^"]*\ben-page\b[^"]*"([^>]*)>', r"<body\1>", doc)
    doc = doc.replace('<body class="en-page">', "<body>")
    return doc


MANAGED_JS = (
    "stats-data.js", "stats.js", "gallery-data.js", "gallery", "motion.js",
    "lang-fab.js", "image-lightbox", "article-toc", "code-block", "papers",
    "img-fallback.js", "stats-i18n", "color-lab",
)


def _is_managed(src: str) -> bool:
    base = src.split("?")[0].split("/")[-1]
    return any(base == x or base.startswith(x) or (x == "gallery" and base.startswith("gallery"))
               for x in MANAGED_JS) or base.startswith("gallery.")


def replace_external_scripts(doc: str, tag_xml: str) -> str:
    """移除所有受管的 /assets 外部脚本标签，并把 tag_xml 插到 </main> 之后。"""
    doc = _normalize_main_wrapper(doc)
    def drop(m: re.Match) -> str:
        src = m.group(1)
        if "/assets/" not in src:
            return m.group(0)
        return "" if _is_managed(src) else m.group(0)

    doc = re.sub(r'<script\b[^>]*\bsrc="([^"]+)"[^>]*>\s*</script>', drop, doc)
    idx = doc.find("</main>")
    if idx < 0:
        raise RuntimeError("</main> missing")
    idx += len("</main>")
    return doc[:idx] + "\n" + tag_xml.strip() + "\n" + doc[idx:]


def script_tags(paths: list[str]) -> str:
    return "\n".join(f'<script defer src="{p}"></script>' for p in paths)


def ver_path(name: str) -> str:
    return f"/assets/{name}?v={asset_ver(name)}"


# 与中文 shell.html 末尾完全一致的灯箱挂载内联脚本：image-lightbox.<loc>.js
# 只定义 window.ImageLightbox，不会自启；缺失它时本地化图详情/guide 文章页的
# data-lightbox-src 图片无法放大（样式表 #lbx-styles 也不会注入）。
LBX_INIT = (
    '<script>try{var __lbx=function(){if(window.ImageLightbox)window.ImageLightbox.'
    'attachImageLightbox(document.body,{exclude:".logo"})};if(document.readyState==='
    '"loading")document.addEventListener("DOMContentLoaded",__lbx);else __lbx()}catch(e){}</script>'
)


def strip_lbx_init(doc: str) -> str:
    """幂等清理旧的灯箱初始化内联脚本，重建时统一追加到受管脚本之后。"""
    return re.sub(r'\s*<script>\s*try\{\s*var __lbx=.*?</script>', "", doc, flags=re.S)


# ───────────────────────── 本地化字串 ─────────────────────────

LOC_TXT = {
    "en": {
        "stats_h1": "Site statistics", "search_h1": "Search",
        "stats_kicker": "GEOSCIPLOT · STATS", "search_kicker": "GEOSCIPLOT · SEARCH",
        "overview": "Archive overview",
        "tile_fig": "Figures archived", "tile_tags": "Tags", "tile_latest": "Last updated",
        "tile_views": "Figure views",
        "top_views": "Most viewed", "top_sub": "Top 5 · by visitor views · all figures",
        "loading": "Loading…",
        "scope": "Scope", "scope_aria": "Filter by scope",
        "style": "Style", "style_aria": "Filter by style",
        "ar": "Orientation", "ar_aria": "Filter by orientation",
        "upload": "Uploaded", "from_aria": "Upload date from", "to_aria": "Upload date to",
        "date_title": "Filter by upload date (month-only dates match the whole month)",
        "all": "All", "reset": "Reset", "empty": "No figures match the current filters",
        "growth": "Upload timeline", "growth_sub": "By upload date · cumulative",
        "donut": "Dominant colours",
        "donut_sub": "First unblocked dominant colour per figure · grouped by colour family",
        "block_label": "Hide colours", "colors": [
            ("白", "White", "Hide white family"), ("黑", "Black", "Hide black family"),
            ("灰", "Grey", "Hide grey family"), ("红", "Red", "Hide red family"),
            ("橙", "Orange", "Hide orange family"), ("黄", "Yellow", "Hide yellow family"),
            ("绿", "Green", "Hide green family"), ("青", "Cyan", "Hide cyan family"),
            ("蓝", "Blue", "Hide blue family"), ("紫", "Purple", "Hide purple family"),
            ("粉", "Pink", "Hide pink family")],
        "bars": "Frequent colours",
        "bars_sub": "Counted when the family appears in a figure’s top 20 colours · grouped by family",
        "cloud": "Tag cloud",
        "cloud_sub": "Top: scope · bottom: style · size by number of figures",
        "cta_title": "Looking for a specific figure?",
        "cta_search": "Search the site",
        "cta_mid": ", or go back to the ",
        "cta_home": "gallery home",
        "cta_after_home": " to browse by tag, or open the ",
        "cta_color": "Colour Lab",
        "cta_end": " to pick and adjust colours.",
        "search_lede": "Search all {n} figures by id / DOI / tag / upload date; separate multiple terms with spaces (all must match).",
        "search_ph": "Search id / DOI / tag…",
        "figure_word": "Figure", "back_all": "Back to all",
        "full_row": "Original {size} · <a href=\"{href}\" target=\"_blank\" rel=\"noopener\">View original</a> (lightbox shows the original)",
        "cl_go": "Open Colour Lab · pick / adjust colours",
        "dt_date": "Uploaded", "dt_views": "Views", "dt_scope": "Scope", "dt_style": "Style",
        "dt_palette": "Palette",
        "prev": "Previous", "next": "Next",
        "swatch": "Click to copy {hex} · {pct}",
        "gallery_home": "Gallery home",
    },
    "es": {
        "stats_h1": "Estadísticas del sitio", "search_h1": "Búsqueda",
        "overview": "Resumen del archivo",
        "tile_fig": "Figuras archivadas", "tile_tags": "Etiquetas",
        "tile_latest": "Última actualización", "tile_views": "Vistas de figuras",
        "top_views": "Más vistas", "top_sub": "Top 5 · por visitas · todos los datos",
        "loading": "Cargando…",
        "scope": "Ámbito", "scope_aria": "Filtrar por ámbito",
        "style": "Estilo", "style_aria": "Filtrar por estilo",
        "ar": "Formato", "ar_aria": "Filtrar por formato",
        "upload": "Subido", "from_aria": "Fecha de subida desde", "to_aria": "Fecha de subida hasta",
        "date_title": "Filtrar por fecha de subida (las fechas con solo mes cubren el mes completo)",
        "all": "Todos", "reset": "Restablecer", "empty": "No hay figuras con los filtros actuales",
        "growth": "Actividad de subidas", "growth_sub": "Por fecha de subida · acumulado",
        "donut": "Colores dominantes",
        "donut_sub": "Primer color dominante no oculto por figura · agrupado por familia",
        "block_label": "Ocultar colores", "colors": [
            ("白", "Blanco", "Ocultar familia blanca"), ("黑", "Negro", "Ocultar familia negra"),
            ("灰", "Gris", "Ocultar familia gris"), ("红", "Rojo", "Ocultar familia roja"),
            ("橙", "Naranja", "Ocultar familia naranja"), ("黄", "Amarillo", "Ocultar familia amarilla"),
            ("绿", "Verde", "Ocultar familia verde"), ("青", "Cian", "Ocultar familia cian"),
            ("蓝", "Azul", "Ocultar familia azul"), ("紫", "Morado", "Ocultar familia morada"),
            ("粉", "Rosa", "Ocultar familia rosa")],
        "bars": "Colores frecuentes",
        "bars_sub": "Se cuenta si la familia aparece entre los 20 colores principales de una figura · por familia",
        "cloud": "Nube de etiquetas",
        "cloud_sub": "Arriba: ámbito · abajo: estilo · tamaño según número de figuras",
        "cta_title": "¿Buscas una figura concreta?",
        "cta_search": "Busca en todo el sitio",
        "cta_mid": ", o vuelve a la ",
        "cta_home": "página principal de la galería",
        "cta_after_home": " para explorar por etiqueta, o abre el ",
        "cta_color": "Laboratorio de color",
        "cta_end": " para muestrear y ajustar colores.",
        "search_lede": "Busca en las {n} figuras por id / DOI / etiqueta / fecha de subida; separa varios términos con espacios (todos deben coincidir).",
        "search_ph": "Buscar id / DOI / etiqueta…",
        "figure_word": "Figura", "back_all": "Volver a todas",
        "full_row": "Original {size} · <a href=\"{href}\" target=\"_blank\" rel=\"noopener\">Ver original</a> (la lupa muestra el original)",
        "cl_go": "Abrir Laboratorio de color · muestrear / ajustar colores",
        "dt_date": "Subido", "dt_views": "Vistas", "dt_scope": "Ámbito", "dt_style": "Estilo",
        "dt_palette": "Paleta",
        "prev": "Anterior", "next": "Siguiente",
        "swatch": "Haz clic para copiar {hex} · {pct}",
        "gallery_home": "Inicio de la galería",
    },
    "fr": {
        "stats_h1": "Statistiques du site", "search_h1": "Recherche",
        "overview": "Vue d’ensemble des archives",
        "tile_fig": "Figures archivées", "tile_tags": "Étiquettes",
        "tile_latest": "Dernière mise à jour", "tile_views": "Vues des figures",
        "top_views": "Les plus consultées", "top_sub": "Top 5 · par vues · ensemble des données",
        "loading": "Chargement…",
        "scope": "Portée", "scope_aria": "Filtrer par portée",
        "style": "Style", "style_aria": "Filtrer par style",
        "ar": "Orientation", "ar_aria": "Filtrer par orientation",
        "upload": "Ajouté", "from_aria": "Date d’ajout (début)", "to_aria": "Date d’ajout (fin)",
        "date_title": "Filtrer par date d’ajout (les dates au mois près couvrent le mois entier)",
        "all": "Tous", "reset": "Réinitialiser", "empty": "Aucune figure ne correspond aux filtres actuels",
        "growth": "Chronologie des ajouts", "growth_sub": "Par date d’ajout · cumulé",
        "donut": "Couleurs dominantes",
        "donut_sub": "Première couleur dominante non masquée par figure · regroupée par famille",
        "block_label": "Masquer des couleurs", "colors": [
            ("白", "Blanc", "Masquer la famille blanche"), ("黑", "Noir", "Masquer la famille noire"),
            ("灰", "Gris", "Masquer la famille grise"), ("红", "Rouge", "Masquer la famille rouge"),
            ("橙", "Orange", "Masquer la famille orange"), ("黄", "Jaune", "Masquer la famille jaune"),
            ("绿", "Vert", "Masquer la famille verte"), ("青", "Cyan", "Masquer la famille cyan"),
            ("蓝", "Bleu", "Masquer la famille bleue"), ("紫", "Violet", "Masquer la famille violette"),
            ("粉", "Rose", "Masquer la famille rose")],
        "bars": "Couleurs fréquentes",
        "bars_sub": "Compté si la famille figure parmi les 20 couleurs principales d’une figure · par famille",
        "cloud": "Nuage d’étiquettes",
        "cloud_sub": "Haut : portée · bas : style · taille selon le nombre de figures",
        "cta_title": "Vous cherchez une figure précise ?",
        "cta_search": "Recherchez sur tout le site",
        "cta_mid": ", ou revenez à l’",
        "cta_home": "accueil de la galerie",
        "cta_after_home": " pour parcourir par étiquette, ou ouvrez le ",
        "cta_color": "Laboratoire de couleurs",
        "cta_end": " pour prélever et ajuster des couleurs.",
        "search_lede": "Recherchez parmi les {n} figures par id / DOI / étiquette / date d’ajout ; séparez plusieurs termes par des espaces (tous doivent correspondre).",
        "search_ph": "Rechercher id / DOI / étiquette…",
        "figure_word": "Figure", "back_all": "Retour à toutes",
        "full_row": "Original {size} · <a href=\"{href}\" target=\"_blank\" rel=\"noopener\">Voir l’original</a> (la loupe affiche l’original)",
        "cl_go": "Ouvrir le Laboratoire de couleurs · prélever / ajuster des couleurs",
        "dt_date": "Ajouté", "dt_views": "Vues", "dt_scope": "Portée", "dt_style": "Style",
        "dt_palette": "Palette",
        "prev": "Précédente", "next": "Suivante",
        "swatch": "Cliquez pour copier {hex} · {pct}",
        "gallery_home": "Accueil de la galerie",
    },
}

# JS 动态词条（stats.js）
STATS_L10N = {
    "en": {
        "all": "All", "nodata": "No data", "noUpload": "No upload-date data",
        "other": "Other", "count": "{n} of {total} figures",
        "donutAria": "Dominant colours grouped by family",
        "donutCenter": "figures · {types} families",
        "donutTitle": "{label} · {n} figures ({pct}%)",
        "growthTip": "{n} figures total (+{add})",
        "blockedBoth": "Blocked {n} figures (all dominant colours fall in blocked families)",
        "blockedExtra": ", plus {m} without dominant-colour data",
        "blockedNoColor": "{n} figures without dominant-colour data are excluded",
        "noViewData": "No view data yet", "figure": "Figure", "viewUnit": "{n} views",
        "viewFail": "Could not load view data (stats service unreachable)",
        "viewTitle": "Counted after deployment from actual visitor views",
        "viewPreview": "No view counts in local preview (counted from actual visitor views after deployment)",
        "ar.横图": "Landscape", "ar.竖图": "Portrait", "ar.方图": "Square",
        "fam.白": "White", "fam.黑": "Black", "fam.灰": "Grey", "fam.红": "Red",
        "fam.橙": "Orange", "fam.黄": "Yellow", "fam.绿": "Green", "fam.青": "Cyan",
        "fam.蓝": "Blue", "fam.紫": "Purple", "fam.粉": "Pink",
    },
    "es": {
        "all": "Todos", "nodata": "Sin datos", "noUpload": "Sin datos de fecha de subida",
        "other": "Otros", "count": "{n} de {total} figuras",
        "donutAria": "Colores dominantes agrupados por familia",
        "donutCenter": "figuras · {types} familias",
        "donutTitle": "{label} · {n} figuras ({pct}%)",
        "growthTip": "{n} figuras en total (+{add})",
        "blockedBoth": "Bloqueadas {n} figuras (todos sus colores dominantes están en familias bloqueadas)",
        "blockedExtra": "; además {m} sin datos de color dominante",
        "blockedNoColor": "{n} figuras sin datos de color dominante no se incluyen",
        "noViewData": "Aún no hay datos de visitas", "figure": "Figura", "viewUnit": "{n} vistas",
        "viewFail": "No se pudieron cargar las visitas (servicio de estadísticas no disponible)",
        "viewTitle": "Se contabiliza tras el despliegue según visitas reales",
        "viewPreview": "Sin recuento de visitas en la vista local (se contabiliza según visitas reales tras el despliegue)",
        "ar.横图": "Horizontal", "ar.竖图": "Vertical", "ar.方图": "Cuadrado",
        "fam.白": "Blanco", "fam.黑": "Negro", "fam.灰": "Gris", "fam.红": "Rojo",
        "fam.橙": "Naranja", "fam.黄": "Amarillo", "fam.绿": "Verde", "fam.青": "Cian",
        "fam.蓝": "Azul", "fam.紫": "Morado", "fam.粉": "Rosa",
    },
    "fr": {
        "all": "Tous", "nodata": "Aucune donnée", "noUpload": "Aucune date d’ajout",
        "other": "Autres", "count": "{n} sur {total} figures",
        "donutAria": "Couleurs dominantes regroupées par famille",
        "donutCenter": "figures · {types} familles",
        "donutTitle": "{label} · {n} figures ({pct} %)",
        "growthTip": "{n} figures au total (+{add})",
        "blockedBoth": "Masqué {n} figures (toutes les couleurs dominantes appartiennent à des familles masquées)",
        "blockedExtra": ", plus {m} sans données de couleur dominante",
        "blockedNoColor": "{n} figures sans données de couleur dominante sont exclues",
        "noViewData": "Aucune donnée de consultation pour l’instant", "figure": "Figure",
        "viewUnit": "{n} vues",
        "viewFail": "Impossible de charger les vues (service de statistiques indisponible)",
        "viewTitle": "Comptabilisé après déploiement selon les visites réelles",
        "viewPreview": "Pas de comptage des vues en aperçu local (comptabilisé selon les visites réelles après déploiement)",
        "ar.横图": "Paysage", "ar.竖图": "Portrait", "ar.方图": "Carré",
        "fam.白": "Blanc", "fam.黑": "Noir", "fam.灰": "Gris", "fam.肥": "Gris",
        "fam.红": "Rouge", "fam.橙": "Orange", "fam.黄": "Jaune", "fam.绿": "Vert",
        "fam.青": "Cyan", "fam.蓝": "Bleu", "fam.紫": "Violet", "fam.粉": "Rose",
    },
}
# fix accidental extra key & ensure all families present
STATS_L10N["fr"].pop("fam.肥", None)


def write_stats_i18n() -> None:
    for loc in LOCS:
        obj = json.dumps(STATS_L10N[loc], ensure_ascii=False, separators=(",", ":"))
        write_asset(f"stats-i18n.{loc}.js", f"window.STATS_L10N = {obj};\n")


# ───────────────────────── 统计页 ─────────────────────────

def localize_geo_stats(content: str, loc: str) -> str:
    t = LOC_TXT[loc]
    s = content
    reps = [
        ("<h1 class=\"spage-title\">全站统计</h1>", f"<h1 class=\"spage-title\">{t['stats_h1']}</h1>"),
        ('aria-label="收录总览"', f'aria-label="{esc_attr(t["overview"])}"'),
        ("收录图片 · 张", t["tile_fig"]), ("标签 · 个", t["tile_tags"]),
        ("最近更新 · 日期", t["tile_latest"]), ("图片被浏览 · 次", t["tile_views"]),
        ("点击量", t["top_views"]), ("Top 5 · 按访客浏览量 · 全量口径", t["top_sub"]),
        ("加载中…", t["loading"]),
        (">范围</span>", f">{t['scope']}</span>"),
        ('aria-label="按范围筛选"', f'aria-label="{esc_attr(t["scope_aria"])}"'),
        (">样式</span>", f">{t['style']}</span>"),
        ('aria-label="按样式筛选"', f'aria-label="{esc_attr(t["style_aria"])}"'),
        (">画幅</span>", f">{t['ar']}</span>"),
        ('aria-label="按画幅筛选"', f'aria-label="{esc_attr(t["ar_aria"])}"'),
        (">上传</span>", f">{t['upload']}</span>"),
        ('aria-label="上传日期 起"', f'aria-label="{esc_attr(t["from_aria"])}"'),
        ('aria-label="上传日期 止"', f'aria-label="{esc_attr(t["to_aria"])}"'),
        ('title="按上传日期筛选（仅精确到月的日期按整月重叠匹配）"',
         f'title="{esc_attr(t["date_title"])}"'),
        ('<option value="*">全部</option>', f'<option value="*">{t["all"]}</option>'),
        ('type="button">重置</button>', f'type="button">{t["reset"]}</button>'),
        ("当前筛选条件下没有图片", t["empty"]),
        ("上传动态", t["growth"]), ("按上传日期 · 累计", t["growth_sub"]),
        (">主色构成<", f">{t['donut']}<"), ("每图取第一未屏蔽主色 · 按色族归类", t["donut_sub"]),
        (">屏蔽色<", f">{t['block_label']}<"),
        ("高频颜色", t["bars"]),
        ("图的前 20 主色中出现该族即计 · 按色族", t["bars_sub"]),
        ("标签词云", t["cloud"]),
        ("上：范围 · 下：样式 · 字号随收录张数", t["cloud_sub"]),
    ]
    for old, new in reps:
        if old not in s:
            raise AssertionError(f"[stats {loc}] missing: {old}")
        s = s.replace(old, new)
    # 屏蔽色按钮：data-fam 保持中文原值（localStorage / 逻辑键），title 与可见文案翻译
    for fam, label, title in t["colors"]:
        pat = re.compile(
            r'(<button type="button" class="st-bl-q" data-fam="' + re.escape(fam)
            + r'" title=")[^"]*(">\s*<i style="background:[^"]+"></i>)[^<]*(</button>)')
        s2, n = pat.subn(lambda m: m.group(1) + esc_attr(title) + m.group(2) + label + m.group(3), s)
        if n == 0:
            raise AssertionError(f"[stats {loc}] button missing: {fam}")
        s = s2
    # 底部 CTA：整段重建，链接指向当前语言
    cta = (
        f'<p class="st-cta">{t["cta_title"]}<a href="/{loc}/search/">{t["cta_search"]}</a>'
        f'{t["cta_mid"]}<a href="/{loc}/">{t["cta_home"]}</a>{t["cta_after_home"]}'
        f'<a href="/{loc}/color-lab/">{t["cta_color"]}</a>{t["cta_end"]}</p>'
    )
    s, n = re.subn(r'<p class="st-cta">.*?</p>', lambda m: cta, s, count=1, flags=re.S)
    if n != 1:
        raise AssertionError("st-cta missing")
    # 其余相对链接
    s = s.replace('href="../search/"', f'href="/{loc}/search/"')
    s = s.replace('href="../color-lab/"', f'href="/{loc}/color-lab/"')
    s = s.replace('href="../"', f'href="/{loc}/"')
    return s


def rebuild_geo_stats(loc: str, gsp_en: dict) -> None:
    zh = zh_content(SITE / "statistics" / "index.html")
    content = localize_geo_stats(zh, loc)
    path = SITE / loc / "statistics" / "index.html"
    doc = path.read_text(encoding="utf-8")
    doc = remove_body_en_page(doc)
    doc = replace_main_before_footer(doc, content)
    gsp_json = json.dumps(gsp_en, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    inline = f'<script>window.GSP_EN = {gsp_json};window.STATS_BASE = "/{loc}/figure/";</script>'
    tags = "\n".join([
        inline,
        script_tags([
            ver_path("stats-data.js"),
            ver_path("stats-i18n." + loc + ".js"),
            ver_path("stats.js"),
            ver_path("gallery." + loc + ".js"),
            ver_path("motion.js"),
            ver_path("lang-fab.js"),
        ]),
    ])
    doc = replace_external_scripts(doc, tags)
    rw(path, doc)


# ───────────────────────── 搜索页 ─────────────────────────

def rebuild_geo_search(loc: str, gsp_en: dict) -> None:
    t = LOC_TXT[loc]
    s = zh_content(SITE / "search" / "index.html")
    s = s.replace('<h1 class="spage-title">全站搜索</h1>', f'<h1 class="spage-title">{t["search_h1"]}</h1>')
    m = re.search(r'<p class="lede">(.*?)</p>', s, re.S)
    if not m:
        raise AssertionError("search lede missing")
    n = re.search(r"(\d+)", m.group(1))
    lede = f'<p class="lede">{t["search_lede"].format(n=n.group(1) if n else "")}</p>'
    s = s[:m.start()] + lede + s[m.end():]
    s = re.sub(r'placeholder="[^"]*"', f'placeholder="{esc_attr(t["search_ph"])}"', s, count=1)
    s = s.replace('data-up="../"', f'data-up="/{loc}/figure/"')
    path = SITE / loc / "search" / "index.html"
    doc = path.read_text(encoding="utf-8")
    doc = remove_body_en_page(doc)
    # 旧本地化搜索页在 </main> 后带 67KB 内联旧检索器，必须先移除
    doc = re.sub(r"<script>\s*\(function\(\)\{\s*var data = \[.*?</script>", "", doc, count=1, flags=re.S)
    doc = replace_main_before_footer(doc, s)
    gsp_json = json.dumps(gsp_en, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    inline = f'<script>window.GSP_EN = {gsp_json};</script>'
    tags = "\n".join([
        inline,
        script_tags([
            ver_path("gallery-data.js"),
            ver_path("gallery." + loc + ".js"),
            ver_path("motion.js"),
            ver_path("lang-fab.js"),
        ]),
    ])
    doc = replace_external_scripts(doc, tags)
    rw(path, doc)


# ───────────────────────── 图详情页 ─────────────────────────

def localize_geo_figure(content: str, loc: str, fig_id: str, gsp_en: dict) -> str:
    t = LOC_TXT[loc]
    tags_map = (gsp_en.get("tags") or {})
    tr = lambda x: tags_map.get(x, x)
    s = content

    # 标题：中文标签串 + 图 id
    m = re.search(r'<h1 class="id-title">(.*?)</h1>', s, re.S)
    if not m:
        raise AssertionError(f"id-title missing {fig_id}")
    old_title = m.group(1)
    parts = old_title.split(" · ")
    raw_tags = [x for x in parts if not x.startswith("图 ")]
    title_tags = " · ".join(tr(x) for x in raw_tags)
    new_title = f'{title_tags} · {t["figure_word"]} {fig_id}' if title_tags else f'{t["figure_word"]} {fig_id}'
    s = s[:m.start()] + f'<h1 class="id-title">{new_title}</h1>' + s[m.end():]
    # 中文 alt 由标签串拼成，不含 " · 图 <id>"（例如 alt="欧洲 · 双变量 · 多类型组图"）
    alt_text = title_tags or f'{t["figure_word"]} {fig_id}'
    img_m = re.search(r'<img\b[^>]*\bdata-lightbox-src="[^"]+"[^>]*>', s)
    if img_m:
        img_tag = img_m.group(0)
        if re.search(r'\balt="[^"]*"', img_tag):
            img_tag = re.sub(r'\balt="[^"]*"', lambda _m: f'alt="{esc_attr(alt_text)}"', img_tag, count=1)
        else:
            img_tag = img_tag[:-1] + f' alt="{esc_attr(alt_text)}">'
        s = s[:img_m.start()] + img_tag + s[img_m.end():]

    # 返回链接
    s = re.sub(r'(<a class="back" id="backLink" href=")\.\./(")',
               lambda m: m.group(1) + f"/{loc}/" + m.group(2), s, count=1)
    s = s.replace(">返回全部</a>", f'>{t["back_all"]}</a>')
    s = s.replace("</svg>返回全部</a>", f'</svg>{t["back_all"]}</a>')

    # 原图行
    def full_row(m: re.Match) -> str:
        return f'<p class="full-row">{t["full_row"].format(size=m.group(1), href=m.group(2))}</p>'
    s, n = re.subn(
        r'<p class="full-row">原图 (.*?) · <a href="([^"]+)" target="_blank" rel="noopener">查看原图</a>（灯箱放大同为原图）</p>',
        full_row, s, count=1)
    if n != 1:
        raise AssertionError(f"full-row missing {fig_id}")

    # 色彩实验入口
    def cl_go(m: re.Match) -> str:
        return f'<p class="cl-go-row"><a class="cl-go" href="/{loc}/color-lab/?id={m.group(1)}">{t["cl_go"]}</a></p>'
    s, n = re.subn(r'<p class="cl-go-row"><a class="cl-go" href="\.\./color-lab/\?id=([^"]+)">.*?</a></p>',
                   cl_go, s, count=1, flags=re.S)
    if n != 1:
        raise AssertionError(f"cl-go missing {fig_id}")

    # dl 标签
    for old, key in (("上传日期", "dt_date"), ("被浏览", "dt_views"), ("范围", "dt_scope"),
                     ("样式", "dt_style"), ("配色", "dt_palette")):
        if f"<dt>{old}</dt>" not in s:
            raise AssertionError(f"dt missing {old} {fig_id}")
        s = s.replace(f"<dt>{old}</dt>", f"<dt>{t[key]}</dt>")

    # 标签链接：href 指向当前语言首页，显示翻译后的标签
    def tag_anchor(m: re.Match) -> str:
        kind, enc, raw = m.group(1), m.group(2), m.group(3)
        return f'<a class="tag" href="/{loc}/?{kind}={enc}">{tr(raw)}</a>'
    s, n = re.subn(r'<a class="tag" href="/\?([a-z]+)=([^"]+)">([^<]+)</a>', tag_anchor, s)
    if n == 0:
        raise AssertionError(f"tag links missing {fig_id}")

    # 配色复制提示
    def swatch(m: re.Match) -> str:
        return f'title="{esc_attr(t["swatch"].format(hex=m.group(1), pct=m.group(2)))}"'
    s = re.sub(r'title="点击复制 (#[0-9A-Fa-f]+) · ([0-9.]+%)"', swatch, s)

    # 上一张 / 下一张（实际 HTML 内带方向箭头 SVG，按文本前后缀替换）
    s = s.replace("上一张</span>", f'{t["prev"]}</span>')
    s = s.replace("下一张<svg", f'{t["next"]}<svg')
    s = re.sub(r'<span class="ttl">图 ([0-9a-f]+)</span>',
               lambda m: f'<span class="ttl">{t["figure_word"]} {m.group(1)}</span>', s)
    s = re.sub(r'(<div class="pager">.*?</div>)', lambda m: re.sub(r'href="\.\./([0-9a-f]+)/"',
               lambda x: f'href="/{loc}/figure/{x.group(1)}/"', m.group(1)), s, count=1, flags=re.S)

    def tr_dir(m: re.Match) -> str:
        segs = m.group(1).split(" · ")
        return '<span class="dir">' + " · ".join(tr(x) for x in segs) + "</span>"
    # 仅翻译 pager 里的方向描述（含 “ · ” 且不是已翻译的上一张/下一张）
    pg = re.search(r'<div class="pager">.*?</div>', s, re.S)
    if pg:
        block = pg.group(0)
        block = re.sub(r'<span class="dir">([^<]* · [^<]*)</span>', tr_dir, block)
        s = s[:pg.start()] + block + s[pg.end():]
    return s


def rebuild_geo_figures(loc: str, gsp_en: dict) -> int:
    zh_dir = SITE
    loc_dir = SITE / loc / "figure"
    ids = sorted(p.name for p in loc_dir.iterdir() if p.is_dir() and (p / "index.html").is_file())
    n = 0
    for fid in ids:
        zh_path = zh_dir / fid / "index.html"
        if not zh_path.is_file():
            continue
        zh = zh_content(zh_path)
        content = localize_geo_figure(zh, loc, fid, gsp_en)
        path = loc_dir / fid / "index.html"
        doc = path.read_text(encoding="utf-8")
        doc = remove_body_en_page(doc)
        doc = strip_lbx_init(doc)
        doc = replace_main_before_footer(doc, content)
        tags = script_tags([
            ver_path("image-lightbox." + loc + ".js"),
            ver_path("gallery." + loc + ".js"),
            ver_path("motion.js"),
            ver_path("lang-fab.js"),
        ]) + "\n" + LBX_INIT
        doc = replace_external_scripts(doc, tags)
        rw(path, doc)
        n += 1
    return n


# ───────────────────────── guide 详情页补丁 ─────────────────────────

RSTYLE_TXT = {
    "en": {
        "group": "Text colour style",
        "plain": "Plain: system colours, no title accent",
        "accent": "Accent: blue title",
        "green": "Accent: green title",
        "purple": "Accent: purple title",
        "orange": "Accent: orange title",
    },
    "es": {
        "group": "Estilo de color del texto",
        "plain": "Normal: colores del sistema, sin acento en el título",
        "accent": "Acento: título azul",
        "green": "Acento: título verde",
        "purple": "Acento: título morado",
        "orange": "Acento: título naranja",
    },
    "fr": {
        "group": "Style de couleur du texte",
        "plain": "Simple : couleurs système, sans accent sur le titre",
        "accent": "Accent : titre bleu",
        "green": "Accent : titre vert",
        "purple": "Accent : titre violet",
        "orange": "Accent : titre orange",
    },
}


def rstyle_html(loc: str) -> str:
    t = RSTYLE_TXT[loc]
    items = [("plain", "rst-dot-plain", "plain", "true"), ("accent", "rst-dot-accent", "accent", "false"),
             ("green", "rst-dot-green", "green", "false"), ("purple", "rst-dot-purple", "purple", "false"),
             ("orange", "rst-dot-orange", "orange", "false")]
    btns = "".join(
        f'<button type="button" class="rst-btn" data-rs="{rs}" title="{esc_attr(t[key])}" aria-pressed="{pressed}">'
        f'<i class="rst-dot {dot}"></i></button>' for rs, dot, key, pressed in items)
    return f'<span class="rstyle" role="group" aria-label="{esc_attr(t["group"])}">{btns}</span>'


def patch_geo_guides(loc: str) -> int:
    n = 0
    for path in sorted((SITE / loc / "guide").glob("*/index.html")):
        doc = path.read_text(encoding="utf-8")
        # 1) 补齐渲染样式切换按钮
        if 'class="rstyle"' not in doc:
            m = re.search(r'(<div class="wk-meta">.*?)(</div>)', doc, re.S)
            if m:
                doc = doc[:m.end(1)] + rstyle_html(loc) + doc[m.start(2):]
        # 2) 恢复上次选择的渲染样式（与中文一致）
        doc = doc.replace('document.documentElement.setAttribute("data-rstyle","plain");',
                          'var r=localStorage.getItem("gsp-rstyle");document.documentElement.setAttribute("data-rstyle",r||"plain");')
        # 3) 本地化脚本（TOC / 代码复制 / 灯箱 / 图库）并保持与中文同资源量
        tags = script_tags([
            ver_path("article-toc." + loc + ".js"),
            ver_path("code-block." + loc + ".js"),
            ver_path("image-lightbox." + loc + ".js"),
            ver_path("gallery." + loc + ".js"),
            ver_path("motion.js"),
            ver_path("lang-fab.js"),
        ]) + "\n" + LBX_INIT
        doc = strip_lbx_init(doc)
        doc = replace_external_scripts(doc, tags)
        rw(path, doc)
        n += 1
    return n


# ───────────────────────── color-lab 补丁 ─────────────────────────

def patch_geo_colorlab(loc: str) -> int:
    path = SITE / loc / "color-lab" / "index.html"
    doc = path.read_text(encoding="utf-8")
    tags = script_tags([
        ver_path("gallery-data.js"),
        ver_path("color-lab." + loc + ".js"),
        ver_path("gallery." + loc + ".js"),
        ver_path("motion.js"),
        ver_path("lang-fab.js"),
    ])
    doc = replace_external_scripts(doc, tags)
    rw(path, doc)
    return 1


def ensure_geo_intl_assets() -> None:
    """补齐英文缺失的本地化小脚本、三语 code-block 与 fr color-lab 引号修复。"""
    # fr color-lab：翻译时字符串内混入未转义引号导致 SyntaxError
    fr_cl = ASSETS / "color-lab.fr.js"
    s = fr_cl.read_text(encoding="utf-8")
    changed = False
    if "l'enregistrement" in s:
        s = s.replace("Ouvrir l'enregistrement de la figure", "Ouvrir l’enregistrement de la figure")
        changed = True
    cl_lines = s.splitlines()
    for _i, _l in enumerate(cl_lines):
        if "isThumb ?" in _l and "vignette" in _l and "»" in _l:
            cl_lines[_i] = ('    setStatus("Figure chargée" + id + " (" + natW + "×" + natH + "px" + '
                            '(isThumb ? " - image originale indisponible ; utilisation de la vignette" : "") + ")");')
            changed = True
        if "selModeBtn.title = on ?" in _l and '"Cliquez pour ouvrir"' in _l:
            cl_lines[_i] = ('    selModeBtn.title = on ? "Désactivez pour revenir à la loupe « Cliquez pour ouvrir »" : '
                            '"Activez pour faire glisser une région pour les statistiques de couleur ; lorsque cette option est désactivée, cliquez sur le canevas pour ouvrir la loupe";')
            changed = True
    s = "\n".join(cl_lines) + ("\n" if s.endswith("\n") else "")
    if changed:
        fr_cl.write_text(s, encoding="utf-8", newline="\n")
        with gzip.open(str(fr_cl) + ".gz", "wb", compresslevel=9) as f:
            f.write(s.encode("utf-8"))

    # 英文本地化 article-toc / image-lightbox（es/fr 已存在）
    if not (ASSETS / "article-toc.en.js").exists():
        base = (ASSETS / "article-toc.js").read_text(encoding="utf-8")
        base = base.replace('"目录"', '"Contents"').replace('"此页内容"', '"On this page"') \
                   .replace('"关闭目录"', '"Close contents"')
        write_asset("article-toc.en.js", base)
    if not (ASSETS / "image-lightbox.en.js").exists():
        base = (ASSETS / "image-lightbox.js").read_text(encoding="utf-8")
        base = base.replace('"图片查看"', '"Image viewer"').replace('"关闭"', '"Close"') \
                   .replace('"上一张"', '"Previous"').replace('"下一张"', '"Next"') \
                   .replace('"图片加载失败"', '"Image failed to load"')
        write_asset("image-lightbox.en.js", base)

    # code-block 三语（从中文模板替换 2 个可见字符串）
    cb = (ASSETS / "code-block.js").read_text(encoding="utf-8")
    cb_map = {
        "en": ('"已复制"', '"Copied"', '"复制"', '"Copy"', '"展开"', '"Expand"', '"折叠/展开"', '"Collapse / expand"'),
        "es": ('"已复制"', '"Copiado"', '"复制"', '"Copiar"', '"展开"', '"Expandir"', '"折叠/展开"', '"Contraer / expandir"'),
        "fr": ('"已复制"', '"Copié"', '"复制"', '"Copier"', '"展开"', '"Déployer"', '"折叠/展开"', '"Replier / déployer"'),
    }
    for loc, pairs in cb_map.items():
        out = cb
        for i in range(0, len(pairs), 2):
            out = out.replace(pairs[i], pairs[i + 1])
        out = out.replace("折叠/展开", {"en": "Collapse / expand", "es": "Contraer / expandir", "fr": "Replier / déployer"}[loc])
        write_asset(f"code-block.{loc}.js", out)


def align_geo() -> dict:
    ensure_geo_intl_assets()
    write_stats_i18n()
    out = {}
    for loc in LOCS:
        gsp_en = load_gsp_en(loc)
        rebuild_geo_stats(loc, gsp_en)
        rebuild_geo_search(loc, gsp_en)
        n_fig = rebuild_geo_figures(loc, gsp_en)
        n_guide = patch_geo_guides(loc)
        patch_geo_colorlab(loc)
        out[loc] = {"figures": n_fig, "guides": n_guide}
    return out


if __name__ == "__main__":
    print(json.dumps(align_geo(), ensure_ascii=False, indent=2))
