// order 0182's dashboard. (1) The loss chart's crosshair and tooltip, pointer and keyboard; the tooltip is written
// with textContent only, and every value is also in the table view. (2) Served live (body data-live=1), the page
// fetches its own /parts.json every 20 s and swaps in the parts that changed: no reload, the scroll and the open
// <details> kept, the last frame kept when a fetch fails (Nick, 2026-12-30: "no refresh, ajax").
(function () {
  var EVERY_MS = 20000, downSince = null, names = [["Train loss", "var(--s1)"], ["Validation loss", "var(--s2)"]];

  function bindChart() {
    var svg = document.getElementById("loss-chart"), hit = document.getElementById("loss-hit");
    var cross = document.getElementById("cross"), tip = document.getElementById("tip");
    var blob = document.getElementById("loss-data");
    if (!svg || !hit || !blob) return;
    var d = JSON.parse(blob.textContent), at = d.rows.length - 1;
    function row(value, name, color) {
      var r = document.createElement("div"), k = document.createElement("i"), b = document.createElement("b");
      var s = document.createElement("span");
      r.className = "row"; k.style.background = color;
      b.textContent = value === null ? "—" : value.toFixed(3); s.textContent = name;
      r.appendChild(k); r.appendChild(b); r.appendChild(s); return r;
    }
    function show(i) {
      at = Math.max(0, Math.min(d.rows.length - 1, i));
      var x = d.x[at], rw = d.rows[at];
      cross.setAttribute("x1", x); cross.setAttribute("x2", x); cross.setAttribute("visibility", "visible");
      tip.textContent = "";
      var h = document.createElement("div"); h.className = "head"; h.textContent = "step " + rw[0].toLocaleString("en");
      tip.appendChild(h);
      for (var j = 0; j < 2; j++) tip.appendChild(row(rw[j + 1], names[j][0], names[j][1]));
      tip.hidden = false;
      var box = svg.getBoundingClientRect(), px = x / d.w * box.width;
      tip.style.left = (px > box.width * 0.6 ? px - tip.offsetWidth - 14 : px + 14) + "px";
    }
    function hide() { cross.setAttribute("visibility", "hidden"); tip.hidden = true; }
    function nearest(evt) {
      var box = svg.getBoundingClientRect(), x = (evt.clientX - box.left) / box.width * d.w, best = 0;
      for (var i = 1; i < d.x.length; i++) if (Math.abs(d.x[i] - x) < Math.abs(d.x[best] - x)) best = i;
      return best;
    }
    hit.addEventListener("pointermove", function (e) { show(nearest(e)); });
    hit.addEventListener("pointerleave", hide);
    svg.addEventListener("focus", function () { show(at); });
    svg.addEventListener("blur", hide);
    svg.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") { show(at - 1); e.preventDefault(); }
      if (e.key === "ArrowRight") { show(at + 1); e.preventDefault(); }
      if (e.key === "Escape") hide();
    });
  }

  function swap(id, html) {                 // the server escaped every part; the open <details> are kept by key
    var el = document.getElementById(id);
    if (!el || el.getAttribute("data-html") === html) return false;
    var open = {};
    el.querySelectorAll("details[open][data-key]").forEach(function (x) { open[x.getAttribute("data-key")] = 1; });
    el.innerHTML = html; el.setAttribute("data-html", html);
    el.querySelectorAll("details[data-key]").forEach(function (x) { if (open[x.getAttribute("data-key")]) x.open = true; });
    return true;
  }

  function stamp(text) { var el = document.getElementById("p-live"); if (el) el.textContent = text; }

  function poll() {
    fetch("parts.json", {cache: "no-store"}).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (p) {
      var now = new Date().toLocaleTimeString();
      downSince = null;
      if (p.error) { stamp("checked " + now + ": " + p.error + " (the last frame is kept)"); return; }
      if (p.written !== document.body.getAttribute("data-written")) {
        document.body.setAttribute("data-written", p.written);
        document.title = p.title;
        swap("p-sub", p.sub); swap("p-now", p.now); swap("p-gens", p.gens);
        if (swap("p-loss", p.loss)) bindChart();
      }
      stamp("live: checked " + now + ", every " + EVERY_MS / 1000 + " s, no reload");
    }).catch(function (err) {
      downSince = downSince || new Date().toLocaleTimeString();
      stamp("can't reach the page's server since " + downSince + " (" + err.message
            + "): the last frame is kept");
    });
  }

  bindChart();
  if (document.body.getAttribute("data-live") === "1") { poll(); setInterval(poll, EVERY_MS); }
})();
