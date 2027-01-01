#!/usr/bin/env python3
"""GeoSciPlot ES/FR 数据层回归：禁止旧机翻/中文残留/法语 figurine 误译，校验 .gz 与源文件同步。"""
from pathlib import Path
from html.parser import HTMLParser
import gzip, re, sys

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BAD = ["Américass", "Occéano"]
BAD_FR = ["figures publiés dans des articles sur", "articles sur les sciences de la Terre",
          "galerie de référence organisée"]
FIGURINE = re.compile(r"\bfigurin", re.I)
CJK = re.compile(r"[\u4e00-\u9fff]")
TEXT_SUFFIXES = (".html", ".js", ".json", ".txt", ".xml")

class Visible(HTMLParser):
    def __init__(self):
        super().__init__(); self.buf = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"): self.skip += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip: self.skip -= 1
    def handle_data(self, data):
        if not self.skip: self.buf.append(data)

def locale_files(loc):
    d = SITE / loc
    if d.exists():
        for f in d.rglob("*"):
            if f.is_file() and f.suffix in TEXT_SUFFIXES:
                yield f
    assets = SITE / "assets"
    if assets.exists():
        for f in sorted(assets.glob(f"*.{loc}.*")):
            if f.is_file() and f.suffix in TEXT_SUFFIXES:
                yield f
    for name in (f"llms-{loc}.txt", f"llms-{loc}-full.txt"):
        p = SITE / name
        if p.exists():
            yield p

def main():
    errors = 0; checked = 0
    for loc in ("es", "fr"):
        d = SITE / loc
        if not d.exists():
            print(f"[WARN] missing {d}"); continue
        for f in locale_files(loc):
            checked += 1
            s = f.read_text(encoding="utf-8", errors="ignore")
            rel = f.relative_to(SITE)
            for b in BAD:
                if b in s:
                    print(f"[BAD] {rel}: {b!r}"); errors += 1
            if loc == "fr":
                for b in BAD_FR:
                    if b in s:
                        print(f"[BAD-FR] {rel}: {b!r}"); errors += 1
                m = FIGURINE.search(s)
                if m:
                    print(f"[FIGURINE] {rel}: {s[max(0, m.start()-20):m.start()+40]!r}"); errors += 1
            if f.suffix == ".html":
                p = Visible()
                try: p.feed(s)
                except Exception: pass
                visible = " ".join(p.buf)
                visible_no_switcher = visible.replace("中文", "")
                for m in CJK.finditer(visible_no_switcher):
                    print(f"[CJK] {rel}: {visible_no_switcher[max(0,m.start()-25):m.start()+35]!r}"); errors += 1; break
            gz = f.with_name(f.name + ".gz")
            if gz.exists() and gzip.decompress(gz.read_bytes()) != f.read_bytes():
                print(f"[GZ-MISMATCH] {gz.relative_to(SITE)}"); errors += 1
    print(f"[geosciplot i18n audit] files={checked} errors={errors}")
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
