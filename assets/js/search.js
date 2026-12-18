/* Answering the Faith — site search (pop-up).
   Click the header search icon (or press "/" or Ctrl/Cmd+K): a centered pop-up opens over the page.
   Type to see matching articles (full text) and tags. Up/Down to move, Enter to open, Esc or a click outside to close.
   No libraries. The index is /search.json, built by Jekyll from your articles automatically. */
(function () {
  "use strict";
  var d = document, root = d.documentElement;
  var base = root.getAttribute("data-base") || "/", ver = root.getAttribute("data-ver") || "1";
  var btn = d.getElementById("search-open");
  if (!btn) return;

  var DB = null, pending = null, ui = null, lastFocus = null;
  var st = { q: "", act: -1, items: [] };
  var MAX_A = 10, MAX_T = 6;

  /* ---------- helpers ---------- */
  function norm(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function reEsc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
  var ta = d.createElement("textarea");
  function dec(s) { ta.innerHTML = String(s || ""); return ta.value; }
  function tokenize(q) { return norm(q).split(/[^\p{L}\p{N}:]+/u).map(function (t) { return t.replace(/^:+|:+$/g, ""); }).filter(Boolean); }
  function wordStart(s, i) { return i === 0 || /[^\p{L}\p{N}]/u.test(s.charAt(i - 1)); }
  function count(s, t, cap) { var n = 0, p = s.indexOf(t); while (p > -1 && n < cap) { n++; p = s.indexOf(t, p + t.length); } return n; }
  function slug(s) { return String(s).toLowerCase().replace(/[^\p{M}\p{L}\p{N}]+/gu, "-").replace(/^-+|-+$/g, ""); } /* same rule Jekyll uses for /tags/<slug>/ */
  function plural(n, w) { return n + " " + w + (n === 1 ? "" : "s"); }
  function hl(text, toks) {
    if (!toks.length) return esc(text);
    var re = new RegExp("(" + toks.slice().sort(function (a, b) { return b.length - a.length; }).map(reEsc).join("|") + ")", "gi");
    return text.split(re).map(function (x, i) { return i % 2 ? "<mark>" + esc(x) + "</mark>" : esc(x); }).join("");
  }

  /* ---------- index ---------- */
  function prepare(j) {
    var seen = {}, tags = {};
    /* The same article saved in two category folders is listed once. */
    j.a = j.a.filter(function (a) { var k = norm(a.title) + "|" + norm(a.body).slice(0, 120); return seen[k] ? false : (seen[k] = 1); });
    j.a.forEach(function (a) {
      a.title = dec(a.title); a.excerpt = dec(a.excerpt); a.body = dec(a.body); a.tags = a.tags || [];
      a.nt = norm(a.title); a.ne = norm(a.excerpt); a.nb = norm(a.body); a.lb = a.body.toLowerCase();
      a.ng = norm(a.tags.join(" ")); a.nc = norm(a.cat + " " + a.sub);
      a.tags.forEach(function (t) {
        var s = slug(t); if (!s) return;
        (tags[s] = tags[s] || { name: dec(t), slug: s, n: 0 }).n++;
      });
    });
    j.tg = Object.keys(tags).map(function (k) { var t = tags[k]; t.nn = norm(t.name); return t; });
    return j;
  }
  function load() {
    if (DB) return Promise.resolve(DB);
    if (pending) return pending;
    pending = fetch(base + "search.json?v=" + ver).then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { DB = prepare(j); return DB; })
      .catch(function () { pending = null; return { err: 1 }; });
    return pending;
  }

  /* ---------- matching ---------- */
  function scoreA(a, toks, phrase) {
    var s = 0, i, t, ti, c;
    for (i = 0; i < toks.length; i++) {
      t = toks[i]; ti = a.nt.indexOf(t); c = count(a.nb, t, 12);
      var g = a.ng.indexOf(t) > -1, k = a.nc.indexOf(t) > -1, e = a.ne.indexOf(t) > -1;
      if (ti < 0 && !g && !k && !e && !c) return 0;
      s += (ti > -1 ? (wordStart(a.nt, ti) ? 60 : 35) : 0) + (g ? 30 : 0) + (k ? 20 : 0) + (e ? 15 : 0) + (c ? 4 + Math.min(c, 10) * 2 : 0);
    }
    if (toks.length > 1) s += a.nt.indexOf(phrase) > -1 ? 80 : a.nb.indexOf(phrase) > -1 ? 25 : 0;
    return s;
  }
  function find(toks) {
    var phrase = toks.join(" "), r = { a: [], t: [] };
    DB.a.forEach(function (a) { var s = scoreA(a, toks, phrase); if (s) r.a.push({ s: s, a: a }); });
    DB.tg.forEach(function (t) {
      if (toks.every(function (x) { return t.nn.indexOf(x) > -1; })) r.t.push({ s: 20 + (t.nn.indexOf(toks[0]) === 0 ? 30 : 0) + (t.nn === phrase ? 50 : 0), t: t });
    });
    r.a.sort(function (x, y) { return y.s - x.s; }); r.t.sort(function (x, y) { return y.s - x.s; });
    return r;
  }
  function snippet(a, toks) {
    var i, t, p, s, e, x;
    for (i = 0; i < toks.length; i++) {
      t = toks[i]; p = a.lb.indexOf(t); if (p < 0) continue;
      s = Math.max(0, p - 70); e = Math.min(a.body.length, p + 150);
      if (s > 0) { x = a.body.indexOf(" ", s); if (x > -1 && x < p) s = x + 1; }
      if (e < a.body.length) { x = a.body.lastIndexOf(" ", e); if (x > p) e = x; }
      return (s > 0 ? "… " : "") + a.body.slice(s, e).trim() + (e < a.body.length ? " …" : "");
    }
    return a.excerpt;
  }

  /* ---------- pop-up ---------- */
  function build() {
    var m = d.createElement("div");
    m.className = "sm"; m.id = "sm"; m.hidden = true;
    m.innerHTML =
      '<div class="sm-back" data-close="1"></div>' +
      '<div class="sm-box" role="dialog" aria-modal="true" aria-label="Search">' +
        '<div class="sm-bar" role="search">' +
          '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>' +
          '<input id="sm-q" type="search" role="combobox" aria-expanded="false" aria-controls="sm-list" aria-autocomplete="list" placeholder="Search articles and tags" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-label="Search articles and tags">' +
          '<button type="button" class="sm-x" id="sm-close" aria-label="Close search">Esc</button>' +
        '</div>' +
        '<div class="sm-list" id="sm-list" role="listbox" aria-label="Results" hidden></div>' +
      '</div>';
    d.body.appendChild(m);
    ui = { root: m, input: m.querySelector("#sm-q"), close: m.querySelector("#sm-close"), list: m.querySelector("#sm-list") };
    ui.input.addEventListener("input", function () { st.q = ui.input.value; st.act = -1; render(); });
    ui.close.addEventListener("click", function () { close(true); });
    m.addEventListener("mousedown", function (e) { if (e.target.getAttribute("data-close")) { e.preventDefault(); close(true); } });
    ui.list.addEventListener("mousemove", function (e) { var it = e.target.closest(".sm-it"); if (it && +it.dataset.n !== st.act) setActive(+it.dataset.n, false); });
    ui.list.addEventListener("click", function (e) {
      var it = e.target.closest(".sm-it"); if (!it) return;
      if (!(e.metaKey || e.ctrlKey || e.shiftKey)) close(false); /* normal link navigation continues */
    });
    m.addEventListener("keydown", onKey);
  }
  function isOpen() { return ui && !ui.root.hidden; }
  function onKey(e) {
    var k = e.key;
    if (k === "Escape") { e.preventDefault(); close(true); }
    else if (k === "ArrowDown" || k === "ArrowUp") {
      if (!st.items.length) return; e.preventDefault();
      var n = st.act + (k === "ArrowDown" ? 1 : -1);
      setActive(n < 0 ? st.items.length - 1 : n >= st.items.length ? 0 : n, true);
    } else if (k === "Enter" && e.target === ui.input) {
      if (st.act > -1) {
        e.preventDefault(); var x = st.items[st.act];
        if (e.metaKey || e.ctrlKey) window.open(x.href, "_blank"); else { close(false); location.href = x.href; }
      }
    } else if (k === "Tab") { /* keep focus inside the pop-up */
      e.preventDefault(); (d.activeElement === ui.input ? ui.close : ui.input).focus();
    }
  }
  function open(q) {
    if (!ui) build();
    if (isOpen()) { ui.input.focus(); return; }
    lastFocus = d.activeElement;
    ui.root.hidden = false; d.body.classList.add("sm-lock"); btn.setAttribute("aria-expanded", "true");
    if (q != null) ui.input.value = q;
    st.q = ui.input.value; st.act = -1; render();
    ui.input.focus(); ui.input.select();
    if (!DB) load().then(function () { if (isOpen()) render(); });
  }
  function close(restore) {
    if (!isOpen()) return;
    ui.root.hidden = true; d.body.classList.remove("sm-lock"); btn.setAttribute("aria-expanded", "false");
    if (restore && lastFocus && lastFocus.focus) lastFocus.focus();
  }
  function setActive(n, scroll) {
    var nodes = ui.list.querySelectorAll(".sm-it");
    [].forEach.call(nodes, function (x) { x.setAttribute("aria-selected", +x.dataset.n === n ? "true" : "false"); });
    st.act = n;
    var cur = nodes[n];
    if (cur) ui.input.setAttribute("aria-activedescendant", cur.id); else ui.input.removeAttribute("aria-activedescendant");
    if (cur && scroll) cur.scrollIntoView({ block: "nearest" });
  }

  /* ---------- rendering ---------- */
  function render() {
    var toks = tokenize(st.q), items = [], html = "", r;
    /* Nothing is shown until the reader starts typing */
    if (!toks.length) { st.items = []; ui.list.innerHTML = ""; ui.list.hidden = true; ui.input.setAttribute("aria-expanded", "false"); return; }
    ui.list.hidden = false; ui.input.setAttribute("aria-expanded", "true");
    if (!DB || DB.err) {
      st.items = [];
      ui.list.innerHTML = '<p class="sm-msg">' + (DB && DB.err ? "Search could not load. Check your connection and try again." : "Loading…") + "</p>";
      return;
    }
    r = find(toks);
    function row(href, kind, title, sub) {
      var n = items.length; items.push({ href: href });
      return '<a class="sm-it" role="option" aria-selected="false" tabindex="-1" id="sm-o' + n + '" data-n="' + n + '" href="' + esc(href) + '">' +
        (kind ? '<span class="k">' + kind + "</span>" : "") + '<span class="t">' + title + "</span>" + (sub ? '<span class="s">' + sub + "</span>" : "") + "</a>";
    }
    if (r.a.length) {
      html += '<div class="sm-h">Articles</div>' + r.a.slice(0, MAX_A).map(function (x) {
        return row(x.a.url, esc(x.a.cat) + (x.a.sub ? " › " + esc(x.a.sub) : ""), hl(x.a.title, toks), hl(snippet(x.a, toks), toks));
      }).join("");
    }
    if (r.t.length) {
      html += '<div class="sm-h">Tags</div>' + r.t.slice(0, MAX_T).map(function (x) {
        return row(base + "tags/" + x.t.slug + "/", "", "# " + hl(x.t.name, toks), plural(x.t.n, "article"));
      }).join("");
    }
    if (!items.length) html = '<p class="sm-msg"><b>No matches found</b>Try fewer or simpler words, or a different spelling.</p>';
    st.items = items; ui.list.innerHTML = html;
    if (items.length) setActive(0, false); else { ui.input.removeAttribute("aria-activedescendant"); st.act = -1; }
    ui.list.scrollTop = 0;
  }

  /* ---------- triggers ---------- */
  btn.addEventListener("click", function () { if (isOpen()) close(true); else open(""); });
  ["pointerenter", "focus", "touchstart"].forEach(function (ev) { btn.addEventListener(ev, load, { passive: true, once: true }); });
  d.addEventListener("keydown", function (e) {
    var t = e.target, typing = t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable);
    if ((e.key === "k" || e.key === "K") && (e.metaKey || e.ctrlKey)) { e.preventDefault(); open(""); }
    else if (e.key === "/" && !typing && !e.metaKey && !e.ctrlKey && !e.altKey) { e.preventDefault(); open(""); }
  });
  var m = location.search.match(/[?&]q=([^&]*)/);
  if (m) open(decodeURIComponent(m[1].replace(/\+/g, " ")));
  window.RFSearch = { open: open, close: close };
})();
