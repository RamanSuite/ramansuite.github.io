// RamanSuite website: the menus, the theme, search, filters and copy buttons.
// Every page reads complete without it: links are links, FAQ answers are <details>.
(function () {
  "use strict";
  var doc = document, root = doc.documentElement;
  var script = doc.currentScript;      // this file: other files are found relative to it, in any language
  function each(sel, fn, scope) { Array.prototype.forEach.call((scope || doc).querySelectorAll(sel), fn); }

  // ---- dropdown menus: the chevron opens one; Escape or a click elsewhere closes it ----
  function closeAll(except) {
    each(".dd.open", function (li) {
      if (li === except) return;
      li.classList.remove("open");
      li.querySelector(".dd-btn").setAttribute("aria-expanded", "false");
    });
  }
  each(".dd-btn", function (btn) {
    var li = btn.closest(".dd");
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = !li.classList.contains("open");
      closeAll(li);
      li.classList.toggle("open", open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      if (open && e.detail === 0) { var a = li.querySelector(".dd-menu a"); if (a) a.focus(); }
    });
    li.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && li.classList.contains("open")) {
        closeAll(); btn.focus(); e.stopPropagation();
      }
      if ((e.key === "ArrowDown" || e.key === "ArrowUp") && li.classList.contains("open")) {
        var links = Array.prototype.slice.call(li.querySelectorAll(".dd-menu a"));
        var i = links.indexOf(doc.activeElement);
        i = e.key === "ArrowDown" ? (i + 1) % links.length : (i - 1 + links.length) % links.length;
        links[i].focus(); e.preventDefault();
      }
    });
  });
  doc.addEventListener("click", function (e) { if (!e.target.closest(".dd")) closeAll(); });

  // ---- the menu on narrow screens ----
  var head = doc.querySelector(".site-head"), mb = doc.querySelector(".menu-btn");
  function setMenu(open) {
    head.classList.toggle("open", open);
    mb.setAttribute("aria-expanded", open ? "true" : "false");
    doc.body.style.overflow = open ? "hidden" : "";
  }
  if (head && mb) {
    mb.addEventListener("click", function () { setMenu(!head.classList.contains("open")); });
    doc.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && head.classList.contains("open")) { setMenu(false); mb.focus(); }
    });
    matchMedia("(min-width: 1100px)").addEventListener("change", function (m) { if (m.matches) setMenu(false); });
  }

  // ---- theme: light (the default), dark, sepia; remembered in this browser only ----
  var THEMES = ["light", "dark", "sepia"];
  function current() { return root.getAttribute("data-theme") || "light"; }
  function setTheme(t) {
    if (t === "light") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", t);
    try { localStorage.setItem("rs-theme-v2", t); } catch (e) { /* private window: this visit only */ }
    each("[data-set-theme]", function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-set-theme") === t ? "true" : "false"); });
    var tb = doc.querySelector(".theme-btn");
    if (tb) tb.setAttribute("aria-label", "Theme: " + t + ". Change the theme");
  }
  var tb = doc.querySelector(".theme-btn");
  if (tb) tb.addEventListener("click", function () {
    setTheme(THEMES[(THEMES.indexOf(current()) + 1) % THEMES.length]);
  });
  each("[data-set-theme]", function (b) {
    b.addEventListener("click", function () { setTheme(b.getAttribute("data-set-theme")); });
  });
  setTheme(current());

  // ---- the documentation's search: the words anywhere in the pages, the results under the box ----
  // The index (docs/search.json, one entry per section of a page) is fetched on the first key.
  function fullText(input) {
    var label = input.closest("label") || input, index = null, loading = false;
    var box = doc.createElement("div");
    box.className = "find-results";
    box.hidden = true;
    label.insertAdjacentElement("afterend", box);
    function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
    function mark(s, words) {
      var out = esc(s);
      words.forEach(function (w) {
        if (w.length < 2) return;
        out = out.replace(new RegExp("(" + esc(w).replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi"), "<mark>$1</mark>");
      });
      return out;
    }
    function snippet(x, words) {
      var low = x.toLowerCase(), at = -1;
      words.forEach(function (w) { var i = low.indexOf(w); if (i >= 0 && (at < 0 || i < at)) at = i; });
      if (at < 0) return x.slice(0, 140) + (x.length > 140 ? "…" : "");
      var a = Math.max(0, at - 60), b = Math.min(x.length, at + 100);
      return (a > 0 ? "…" : "") + x.slice(a, b) + (b < x.length ? "…" : "");
    }
    function show() {
      var q = input.value.trim().toLowerCase();
      if (q.length < 2) { box.hidden = true; box.innerHTML = ""; return; }
      if (!index) { load(); return; }
      var words = q.split(/\s+/), hits = [];
      index.forEach(function (e) {
        var t = e.t.toLowerCase(), s = e.s.toLowerCase(), k = e.k || "", x = e.x.toLowerCase(), score = 0;
        for (var i = 0; i < words.length; i++) {
          var w = words[i], inT = t.indexOf(w) >= 0, inS = s.indexOf(w) >= 0, n = x.split(w).length - 1;
          if (!inT && !inS && !n) return;
          // the page's title, then a section heading, then the page's keywords, then how often
          score += (inT ? 12 : 0) + (inS ? 8 : 0) + (k.indexOf(w) >= 0 && n ? 7 : 0) + Math.min(n, 6);
        }
        hits.push({ e: e, score: score });
      });
      hits.sort(function (a, b) { return b.score - a.score; });
      var perPage = {}, shown = [];
      hits.forEach(function (h) {
        var p = h.e.u.split("#")[0];
        perPage[p] = (perPage[p] || 0) + 1;
        if (perPage[p] <= 2 && shown.length < 8) shown.push(h.e);
      });
      box.innerHTML = shown.length
        ? shown.map(function (e) {
            return '<a href="' + e.u + '"><b>' + mark(e.t, words) + "</b>" +
              (e.s ? '<span class="where">' + mark(e.s, words) + "</span>" : "") +
              '<span class="snip">' + mark(snippet(e.x, words), words) + "</span></a>";
          }).join("")
        : '<p class="find-none">No page mentions “' + esc(input.value.trim()) + '”.</p>';
      box.hidden = false;
    }
    function load() {
      if (loading) return;
      loading = true;
      fetch(input.getAttribute("data-index"))
        .then(function (r) { return r.json(); })
        .then(function (d) { index = d; show(); })
        .catch(function () { loading = false; });
    }
    input.addEventListener("input", show);
    input.addEventListener("focus", function () { if (!index) load(); });
    // Enter opens the first result; the arrow keys move through them; Escape clears
    input.addEventListener("keydown", function (e) {
      var links = box.querySelectorAll("a");
      if (e.key === "Enter" && links.length) { location.href = links[0].href; e.preventDefault(); }
      else if (e.key === "ArrowDown" && links.length) { links[0].focus(); e.preventDefault(); }
      else if (e.key === "Escape") { input.value = ""; input.dispatchEvent(new Event("input")); }
    });
    box.addEventListener("keydown", function (e) {
      var links = Array.prototype.slice.call(box.querySelectorAll("a")), i = links.indexOf(doc.activeElement);
      if (e.key === "ArrowDown" && i < links.length - 1) { links[i + 1].focus(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { (i > 0 ? links[i - 1] : input).focus(); e.preventDefault(); }
    });
  }

  // ---- search: find a page (or a question) by its words ----
  each("[data-find]", function (input) {
    var scope = input.closest(".doc-side") || input.closest("main") || doc;
    function run() {
      var q = input.value.trim().toLowerCase(), shown = 0;
      var words = q ? q.split(/\s+/) : [];
      each("[data-k]", function (el) {
        var k = el.getAttribute("data-k");
        var hit = words.every(function (w) { return k.indexOf(w) >= 0; });
        el.hidden = !hit;
        if (hit) shown++;
      }, scope);
      // a group with nothing left goes too
      each(".hgroup, .doc-nav ul, .faq-group", function (g) {
        var any = g.querySelector("[data-k]:not([hidden])");
        g.hidden = !any;
        var h = g.previousElementSibling;
        if (g.tagName === "UL" && h && h.tagName === "H2") h.hidden = !any;
      }, scope);
      each(".none", function (n) { n.hidden = shown > 0; }, scope);
      if (q) each("details[data-k]:not([hidden])", function (d) { if (shown <= 3) d.open = true; }, scope);
    }
    input.addEventListener("input", run);
    if (input.hasAttribute("data-index")) fullText(input);
    var m = /[?&]q=([^&]+)/.exec(location.search);
    if (m && input.hasAttribute("data-autofocus")) { input.value = decodeURIComponent(m[1].replace(/\+/g, " ")); input.dispatchEvent(new Event("input")); }
    if (location.hash === "#find" && input.hasAttribute("data-autofocus")) input.focus();
  });
  // Ctrl+K (or /): the page's search, or the documentation's
  doc.addEventListener("keydown", function (e) {
    var typing = /INPUT|TEXTAREA|SELECT/.test((doc.activeElement || {}).tagName || "");
    if ((e.key === "k" && (e.ctrlKey || e.metaKey)) || (e.key === "/" && !typing)) {
      var box = doc.querySelector("main [data-find]");
      if (box) { box.focus(); box.select(); }
      else { var a = doc.querySelector('.head-act a[href*="docs/"]'); if (a) location.href = a.href; }
      e.preventDefault();
    }
  });

  // ---- the documentation's contents: folded on phones, always open on wider screens ----
  each(".doc-side", function (d) {
    if (matchMedia("(max-width: 767px)").matches && !d.querySelector("[data-find]:focus")) d.open = false;
    d.querySelector("summary").addEventListener("click", function (e) {
      if (!matchMedia("(max-width: 767px)").matches) e.preventDefault();
    });
  });

  // ---- filters (tutorials by level, examples by kind) ----
  each(".chips", function (group) {
    var list = doc.querySelector("[data-filtered]");
    if (!list) return;
    group.addEventListener("click", function (e) {
      var b = e.target.closest(".chip");
      if (!b) return;
      var f = b.getAttribute("data-filter"), shown = 0;
      each(".chip", function (c) { c.setAttribute("aria-pressed", c === b ? "true" : "false"); }, group);
      each("[data-level]", function (c) {
        var hit = f === "all" || c.getAttribute("data-level") === f;
        c.hidden = !hit;
        if (hit) shown++;
      }, list);
      var none = list.parentNode.querySelector(".none");
      if (none) none.hidden = shown > 0;
    });
  });

  // ---- the home page's stack of windows: continuous motion, eased frame by frame ----
  // The window nearest the pointer is drawn out toward you, the others step back, the stack tilts
  // after the pointer, and scrolling past the hero lets the windows drift apart and fade. Every
  // value moves toward its target a little each frame, so nothing jumps. Off for reduced motion.
  (function () {
    var stage = doc.querySelector(".art-stage");
    if (!stage || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var art = stage.parentNode, hero = stage.closest("section") || art;
    var wins = Array.prototype.slice.call(stage.querySelectorAll(".awin"));
    var n = wins.length, lift = [], dim = [], goal = [], focus = -1;
    var mx = 0, my = 0, gmx = 0, gmy = 0, s = 0, gs = 0, running = false;
    for (var i = 0; i < n; i++) { lift[i] = 0; dim[i] = 0; goal[i] = 0; }

    function centres() {      // where each window rests, as fractions of the stack (transforms ignored)
      var W = stage.offsetWidth || 1, H = stage.offsetHeight || 1;
      return wins.map(function (w) {
        return [(w.offsetLeft + w.offsetWidth / 2) / W, (w.offsetTop + w.offsetHeight / 2) / H];
      });
    }
    function aim(u, v) {      // near windows weigh more; the nearest wins smoothly, never by a switch
      var c = centres(), wt = [], sum = 0, top = 0;
      for (var k = 0; k < n; k++) {
        var dx = u - c[k][0], dy = (v - c[k][1]) * 0.8;
        var w = Math.exp(-(dx * dx + dy * dy) / 0.045);
        wt[k] = Math.pow(w, 4); sum += wt[k]; top = Math.max(top, w);
      }
      for (k = 0; k < n; k++) goal[k] = (wt[k] / (sum + 1e-4)) * Math.min(1, top * 1.4);
    }
    function frame() {
      var moving = false, near = 0;
      mx += (gmx - mx) * 0.08; my += (gmy - my) * 0.08; s += (gs - s) * 0.15;
      for (var k = 0; k < n; k++) {
        var g = focus >= 0 ? (k === focus ? 1 : 0) : goal[k];
        lift[k] += (g - lift[k]) * 0.1;
        near = Math.max(near, lift[k]);
        if (Math.abs(g - lift[k]) > 0.002) moving = true;
      }
      for (k = 0; k < n; k++) {
        dim[k] = Math.max(0, near - lift[k]);
        wins[k].style.setProperty("--lift", lift[k].toFixed(4));
        wins[k].style.setProperty("--dim", dim[k].toFixed(4));
      }
      stage.style.setProperty("--mx", mx.toFixed(4));
      stage.style.setProperty("--my", my.toFixed(4));
      stage.style.setProperty("--s", s.toFixed(4));
      if (moving || Math.abs(gmx - mx) > 0.002 || Math.abs(gmy - my) > 0.002 || Math.abs(gs - s) > 0.002) {
        requestAnimationFrame(frame);
      } else running = false;
    }
    function go() { if (!running) { running = true; requestAnimationFrame(frame); } }

    art.addEventListener("pointermove", function (e) {
      var r = stage.getBoundingClientRect();
      var u = (e.clientX - r.left) / r.width, v = (e.clientY - r.top) / r.height;
      gmx = Math.max(-1, Math.min(1, (u - 0.5) * 2)); gmy = Math.max(-1, Math.min(1, (v - 0.5) * 2));
      aim(u, v); go();
    });
    art.addEventListener("pointerleave", function () {
      gmx = gmy = 0; for (var k = 0; k < n; k++) goal[k] = 0; go();
    });
    wins.forEach(function (w, k) {   // the keyboard draws out the window it is on
      w.addEventListener("focus", function () { focus = k; go(); });
      w.addEventListener("blur", function () { focus = -1; go(); });
    });
    function onScroll() {
      var h = hero.offsetHeight || 600;
      gs = Math.max(0, Math.min(1, window.scrollY / (h * 0.8))); go();
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  })();

  // ---- copy buttons: the text of the element they name, and a word to say it worked ----
  each("[data-copy]", function (b) {
    b.hidden = !navigator.clipboard;
    b.addEventListener("click", function () {
      var src = doc.getElementById(b.getAttribute("data-copy"));
      if (!src) return;
      navigator.clipboard.writeText(src.innerText.trim()).then(function () {
        var say = b.parentNode.querySelector(".copied");
        if (say) { say.hidden = false; say.textContent = b.getAttribute("data-done") || "Copied"; }
        setTimeout(function () { if (say) say.hidden = true; }, 2200);
      });
    });
  });

  // ---- download counts: downloads.json, kept up to date by .github/workflows/downloads.yml ----
  // An element with data-downloads="total", "python" or "matlab" shows that count, in the page's
  // language (in its .dl-n, if it has one, beside an icon); it stays hidden until there is
  // something to show.
  var counters = doc.querySelectorAll("[data-downloads]");
  if (counters.length && window.fetch && script) {
    var lang = (root.getAttribute("lang") || "en").slice(0, 2);
    var words = {
      en: function (n, s) { return s + (n === 1 ? " download" : " downloads"); },
      de: function (n, s) { return s + (n === 1 ? " Download" : " Downloads"); },
      fr: function (n, s) { return s + (n === 1 ? " téléchargement" : " téléchargements"); },
      es: function (n, s) { return s + (n === 1 ? " descarga" : " descargas"); },
      hi: function (n, s) { return s + " डाउनलोड"; },
      zh: function (n, s) { return s + " 次下载"; },
      ja: function (n, s) { return s + " 回ダウンロード"; }
    };
    var say = words[lang] || words.en, fmt;
    try { fmt = new Intl.NumberFormat(root.getAttribute("lang") || "en"); } catch (e) { fmt = null; }
    fetch(new URL("downloads.json", script.src), { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) return;
        Array.prototype.forEach.call(counters, function (el) {
          var key = el.getAttribute("data-downloads");
          var n = key === "total" ? d.total : (d.repos && d.repos[key] ? d.repos[key].total : 0);
          if (!(n > 0)) return;
          (el.querySelector(".dl-n") || el).textContent = say(n, fmt ? fmt.format(n) : String(n));
          el.hidden = false;
        });
      })
      .catch(function () {});
  }
})();
