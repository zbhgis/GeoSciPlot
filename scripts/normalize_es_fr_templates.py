#!/usr/bin/env python3
"""GeoSciPlot ES/FR 本地化文案回归修复（可重复执行，幂等）。"""
from __future__ import annotations

import gzip
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
TEXT_SUFFIXES = {".html", ".js", ".json", ".txt", ".xml"}

ES_REPL = [
    (
        "> Galería de referencia curada de figuras publicadas en artículos de ciencias de la Tierra, para\n"
        "> Diseño de figuras, disposición e inspiración de colores. Cada registro se vincula a su DOI de origen.\n"
        "> y lleva etiquetas de alcance geográfico, etiquetas de estilo visual y una paleta de colores dominantes extraída.",
        "> Galería curada de figuras publicadas en artículos de ciencias de la Tierra para inspirar el diseño, la composición y la paleta de colores. Cada registro enlaza con su DOI de origen\n"
        "> y reúne etiquetas de alcance geográfico, etiquetas de estilo visual y una paleta de colores dominantes extraída.",
    ),
]

FR_REPL = [
    (
        "> Galerie de référence organisée de figures publiés dans des articles sur les sciences de la Terre, pour\n"
        "> conception de figurines, mise en page et inspiration de couleurs. Chaque enregistrement est lié à son DOI source\n"
        "> et contient des balises de portée géographique, des balises de style visuel et une palette de couleurs dominantes extraite.",
        "> Galerie de référence de figures publiées dans des articles de sciences de la Terre, pensée pour la conception de figures, leur mise en page et l’inspiration colorimétrique.\n"
        "> Chaque enregistrement renvoie à son DOI source et comporte des étiquettes de portée géographique, des étiquettes de style visuel et une palette de couleurs dominantes extraite.",
    ),
    (
        "articles sur les sciences de la Terre",
        "articles de sciences de la Terre",
    ),
    (
        "galerie de référence organisée de figures",
        "galerie de référence de figures",
    ),
    (
        "Une galerie de référence organisée de figures",
        "Une galerie de référence de figures",
    ),
]

# In scientific French, "figure" (not "figurine", a statuette) is the correct term.
FIGURINE_RE = re.compile(r"\bfigurine(s?)\b", re.I)


def _fix_figurine(m: re.Match) -> str:
    word = m.group(0)
    plural = word.lower().endswith("s")
    if word[:1].isupper():
        return "Figures" if plural else "Figure"
    return "figures" if plural else "figure"


def sync_gz(path: Path) -> None:
    gz = path.with_name(path.name + ".gz")
    if gz.exists():
        gz.write_bytes(gzip.compress(path.read_bytes(), compresslevel=9, mtime=0))


def locale_files(loc: str):
    """Yield localized HTML/data files, localized assets, and root llms/sitemap files."""
    for f in sorted(SITE.rglob("*")):
        if not f.is_file() or f.suffix not in TEXT_SUFFIXES:
            continue
        rel = f.relative_to(SITE)
        if rel.parts[0] == loc:
            yield f
        elif rel.parts[0] == "assets" and f".{loc}." in f.name:
            yield f
        elif len(rel.parts) == 1 and (
            f.name.startswith(f"llms-{loc}") or f.name == f"sitemap-{loc}.xml"
        ):
            yield f


def main() -> int:
    changed = 0
    for loc, repl in (("es", ES_REPL), ("fr", FR_REPL)):
        for f in locale_files(loc):
            try:
                s = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            orig = s
            for a, b in repl:
                s = s.replace(a, b)
            if loc == "fr":
                s = FIGURINE_RE.sub(_fix_figurine, s)
            if s != orig:
                f.write_text(s, encoding="utf-8")
                sync_gz(f)
                changed += 1
    print(f"[geosciplot i18n normalize] files changed={changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
