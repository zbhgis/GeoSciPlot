#!/usr/bin/env python3
"""GeoSciPlot ES/FR 数据层回归：禁止旧机翻/中文残留，校验 .gz 与源文件同步。"""
from pathlib import Path
from html.parser import HTMLParser
import gzip, re, sys

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BAD = ["Américass", "Occéano"]
CJK = re.compile(r"[\u4e00-\u9fff]")

class Visible(HTMLParser):
    def __init__(self):
        super().__init__(); self.buf = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"): self.skip += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip: self.skip -= 1
    def handle_data(self, data):
        if not self.skip: self.buf.append(data)

def main():
    errors = 0; checked = 0
    for loc in ("es", "fr"):
        d = SITE / loc
        if not d.exists():
            print(f"[WARN] missing {d}"); continue
        for f in d.rglob("*"):
            if not f.is_file(): continue
            if f.suffix == ".gz":
                src = f.with_suffix("")
                if src.exists() and gzip.decompress(f.read_bytes()) != src.read_bytes():
                    print(f"[GZ-MISMATCH] {f}"); errors += 1
                continue
            if f.suffix not in (".html", ".js", ".json", ".txt", ".xml"): continue
            checked += 1
            s = f.read_text(encoding="utf-8", errors="ignore")
            for b in BAD:
                if b in s:
                    print(f"[BAD] {f.relative_to(SITE)}: {b!r}"); errors += 1
            if f.suffix == ".html":
                p = Visible()
                try: p.feed(s)
                except Exception: pass
                visible = " ".join(p.buf)
                visible_no_switcher = visible.replace("中文", "")
                for m in CJK.finditer(visible_no_switcher):
                    print(f"[CJK] {f.relative_to(SITE)}: {visible_no_switcher[max(0,m.start()-25):m.start()+35]!r}"); errors += 1; break
    print(f"[geosciplot i18n audit] files={checked} errors={errors}")
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
