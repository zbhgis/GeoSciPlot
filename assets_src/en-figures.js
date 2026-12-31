/* English GeoSciPlot gallery: search / scope / style / colour sort / pagination.
   Reads window.GALLERY_DATA and English labels/config from window.GSP_EN. */
(function () {
  "use strict";
  var data = Array.isArray(window.GALLERY_DATA) ? window.GALLERY_DATA : [];
  var EN = window.GSP_EN || {};
  var L = EN.library || {};
  var TAGS = EN.tags || {};
  var IMG_BASE = EN.imgBase || "";
  var PAGE_SIZE = 24;
  var grid = document.getElementById("enFigGrid");
  var countEl = document.getElementById("enFigCount");
  var pagerEl = document.getElementById("enFigPager");
  var searchEl = document.getElementById("enFigSearch");
  var scopeEl = document.getElementById("enFigScope");
  var styleEl = document.getElementById("enFigStyle");
  var sortEl = document.getElementById("enFigSort");
  var colorEl = document.getElementById("enFigColor");
  var resetEl = document.getElementById("enFigReset");
  if (!grid || !data.length) return;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function enTag(t) { return String(TAGS[t] || "").trim() || "Other"; }
  function slug(label) {
    return String(label).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "other";
  }
  function param(name) {
    try { return new URLSearchParams(location.search).get(name) || ""; } catch (e) { return ""; }
  }
  var SEED_KEY = "gsp-en-rand-seed";
  var randSeed = "";
  function makeSeed() { return Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8); }
  try {
    randSeed = sessionStorage.getItem(SEED_KEY) || "";
    if (!randSeed) { randSeed = makeSeed(); sessionStorage.setItem(SEED_KEY, randSeed); }
  } catch (e) { randSeed = makeSeed(); }
  function refreshSeed() {
    randSeed = makeSeed();
    try { sessionStorage.setItem(SEED_KEY, randSeed); } catch (e) {}
  }
  function hash32(s) {
    var h = 2166136261;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function cmpRandom(a, b) {
    var d = hash32(String(a.id) + randSeed) - hash32(String(b.id) + randSeed);
    return d || String(a.id).localeCompare(String(b.id));
  }
  function doiHref(d) {
    d = String(d || "").trim();
    if (!d) return "";
    if (/^https?:\/\//i.test(d)) return d;
    return "https://doi.org/" + d.replace(/^(?:doi:\s*)/i, "");
  }
  function uniq(list) {
    var seen = {}, out = [];
    list.forEach(function (v) { var k = String(v || "").trim(); if (k && !seen[k]) { seen[k] = 1; out.push(k); } });
    return out;
  }
  function fillSelect(el, values, counts, initialSlug, allLabel) {
    if (!el) return;
    el.innerHTML = "";
    var o0 = document.createElement("option");
    o0.value = ""; o0.textContent = allLabel || "All";
    el.appendChild(o0);
    values.forEach(function (v) {
      var o = document.createElement("option");
      o.value = slug(enTag(v));
      o.textContent = enTag(v) + (counts && counts[v] ? " (" + counts[v] + ")" : "");
      el.appendChild(o);
    });
    el.value = values.some(function (v) { return slug(enTag(v)) === initialSlug; }) ? initialSlug : "";
  }
  function zhForSlug(values, sl) {
    for (var i = 0; i < values.length; i++) if (slug(enTag(values[i])) === sl) return values[i];
    return "";
  }

  var allScopes = uniq(data.flatMap(function (p) { return p.sc || []; }));
  var allStyles = uniq(data.flatMap(function (p) { return p.st || []; }));
  var scopeCounts = {}, styleCounts = {};
  data.forEach(function (p) {
    (p.sc || []).forEach(function (t) { scopeCounts[t] = (scopeCounts[t] || 0) + 1; });
    (p.st || []).forEach(function (t) { styleCounts[t] = (styleCounts[t] || 0) + 1; });
  });
  var scopes = allScopes.slice().sort(function (a, b) { return (scopeCounts[b] - scopeCounts[a]) || enTag(a).localeCompare(enTag(b)); });
  var styles = allStyles.slice().sort(function (a, b) { return (styleCounts[b] - styleCounts[a]) || enTag(a).localeCompare(enTag(b)); });

  var initScope = param("scope"), initStyle = param("style");
  fillSelect(scopeEl, scopes, scopeCounts, initScope, L.all || "All");
  fillSelect(styleEl, styles, styleCounts, initStyle, L.all || "All");

  var requestedSort = param("sort") || "newest";
  var sortValid = false;
  if (sortEl) {
    Array.prototype.forEach.call(sortEl.options, function (o) { if (o.value === requestedSort) sortValid = true; });
    sortEl.value = sortValid ? requestedSort : "newest";
  }
  var state = {
    q: param("q"),
    scope: zhForSlug(scopes, initScope),
    style: zhForSlug(styles, initStyle),
    sort: sortValid ? requestedSort : "newest",
    color: (param("color") || "").replace(/^#/, "").toUpperCase(),
    page: Math.max(1, parseInt(param("page") || "1", 10) || 1)
  };
  if (searchEl) searchEl.value = state.q;
  if (colorEl && /^[0-9A-F]{6}$/.test(state.color)) colorEl.value = "#" + state.color;

  function syncUrl() {
    try {
      var p = new URLSearchParams();
      if (state.q) p.set("q", state.q);
      if (state.scope) p.set("scope", slug(enTag(state.scope)));
      if (state.style) p.set("style", slug(enTag(state.style)));
      if (state.sort && state.sort !== "newest") p.set("sort", state.sort);
      if (state.color && state.sort === "color") p.set("color", state.color);
      if (state.page > 1) p.set("page", String(state.page));
      var qs = p.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
    } catch (e) {}
  }
  function parseHex(h) {
    var m = /^#?([0-9a-f]{6})$/i.exec(String(h || "").trim());
    return m ? [parseInt(m[1].slice(0, 2), 16), parseInt(m[1].slice(2, 4), 16), parseInt(m[1].slice(4, 6), 16)] : null;
  }
  function colorDist(item, rgb) {
    var cs = item.cs || [], best = 1e9;
    for (var i = 0; i < cs.length; i++) {
      var h = parseHex(cs[i] && cs[i][0]);
      if (!h) continue;
      var d = Math.pow(h[0] - rgb[0], 2) * 0.3 + Math.pow(h[1] - rgb[1], 2) * 0.59 + Math.pow(h[2] - rgb[2], 2) * 0.11;
      if (d < best) best = d;
    }
    return best;
  }
  function haystack(p) {
    var tags = (p.sc || []).concat(p.st || []).map(function (t) { return enTag(t) + " " + t; });
    var cols = (p.cs || []).slice(0, 12).map(function (c) { return c[0]; });
    return [p.id, p.ad, p.doi || "", enTag((p.sc || [])[0] || ""), (p.sc || []).map(enTag).join(" "),
            (p.st || []).map(enTag).join(" "), tags.join(" "), cols.join(" ")].join(" ").toLowerCase();
  }

  function filtered() {
    var q = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    var out = data.filter(function (p) {
      if (state.scope && (p.sc || []).indexOf(state.scope) < 0) return false;
      if (state.style && (p.st || []).indexOf(state.style) < 0) return false;
      if (!q.length) return true;
      var h = haystack(p);
      return q.every(function (w) { return h.indexOf(w) >= 0; });
    });
    var cmpDate = function (a, b) { return String((a.ad || "") + " " + a.id).localeCompare(String((b.ad || "") + " " + b.id)); };
    if (state.sort === "oldest") out.sort(cmpDate);
    else if (state.sort === "largest") out.sort(function (a, b) { return ((b.w || 0) * (b.h || 0)) - ((a.w || 0) * (a.h || 0)); });
    else if (state.sort === "smallest") out.sort(function (a, b) { return ((a.w || 0) * (a.h || 0)) - ((b.w || 0) * (b.h || 0)); });
    else if (state.sort === "random") out.sort(cmpRandom);
    else if (state.sort === "color") {
      var rgb = parseHex(state.color);
      if (rgb) out.sort(function (a, b) { return colorDist(a, rgb) - colorDist(b, rgb) || cmpDate(b, a); });
      else out.sort(function (a, b) { return cmpDate(b, a); });
    } else out.sort(function (a, b) { return cmpDate(b, a); });
    return out;
  }

  function tagsHtml(p) {
    var sc = (p.sc || []).map(function (t) { return '<i class="sc">' + esc(enTag(t)) + "</i>"; }).join("");
    var st = (p.st || []).map(function (t) { return "<i>" + esc(enTag(t)) + "</i>"; }).join("");
    return sc + st;
  }
  function tagsText(p) { return (p.sc || []).map(enTag).concat((p.st || []).map(enTag)).join(" · "); }
  function swatches(p) {
    var cs = (p.cs || []).slice(0, 5);
    if (!cs.length) return "";
    return '<span class="en-fig-sw" aria-hidden="true">' + cs.map(function (c) {
      return '<i style="background:#' + esc(String(c[0]).replace(/^#/, "")) + '"></i>';
    }).join("") + "</span>";
  }
  function cardHtml(p) {
    var rel = String(p.rel || "");
    var src = rel ? IMG_BASE + "/" + rel : "";
    var w = parseInt(p.w || 0, 10), h = parseInt(p.h || 0, 10);
    var dims = (w && h) ? ' width="' + w + '" height="' + h + '"' : "";
    var alt = tagsText(p) || ("Geoscience figure " + p.id);
    var doi = String(p.doi || "").trim();
    var doiLink = doi ? '<a href="' + esc(doiHref(doi)) + '" target="_blank" rel="noopener">DOI ↗</a>' : "";
    var meta = String(p.ad || "") + (w && h ? " · " + w + "×" + h : "");
    return '<article class="en-fig"><a class="card" href="/en/figure/' + esc(p.id) + '/" data-id="' + esc(p.id) + '" title="' + esc(tagsText(p)) + '">' +
      (src ? '<span class="c-covbox"><img src="' + esc(src) + '" data-rel="' + esc(rel) + '" data-try="1"' + dims + ' alt="' + esc(alt) + '" loading="lazy"></span>' : "") +
      '<span class="cap"><span class="tags">' + tagsHtml(p) + "</span></span></a>" +
      '<div class="en-fig-meta"><span>' + swatches(p) + esc(meta) + "</span>" + doiLink + "</div></article>";
  }

  function render() {
    var list = filtered();
    var total = list.length;
    var pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (state.page > pages) state.page = pages;
    var start = (state.page - 1) * PAGE_SIZE;
    var slice = list.slice(start, start + PAGE_SIZE);
    grid.innerHTML = slice.length ? slice.map(cardHtml).join("") : '<p class="en-lib-empty">' + esc(L.empty || "No figures match the current filters.") + "</p>";
    if (countEl) {
      var word = L.figures || "figures";
      countEl.textContent = total ? (start + 1) + "–" + (start + slice.length) + " of " + total + " " + word : "0 " + word;
    }
    if (pagerEl) {
      var buttons = [];
      buttons.push('<button type="button" class="en-page-btn" data-page="' + (state.page - 1) + '"' + (state.page <= 1 ? " disabled" : "") + ">" + esc(L.previous || "Previous") + "</button>");
      var from = Math.max(1, state.page - 2), to = Math.min(pages, state.page + 2);
      if (from > 1) buttons.push('<button type="button" class="en-page-btn" data-page="1">1</button>' + (from > 2 ? '<span class="en-page-gap">…</span>' : ""));
      for (var i = from; i <= to; i++) buttons.push('<button type="button" class="en-page-btn" data-page="' + i + '"' + (i === state.page ? ' aria-current="page"' : "") + ">" + i + "</button>");
      if (to < pages) buttons.push((to < pages - 1 ? '<span class="en-page-gap">…</span>' : "") + '<button type="button" class="en-page-btn" data-page="' + pages + '">' + pages + "</button>");
      buttons.push('<button type="button" class="en-page-btn" data-page="' + (state.page + 1) + '"' + (state.page >= pages ? " disabled" : "") + ">" + esc(L.next || "Next") + "</button>");
      pagerEl.innerHTML = pages > 1 ? buttons.join("") : "";
    }
    syncUrl();
  }

  function updateFilters() {
    var prevSort = state.sort;
    state.scope = zhForSlug(scopes, scopeEl ? scopeEl.value : "");
    state.style = zhForSlug(styles, styleEl ? styleEl.value : "");
    state.sort = sortEl ? sortEl.value : "newest";
    if (state.sort === "random" && prevSort !== "random") refreshSeed();
    state.color = colorEl ? String(colorEl.value || "").replace(/^#/, "").toUpperCase() : "";
    state.page = 1;
    render();
  }
  var searchTimer, colorTimer;
  if (searchEl) searchEl.addEventListener("input", function () {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(function () { state.q = searchEl.value; state.page = 1; render(); }, 120);
  });
  [scopeEl, styleEl, sortEl, colorEl].forEach(function (el) { if (el) el.addEventListener("change", updateFilters); });
  if (colorEl) colorEl.addEventListener("input", function () { clearTimeout(colorTimer); colorTimer = setTimeout(updateFilters, 180); });
  if (resetEl) resetEl.addEventListener("click", function () {
    state = { q: "", scope: "", style: "", sort: "newest", color: "", page: 1 };
    if (searchEl) searchEl.value = "";
    if (scopeEl) scopeEl.value = "";
    if (styleEl) styleEl.value = "";
    if (sortEl) sortEl.value = "newest";
    if (colorEl) colorEl.value = "#D01C8B";
    render();
  });
  if (pagerEl) pagerEl.addEventListener("click", function (e) {
    var b = e.target.closest("button[data-page]");
    if (!b || b.disabled) return;
    state.page = Math.max(1, parseInt(b.getAttribute("data-page"), 10) || 1);
    render();
    var top = grid.getBoundingClientRect().top + window.scrollY - 90;
    if (window.scrollY > top) window.scrollTo({ top: top, behavior: "smooth" });
  });
  render();
})();
