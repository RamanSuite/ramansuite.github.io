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

  // ---- floating buttons (share, news) stay clear of the footer: when it scrolls into view they
  // rise with it. "after" runs on each move, to fit an open menu into the room left above.
  function keepAboveFooter(dock, after) {
    var foot = doc.querySelector(".site-foot"), base = 0, ticking = false;
    function measure() { dock.style.bottom = ""; base = parseFloat(getComputedStyle(dock).bottom) || 0; }
    function lift() {
      ticking = false;
      var over = foot ? innerHeight - foot.getBoundingClientRect().top : 0;
      dock.style.bottom = over > 0 ? (base + over) + "px" : "";
      if (after) after();
    }
    addEventListener("scroll", function () { if (!ticking) { ticking = true; requestAnimationFrame(lift); } }, { passive: true });
    addEventListener("resize", function () { measure(); lift(); });
    measure(); lift();
  }

  // ---- share: the floating share button (bottom right, under the bell) opens a menu of plain links (no scripts from those
  // sites, nothing tracked). "More" opens the device's own share sheet, which also offers
  // Instagram, Telegram and the rest. The address shared is the public one, also when the page
  // is opened locally.
  var shareBox = doc.querySelector("[data-share]");
  if (shareBox) {
    var slang = (root.getAttribute("lang") || "en").slice(0, 2);
    var sw = {
      en: ["Share", "Copy link", "Link copied", "More", "Email"],
      de: ["Teilen", "Link kopieren", "Link kopiert", "Mehr", "E-Mail"],
      fr: ["Partager", "Copier le lien", "Lien copié", "Plus", "E-mail"],
      es: ["Compartir", "Copiar enlace", "Enlace copiado", "Más", "Correo"],
      hi: ["साझा करें", "लिंक कॉपी करें", "लिंक कॉपी हो गया", "और", "ईमेल"],
      zh: ["分享", "复制链接", "链接已复制", "更多", "电子邮件"],
      ja: ["共有", "リンクをコピー", "リンクをコピーしました", "その他", "メール"]
    }[slang] || ["Share", "Copy link", "Link copied", "More", "Email"];
    var here = /(^|\.)github\.io$/.test(location.hostname) ? location.origin : "https://ramansuite.github.io";
    var surl = here + location.pathname.replace(/index\.html$/, "");
    var stitle = doc.title, enc = encodeURIComponent;
    var BRAND = {"linkedin": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z", "x": "M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z", "reddit": "M12 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0zm5.01 4.744c.688 0 1.25.561 1.25 1.249a1.25 1.25 0 0 1-2.498.056l-2.597-.547-.8 3.747c1.824.07 3.48.632 4.674 1.488.308-.309.73-.491 1.207-.491.968 0 1.754.786 1.754 1.754 0 .716-.435 1.333-1.01 1.614a3.111 3.111 0 0 1 .042.52c0 2.694-3.13 4.87-7.004 4.87-3.874 0-7.004-2.176-7.004-4.87 0-.183.015-.366.043-.534A1.748 1.748 0 0 1 4.028 12c0-.968.786-1.754 1.754-1.754.463 0 .898.196 1.207.49 1.207-.883 2.878-1.43 4.744-1.487l.885-4.182a.342.342 0 0 1 .14-.197.35.35 0 0 1 .238-.042l2.906.617a1.214 1.214 0 0 1 1.108-.701zM9.25 12C8.561 12 8 12.562 8 13.25c0 .687.561 1.248 1.25 1.248.687 0 1.248-.561 1.248-1.249 0-.688-.561-1.249-1.249-1.249zm5.5 0c-.687 0-1.248.561-1.248 1.25 0 .687.561 1.248 1.249 1.248.688 0 1.249-.561 1.249-1.249 0-.687-.562-1.249-1.25-1.249zm-5.466 3.99a.327.327 0 0 0-.231.094.33.33 0 0 0 0 .463c.842.842 2.484.913 2.961.913.477 0 2.105-.056 2.961-.913a.361.361 0 0 0 .029-.463.33.33 0 0 0-.464 0c-.547.533-1.684.73-2.512.73-.828 0-1.979-.196-2.512-.73a.326.326 0 0 0-.232-.095z", "whatsapp": "M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"};
    var LINE = {
      mail: '<rect x="4" y="6.5" width="20" height="15" rx="2"/><path d="m4.5 7.5 9.5 7.5 9.5-7.5"/>',
      copy: '<rect x="10" y="10" width="13" height="13" rx="2"/><path d="M6 18V7a2 2 0 0 1 2-2h10"/>',
      check: '<path d="m5 14.5 6 6L23 8"/>',
      share: '<circle cx="20" cy="7" r="3"/><circle cx="8" cy="14" r="3"/><circle cx="20" cy="21" r="3"/><path d="m10.7 12.6 6.6-4.2M10.7 15.4l6.6 4.2"/>',
      more: '<circle cx="7" cy="14" r="1.3"/><circle cx="14" cy="14" r="1.3"/><circle cx="21" cy="14" r="1.3"/>'
    };
    var svg = function (name, size) {
      return BRAND[name]
        ? '<svg width="' + (size - 2) + '" height="' + (size - 2) + '" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="' + BRAND[name] + '"/></svg>'
        : '<svg width="' + size + '" height="' + size + '" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + LINE[name] + "</svg>";
    };
    var toggle = doc.createElement("button");
    toggle.type = "button"; toggle.className = "share-toggle"; toggle.innerHTML = svg("share", 22);
    toggle.setAttribute("aria-label", sw[0]); toggle.title = sw[0];
    toggle.setAttribute("aria-expanded", "false"); toggle.setAttribute("aria-controls", "share-menu");
    var menu = doc.createElement("div"); menu.className = "share-menu"; menu.id = "share-menu"; menu.hidden = true;
    var shareHead = doc.createElement("p"); shareHead.className = "share-head"; shareHead.textContent = sw[0]; menu.appendChild(shareHead);
    var item = function (tag, name, label, href) {
      var el = doc.createElement(tag); el.className = "share-item share-" + name;
      el.innerHTML = svg(name, 20) + "<span></span>"; el.lastChild.textContent = label;
      if (tag === "a") { el.href = href; if (!/^mailto:/.test(href)) { el.target = "_blank"; el.rel = "noopener noreferrer"; } }
      else el.type = "button";
      menu.appendChild(el); return el;
    };
    item("a", "linkedin", "LinkedIn", "https://www.linkedin.com/sharing/share-offsite/?url=" + enc(surl));
    item("a", "x", "X", "https://x.com/intent/tweet?text=" + enc(stitle) + "&url=" + enc(surl));
    item("a", "reddit", "Reddit", "https://www.reddit.com/submit?url=" + enc(surl) + "&title=" + enc(stitle));
    item("a", "whatsapp", "WhatsApp", "https://wa.me/?text=" + enc(stitle + " " + surl));
    item("a", "mail", sw[4], "mailto:?subject=" + enc(stitle) + "&body=" + enc(surl));
    var cp = item("button", "copy", sw[1]);
    cp.setAttribute("aria-live", "polite");
    cp.addEventListener("click", function () {
      var done = function () {
        cp.innerHTML = svg("check", 20) + "<span></span>"; cp.lastChild.textContent = sw[2];
        setTimeout(function () { cp.innerHTML = svg("copy", 20) + "<span></span>"; cp.lastChild.textContent = sw[1]; }, 1800);
      };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(surl).then(done, function () {});
      else {
        var ta = doc.createElement("textarea"); ta.value = surl; ta.setAttribute("readonly", "");
        ta.style.position = "fixed"; ta.style.opacity = "0"; doc.body.appendChild(ta); ta.select();
        try { if (doc.execCommand("copy")) done(); } catch (e) {}
        ta.remove();
      }
    });
    if (navigator.share) {
      item("button", "more", sw[3]).addEventListener("click", function () {
        openShare(false);
        navigator.share({ title: stitle, url: surl }).catch(function () {});
      });
    }
    function fit() {          // the menu fits in the room above the button, below the sticky header (80 px)
      menu.style.maxHeight = Math.max(120, Math.floor(toggle.getBoundingClientRect().top - 12 - 80)) + "px";
    }
    function openShare(open) {
      if (open) fit();
      menu.hidden = !open; toggle.setAttribute("aria-expanded", open ? "true" : "false");
      if (open) { var first = menu.querySelector(".share-item"); if (first) first.focus(); }
    }
    // on a phone the phone's own share sheet is the better menu (it has every app installed), so
    // the button opens it directly; on a computer, the menu above
    var native = navigator.share && matchMedia("(pointer: coarse)").matches;
    toggle.addEventListener("click", function (e) {
      e.stopPropagation();
      if (native) navigator.share({ title: stitle, url: surl }).catch(function () {});
      else openShare(menu.hidden);
    });
    doc.addEventListener("click", function (e) { if (!menu.hidden && !shareBox.contains(e.target)) openShare(false); });
    doc.addEventListener("keydown", function (e) { if (e.key === "Escape" && !menu.hidden) { openShare(false); toggle.focus(); } });
    shareBox.appendChild(menu); shareBox.appendChild(toggle);
    shareBox.hidden = false;
    keepAboveFooter(shareBox, fit);
  }

  // ---- news: the bell at the bottom right, for what every user must know (an urgent update, a
  // hot fix). It reads news.json; with ?news=example in the address, news.example.json instead,
  // to see how a notice looks. The bell is always there; it lists the notices that are current
  // (between "from" and "until"), or says there is no news. A red dot marks a notice not yet opened in this browser; an urgent one also pulses.
  var dock = doc.querySelector("[data-news]");
  if (dock && window.fetch && script) {
    var nlang = (root.getAttribute("lang") || "en").slice(0, 2);
    var tags = {
      en: ["Urgent", "Update", "News"], de: ["Dringend", "Update", "Neuigkeit"],
      fr: ["Urgent", "Mise à jour", "Info"], es: ["Urgente", "Actualización", "Aviso"],
      hi: ["तत्काल", "अपडेट", "सूचना"], zh: ["紧急", "更新", "消息"], ja: ["緊急", "アップデート", "お知らせ"]
    }[nlang] || ["Urgent", "Update", "News"];
    var none = {
      en: "No news right now. Urgent updates and fixes will appear here.",
      de: "Zurzeit keine Neuigkeiten. Dringende Updates und Korrekturen erscheinen hier.",
      fr: "Aucune nouvelle pour le moment. Les mises à jour urgentes et les correctifs apparaîtront ici.",
      es: "No hay novedades por ahora. Las actualizaciones urgentes y las correcciones aparecerán aquí.",
      hi: "अभी कोई समाचार नहीं। ज़रूरी अपडेट और सुधार यहाँ दिखाई देंगे।",
      zh: "目前没有消息。紧急更新和修复会显示在这里。",
      ja: "現在お知らせはありません。緊急のアップデートや修正はここに表示されます。"
    }[nlang] || "No news right now. Urgent updates and fixes will appear here.";
    var pick = function (v) { return v == null ? "" : typeof v === "string" ? v : (v[nlang] || v.en || ""); };
    var file = /[?&]news=example\b/.test(location.search) ? "news.example.json" : "news.json";
    fetch(new URL(file, script.src), { cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; })
      .then(function (d) {
        var today = new Date().toISOString().slice(0, 10);
        var items = ((d && d.items) || []).filter(function (it) {
          return it && pick(it.title) && !(it.until && it.until < today) && !(it.from && it.from > today);
        }).sort(function (a, b) { return (b.date || "") < (a.date || "") ? -1 : 1; });
        var list = dock.querySelector(".notice-list"), card = dock.querySelector(".notice-card");
        var btn = dock.querySelector(".notice-btn"), dot = dock.querySelector(".notice-dot");
        var dfmt; try { dfmt = new Intl.DateTimeFormat(root.getAttribute("lang") || "en", { day: "numeric", month: "long", year: "numeric" }); } catch (e) { dfmt = null; }
        function add(parent, tag, cls, text) {
          var el = doc.createElement(tag); if (cls) el.className = cls; if (text) el.textContent = text;
          parent.appendChild(el); return el;
        }
        items.forEach(function (it) {
          var level = it.level === "urgent" ? 0 : it.level === "update" ? 1 : 2;
          var li = add(list, "li", "notice-item lv-" + ["urgent", "update", "info"][level]);
          var meta = add(li, "p", "notice-meta");
          add(meta, "span", "notice-tag", tags[level]);
          if (it.date) {
            var t = add(meta, "time", "", it.date); t.setAttribute("datetime", it.date);
            if (dfmt) { try { t.textContent = dfmt.format(new Date(it.date + "T12:00:00")); } catch (e) {} }
          }
          add(li, "p", "notice-title", pick(it.title));
          if (pick(it.text)) add(li, "p", "notice-text", pick(it.text));
          var href = it.link || "";      // a web address, or a page of this site (docs/tour.html)
          if (href && (/^https?:\/\//i.test(href) || !/^[a-z][a-z0-9+.-]*:/i.test(href))) {
            var a = add(li, "a", "btn btn-pri notice-go", pick(it.link_text) || href);
            a.href = /^https?:\/\//i.test(href) || href.charAt(0) === "/" ? href : new URL(href, script.src).href;
          }
        });
        if (!items.length) add(list, "li", "notice-item notice-empty", none);
        var id = items.length ? items[0].id || (items[0].date || "") + "|" + pick(items[0].title) : "";
        var seen = ""; try { seen = localStorage.getItem("rs-news-seen") || ""; } catch (e) {}
        if (id && seen !== id) { dot.hidden = false; if (items[0].level === "urgent") btn.classList.add("pulse"); }
        var pinned = false, timer = 0;
        function show(open) {
          clearTimeout(timer);
          card.hidden = !open; btn.setAttribute("aria-expanded", open ? "true" : "false");
          if (open) {
            dot.hidden = true; btn.classList.remove("pulse");
            if (id) { try { localStorage.setItem("rs-news-seen", id); } catch (e) {} }
          } else pinned = false;
        }
        btn.addEventListener("click", function () { pinned = card.hidden || !pinned; show(pinned); });
        dock.querySelector(".notice-x").addEventListener("click", function () { show(false); btn.focus(); });
        if (matchMedia("(hover: hover)").matches) {
          dock.addEventListener("mouseenter", function () { if (card.hidden) show(true); });
          dock.addEventListener("mouseleave", function () { if (!pinned) timer = setTimeout(function () { show(false); }, 300); });
        }
        doc.addEventListener("keydown", function (e) { if (e.key === "Escape" && !card.hidden) { show(false); btn.focus(); } });
        doc.addEventListener("click", function (e) { if (!card.hidden && !dock.contains(e.target)) show(false); });
        dock.hidden = false;
        keepAboveFooter(dock, function () {   // and keep the open list on screen, below the sticky header (80 px)
          var room = Math.floor(btn.getBoundingClientRect().top - 12 - 80);
          card.style.maxHeight = "min(70vh, 520px, " + Math.max(160, room) + "px)";
        });
      });
  }
})();
