"""English copy for the GeoSciPlot Colour Lab (`/en/color-lab/`).

The interactive tool's logic lives in assets_src/color-lab.js. Instead of
forking a 38 KB script, the English build rewrites only the user-visible JS
string literals (plus the figure-detail link path) and writes the result to
site/assets/color-lab.en.js. Every replacement is asserted so a future edit to
color-lab.js fails the build loudly rather than silently leaking Chinese copy.
"""
from __future__ import annotations

import re

# Exact raw JS string tokens from assets_src/color-lab.js (Chinese -> English).
# Keep in the same order as the source file for easy diffing.
JS_REPLACEMENTS: list[tuple[str, str]] = [
    ('"Protanopia（红色盲）"', '"Protanopia (red-blind)"'),
    ('"Deuteranopia（绿色盲）"', '"Deuteranopia (green-blind)"'),
    ('"Tritanopia（蓝色盲）"', '"Tritanopia (blue-blind)"'),
    ('"Achromatopsia（全色盲）"', '"Achromatopsia (monochrome)"'),
    ("' title=\"打开详情页\">'", "' title=\"Open figure record\">'"),
    ("'<span>入库 '", "'<span>Added '"),
    ('"请先输入图片 id"', '"Enter a figure id first"'),
    ('"图库里没有 id 为 "', '"No figure with id "'),
    ('" 的图片"', '" in the collection"'),
    ('"载入中："', '"Loading: "'),
    ('"载入失败："', '"Failed to load: "'),
    ('"（图片托管于 GitHub，需要具备访问能力）"', '" (images are hosted on GitHub and require access)"'),
    ('"未选择"', '"None"'),
    ('"已载入 图 "', '"Loaded figure "'),
    ('"（"', '" ("'),
    ('"，原图不可达，暂用缩略图"', '" — original image unavailable; using thumbnail"'),
    ('"）"', '")"'),
    ('"结束框选"', '"Finish selection"'),
    ('"开始框选"', '"Start selection"'),
    ('"关闭后恢复单击打开放大镜"', '"Turn off to return to click-to-open magnifier"'),
    ('"开启后拖拽框选统计区域；关闭时单击画布打开放大镜"', '"Turn on to drag a region for colour statistics; when off, click the canvas to open the magnifier"'),
    ('"未框选 · 当前统计整张图（"', '"No selection · counting the whole image ("'),
    ('"已框选 "', '"Selected "'),
    ('"px（占整图 "', '"px (of full image "'),
    ('"%）"', '"%)"'),
    ('"读取像素失败（图片源不允许跨域读取）"', '"Could not read pixels (image source does not allow cross-origin reads)"'),
    ("'<p class=\"cl-note\">该区域没有不透明像素</p>'", "'<p class=\"cl-note\">No opaque pixels in this region</p>'"),
    ("'<p class=\"cl-note\">黑名单屏蔽了该区域全部颜色，可移除部分或清空黑名单</p>'", "'<p class=\"cl-note\">The blacklist covers every colour in this region; remove some entries or clear the blacklist</p>'"),
    ("'\" title=\"色觉模拟后\"></span>'", "'\" title=\"After colour-vision simulation\"></span>'"),
    ("' title=\"点击设为要替换的目标色\">'", "' title=\"Click to set as the target colour to replace\">'"),
    ("'<span class=\"cl-copy\" title=\"复制色号\">复制</span>'", "'<span class=\"cl-copy\" title=\"Copy hex code\">Copy</span>'"),
    ("'<span class=\"cl-ban\" title=\"加入黑名单（含相近色，不计入统计）\">屏蔽</span></button>'", "'<span class=\"cl-ban\" title=\"Add to blacklist (including similar shades; excluded from counts)\">Block</span></button>'"),
    ('"已屏蔽 "', '"Blocked "'),
    ('"（含相近色），主色已重算"', '" (and similar shades); dominant colours recalculated"'),
    ("'\" title=\"移除\">×</a></span>'", "'\" title=\"Remove\">×</a></span>'"),
    ('"黑名单已清空，主色已重算"', '"Blacklist cleared; dominant colours recalculated"'),
    ('"已复制 "', '"Copied "'),
    ('"读取像素失败"', '"Could not read pixels"'),
    ('"容差 "', '"Tolerance "'),
    ('" 内没有命中「"', '" found no pixels for "'),
    ('"」的像素，可调大容差"', '" — try increasing the tolerance"'),
    ('"已替换 "', '"Replaced "'),
    ('" 个像素 → "', '" pixels → "'),
    ('"已撤销一步"', '"Undid one step"'),
    ('"已还原为原图"', '"Restored the original image"'),
    ('"已按 "', '"Applied "'),
    ('" 把模拟结果写回图像（强度 "', '" simulation to the image (strength "'),
    ('"%），下载 PNG 即为模拟图，可撤销"', '"%); the downloaded PNG is now simulated and this step can be undone"'),
    ('"导出失败"', '"Export failed"'),
    ('"-调色.png"', '"-palette.png"'),
    ('"色觉模拟："', '"Colour-vision simulation: "'),
    ('" · 强度 "', '" · strength "'),
    ('"% · 只改显示，像素未动"', '"% · display only, pixels unchanged"'),
    ('"色觉模拟已关闭"', '"Colour-vision simulation off"'),
]

# The web component links to a figure record; English records live at
# /en/figure/<id>/ instead of /<id>/. From /en/color-lab/ that is ../figure/<id>/.
_RAW_REPLACEMENTS: list[tuple[str, str]] = [
    ("'<a class=\"cl-mid mono\" href=\"../'", "'<a class=\"cl-mid mono\" href=\"../figure/'"),
    # gallery-data.js stores Chinese tag labels; the English page injects
    # window.COLORLAB_TAGS (from i18n/en.json) and maps them in the meta bar.
    (
        "(it.sc || []).forEach(function (t) { html += '<i class=\"cl-mtag sc\">' + escHtml(t) + '</i>'; });",
        "(it.sc || []).forEach(function (t) { html += '<i class=\"cl-mtag sc\">' + escHtml((window.COLORLAB_TAGS && window.COLORLAB_TAGS[t]) || t) + '</i>'; });",
    ),
    (
        "(it.st || []).forEach(function (t) { html += '<i class=\"cl-mtag\">' + escHtml(t) + '</i>'; });",
        "(it.st || []).forEach(function (t) { html += '<i class=\"cl-mtag\">' + escHtml((window.COLORLAB_TAGS && window.COLORLAB_TAGS[t]) || t) + '</i>'; });",
    ),
]

_CJK_RE = re.compile(r"[\u3400-\u9fff\u3000-\u303f\uff00-\uffef]")


def translate_colorlab_js(src: str) -> str:
    """Return the English build of color-lab.js; fail if source strings drifted."""
    out = src
    for old, new in JS_REPLACEMENTS:
        if old not in out:
            raise ValueError(f"colorlab_en: JS literal not found (update map): {old!r}")
        out = out.replace(old, new)
    for old, new in _RAW_REPLACEMENTS:
        if old not in out:
            raise ValueError(f"colorlab_en: JS snippet not found: {old!r}")
        out = out.replace(old, new)
    # Comments may still contain Chinese until build_site's minify_js strips
    # them; only string literals must be clean here.
    return out


def assert_no_visible_cjk(js: str) -> None:
    """Post-minify guard: no CJK characters should remain in the English JS."""
    m = _CJK_RE.search(js)
    if m:
        raise ValueError(f"colorlab_en: CJK left in English JS near {js[max(0, m.start()-40):m.start()+40]!r}")
