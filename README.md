<p align="center">
  <img src="assets_src/logo.png" alt="GeoSciPlot" width="180">
</p>

<h1 align="center">GeoSciPlot</h1>

<p align="center">A searchable reference gallery of published earth-science figures — for studying figure structure, colour palettes and layout.</p>

<p align="center"><a href="https://geosciplot.zbhgis.com/en/">geosciplot.zbhgis.com</a> · <a href="https://geosciplot.zbhgis.com/">中文站</a> · <a href="usage.md">Maintenance guide (Chinese)</a> · <a href="README.zh-CN.md">中文说明</a></p>

## What is this

A searchable, filterable gallery of published earth-science and scientific figures:

- **Masonry grid** (1320px container: 4 columns on desktop, 3 at ≤1199px, 2 at ≤760px, 1 at ≤430px), 20 / 30 (default) / 50 items per page, lazy-loading only the current page.
- **Search and filters**: home search by ID / DOI / tag, scope and style filters (multi-select inside a group, combinable across groups), upload-date range, plus a standalone full-site search page with thumbnails and hit highlighting.
- **Figure detail page**: display-size WebP (≤1600px, fast loading) with a lightbox to the uncompressed original, DOI link, clickable tags and view counter.
- **Sorting**: newest / oldest / random; filter state is shareable through URL parameters.
- **Floating action rail**: full-site search, home, GitHub, theme toggle and back-to-top.
- **English pages (overseas rollout)**: `/en/` landing page, `/en/about/`, a full English interactive gallery at `/en/figures/` (search, scope/style filters, colour-closeness sort, pagination) and 464 English figure records at `/en/figure/<id>/`, backed by `sitemap-en.xml`, `llms-en.txt` and hreflang. Chinese URLs and UI are unchanged.

Images are not bundled into the site: they are distributed from GitHub with per-image fallback (jsDelivr → GitHub raw), with optional origin distribution (see `usage.md`). Placeholders use the real aspect ratio to avoid layout shift.

## Local preview

```bash
pip install -r requirements.txt          # Python 3.10+ and Pillow only
git clone https://github.com/zbhgis/GeoSciPlot.git
cd GeoSciPlot
python scripts/build_site.py --preview   # build the static site with local image copies
cd site && python -m http.server 7332    # open http://127.0.0.1:7332
```

## Contributing figures

Suggestions of published earth-science / scientific figures are welcome:

1. Open [Issues → New issue](https://github.com/zbhgis/GeoSciPlot/issues/new/choose) and choose the figure-submission template.
2. Drag images into the image field (multiple files allowed), add the DOI (required), suggested tags and a one-line note.
3. Confirm the copyright checkbox and submit.

The maintainer downloads the images, adds them to the gallery, and replies in the issue once published.

## Maintenance

Curation, editing and publishing use a local admin interface (drag-and-drop upload → DOI + tags → one-click static-site release). Release pipeline, troubleshooting, server deployment and setup notes are documented in **[usage.md](usage.md)** (Chinese).

## License

Code is MIT-licensed. Figure copyrights belong to their respective original authors. Only publicly published, redistributable figures are included; rights holders can request removal via an issue.
