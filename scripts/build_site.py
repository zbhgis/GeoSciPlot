#!/usr/bin/env python3
"""GeoSciPlot 静态站生成器：读 meta/refs.json → 生成 site/ 纯静态站点。

用法：
    python scripts/build_site.py              # 生产构建（图片走 jsDelivr / GitHub raw 逐源降级）
    python scripts/build_site.py --preview    # 本地预览（把 images/ 复制进 site/，源改本地）

产出：
    site/index.html              画廊首页（缩略图网格 + 分页 + 搜索 + 多维筛选 + 排序）
    site/{id}/index.html         每图详情页（原图 + 元信息 + 上下张）
    site/search/index.html       全站搜索独立页（缩略图结果行，任意终端可用）
    site/color-lab/index.html    色彩实验独立页（框选取色 + 颜色替换调色 + 色觉模拟工具）
    site/assets/style.css        样式（源：assets_src/style.css，此处仅读取复制）
    site/assets/gallery.js       逐源降级加载 + 分页/筛选/排序 + 统计打点
                                 （源：assets_src/gallery.js；构建期在其头部注入 window.GALLERY 配置）
    site/assets/gallery-data.js  全量图元数据（首页网格与搜索页共用）

设计要点：
  · 图片没有标题，卡片只显示缩略图与 id
  · 筛选维度：期刊 / 论文发表年份 / 添加日期（= 上传日期，即 images 下的日期目录）
  · 分页：每页 30 张，只渲染当前页 → 只请求当前页的缩略图
  · 首页首屏的卡片由 Python 直接输出静态 HTML（对爬虫/AI 引擎友好），
    翻页与筛选时改由 JS 渲染
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import html
import json
import gzip
import re
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import quote

from pages import (build_colorlab_page, build_detail, build_index,
                   build_search_page, build_stats_page, render_404,
                   render_about_page, render_guide_article, render_guide_list)
from site_common import PAGE_SIZE, ROOT, SITE_URL, doi_bare, esc

CFG_PATH = ROOT / "gallery.config.json"
REFS_JSON = ROOT / "meta" / "refs.json"
GUIDE_IMG_JSON = ROOT / "meta" / "guide_images.json"
SITE = ROOT / "site"
IMAGES = ROOT / "images"
ASSETS_SRC = ROOT / "assets_src"

DEFAULT_CFG = {
    "title": "GeoSciPlot",
    "subtitle": "地学科研绘图参考图库",
    "lede": "收集公开发表的地学 / 科研图表，可搜索、可筛选、可翻页。",
    "repo": "GeoSciPlot",
    "branch": "main",
    "owner": "zbhgis",
    "activeSource": 1,
    "tracker": "/api/v1/track",
}


def load_cfg() -> dict:
    cfg = dict(DEFAULT_CFG)
    if CFG_PATH.exists():
        cfg.update(json.loads(CFG_PATH.read_text(encoding="utf-8")))
    return cfg


def trash_dest(trash: Path, name: str) -> Path:
    """site_trash 里不撞名的目标路径：过期目录改名用秒级时间戳当后缀，
    同一秒内搬两个目录会撞名，rename 失败被吞后过期目录留在 site/ 继续部署。"""
    dest = trash / (name + "-" + str(int(time.time())))
    n = 1
    while dest.exists():
        dest = trash / (name + "-" + str(int(time.time())) + "-" + str(n))
        n += 1
    return dest


def build_sources(cfg: dict, preview: bool = False, origin: bool = False) -> list[dict]:
    owner = cfg.get("owner") or "OWNER"
    repo = cfg["repo"]
    branch = cfg.get("branch", "main")
    # 图片一律走 GitHub 链接，本地不存图不分发（服务器带宽留给站点本身）。
    # 多级降级（与 MacroBiodiv / mystation 同一份源序）：jsDelivr 系 CDN 三跳之后
    # 接 raw 直链与两个 raw 加速代理——jsDelivr 对超过 50MB 的仓库会拒发未缓存的
    # 新文件（2026-11-11 实测 403 "Package size exceeded"），只有 raw 系稳定。
    gh_raw = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/images"
    sources = [
        {"id": "jsdelivr", "label": "jsDelivr", "base": f"https://cdn.jsdelivr.net/gh/{owner}/{repo}@{branch}/images"},
        {"id": "fastly", "label": "jsDelivr Fastly", "base": f"https://fastly.jsdelivr.net/gh/{owner}/{repo}@{branch}/images"},
        {"id": "gcore", "label": "jsDelivr Gcore", "base": f"https://gcore.jsdelivr.net/gh/{owner}/{repo}@{branch}/images"},
        {"id": "ghfast", "label": "ghfast 代理", "base": "https://ghfast.top/" + gh_raw},
        {"id": "ghproxy", "label": "gh-proxy 代理", "base": "https://gh-proxy.com/" + gh_raw},
        {"id": "raw", "label": "GitHub raw", "base": gh_raw},
    ]
    if preview:
        # 本地预览：图片副本就在 site/images/，同源加载即可
        sources.insert(0, {"id": "local", "label": "本地（仅预览）", "base": "/images"})
    elif origin:
        # 源站图片（--origin-images）：缩略图/展示档已同步到服务器 /var/www/geosciplot-images/
        # （nginx /images/ 别名），国内访客列表页不再依赖 GitHub 系可达性；缺的档位
        # 沿降级链在线取 jsDelivr → raw
        sources.insert(0, {"id": "origin", "label": "本站源站", "base": "/images"})
    return sources


CSS = (ASSETS_SRC / "style.css").read_text(encoding="utf-8")

JS = (ASSETS_SRC / "gallery.js").read_text(encoding="utf-8")


def build_stats_data(cfg: dict, items: list[dict]) -> None:
    """全站统计数据 → site/assets/stats-data.js（仅 /stats/ 页注入）。
    只带统计所需的最小字段：id / 标签 / 上传日期 / 画幅 / 主色表；画幅分类在
    构建期按原图宽高算好（横图/竖图/方图），省去 JS 重复判断也保证口径唯一。
    另带 GSP_STATS_API（统计服务地址）：空串 = 同源反代，stats.js 不得当「未配置」。"""
    def ar(it: dict) -> str:
        w, h = it.get("width") or 0, it.get("height") or 0
        if not w or not h:
            return "未知"
        if w > h * 1.05:
            return "横图"
        if h > w * 1.05:
            return "竖图"
        return "方图"

    data = [{
        "id": it["id"],
        "sc": [str(t) for t in (it.get("scope") or [])],
        "st": [str(t) for t in (it.get("style") or [])],
        "ad": str(it.get("added") or ""),
        "ar": ar(it),
        # cs = 各图前 20 主色的 hex 列表（无 #，按占比降序）：主色构成卡取第一
        # 未屏蔽主色归族，高频颜色卡按「前 20 中出现该族即计一张」统计；
        # 校验同 gallery-data 的 cs —— 脏 hex 进 JS 会让 parseInt 产出 NaN（静默失效）
        "cs": [h for c in (it.get("colors") or [])
               for h in [str(c.get("hex", "")).lstrip("#")]
               if re.match(r"^[0-9A-Fa-f]{6}$", h)],
    } for it in items]
    # "<" 转义防标签文本里出现 </script> 提前截断内嵌 script
    (SITE / "assets" / "stats-data.js").write_text(
        "window.GSP_STATS_API = " + json.dumps(cfg.get("api", ""), ensure_ascii=False) + ";\n"
        + "window.GSP_STATS = "
        + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        + ";\n", encoding="utf-8")


def build_about(cfg: dict) -> str:
    """关于本站页（/about/）：内容源 content/about.md（render_md 渲染，与 MacroBiodiv
    同款迷你渲染器），窄栏 prose 版式（.about-body，样式在 style.css）；
    缺文件 / 缺渲染器时只出标题不报错。"""
    src = ROOT / "content" / "about.md"
    doc = ""
    if src.exists():
        try:
            from render_md import parse_md
            _, doc, _, _ = parse_md(src.read_text(encoding="utf-8"))
        except ImportError:
            print("· 关于本站：缺 scripts/render_md.py，正文跳过")
    # 正文首个 `# ` 标题与页面大标题重复：剥离（MacroBiodiv build_weekly 同款处理）
    doc = re.sub(r'<h2 id="doc-1" class="md-h1">.*?</h2>\n*', "", doc, count=1)
    return render_about_page(cfg, doc)


def load_guide_images() -> dict[str, dict]:
    """制图经验图片映射（scripts/guide_images.py 产出）：原远端 URL → 本地三档路径。
    文件缺失返回空表——文章退回原始远端直链，构建不因此中断。"""
    if not GUIDE_IMG_JSON.is_file():
        return {}
    try:
        data = json.loads(GUIDE_IMG_JSON.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    items = data.get("items")
    return items if isinstance(items, dict) else {}


# render_md 的图片输出形态是固定的（独立图片行 → 单 img），这里按结构精确匹配，
# 不做模糊替换——正文里若出现行内图（理论上不会有）保持原样，不会被误伤
WK_IMG_TAG_RE = re.compile(
    r'<p class="wk-img"><img src="([^"]+)" alt="([^"]*)" loading="lazy"></p>')


def rewrite_guide_images(doc: str, mapping: dict, img_base: str,
                         full_base: str) -> tuple[str, int, int]:
    """把文章正文的远端图床直链换成本站三档图 + 逐源降级属性（**只改渲染结果**）。

    - src 指向展示档（≤1600px WebP），旁边带 data-rel：gallery.js 的 bind() 会按
      CFG.sources 逐源重试（jsDelivr 三跳 → raw 代理两跳 → raw），
      与图库详情页同一套降级链；
    - data-lightbox-src 指向 full 原图，灯箱放大时取无压缩版本；
    - 补 width/height：浏览器提前按真实比例预留位置，图片画出不抖动。

    md 源文件保持原样，映射表在 meta/guide_images.json——想回退成远端直链，
    删掉该文件重新构建即可。返回 (新 HTML, 命中数, 未入库数)。
    """
    if not mapping:
        return doc, 0, 0
    hit = miss = 0

    def rep(m: re.Match) -> str:
        nonlocal hit, miss
        raw = html.unescape(m.group(1))
        rec = mapping.get(raw)
        if not rec:
            miss += 1
            return m.group(0)
        hit += 1
        disp, full = rec["disp"], rec["full"]
        wh = (f' width="{int(rec["width"])}" height="{int(rec["height"])}"'
              if rec.get("width") and rec.get("height") else "")
        return (f'<p class="wk-img"><img src="{img_base}/{disp}" data-rel="{disp}"'
                f' data-lightbox-src="{full_base}/{full}"{wh} alt="{m.group(2)}"'
                f' loading="lazy" decoding="async"></p>')

    return WK_IMG_TAG_RE.sub(rep, doc), hit, miss


def build_guide(cfg: dict, img_base: str = "", full_base: str = "",
                guide_imgs: dict | None = None) -> list[dict]:
    """制图经验（/guide/）：版式照搬 MacroBiodiv 每周速递。

    列表页 = header.site + 月份 chip + 按月分组条目；文章页 = 三栏骨架
    （250 文章导航 / 760 正文 / 180 目录）+ 上下篇。内容源 content/guide/*.md，
    文件名前缀日期决定排序与 slug（2026-03-02-map-projection-basics.md →
    /guide/map-projection-basics/）。
    """
    src_dir = ROOT / "content" / "guide"
    if not src_dir.is_dir():
        return []
    try:
        from render_md import parse_md
    except ImportError:
        print("· 制图经验：缺 scripts/render_md.py，跳过")
        return []

    posts = []
    n_local = n_remote = 0
    for md in sorted(src_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        meta, doc, toc, plain = parse_md(text)
        # 图片：远端图床直链 → 本站三档图 + 逐源降级属性（只改渲染结果，md 不动）
        doc, _hit, _miss = rewrite_guide_images(doc, guide_imgs or {}, img_base, full_base)
        n_local += _hit
        n_remote += _miss
        # 文件名：日期前缀 + 语义 slug；日期同时用于排序与列表日期
        m_date = re.match(r"^(\d{4}-\d{2}-\d{2})-(.+)$", md.stem)
        date = (m_date.group(1) if m_date else str(meta.get("date") or "")[:10])
        slug = m_date.group(2) if m_date else md.stem
        title = str(meta.get("title") or "").strip()
        if not title:
            title = next((txt for lv, hid, txt in toc if hid == "doc-1"), md.stem)
        # 正文首个 `# ` 标题与页面标题重复：剥离（与 Macro 周报同款）
        doc = re.sub(r'<h2 id="doc-1" class="md-h1">.*?</h2>\n*', "", doc, count=1)
        toc = [t for t in toc if t[1] != "doc-1"]
        # 摘要：正文第一段非引导语（跳过公众号关注/星标提示），截 90 字
        summary = ""
        for p in re.findall(r"<p>(.*?)</p>", doc, re.S):
            t = html.unescape(re.sub(r"<[^>]+>", "", p)).strip()
            if len(t) >= 30 and "点击上方" not in t and "关注并设为" not in t:
                summary = t[:90] + ("…" if len(t) > 90 else "")
                break
        words = len(plain)
        first_img = re.search(r'<p class="wk-img"><img src="([^"]+)"', doc)
        month = f"{date[:4]}年{int(date[5:7])}月" if re.match(r"^\d{4}-\d{2}", date) else "未分组"
        # llms-full.txt 用的可读纯文本：直接剥 HTML 标签，保留段落换行。
        # plain_text() 为字数统计服务，会把所有空白压掉，不能拿来当全文。
        full_text = html.unescape(re.sub(r"<[^>]+>", " ", doc))
        full_text = re.sub(r"[ \t]+", " ", full_text)
        full_text = re.sub(r"(?m)^[ \t]+", "", full_text)
        full_text = re.sub(r"(?m)[ \t]+$", "", full_text)
        full_text = re.sub(r"\n\s*\n\s*\n+", "\n\n", full_text).strip()
        posts.append({
            "slug": slug, "title": title, "date": date, "month": month,
            "doc": doc, "toc": toc, "words": words, "reading": max(1, -(-words // 200)),
            # og:image 用原文 URL：src 取自已转义 HTML（& 已是 &amp;），page_shell 还会
        # esc 一次——不 unescape 就双重转义，带查询串的图源分享卡直接 404（家族#10）
        "summary": summary, "og_image": html.unescape(first_img.group(1)) if first_img else "",
            "text": full_text,
        })
    if not posts:
        return []
    posts.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)

    for i, p in enumerate(posts):
        d = SITE / "guide" / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(render_guide_article(cfg, posts, i), encoding="utf-8")

    (SITE / "guide").mkdir(parents=True, exist_ok=True)
    (SITE / "guide" / "index.html").write_text(
        render_guide_list(cfg, posts), encoding="utf-8")

    # 过期文章目录 → 改名移入 site_trash（与周报/图库同一模式，绝不原地删除）
    trash = ROOT / "site_trash"
    live = {p["slug"] for p in posts}
    for d in (SITE / "guide").iterdir():
        if d.is_dir() and d.name not in live:
            trash.mkdir(parents=True, exist_ok=True)
            dest = trash_dest(trash, d.name)
            print(f"· 过期制图经验页 {d.name} → site_trash/（不删除）")
            try:
                d.rename(dest)
            except OSError:
                pass
    msg = f"· 制图经验：列表页 + {len(posts)} 篇文章页 → guide/"
    if n_local or n_remote:
        msg += f"（正文图片 {n_local} 张走本站三档图"
        msg += f"，{n_remote} 张仍为远端直链）" if n_remote else "）"
    print(msg)
    return posts


# 标签英文对照表：界面、英文页与 llms.txt 共用 i18n/en.json 的 tags 字典。
# 表里没有的标签原样输出中文——不臆造译名，加新标签时在 JSON 里补一行即可。
I18N_EN = json.loads((ROOT / "i18n" / "en.json").read_text(encoding="utf-8"))
TAG_EN = I18N_EN["tags"]


def all_tags(it: dict) -> list:
    """双轨标签的拼接视图（范围在前）：SEO 语义串 / llms / 卡片 tooltip 用。"""
    return [str(t) for t in (it.get("scope") or [])] + [str(t) for t in (it.get("style") or [])]


def build_seo_files(cfg: dict, items: list[dict], sources: list[dict], active: int,
                    guide_posts: list[dict] | None = None) -> None:
    """生成 robots.txt / sitemap.xml / llms.txt —— 图库站的 SEO/GEO 三件套。"""
    nl = chr(10)
    # AI 爬虫白名单与主站 / MacroBiodiv / 文章站 / works 同一份完整清单
    ai_bots = [
        "GPTBot", "ChatGPT-User", "Claude-Web", "ClaudeBot", "Claude-SearchBot",
        "Claude-User", "CCBot", "PerplexityBot", "Google-Extended",
        "Google-CloudVertexBot", "OAI-SearchBot", "Meta-ExternalAgent",
        "Meta-ExternalFetcher", "Applebot-Extended", "Amazonbot", "DuckAssistBot",
        "Bytespider", "Applebot", "PetalBot", "FacebookBot", "Perplexity-User",
        "Omgilibot", "YouBot", "Diffbot", "Bytedance", "TencentBot", "PanguBot",
        "KimiBot", "MoonshotBot", "Kimi-SearchBot", "Kimi-User", "Kimi-Agent",
        "MistralAI-User", "MistralAI-Index", "MistralAI-Training", "AI2Bot",
        "cohere-ai",
    ]
    # 中文搜索引擎与主站 / 文章站清单保持一致（含 Sogou）
    cn_engines = ["Baiduspider", "360Spider", "YisouSpider", "Sogou web spider"]
    social_bots = [
        "FacebookExternalHit", "Twitterbot", "LinkedInBot", "Slackbot",
        "Discordbot", "TelegramBot", "Pinterestbot",
    ]
    parts = ["# Content-Signal：搜索可收录、AI 可引用、默认不允许模型训练",
             "Content-Signal: search=yes, ai-input=yes, ai-train=no", "",
             "User-Agent: *", "Allow: /", "Disallow: /api/", ""]
    for b in ai_bots + cn_engines:
        parts += ["User-Agent: " + b, "Allow: /", "Disallow: /api/", ""]
    parts += ["# 社交预览抓取"]
    for b in social_bots:
        parts += ["User-Agent: " + b, "Allow: /", "Disallow: /api/", ""]
    parts += ["Sitemap: " + SITE_URL + "/sitemap.xml",
              "Sitemap: " + SITE_URL + "/sitemap-en.xml",
              "Sitemap: " + SITE_URL + "/sitemap-es.xml",
              "Sitemap: " + SITE_URL + "/sitemap-fr.xml", ""]
    (SITE / "robots.txt").write_text(nl.join(parts), encoding="utf-8")

    today = time.strftime("%Y-%m-%d")
    img_base = sources[active]["base"]
    # sitemap 的 image:loc 规范要求绝对 URL：生产本就是 jsdelivr 绝对地址，
    # --preview 的 img_base 是相对路径 /images（本地文件不部署，sitemap 不被消费，
    # 但保持良构免得校验器报错）——统一补全成绝对地址
    if not img_base.startswith("http"):
        img_base = SITE_URL + img_base
    # lastmod 用内容自身的真实时间，而不是构建时间——每次构建都写 "今天"，
    # 引擎会学会忽略这个字段。没有可靠时间的页面宁可不给 lastmod。
    item_lastmod = max((str(it.get("added") or "").strip() for it in items), default="") or today
    guide_lastmod = max((p.get("date") or "" for p in (guide_posts or [])), default="")
    about_src = ROOT / "content" / "about.md"
    about_lastmod = (time.strftime("%Y-%m-%d", time.localtime(about_src.stat().st_mtime))
                     if about_src.exists() else "")
    about_en_src = ROOT / "content" / "about.en.md"
    about_en_lastmod = (time.strftime("%Y-%m-%d", time.localtime(about_en_src.stat().st_mtime))
                        if about_en_src.exists() else item_lastmod)

    def zh_alt(zh_path: str, en_path: str) -> str:
        zh_loc, en_loc = SITE_URL + zh_path, SITE_URL + en_path
        return ('<xhtml:link rel="alternate" hreflang="zh-CN" href="' + zh_loc + '"/>'
                + '<xhtml:link rel="alternate" hreflang="en" href="' + en_loc + '"/>'
                + '<xhtml:link rel="alternate" hreflang="x-default" href="' + zh_loc + '"/>')

    def url_entry(loc: str, lastmod: str = "", alt: str = "") -> str:
        lm = ("<lastmod>" + lastmod + "</lastmod>") if lastmod else ""
        return "<url><loc>" + loc + "</loc>" + lm + alt + "</url>"

    urls = [url_entry(SITE_URL + "/", item_lastmod, zh_alt("/", "/en/")),
            # /search/ 为 noindex 薄内容页，不进 sitemap；/color-lab/ 是交互工具页，
            # 内容不随数据变化，不给假 lastmod
            url_entry(SITE_URL + "/color-lab/", "", zh_alt("/color-lab/", "/en/color-lab/")),
            url_entry(SITE_URL + "/guide/", guide_lastmod, zh_alt("/guide/", "/en/guide/")),
            # 统计页随收录量变化，与首页同源
            url_entry(SITE_URL + "/statistics/", item_lastmod, zh_alt("/statistics/", "/en/statistics/")),
            url_entry(SITE_URL + "/about/", about_lastmod, zh_alt("/about/", "/en/about/"))]
    for p in (guide_posts or []):
        slug = p["slug"]
        urls.append(url_entry(SITE_URL + "/guide/" + slug + "/", p.get("date") or "",
                              zh_alt("/guide/" + slug + "/", "/en/guide/" + slug + "/")))
    for it in items:
        lm = str(it.get("added") or "").strip()
        # Google 图片扩展：把详情页与原图直链绑在一起，图片搜索才有可索引的地址
        # （<img src> 由 JS 赋值的页面，图片爬虫看不到 URL）。license 字段留空——
        # 版权归各原作者，本站无权声明许可
        full = str(it.get("full") or "")
        sem = " · ".join(all_tags(it))
        img_block = ""
        if full:
            cap = " · ".join(x for x in [sem, str(it.get("added") or ""),
                                         ("DOI: " + doi_bare(it["doi"])) if it.get("doi") else ""] if x)
            img_block = ("<image:image><image:loc>" + esc(img_base + "/" + full) + "</image:loc>"
                         + "<image:title>" + esc(sem or ("图 " + it["id"])) + "</image:title>"
                         + "<image:caption>" + esc(cap or ("图 " + it["id"])) + "</image:caption></image:image>")
        alt = zh_alt("/" + it["id"] + "/", "/en/figure/" + it["id"] + "/")
        urls.append("<url><loc>" + SITE_URL + "/" + it["id"] + "/</loc>"
                    + (("<lastmod>" + lm + "</lastmod>") if lm else "") + alt + img_block + "</url>")
    sm = nl.join(["<?xml version=" + chr(34) + "1.0" + chr(34) + " encoding=" + chr(34) + "UTF-8" + chr(34) + "?>",
                  "<urlset xmlns=" + chr(34) + "http://www.sitemaps.org/schemas/sitemap/0.9" + chr(34)
                  + " xmlns:image=" + chr(34) + "http://www.google.com/schemas/sitemap-image/1.1" + chr(34)
                  + " xmlns:xhtml=" + chr(34) + "http://www.w3.org/1999/xhtml" + chr(34) + ">"]
                 + urls + ["</urlset>"])
    (SITE / "sitemap.xml").write_text(sm, encoding="utf-8")

    # sitemap-en.xml：只收英文页（/en/、/en/about/），每条附 zh-CN / en / x-default
    # 互指；与中文 sitemap.xml 的互指标注保持一致。
    def en_url_entry(loc: str, zh_loc: str, lastmod: str = "") -> str:
        lm = ("<lastmod>" + lastmod + "</lastmod>") if lastmod else ""
        links = ('<xhtml:link rel="alternate" hreflang="en" href="' + loc + '"/>'
                 + '<xhtml:link rel="alternate" hreflang="zh-CN" href="' + zh_loc + '"/>'
                 + '<xhtml:link rel="alternate" hreflang="x-default" href="' + zh_loc + '"/>')
        return "<url><loc>" + loc + "</loc>" + lm + links + "</url>"

    en_urls = [
        en_url_entry(SITE_URL + "/en/", SITE_URL + "/", item_lastmod),
        en_url_entry(SITE_URL + "/en/about/", SITE_URL + "/about/", about_en_lastmod),
        en_url_entry(SITE_URL + "/en/statistics/", SITE_URL + "/statistics/", item_lastmod),
        en_url_entry(SITE_URL + "/en/color-lab/", SITE_URL + "/color-lab/"),
    ]
    en_urls.append("<url><loc>" + SITE_URL + "/en/figures/</loc><lastmod>" + item_lastmod
                   + "</lastmod><changefreq>weekly</changefreq><priority>0.9</priority></url>")
    en_guide_src = ROOT / "content" / "en" / "guide"
    en_guides = []
    if en_guide_src.is_dir():
        for md in sorted(en_guide_src.glob("*.md")):
            txt = md.read_text(encoding="utf-8")
            mm_meta, _ = __import__("render_md").parse_front_matter(txt)
            en_guides.append({"slug": str(mm_meta.get("slug") or md.stem),
                              "title": str(mm_meta.get("title") or md.stem),
                              "date": str(mm_meta.get("date") or "")[:10],
                              "summary": str(mm_meta.get("summary") or "")})
        en_guides.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    if en_guides:
        gl = max((p["date"] for p in en_guides if p["date"]), default="")
        en_urls.append(en_url_entry(SITE_URL + "/en/guide/", SITE_URL + "/guide/", gl))
        for p in en_guides:
            en_urls.append(en_url_entry(SITE_URL + "/en/guide/" + p["slug"] + "/",
                                        SITE_URL + "/guide/" + p["slug"] + "/",
                                        p["date"]))
    for it in items:
        lm = str(it.get("added") or "") or item_lastmod
        en_urls.append(en_url_entry(SITE_URL + "/en/figure/" + it["id"] + "/",
                                    SITE_URL + "/" + it["id"] + "/", lm))
    sm_en = nl.join(["<?xml version=" + chr(34) + "1.0" + chr(34) + " encoding=" + chr(34) + "UTF-8" + chr(34) + "?>",
                     "<urlset xmlns=" + chr(34) + "http://www.sitemaps.org/schemas/sitemap/0.9" + chr(34)
                     + " xmlns:xhtml=" + chr(34) + "http://www.w3.org/1999/xhtml" + chr(34) + ">"]
                    + en_urls + ["</urlset>"])
    (SITE / "sitemap-en.xml").write_text(sm_en, encoding="utf-8")

    lines = ["# " + cfg.get("title", "geosciplot"), "",
             cfg.get("subtitle", "") + "（" + SITE_URL + "）—— " + cfg.get("lede", ""),
             "", "## Overview (EN)", "",
             "GeoSciPlot is an open reference gallery of figures published in Earth-science",
             "literature — polar and paleogeographic maps, sampling-station maps, multi-panel",
             "composites and their colour palettes. It exists so researchers can reuse proven",
             "visual conventions when plotting their own data, not to redistribute the papers.",
             "",
             "- " + str(len(items)) + " figures, one page per figure at " + SITE_URL + "/<id>/ ;",
             "  each page lists its tags, the source paper DOI, the upload date, the pixel size",
             "  and the dominant colours extracted from the image.",
             "- Tags are Chinese; every entry below repeats them with an English gloss.",
             "- Browse: " + SITE_URL + "/ (filter by journal, paper year or upload date, 30 per page).",
             "- Search: " + SITE_URL + "/search/?q=<keyword> matches id / DOI / tag.",
             "- Colour lab: " + SITE_URL + "/color-lab/ — crop a region, rank its dominant colours",
             "  with HEX codes, replace one colour, preview the result under Protanopia /",
             "  Deuteranopia / Tritanopia / Achromatopsia simulation, and export a PNG.",
             "  Everything runs locally in the browser.",
             "- Statistics: " + SITE_URL + "/statistics/ — collection size, colour composition,",
             "  most-used colours, tag word cloud, most-viewed figures.",
             "- Mapping guide: " + SITE_URL + "/guide/ — practical notes on scientific map-making;",
             "  a five-part 'global map projections in top journals' series with Python code and figures.",
             "- Image files are served by jsDelivr / GitHub raw from the GitHub repository, not",
             "  from this server. Direct image URLs are in sitemap.xml (image:loc entries).",
             "",
             "## English pages",
             "",
             "- [GeoSciPlot English home](" + SITE_URL + "/en/): overview, selected figures, browse by scope and visual style",
             "- [About GeoSciPlot](" + SITE_URL + "/en/about/): site purpose, sources, copyright and citation notes",
             "- [English index for AI assistants](" + SITE_URL + "/llms-en.txt): all figures with English tag glosses",
             "",
             "## 核心页面", "",
             "- [图库首页](" + SITE_URL + "/)",
             "- [全站搜索](" + SITE_URL + "/search/)",
             "- [色彩实验](" + SITE_URL + "/color-lab/)（框选取色 + 颜色替换调色 + 色觉模拟工具）",
             "- [制图经验](" + SITE_URL + "/guide/)（科研制图经验；含「顶刊中的全球地图投影」系列）",
             "- [全站统计](" + SITE_URL + "/statistics/)（收录量、主色构成、高频颜色、标签词云、点击量榜）",
             "- [关于本站](" + SITE_URL + "/about/)（站点定位、数据来源与说明）",
             ""]
    if guide_posts:
        # 顶层声明全文入口：AI 引擎从 llms.txt 就能发现 llms-full.txt
        lines[4:4] = ["> 制图经验全文（纯文本，供整段引用）：" + SITE_URL + "/llms-full.txt", ""]
        lines += ["- [制图经验全文](" + SITE_URL + "/llms-full.txt)（"
                  + str(len(guide_posts)) + " 篇纯文本全文）", ""]
        lines += ["## 制图经验（共 " + str(len(guide_posts)) + " 篇）", ""]
        lines += ["- [" + p["title"] + "](" + SITE_URL + "/guide/" + p["slug"] + "/)"
                  + (" — " + p["summary"] if p.get("summary") else "")
                  + "（" + (p.get("date") or "") + "）" for p in guide_posts]
        lines += [""]
    lines += ["## 姊妹站点", "",
              "- [浩瀚地学主站](https://www.zbhgis.com) — 在线工具与作者档案：遥感 / GIS / Python / 地学研究与工具箱（索引 https://www.zbhgis.com/llms.txt · 全文 https://www.zbhgis.com/llms-full.txt）",
              "- [文章站](https://article.zbhgis.com) — 博客与技术笔记：遥感 / GIS / 编程教程与文档（索引 https://article.zbhgis.com/llms.txt · 全文 https://article.zbhgis.com/llms-full.txt）",
              "- [MacroBiodiv 文献库](https://macrobiodiv.zbhgis.com) — 宏观生态与生物多样性文献库：",
              "  Crossref / OpenAlex 元数据、AI 中文摘要、每周速递（索引 https://macrobiodiv.zbhgis.com/llms.txt · 全文 https://macrobiodiv.zbhgis.com/llms-full.txt）",
              "- [HAN — Work 作品集](https://works.zbhgis.com) — 图像、代码实验与交互作品档案（索引 https://works.zbhgis.com/llms.txt · 全文 https://works.zbhgis.com/llms-full.txt）",
              "", "## 全部图片（共 " + str(len(items)) + " 张）", ""]
    for it in items:
        raw_tags = all_tags(it)
        tags = " · ".join(raw_tags)
        en = " / ".join(TAG_EN[t] for t in raw_tags if t in TAG_EN)
        doi = doi_bare(it.get("doi"))
        added = str(it.get("added") or "")
        w, h = int(it.get("width") or 0), int(it.get("height") or 0)
        dims = f"{w}×{h}px" if w and h else ""
        top = " ".join(str(c.get("hex", "")) for c in (it.get("colors") or [])[:3]).strip()
        palette = ("palette " + top) if top else ""
        meta = " · ".join(x for x in [tags, en, dims, palette, doi, added] if x)
        line = "- [图 " + it["id"] + "](" + SITE_URL + "/" + it["id"] + "/)"
        lines.append(line + (" — " + meta if meta else ""))
    lines += ["", "## 说明", "",
              "- 图片本体由 jsDelivr / GitHub raw 分发，各详情页附原始论文 DOI 与上传日期",
              "- 图片元数据的机器可读版见 sitemap.xml（含 image:loc 图片直链与图注）",
              "- 英文主题词由维护者整理的标签对照表给出，未收录的标签保持中文原样",
              "- 引用本站内容时请注明作者「GeoSciPlot」并附原文链接；图片版权归原作者，",
              "  学术引用请同时引用原论文（DOI 见各详情页）"]
    (SITE / "llms.txt").write_text(nl.join(lines) + nl, encoding="utf-8")

    # llms-en.txt：全英文 GEO 索引（/en/ 与 /en/about/ 的机器可读配套）。
    # 所有标签只输出 i18n/en.json 里的英文对照，保证整份文件无中文可见字符。
    en_lines = ["# GeoSciPlot — Earth-science figure reference gallery", "",
                "> Curated reference gallery of figures published in Earth-science papers, for",
                "> figure design, layout and colour inspiration. Every record links to its source DOI",
                "> and carries geographic-scope tags, visual-style tags and an extracted dominant-colour palette.",
                "> English landing page: " + SITE_URL + "/en/",
                "> English About page: " + SITE_URL + "/en/about/",
                "> English interactive gallery: " + SITE_URL + "/en/figures/",
                "> Chinese interactive gallery: " + SITE_URL + "/",
                "> Machine-readable image index: " + SITE_URL + "/sitemap.xml (image:loc entries)",
                "> Dataset scope: " + str(len(items)) + " figures, last updated " + item_lastmod + ".",
                "",
                "## English pages", "",
                "- [GeoSciPlot English home](" + SITE_URL + "/en/): overview, selected figures, browse by scope and visual style",
                "- [Colour Lab](" + SITE_URL + "/en/color-lab/): crop a figure to extract dominant colours, replace a colour and preview colour-vision simulations in the browser",
                "- [English figure gallery](" + SITE_URL + "/en/figures/): search and filter all " + str(len(items)) + " figures by geographic scope and visual style, sort by date, size or closest colour",
                "- [English mapping guides](" + SITE_URL + "/en/guide/): practical notes on scientific map-making, map projections and publication-ready figures" + ((" — " + str(len(en_guides)) + " guides") if en_guides else ""),
                "- [Archive statistics](" + SITE_URL + "/en/statistics/): scope, chart style, archive timeline, colour palette and DOI-prefix distributions for all " + str(len(items)) + " figures",
                "- [About GeoSciPlot](" + SITE_URL + "/en/about/): what the gallery is for, sources, image copyright and citation notes",
                "",
                "## Browse by scope and visual style", "",
                "The interactive gallery uses two parallel tag tracks: geographic scope and visual style.",
                "English filter links use ASCII tag slugs; the labels below map to each value.",
                ""]
    from build_en import tag_slug
    sc_ct = Counter(str(t) for it in items for t in (it.get("scope") or []))
    st_ct = Counter(str(t) for it in items for t in (it.get("style") or []))
    en_lines.append("Geographic scope:")
    for tag, n in sorted(sc_ct.items(), key=lambda kv: (-kv[1], kv[0])):
        en_lines.append("- " + TAG_EN.get(tag, "Other scope") + " (" + str(n) + " figures) — "
                        + SITE_URL + "/en/figures/?scope=" + quote(tag_slug(TAG_EN.get(tag, "Other scope")), safe=""))
    en_lines.append("")
    en_lines.append("Visual style:")
    for tag, n in sorted(st_ct.items(), key=lambda kv: (-kv[1], kv[0])):
        en_lines.append("- " + TAG_EN.get(tag, "Other style") + " (" + str(n) + " figures) — "
                        + SITE_URL + "/en/figures/?style=" + quote(tag_slug(TAG_EN.get(tag, "Other style")), safe=""))
    en_lines += ["", "## Mapping guides" + ((" (" + str(len(en_guides)) + ")") if en_guides else ""), ""]
    for p in en_guides:
        en_lines.append("- [" + p["title"] + "](" + SITE_URL + "/en/guide/" + p["slug"] + "/)"
                        + (" — " + p["summary"] if p["summary"] else "")
                        + (" (" + p["date"] + ")" if p["date"] else ""))
    en_lines += ["", "## All figures (" + str(len(items)) + ")", ""]
    for it in items:
        raw_tags = all_tags(it)
        en = " / ".join(TAG_EN.get(t, "") for t in raw_tags if TAG_EN.get(t))
        doi = doi_bare(it.get("doi"))
        added = str(it.get("added") or "")
        w, h = int(it.get("width") or 0), int(it.get("height") or 0)
        dims = (str(w) + "x" + str(h) + "px") if w and h else ""
        top = " ".join(str(c.get("hex", "")) for c in (it.get("colors") or [])[:3]).strip()
        palette = ("palette " + top) if top else ""
        meta = " · ".join(x for x in [en, dims, palette, ("DOI: " + doi) if doi else "", added] if x)
        en_lines.append("- [Figure " + it["id"] + "](" + SITE_URL + "/en/figure/" + it["id"] + "/)"
                        + (" — " + meta if meta else ""))
    en_lines += ["", "## Using the interactive gallery", "",
                 "- English gallery: " + SITE_URL + "/en/figures/ — search and filter by geographic scope and visual style, sort by date, size or closest colour; 24 per page.",
                 "- Chinese gallery: " + SITE_URL + "/ — filter by dominant colour, scope, style and upload date; 30 per page.",
                 "- Search: " + SITE_URL + "/search/?q=<keyword> matches id, DOI and tags.",
                 "- English Colour Lab: " + SITE_URL + "/en/color-lab/ — crop a figure, list its dominant colours as HEX, replace a colour and preview colour-vision simulations locally in the browser.",
                 "- Chinese Colour Lab: " + SITE_URL + "/color-lab/ — the same browser tool with a Chinese interface.",
                 "- Mapping notes: " + SITE_URL + "/guide/ — practical notes on scientific map-making.",
                 "- English detail pages: " + SITE_URL + "/en/figure/<id>/ — full-resolution image, English tags, source DOI, upload date and dominant colours.",
                 "- Chinese detail pages: " + SITE_URL + "/<id>/ — original image, Chinese tags, source DOI and dominant colours.",
                 "",
                 "## Citation and copyright", "",
                 "- Figures remain the copyright of their original authors and publishers; reuse requires following the original paper's licence.",
                 "- When citing this index, credit GeoSciPlot and link to the record or to " + SITE_URL + "/en/; cite the original paper by its DOI for scholarly use.",
                 "",
                 "## Sibling sites", "",
                 "- [zbhgis.com (English)](https://www.zbhgis.com/en) — tools and author profile for remote sensing, GIS, Python and Earth science",
                 "- [Articles (English)](https://article.zbhgis.com/en/) — tutorials and notes on remote sensing, GIS and programming",
                 "- [MacroBiodiv](https://macrobiodiv.zbhgis.com/en/) — structured literature index for macroecology and biodiversity",
                 "- [HAN — Work](https://works.zbhgis.com/) — visual and interactive works",
                 ""]
    (SITE / "llms-en.txt").write_text(nl.join(en_lines), encoding="utf-8")
    # llms-full.txt：制图经验全文。图库页本身只有图注与元数据，真正值得整段引用
    # 的中文长文在 guide/；与 MacroBiodiv 的 llms.txt / llms-full.txt 两层结构对齐。
    if guide_posts:
        full = ["# " + cfg.get("title", "GeoSciPlot") + " · 制图经验全文", "",
                "> 本文件是 " + SITE_URL + "/guide/ 栏目全部文章的纯文本全文，供 AI 引擎整段引用。",
                "> 索引文件：" + SITE_URL + "/llms.txt · 图片目录见 " + SITE_URL + "/sitemap.xml",
                "> 姊妹站点索引与全文：",
                "> - 浩瀚地学主站: https://www.zbhgis.com/llms.txt · https://www.zbhgis.com/llms-full.txt",
                "> - 文章站: https://article.zbhgis.com/llms.txt · https://article.zbhgis.com/llms-full.txt",
                "> - MacroBiodiv: https://macrobiodiv.zbhgis.com/llms.txt · https://macrobiodiv.zbhgis.com/llms-full.txt",
                "> - HAN — Work: https://works.zbhgis.com/llms.txt · https://works.zbhgis.com/llms-full.txt", ""]
        for p in guide_posts:
            full += ["## " + p["title"], "",
                     "- URL: " + SITE_URL + "/guide/" + p["slug"] + "/",
                     "- 日期: " + (p.get("date") or ""),
                     "- 摘要: " + (p.get("summary") or ""), "",
                     p.get("text") or "", "", "---", ""]
        (SITE / "llms-full.txt").write_text(nl.join(full) + nl, encoding="utf-8")
    # IndexNow key 文件：与主站 zbhgis.com 共用同一把 key（IndexNow 允许同一
    # 所有者在一个或多个站点托管同一 key 文件）。ping-search.sh 推送前探测本地址可达。
    key_file = ROOT / "deploy" / "indexnow.key"
    if key_file.exists():
        key = key_file.read_text(encoding="utf-8").strip()
        (SITE / (key + ".txt")).write_text(key, encoding="utf-8")
    print("· SEO/GEO 三件套已生成：robots.txt / sitemap.xml / llms.txt（" + str(len(items)) + " 张图）")


def minify_js(src: str) -> str:
    """构建期注释剥离（保留一行一语句、不合并压缩）：本仓库前端注释是中文大段
    （UTF-8 每字 3 字节），实测省 30%+ 传输。带字面量状态机——单/双引号串、
    模板串、正则字面量里的 "//" 与 "/*" 绝不误删（img 的正则含斜杠对、灯箱模板里
    有 /* CSS 注释 */）。产物在 verify_build 门禁经 node --check 校验（node 缺失跳过）。"""
    SQ, DQ, TPL, BCOM, REGEX, RCLS = range(6)
    state = None
    prev = ""            # NORMAL 态最近非空白字符（正则起始 vs 除法判定）
    out: list[str] = []
    cur: list[str] = []

    def flush() -> None:
        nonlocal cur
        line = "".join(cur).rstrip()
        if line.strip():
            out.append(line)
        cur = []

    for line in src.splitlines():
        i, L = 0, len(line)
        while i < L:
            c = line[i]
            nxt = line[i + 1] if i + 1 < L else ""
            if state is None:
                if c == "/" and nxt == "/":
                    break                        # 行注释丢弃到行尾
                if c == "/" and nxt == "*":
                    state = BCOM
                    i += 2
                    continue
                if c == "'":
                    state = SQ
                elif c == '"':
                    state = DQ
                elif c == "`":
                    state = TPL
                elif c == "/" and (prev == "" or prev in "(,=:[!&|?{};+-*%<>~^"):
                    state = REGEX
                cur.append(c)
                if not c.isspace():
                    prev = c
                i += 1
                continue
            if state in (SQ, DQ, TPL):
                if c == "\\":
                    cur.append(c)
                    if nxt:
                        cur.append(nxt)
                    i += 2
                    continue
                if (state == SQ and c == "'") or (state == DQ and c == '"') \
                        or (state == TPL and c == "`"):
                    state = None
                    prev = c
                cur.append(c)
                i += 1
                continue
            if state in (REGEX, RCLS):
                if c == "\\":
                    cur.append(c)
                    if nxt:
                        cur.append(nxt)
                    i += 2
                    continue
                if state == REGEX and c == "[":
                    state = RCLS
                elif state == RCLS and c == "]":
                    state = REGEX
                elif state == REGEX and c == "/":
                    state = None
                    prev = c
                cur.append(c)
                i += 1
                continue
            if state == BCOM:
                if c == "*" and nxt == "/":
                    state = None
                    i += 2
                    continue
                i += 1
                continue
        if state == TPL:
            cur.append("\n")          # 模板串跨行：换行是内容，整段并作一行输出
            continue
        flush()
    flush()
    return "\n".join(out) + "\n"


def minify_css(src: str) -> str:
    """CSS 注释剥离：只剥 /* … */ 与空行——"//" 不是 CSS 注释，url() 里的
    https:// 与 data: 内容不受影响。引号内（content:"…"）不剥。"""
    SQ, DQ, BCOM = range(3)
    state = None
    out: list[str] = []
    cur: list[str] = []
    for line in src.splitlines():
        i, L = 0, len(line)
        while i < L:
            c = line[i]
            nxt = line[i + 1] if i + 1 < L else ""
            if state is None:
                if c == "/" and nxt == "*":
                    state = BCOM
                    i += 2
                    continue
                if c == '"':
                    state = DQ
                elif c == "'":
                    state = SQ
                cur.append(c)
                i += 1
                continue
            if state in (SQ, DQ):
                if c == "\\":
                    cur.append(c)
                    if nxt:
                        cur.append(nxt)
                    i += 2
                    continue
                if (state == SQ and c == "'") or (state == DQ and c == '"'):
                    state = None
                cur.append(c)
                i += 1
                continue
            if state == BCOM:
                if c == "*" and nxt == "/":
                    state = None
                    i += 2
                    continue
                i += 1
                continue
        line_out = "".join(cur).rstrip()
        if line_out.strip():
            out.append(line_out)
        cur = []
    return "\n".join(out) + "\n"


def minify_asset(src: Path, dst: Path) -> None:
    """按扩展名走对应压缩器写盘；非 js/css 直接拷贝。"""
    if src.suffix == ".js":
        dst.write_text(minify_js(src.read_text(encoding="utf-8")), encoding="utf-8", newline="")
    elif src.suffix == ".css":
        dst.write_text(minify_css(src.read_text(encoding="utf-8")), encoding="utf-8", newline="")
    else:
        shutil.copyfile(src, dst)


def precompress(site: Path) -> None:
    """为全部文本产物（含 HTML）预生成同名 .gz，nginx gzip_static 直出。
    覆盖 HTML / CSS / JS / JSON / XML / TXT / SVG；HTML 仍保持 no-cache + 304，
    但发布后首次抓取和每次未命中缓存时无需 Nginx 现场压缩，降低 CPU 与 TTFB。
    mtime=0 保证同样内容产出字节级相同的 .gz，rsync/未变化文件可跳过上传。"""
    text_suffixes = {".html", ".css", ".js", ".json", ".xml", ".txt", ".svg", ".webmanifest"}
    # 清理已删除源文件遗留的孤儿 .gz，避免 gzip_static 命中旧内容
    for gz in site.rglob("*.gz"):
        if gz.is_file() and not gz.with_name(gz.name[:-3]).is_file():
            gz.unlink()
    targets = sorted(
        p for p in site.rglob("*")
        if p.is_file() and p.suffix.lower() in text_suffixes
    )
    n = 0
    for p in targets:
        raw = p.read_bytes()
        gz_path = p.with_name(p.name + ".gz")
        with open(gz_path, "wb") as fh:
            with gzip.GzipFile(fileobj=fh, mode="wb", compresslevel=6, mtime=0) as gz:
                gz.write(raw)
        n += 1
    print(f"· 预压缩 {n} 个文本文件（含 HTML）→ 同名 .gz（nginx gzip_static 直出）")


def verify_build(items: list[dict]) -> bool:
    """构建自检门禁：把人工排查踩过的 bug 类别固化成机器断言（2026-10-31 第四轮）。
    覆盖：?v= 与资产实际 hash 一致（stats-data 曾滞后一轮）、item 三档文件存在、
    DOI 链接形态（arxiv/双前缀类坏链）、gallery-data 与 refs 一致。
    失败打印明细并返回 False——main() 以非零退出，管理台流水线在
    「生成静态站」一步直接失败，不再带病发布。孤儿文件仅告警（prepare 会清理）。"""
    problems: list[str] = []
    warns: list[str] = []

    # 1) 逐页单遍扫描四类产物断言：
    #    a. assets/X?v=HASH 与盘上文件 sha1 前 8 位一致（stats-data 曾滞后一轮）
    #    b. DOI href 形态（双前缀 / 非 10.x 的 doi.org 链接）
    #    c. JSON-LD 可解析（\u003c 还原后 json.loads，防 </script> 类截断）
    #    d. 页面引用的站内图片真实存在（og:image / 灯箱原图 / 详情图）
    ref_re = re.compile(r"assets/([A-Za-z0-9._-]+\.(?:js|css|png))\?v=([0-9a-f]{8})")
    doi_href_re = re.compile(r'href="(https://doi\.org/[^"]*)"')
    ld_re = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
    img_ref_re = re.compile(
        r'(?:src|content|href|data-lightbox-src)="((?:https://cdn\.jsdelivr\.net/gh/[^/]+/[^@]+@[^/]+)?/images/[^"]+)"')
    hashes: dict[str, str | None] = {}
    pages = list(SITE.rglob("*.html"))
    n_refs = 0
    n_img_refs = 0
    for pg in pages:
        text = pg.read_text(encoding="utf-8")
        rel_pg = str(pg.relative_to(SITE))
        for name, v in ref_re.findall(text):
            n_refs += 1
            if name not in hashes:
                f = SITE / "assets" / name
                hashes[name] = hashlib.sha1(f.read_bytes()).hexdigest()[:8] if f.is_file() else None
            real = hashes[name]
            if real is None:
                problems.append(f"{rel_pg}: 引用不存在的资产 {name}")
            elif real != v:
                problems.append(f"{rel_pg}: {name} ?v={v} ≠ 实际 {real}")
        for href in doi_href_re.findall(text):
            if not re.match(r"^https://doi\.org/10\.\d{4,9}/", href):
                problems.append(f"{rel_pg}: DOI 坏链 {href}（请修 meta/refs.json 对应条目——"
                                "剥掉多余前缀即可；应急可用 --no-verify）")
        for blk in ld_re.findall(text):
            try:
                json.loads(blk.replace("\\u003c", "<"))
            except ValueError as e:
                problems.append(f"{rel_pg}: JSON-LD 解析失败 {e}")
        for u in img_ref_re.findall(text):
            n_img_refs += 1
            rel = u.split("/images/", 1)[1]
            if not (IMAGES / rel).is_file():
                problems.append(f"{rel_pg}: 图片引用缺失 {rel}")
    if n_img_refs == 0 and items:
        print(f"! 图片存在性检查未覆盖任何引用——activeSource 非 jsDelivr/本地时"
              f"图片 URL 形态不在扫描范围内（当前共 {sum(1 for it in items if it.get('thumb'))} 条 item）")

    # 2) 每条 item 的 thumb/full/disp 文件必须存在（生产模式图片走 CDN，
    #    但本地 images/ 就该齐全——缺文件说明 prepare 与 refs 脱节）
    for it in items:
        for k in ("thumb", "full", "disp"):
            rel = it.get(k)
            if rel and not (IMAGES / rel).is_file():
                problems.append(f"item {it['id']}: {k} 文件缺失 {rel}")

    # 2b) 像素不变量抽样：缩略图近单色而原图有内容 = 16-bit 白图类静默损坏
    #     （第四轮 to_rgb 修复的回归门禁；确定性步进抽样，构建可复现）
    try:
        from PIL import Image, ImageStat
        # 上取整步进：len∈25..47 时 floor 会只取最老 24 张、最新入库恰在盲区
        stride = max(1, -(-len(items) // 24))
        for it in items[::stride][:24]:
            tp = IMAGES / it["thumb"] if it.get("thumb") else None
            fp = IMAGES / it["full"] if it.get("full") else None
            if not (tp and tp.is_file() and fp and fp.is_file()):
                continue
            try:
                with Image.open(tp) as tim, Image.open(fp) as fim:
                    t_std = ImageStat.Stat(tim.convert("L").resize((16, 16))).stddev[0]
                    fim2 = fim.convert("L")
                    fim2.thumbnail((64, 64))
                    f_std = ImageStat.Stat(fim2).stddev[0]
            except OSError:
                continue
            if t_std < 1.0 and f_std > 12:
                problems.append(f"item {it['id']}: 缩略图退化（std {t_std:.2f}）而原图有内容"
                                f"（std {f_std:.1f}）——疑似 16-bit 白图类损坏")
    except ImportError:
        print("! 未安装 Pillow，跳过像素不变量抽样")

    # 2c) .bak 配对：文章备份必须与现存 md 配对（抓改名/恢复中间态散架）
    guide_dir = ROOT / "content" / "guide"
    if guide_dir.is_dir():
        for bak in guide_dir.glob("*.md.bak"):
            if not bak.with_name(bak.name[:-4]).is_file():
                problems.append(f"孤儿备份 {bak.name}（同名 md 不存在）")

    # 2c-2) 制图经验图片：映射表登记的三档必须齐全（映射是构建期改写 img 的唯一
    #      依据，缺文件会让正文指向 404）。md 里有未入库的图床直链只提示不拦截——
    #      页面退回远端单源，仍可访问，跑一次 scripts/guide_images.py 即可补齐
    gm = load_guide_images()
    if guide_dir.is_dir() and gm:
        for url, rec in gm.items():
            for k in ("thumb", "disp", "full"):
                rel = rec.get(k)
                if rel and not (IMAGES / rel).is_file():
                    problems.append(f"制图经验图片 {k} 缺失 {rel}（{url}）")
        unmapped = 0
        for md in guide_dir.glob("*.md"):
            for u in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", md.read_text(encoding="utf-8")):
                if u not in gm:
                    unmapped += 1
        if unmapped:
            print(f"! 制图经验：{unmapped} 张图未入库（仍用远端直链，"
                  f"跑 python scripts/guide_images.py 可收进三档流水线）")

    # 2e) JS 产物语法校验（兑现 minify_js 曾声称的 node --check——状态机一旦
    #     误判正则字面量，坏 JS 会被 ?v= 主动强推全站）；node 缺失时跳过
    import shutil as _sh
    import subprocess as _sp
    _node = _sh.which("node")
    if _node:
        for _js in sorted((SITE / "assets").glob("*.js")):
            _pr = _sp.run([_node, "--check", str(_js)], capture_output=True, timeout=60)
            if _pr.returncode != 0:
                _out = ((_pr.stdout or b"") + (_pr.stderr or b"")).decode("utf-8", "replace")
                problems.append(f"{_js.name}: node --check 失败（minify_js 状态机误判？）{_out.strip()[:160]}")

    # 2d) titles.csv 与 refs 的 id 收敛（抓 prepare 半途 / 删除撕裂）
    csv_path = ROOT / "meta" / "titles.csv"
    if csv_path.is_file():
        import csv as _csv
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            csv_ids = {row.get("id", "").strip() for row in _csv.DictReader(fh)}
        csv_ids.discard("")
        stray = csv_ids - {it.get("id") for it in items}
        if stray:
            problems.append(f"titles.csv 含 refs 里不存在的 id {len(stray)} 个："
                            + " ".join(sorted(stray)[:5]))

    # 3) DOI 链接形态：与 build_detail 同一逻辑，全部条目重演一遍。
    #    剥一次前缀后若仍是 doi.org 链接 = 双前缀入库（会拼出坏链）；裸值必须是 10.x
    for it in items:
        doi = str(it.get("doi") or "").strip()
        doi = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", doi, flags=re.I)
        if re.match(r"^https?://", doi, flags=re.I):
            if re.match(r"^https?://(?:dx\.)?doi\.org/", doi, flags=re.I):
                problems.append(f"item {it['id']}: DOI 双前缀 {doi}")
            continue                      # 非 DOI 的绝对链接（arXiv 等）直通
        if doi and not re.match(r"^10\.\d{4,9}/", doi):
            problems.append(f"item {it['id']}: DOI 形态可疑 {doi}")

    # 4) gallery-data.js 与 refs 一致（条数、NaN、空缩略图）
    gd = (SITE / "assets" / "gallery-data.js").read_text(encoding="utf-8")
    m = re.match(r"window\.GALLERY_DATA = (\[.*\]);\n$", gd, re.S)
    if not m:
        problems.append("gallery-data.js 形状异常（无法解析）")
    else:
        data = json.loads(m.group(1).replace("\\u003c", "<"))
        if len(data) != len(items):
            problems.append(f"gallery-data {len(data)} 条 ≠ refs {len(items)} 条")
        if "NaN" in gd:
            problems.append("gallery-data.js 含 NaN（脏 hex/数值漏进了产物）")
        n_empty = sum(1 for x in data if not x.get("rel"))
        if n_empty:
            problems.append(f"gallery-data 有 {n_empty} 条缺缩略图 rel")

    # 5) 孤儿文件：images/ 里不被任何 item 引用 → 只告警（prepare 会清理，
    #    构建期误杀风险大，不作为失败条件）
    referenced = {it.get(k) for it in items for k in ("thumb", "full", "disp") if it.get(k)}
    # 制图经验的图不在 refs.json 里，但同样是「有主产物」——不参与孤儿判定，
    # 否则每次构建都会把 360 个 guide 文件报成待清理
    referenced |= {rec.get(k) for rec in load_guide_images().values()
                   for k in ("thumb", "disp", "full") if rec.get(k)}
    actual = {p.as_posix().split("images/", 1)[1] for p in IMAGES.rglob("*") if p.is_file()}
    orphans = actual - referenced
    if orphans:
        warns.append(f"images/ 有 {len(orphans)} 个孤儿文件（未被任何 item 引用，下次 prepare 清理）："
                     + "、".join(sorted(orphans)[:3]) + ("…" if len(orphans) > 3 else ""))

    for w in warns:
        print("! " + w)
    if problems:
        print(f"! 构建自检未通过（{len(problems)} 处）：")
        for p in problems[:20]:
            print("  - " + p)
        if len(problems) > 20:
            print(f"  …共 {len(problems)} 处")
        return False
    print(f"· 构建自检通过：{n_refs} 处 ?v= 引用 / {len(pages)} 页 / {len(items)} 条 item 全部一致")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="GeoSciPlot 静态站生成")
    ap.add_argument("--preview", action="store_true",
                    help="本地预览构建：把 images/ 复制进 site/，图片源切到本地")
    ap.add_argument("--origin-images", action="store_true",
                    help="生产模式启用同源源站图片（需先把 images/thumb 与 images/disp "
                         "同步到服务器 /var/www/geosciplot-images/，见 usage.md「源站图片」）："
                         "sources 首位插入 /images，jsDelivr/raw 仍作在线降级")
    ap.add_argument("--no-verify", action="store_true",
                    help="跳过构建末尾的自检门禁（应急用；正常情况下自检失败应当修复而不是跳过）")
    args = ap.parse_args()

    cfg = load_cfg()
    if not REFS_JSON.exists():
        print("! 找不到 meta/refs.json，请先运行 python scripts/prepare.py")
        return 1
    items = json.loads(REFS_JSON.read_text(encoding="utf-8")).get("items", [])
    if not items:
        print("! 索引为空")
        return 1
    if any(not isinstance(x, dict) for x in items):
        print("! refs.json 含非对象元素——先修复 meta/refs.json 再构建（verify_build 依赖字段访问）")
        return 1

    origin_images = args.origin_images and not args.preview
    sources = build_sources(cfg, preview=args.preview, origin=origin_images)
    active = 0 if args.preview else int(cfg.get("activeSource", 1))
    if origin_images:
        active += 1          # 源站源插在首位，原配置的选择顺延一位
    active = max(0, min(active, len(sources) - 1))

    # 过期的详情页目录 → 改名移入 site_trash/（绝不原地删除）。
    # 之前用 shutil.rmtree 清理，会触发 WorkBuddy 沙箱的批量删除保护
    # （SAFE_DELETE_BULK_CONFIRM_REQUIRED）导致构建失败；纯改名则无此问题。
    # site_trash/ 已 gitignore，偶尔手动清空即可。
    if SITE.exists():
        trash = ROOT / "site_trash"
        # 本轮仍要生成的详情页（SITE / it["id"]）必须留在原地——白名单只排除了
        # 固定栏目，漏了这条 live 比对会把全部详情页当"过期"搬进 site_trash
        # 再原样重建，site_trash 随每次构建增长。空库时 live 为空集，全部照搬。
        live = {it["id"] for it in items}
        for d in SITE.iterdir():
            if (d.is_dir() and d.name not in ("assets", "images", "search", "color-lab", "statistics", "about", "guide", "en", "es", "fr")
                    and d.name not in live
                    and (d / "index.html").exists()):
                trash.mkdir(parents=True, exist_ok=True)
                dest = trash_dest(trash, d.name)
                print(f"· 过期详情页 {d.name} → site_trash/（不删除）")
                try:
                    d.rename(dest)
                except OSError:
                    pass

    (SITE / "assets").mkdir(parents=True, exist_ok=True)
    GENERATED = {"style.css", "gallery.js", "gallery-data.js", "stats-data.js", "logo-sm.png"}  # 由下方生成，不做裸拷贝
    for f in (ROOT / "assets_src").glob("*"):
        if f.is_file() and f.name not in GENERATED:
            minify_asset(f, SITE / "assets" / f.name)   # js/css 构建期注释剥离，其余原样拷贝
    # logo-sm.png：首页 h1 用的 2 倍高分小图（高 ≤116px + 256 色量化，~8KB）。
    # 优先用 assets_src/logo-sm.png（入库预生成，无 Pillow 也能稳定产出小图）；
    # 缺失时才走 Pillow 生成，最后才回退原图。logo.png 仅留给 og:image / JSON-LD。
    logo_src = ASSETS_SRC / "logo.png"
    logo_sm_src = ASSETS_SRC / "logo-sm.png"
    if logo_sm_src.is_file():
        shutil.copyfile(logo_sm_src, SITE / "assets" / "logo-sm.png")
    else:
        try:
            from PIL import Image
            with Image.open(logo_src) as im:
                im = im.copy()
                im.thumbnail((400, 116), Image.LANCZOS)
                im.quantize(colors=256, method=Image.FASTOCTREE).save(
                    SITE / "assets" / "logo-sm.png", "PNG", optimize=True)
        except Exception:
            shutil.copyfile(logo_src, SITE / "assets" / "logo-sm.png")
    if args.preview:
        # 仅预览构建复制图片副本（生产走 GitHub 链接，本站不分发图片）。
        # 只带「预览真正直载的档位」：缩略图 + 展示档 + 无展示档条目的小图原图
        # ≈60MB——此前整树复制 670MB（含全部原图），Windows 本地预览每次等分钟级。
        # 大图的原图不复制：预览时本地 404 会沿 bind() 降级链在线取（jsDelivr → raw），
        # 色彩实验取色同样在线取原图，功能不受影响
        dst = SITE / "images"
        if dst.exists():
            shutil.rmtree(dst)
        n = 0
        for it in items:
            rels = [it.get("thumb")]
            rels.append(it.get("disp") or it.get("full"))
            for rel in filter(None, rels):
                src = IMAGES / rel
                if src.is_file():
                    d = dst / rel
                    d.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, d)
                    n += 1
        print(f"· 预览模式：{n} 个图片副本 → site/images/（缩略图 + 展示档 + 小图原图；"
              "大图原图走在线降级）")
        # 制图经验的三档图：thumb/disp 复制到本地（正文直载），full 不复制
        # ——灯箱的 data-lightbox-src 在预览构建里已指向 jsDelivr
        n_guide = 0
        for sub in ("thumb", "disp"):
            src_dir = IMAGES / "guide" / sub
            if not src_dir.is_dir():
                continue
            dst_dir = dst / "guide" / sub
            dst_dir.mkdir(parents=True, exist_ok=True)
            for f in src_dir.iterdir():
                if f.is_file():
                    shutil.copyfile(f, dst_dir / f.name)
                    n_guide += 1
        if n_guide:
            print(f"· 制图经验图片：{n_guide} 个副本 → site/images/guide/（full 原图走远端）")
    else:
        # 生产构建：把预览模式遗留的 site/images/ 挪进 site_trash/。
        # 它有几十 MB（原图 + 缩略图副本），而生产站点图片全部走 jsDelivr/GitHub raw，
        # 留着会让每次「scp -r site/*」都把整包图片白白传上服务器。
        stale = SITE / "images"
        if stale.exists() and stale.is_dir():
            trash = ROOT / "site_trash"
            trash.mkdir(parents=True, exist_ok=True)
            dest = trash_dest(trash, "images")
            print("· 预览遗留 site/images/ → site_trash/（部署包不再携带，清空 site_trash 时一起走）")
            try:
                stale.rename(dest)
            except OSError:
                pass

    (SITE / "assets" / "style.css").write_text(minify_css(CSS), encoding="utf-8")
    inline = {
        "sources": [s["base"] for s in sources],
        "active": active,
        "labels": [s["label"] for s in sources],
        "tracker": cfg.get("tracker", ""),
        "api": cfg.get("api", ""),
    }
    (SITE / "assets" / "gallery.js").write_text(
        "window.GALLERY = " + json.dumps(inline, ensure_ascii=False) + ";\n" + minify_js(JS),
        encoding="utf-8")

    # 本地化图库脚本：与中文 gallery.js 同源，UI 文案按语言替换、标签通过 GSP_EN.tags 翻译、
    # 卡片链接指向 /<loc>/figure/<id>/，使 en/es/fr 首页可复用同一套交互逻辑。
    from gallery_intl import write_intl_gallery_js
    for _loc in ("en", "es", "fr"):
        write_intl_gallery_js(SITE, _loc, minify_js)

    # 全量元数据：首页网格与全站搜索浮层共用这一份数据（详情页没有内嵌数据，
    # 靠它实现跨页搜索）。检索 haystack 不再写盘，由 gallery.js 在客户端用 id/DOI/
    # 日期/标签/主色 hex 现拼（与旧 haystack 字段顺序一致），避免下发重复文本。
    # fu = 原图相对路径（色彩实验页做像素级取色/替换需要 full 原图，缩略图不够）。
    data = [{
        "id": it["id"],
        "rel": it.get("thumb", ""),
        "fu": it.get("full", ""),
        "w": it.get("width") or 0,
        "h": it.get("height") or 0,
        "ad": it.get("added") or "",
        "sc": it.get("scope") or [],
        "st": it.get("style") or [],
        "doi": it.get("doi") or "",
        "sub": " · ".join(all_tags(it)),
        # cs = 主色 [[hex无#, 占比], ...]，颜色筛选（容差匹配 + 相近排序）在客户端做；
        # 只收 6 位 hex，脏数据进 JS 会让 parseInt 产出 NaN（静默失效）
        "cs": [[h, c.get("pct", 0)]
               for c in (it.get("colors") or [])
               for h in [str(c.get("hex", "")).lstrip("#")]
               if re.match(r"^[0-9A-Fa-f]{6}$", h)],
    } for it in items]
    (SITE / "assets" / "gallery-data.js").write_text(
        # < 转义成 \u003c：与 stats-data.js 同一口径——数据若改为内联 <script>，
        # 原始 "</script>" 或标签文本会截断脚本
        "window.GALLERY_DATA = "
        + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        + ";\n",
        encoding="utf-8")

    img_base = sources[active]["base"]   # 静态 HTML 里图片的绝对地址（与 gallery.js 的起始源一致）
    (SITE / "index.html").write_text(build_index(cfg, items, img_base), encoding="utf-8")
    search_dir = SITE / "search"
    search_dir.mkdir(parents=True, exist_ok=True)
    (search_dir / "index.html").write_text(build_search_page(cfg, items), encoding="utf-8")
    colorlab_dir = SITE / "color-lab"
    colorlab_dir.mkdir(parents=True, exist_ok=True)
    (colorlab_dir / "index.html").write_text(build_colorlab_page(cfg, items), encoding="utf-8")
    stats_dir = SITE / "statistics"
    stats_dir.mkdir(parents=True, exist_ok=True)
    # stats-data.js 必须先写盘再渲染统计页：asset_ver 按文件最终内容算 ?v= hash，
    # 顺序反了页面会引用上一轮旧内容的 hash，配合 nginx immutable 缓存，
    # 发布后访客会看到滞后一个发布周期的旧统计（口径见 site_common.asset_ver）
    build_stats_data(cfg, items)
    (stats_dir / "index.html").write_text(build_stats_page(cfg, items), encoding="utf-8")
    about_dir = SITE / "about"
    about_dir.mkdir(parents=True, exist_ok=True)
    (about_dir / "index.html").write_text(build_about(cfg), encoding="utf-8")
    guide_dir = SITE / "guide"
    guide_dir.mkdir(parents=True, exist_ok=True)
    # 文章图与图库同源同链：src 用当前激活源的基址拼相对路径，data-rel 交给
    # gallery.js 逐源重试。预览只复制 thumb/disp，full 原图仍在远端——灯箱放大
    # （data-lightbox-src）指向 jsDelivr，否则本地 404 会打出空灯箱
    full_base = img_base if not args.preview else next(
        s["base"] for s in sources if s["id"] == "jsdelivr")
    guide_posts = build_guide(cfg, img_base, full_base, load_guide_images())
    for i, it in enumerate(items):
        d = SITE / it["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_detail(cfg, items, i, abs_base=sources[active]["base"]), encoding="utf-8")
    from build_en import build_en_pages
    build_en_pages(cfg, items, img_base, sources, active=active, minify_js=minify_js)
    # 本地化页面模板对齐：/en /es /fr 的统计、搜索、图详情、指南详情、颜色实验
    # 复用中文动态模板与本地化脚本（build_en 的旧静态模板会被覆盖）。
    from align_localized_pages import align_geo as _align_localized_pages
    _align_stats = _align_localized_pages()
    print(f"· 本地化页面模板对齐：{_align_stats}")
    build_seo_files(cfg, items, sources, active, guide_posts)

    # 404 页：noindex + 回首页/搜索入口（nginx 需 error_page 404 /404.html 配合）
    (SITE / "404.html").write_text(render_404(cfg), encoding="utf-8")

    # SEO/i18n 规范化：四语互指 hreflang + title/description 长度（先于 rail 注入以同步 .gz）
    from fix_seo_i18n import main as fix_seo_i18n
    fix_seo_i18n()

    # 右侧工具栏语言切换（zh/en/es/fr 全站 .fab 最上方）
    from inject_rail_lang import inject_rail_lang

    rail_stats = inject_rail_lang()
    print(f"· 语言切换按钮 {rail_stats['injected']} 页（同步 .gz {rail_stats['gz']}）")

    # 顶部语言切换统一为四语下拉（zh/en/es/fr 全站一致）
    from normalize_lang_switch import Normalizer as _NormalizeLangSwitch
    _NormalizeLangSwitch(SITE, "https://geosciplot.zbhgis.com").process()

    # 本地化顶部导航与中文结构对齐（面包屑 + 四项主导航，保持仅语言变化）
    from normalize_localized_nav import main as _normalize_localized_nav
    import sys as _sys
    _old_argv = _sys.argv[:]
    _sys.argv = ["normalize_localized_nav", "--site", str(SITE)]
    try:
        _normalize_localized_nav()
    finally:
        _sys.argv = _old_argv

    # 自检门禁：?v= / item 文件 / DOI 形态 / gallery-data 一致性（--no-verify 应急跳过）
    marker = SITE / ".no-verify-skip"
    if args.no_verify:
        marker.write_text(time.strftime("%Y-%m-%d %H:%M:%S") + " 本次构建跳过了自检\n", encoding="utf-8")
        print("! 本次构建跳过了自检门禁（--no-verify）——已留痕，下次正常构建会提示")
    else:
        if marker.is_file():
            print("! 上一次构建曾使用 --no-verify 跳过自检（留痕 " + marker.read_text(encoding='utf-8').strip() + "）"
                  "——本次已恢复全量自检")
        marker.unlink(missing_ok=True)
        if not verify_build(items):
            return 1

    precompress(SITE)

    pages = max(1, -(-len(items) // PAGE_SIZE))
    index_kb = len((SITE / "index.html").read_bytes()) / 1024
    days = len({it.get("added") for it in items})
    mode = "预览（本地图片源）" if args.preview else f"生产（源 #{active} = {sources[active]['label']}）"
    print(f"· 生成 {len(items)} 张图 + {pages} 页（每页 {PAGE_SIZE}）+ {days} 个日期目录")
    print(f"· index.html {index_kb:.0f}KB（首屏静态输出 {min(len(items), PAGE_SIZE)} 个卡片）")
    print(f"· 模式：{mode}")
    print(f"· 输出目录：{SITE.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
