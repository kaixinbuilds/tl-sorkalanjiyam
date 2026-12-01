/* சொற்களஞ்சியம் · TL vocab catalogue. Static, no build step, no storage of student data. */
(function () {
  "use strict";
  var COURSES = [
    { id: "G1", file: "data/g1.json", c: "var(--g1)" },
    { id: "G2", file: "data/g2.json", c: "var(--g2)" },
    { id: "G3", file: "data/g3.json", c: "var(--g3)" },
    { id: "HTL", file: "data/htl.json", c: "var(--htl)" }
  ];
  var TYPES = [
    { id: "மரபுத்தொடர்", label: "மரபுத்தொடர் · idiom" },
    { id: "இணைமொழி", label: "இணைமொழி · word pair" },
    { id: "பழமொழி", label: "பழமொழி · proverb" },
    { id: "அடிப்படை வினைச்சொல்", label: "வினைச்சொல் · core verb" }
  ];
  var LOOSE = "அலகு அடையாளம் காணப்படவில்லை · Unit not identified";
  var state = { course: "all", level: "all", type: "all", q: "", view: "when" };
  var data = {};   // course id -> json
  var items = [];  // flat list of every listed item with its place

  var $ = function (s, r) { return (r || document).querySelector(s); };
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function norm(s) { return String(s || "").normalize("NFC").replace(/[\s‌‍]/g, "").toLowerCase(); }
  function hl(text) {
    var t = esc(text);
    if (!state.q) return t;
    var q = state.q.trim();
    if (!q) return t;
    var i = String(text).toLowerCase().indexOf(q.toLowerCase());
    if (i < 0) return t;
    return esc(text.slice(0, i)) + "<mark>" + esc(text.slice(i, i + q.length)) + "</mark>" + esc(text.slice(i + q.length));
  }
  var TERM = { 1: "Term 1 · 4 Jan–12 Mar", 2: "Term 2 · 22 Mar–28 May", 3: "Term 3 · 28 Jun–3 Sep", 4: "Term 4 · 13 Sep–19 Nov" };

  function load() {
    return Promise.all(COURSES.map(function (c) {
      return fetch(c.file).then(function (r) { if (!r.ok) throw new Error(c.file); return r.json(); }).then(function (j) { data[c.id] = j; });
    }));
  }

  function flatten() {
    COURSES.forEach(function (c) {
      data[c.id].levels.forEach(function (L) {
        L.units.forEach(function (U) {
          U.components.forEach(function (C) {
            (C.words || []).forEach(function (w) {
              items.push({ course: c.id, color: c.c, level: L.n, levelName: L.level, unit: U, comp: C.component,
                placed: U.unit !== LOOSE && U.unit !== "PLT", w: w });
            });
          });
        });
      });
    });
  }

  function matches(it) {
    if (state.course !== "all" && it.course !== state.course) return false;
    if (state.level !== "all" && String(it.level) !== state.level) return false;
    if (state.type !== "all" && it.w.type !== state.type) return false;
    if (state.q) {
      var q = norm(state.q);
      var hay = norm([it.w.w, it.w.meaning, it.w.meaning_en, it.w.example].join(" "));
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  }
  function filtering() { return state.q || state.type !== "all"; }

  /* ---------- chips ---------- */
  function chips(el, opts, key) {
    el.innerHTML = opts.map(function (o) {
      return '<button type="button" class="chip" data-k="' + key + '" data-v="' + esc(o[0]) + '" aria-pressed="' + (state[key] === o[0]) + '">' + esc(o[1]) + "</button>";
    }).join("");
  }
  function drawChips() {
    chips($("#fCourse"), [["all", "All courses"]].concat(COURSES.map(function (c) { return [c.id, c.id]; })), "course");
    chips($("#fLevel"), [["all", "All levels"], ["1", "Sec 1"], ["2", "Sec 2"], ["3", "Sec 3"], ["4", "Sec 4"], ["5", "Sec 5"]], "level");
    chips($("#fType"), [["all", "All types"]].concat(TYPES.map(function (t) { return [t.id, t.label]; })), "type");
  }

  /* ---------- item row ---------- */
  function row(w) {
    var def = "";
    if (w.meaning) def += '<span class="ta">' + hl(w.meaning) + "</span>";
    if (w.meaning_en) def += '<span class="en">' + hl(w.meaning_en) + "</span>";
    if (w.example) def += '<span class="ex">' + hl(w.example) + "</span>";
    if (!def) def = '<span class="none">பொருள் இன்னும் சேர்க்கப்படவில்லை · meaning not yet added</span>';
    var src = w.src + (w.meaning_src ? " · meaning: " + w.meaning_src : "") + (w.note ? " · " + w.note : "");
    return '<li><span class="w" lang="ta">' + hl(w.w) + '</span><span class="def">' + def + '<span class="src">' + esc(w.id) + " · " + esc(src) + "</span></span></li>";
  }

  /* ---------- view: by unit ---------- */
  function unitCard(course, L, U) {
    var comps = U.components.map(function (C) {
      if (C.status === "unknown") {
        if (filtering()) return "";
        return '<div class="comp unknown"><h4>' + esc(C.component) + '</h4><p class="note">' + esc(C.note) + "</p></div>";
      }
      var ws = (C.words || []).filter(function (w) { return matches({ course: course.id, level: L.n, w: w }); });
      if (!ws.length) return "";
      return '<div class="comp"><h4>' + esc(C.component) + ' <span class="pill">' + ws.length + '</span></h4><ul class="items">' + ws.map(row).join("") + "</ul></div>";
    }).join("");
    var listed = 0, unknown = 0;
    U.components.forEach(function (C) {
      if (C.status === "unknown") unknown++;
      else listed += (C.words || []).filter(function (w) { return matches({ course: course.id, level: L.n, w: w }); }).length;
    });
    if (filtering() && !listed) return "";
    var loose = U.unit === LOOSE;
    var title = loose ? "<span class=\"utitle\">அலகு அடையாளம் காணப்படவில்லை</span><span class=\"uen\">Unit not identified: taught in Sec " + L.n + ", unit unknown</span>"
      : U.unit === "PLT" ? '<span class="utitle">' + esc(U.title) + '</span><span class="uen">' + esc(U.when || "") + "</span>"
      : '<span class="utitle" lang="ta">' + esc(U.title || "தலைப்பு இல்லை") + '</span><span class="uen">' + esc(U.title_en || (U.title ? "" : "title not in the SOW")) + (U.domain_en ? " · " + esc(U.domain_en) : "") + "</span>";
    var counts = '<span class="counts">' + (listed ? '<span class="pill">' + listed + " item" + (listed > 1 ? "s" : "") + "</span>" : "") +
      (unknown && !filtering() ? '<span class="pill unk">textbook words: not yet listed</span>' : "") + "</span>";
    var open = filtering() || loose ? " open" : "";
    return '<details class="unit' + (loose ? " loose" : "") + '" style="--c:' + course.c + '"' + open + "><summary>" +
      '<span class="ucode">' + esc(loose ? "?" : U.code || U.unit) + "</span>" + title + counts + '</summary><div class="ubody">' + comps + "</div></details>";
  }

  function viewUnit() {
    var out = [];
    COURSES.forEach(function (course) {
      if (state.course !== "all" && state.course !== course.id) return;
      var d = data[course.id];
      var levels = d.levels.filter(function (L) { return state.level === "all" || String(L.n) === state.level; });
      var html = levels.map(function (L) {
        var byTerm = {}, order = [];
        L.units.forEach(function (U) {
          var t = U.term ? "T" + U.term : (U.unit === "PLT" ? "PLT" : "?");
          if (!byTerm[t]) { byTerm[t] = []; order.push(t); }
          byTerm[t].push(U);
        });
        order.sort(function (a, b) { var r = function (x) { return x === "PLT" ? 8 : x === "?" ? 9 : +x.slice(1); }; return r(a) - r(b); });
        var body = order.map(function (t) {
          var cards = byTerm[t].map(function (U) { return unitCard(course, L, U); }).join("");
          if (!cards) return "";
          var label = t === "PLT" ? "BVSS school-made list (no textbook unit)" : t === "?" ? "Year known, unit not known" : "2027 " + TERM[+t.slice(1)];
          return '<div class="term">' + esc(label) + "</div>" + cards;
        }).join("");
        if (!body) return "";
        return '<div class="level"><h3>' + esc(L.level) + (L.guide ? "" : " · no CPDD guide on file") + "</h3>" + body + "</div>";
      }).join("");
      if (!html) return;
      out.push('<div class="course" style="--c:' + course.c + '"><h2><span class="dot"></span><span lang="ta">' + esc(d.meta.courseName) + "</span></h2>" + html + "</div>");
    });
    $("#view-unit").innerHTML = out.join("") || '<p class="empty">Nothing matches. Clear the search or filters.</p>';
  }

  /* ---------- view: when (coverage matrix) ---------- */
  function viewWhen() {
    var rows = [];
    COURSES.forEach(function (course) {
      if (state.course !== "all" && state.course !== course.id) return;
      data[course.id].levels.forEach(function (L) {
        if (state.level !== "all" && String(L.n) !== state.level) return;
        var its = items.filter(function (it) { return it.course === course.id && it.level === L.n && matches(it); });
        var by = function (type, placed) { return its.filter(function (it) { return it.w.type === type && (placed == null || it.placed === placed); }).length; };
        var units = L.units.filter(function (U) { return U.unit !== LOOSE && U.unit !== "PLT"; }).length;
        var idP = by("மரபுத்தொடர்", true), idL = by("மரபுத்தொடர்", false), prP = by("இணைமொழி", true), prL = by("இணைமொழி", false);
        var pv = by("பழமொழி"), cv = by("அடிப்படை வினைச்சொல்");
        var placed = idP + prP + its.filter(function (it) { return it.w.type === "பழமொழி" && it.placed; }).length;
        var tot = its.length - cv;
        rows.push("<tr><th style=\"--c:" + course.c + "\"><span class=\"ucode\">" + course.id + "</span> Sec " + L.n + "</th>" +
          '<td class="n">' + units + "</td>" +
          '<td class="n">' + (idP + idL ? idP + " / " + (idP + idL) : "–") + "</td>" +
          '<td class="n">' + (prP + prL ? prP + " / " + (prP + prL) : "–") + "</td>" +
          '<td class="n">' + (pv || "–") + "</td>" +
          '<td class="n">' + (cv || "–") + "</td>" +
          '<td>' + (units ? '<span class="unk-tag">' + units + " units not yet listed</span>" : "–") + "</td>" +
          '<td style="--c:' + course.c + '">' + (tot ? '<div class="bar" title="' + placed + " of " + tot + ' placed in a unit"><i style="width:' + (100 * placed / tot) + '%"></i><i class="u" style="width:' + (100 * (tot - placed) / tot) + '%"></i></div><span class="small muted">' + Math.round(100 * placed / tot) + "% in a unit</span>" : "–") + "</td></tr>");
      });
    });
    $("#view-when").innerHTML =
      '<p class="lede">What a student in each course should know by the end of each year, and how much of it we can pin to a unit and a 2027 term. <b>Idioms and word pairs</b> come from the 2021 syllabus lists, so the <em>year</em> is certain. The <em>unit</em> is shown only where the CPDD guide names the item in one unit. <b>Textbook words</b> for each unit are not yet listed anywhere.</p>' +
      '<div class="legend"><span style="--k:var(--acc)">placed in a unit</span><span style="--k:var(--unk)">year known, unit not identified</span></div>' +
      '<div class="tablewrap"><table><thead><tr><th>Course · year</th><th>Units</th><th>Idioms in a unit / total</th><th>Word pairs in a unit / total</th><th>Proverbs</th><th>Core verbs (PLT)</th><th>Textbook words</th><th>Placement</th></tr></thead><tbody>' +
      (rows.join("") || '<tr><td colspan="8" class="empty">Nothing matches.</td></tr>') + "</tbody></table></div>" +
      '<p class="small muted">G1 has no syllabus idiom list; its counts are the items its guides name. G2 runs to Sec 5 in the syllabus. The 50 PLT core verbs are a BVSS list for G1/G2 in Sec 1–2. Open <a href="#unit">By unit</a> to see the items.</p>';
  }

  /* ---------- view: A–Z ---------- */
  function viewIndex() {
    var map = {};
    items.filter(matches).forEach(function (it) {
      var k = norm(it.w.w);
      if (!map[k]) map[k] = { w: it.w, where: [] };
      map[k].where.push(it);
      if (!map[k].w.meaning && it.w.meaning) map[k].w = it.w;
    });
    var keys = Object.keys(map).sort(function (a, b) { return map[a].w.w.localeCompare(map[b].w.w, "ta"); });
    $("#view-index").innerHTML = keys.length ? '<ul class="az">' + keys.map(function (k) {
      var e = map[k], w = e.w;
      var def = (w.meaning ? '<span class="ta">' + hl(w.meaning) + "</span>" : "") + (w.meaning_en ? '<span class="en">' + hl(w.meaning_en) + "</span>" : "") ||
        '<span class="none">meaning not yet added</span>';
      var where = e.where.map(function (it) {
        var u = it.unit.unit === LOOSE ? "unit ?" : it.unit.unit === "PLT" ? "PLT" : (it.unit.code || "") + (it.unit.term ? " · T" + it.unit.term : "");
        return '<span class="pill" style="--c:' + it.color + '">' + it.course + " Sec " + it.level + " · " + esc(u) + "</span>";
      }).join("");
      return '<li><span class="w" lang="ta">' + hl(w.w) + '</span><span class="def">' + def + '<span class="src">' + esc(w.type) + '</span><span class="where">' + where + "</span></span></li>";
    }).join("") + "</ul>" : '<p class="empty">Nothing matches.</p>';
  }

  /* ---------- Tamil-English table (1 Dec 2026). Drafts (en_draft) are machine translations, to be checked by the TL team. ---------- */
  function viewTable() {
    var its = items.filter(matches), last = "";
    var body = its.map(function (it) {
      var U = it.unit;
      var g = it.course + " · Sec " + it.level + " · " + (U.unit === LOOSE ? "unit not identified" : U.unit === "PLT" ? "PLT core verbs" : (U.code || U.unit) + " " + (U.title || "") + (U.term ? " · Term " + U.term : ""));
      var head = "";
      if (g !== last) { last = g; head = '<tr class="grp" style="--c:' + it.color + '"><th colspan="3" lang="ta">' + esc(g) + "</th></tr>"; }
      var en = it.w.meaning_en ? hl(it.w.meaning_en) + (it.w.en_draft ? ' <span class="small muted" title="Machine-translated draft, to be checked">draft</span>' : "") : '<span class="none">not yet</span>';
      return head + '<tr><td class="o" lang="ta">' + hl(it.w.w) + '</td><td class="py">' + esc(it.w.type) + '</td><td class="e">' + en + "</td></tr>";
    }).join("");
    $("#view-table").innerHTML = its.length
      ? '<p class="small muted">English from the department idiom lists where they have it. Items marked <i>draft</i> were machine-translated on 1 Dec 2026 and need checking by the TL team.</p><div class="tablewrap"><table class="vt"><thead><tr><th>தமிழ் Tamil</th><th>Type</th><th>English</th></tr></thead><tbody>' + body + "</tbody></table></div>"
      : '<p class="empty">Nothing matches.</p>';
  }

  /* ---------- csv ---------- */
  function csv() {
    var cols = ["id", "course", "level", "term_2027", "unit", "unit_title", "unit_title_en", "placed_in_unit", "type", "item", "meaning", "meaning_en", "example", "source", "meaning_source", "note", "english_is_draft"];
    var lines = [cols.join(",")];
    var q = function (v) { v = v == null ? "" : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
    items.filter(matches).forEach(function (it) {
      var U = it.unit, w = it.w;
      lines.push([w.id, it.course, it.level, U.term || "", U.unit === LOOSE ? "" : (U.code || U.unit), U.unit === LOOSE ? "" : U.title, U.title_en || "",
        it.placed ? "yes" : "no", w.type, w.w, w.meaning, w.meaning_en, w.example, w.src, w.meaning_src, w.note, w.en_draft ? "yes" : ""].map(q).join(","));
    });
    var blob = new Blob(["﻿" + lines.join("\n")], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "tl-vocab-catalogue.csv";
    document.body.appendChild(a); a.click(); a.remove();
  }

  /* ---------- render ---------- */
  function render() {
    var v = state.view;
    ["when", "unit", "index", "table", "stocktake"].forEach(function (k) { $("#view-" + k).hidden = k !== v; });
    document.querySelectorAll(".tabs a").forEach(function (a) { a.setAttribute("aria-current", a.dataset.view === v ? "page" : "false"); });
    $("#controls").hidden = v === "stocktake";
    if (v === "stocktake") return;
    var n = items.filter(matches).length;
    $("#count").textContent = n + " item" + (n === 1 ? "" : "s") + (filtering() || state.course !== "all" || state.level !== "all" ? " match" : " in the catalogue");
    if (v === "unit") viewUnit();
    else if (v === "when") viewWhen();
    else if (v === "table") viewTable();
    else viewIndex();
  }

  function route() {
    var h = (location.hash || "#when").slice(1);
    state.view = ["when", "unit", "index", "table", "stocktake"].indexOf(h) >= 0 ? h : "when";
    render();
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest(".chip");
    if (!b) return;
    state[b.dataset.k] = b.dataset.v;
    drawChips(); render();
  });
  var timer;
  $("#q").addEventListener("input", function (e) { clearTimeout(timer); timer = setTimeout(function () { state.q = e.target.value.trim(); render(); }, 120); });
  $("#csvBtn").addEventListener("click", csv);
  $("#printBtn").addEventListener("click", function () {
    document.querySelectorAll("details.unit").forEach(function (d) { d.open = true; });
    window.print();
  });
  window.addEventListener("hashchange", route);

  load().then(function () {
    flatten();
    $("#loading").hidden = true;
    drawChips();
    route();
  }).catch(function (err) {
    $("#loading").textContent = location.protocol === "file:"
      ? "Open this page through a web server (for example GitHub Pages): browsers block loading the data files from a local file."
      : "Could not load the catalogue data (" + err.message + ").";
  });
})();
