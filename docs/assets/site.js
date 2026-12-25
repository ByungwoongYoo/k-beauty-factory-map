(function () {
  var data = JSON.parse(document.getElementById("data").textContent);
  var rows = [].slice.call(document.querySelectorAll("#rows tr"));
  var input = document.getElementById("q"), facts = document.getElementById("facts");
  var count = document.getElementById("count"), none = document.getElementById("none"), more = document.getElementById("more");
  var chips = [].slice.call(document.querySelectorAll(".chips button"));
  var FIRST = matchMedia("(max-width:680px)").matches ? 10 : 20, all = false, type = "";
  var plain = function (s) { return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim(); };
  rows.forEach(function (r) { r.q = plain(r.dataset.q); r.n = plain(r.dataset.b); });

  function el(tag, text, cls) {
    var x = document.createElement(tag);
    if (text != null) x.textContent = text;
    if (cls) x.className = cls;
    return x;
  }

  function panel(brand) {
    if (facts.dataset.b === brand) return;
    facts.dataset.b = brand;
    facts.textContent = "";
    facts.append(el("h2", "Factory facts"), el("div", brand + " sunscreen", "who"));
    var list = data.facts[brand];
    if (!list) {
      facts.append(el("p", "The US labels we read for " + brand + " don’t name a manufacturer, so we can’t say which factory makes it."));
      return;
    }
    var dl = el("dl");
    list.forEach(function (f) {
      var d = el("div"), shown = f[2].slice(0, 3);
      d.append(el("dt", f[0]), el("dd", f[1]), el("dd", shown.join(", ") + (f[2].length > 3 ? " and " + (f[2].length - 3) + " more" : "")));
      dl.append(d);
    });
    facts.append(dl);
    facts.classList.remove("swap");
    void facts.offsetWidth;
    facts.classList.add("swap");
  }

  function silentMatch(q) {
    return data.silent.find(function (s) { return q.length > 2 && plain(s).replace(/ /g, "").indexOf(q.replace(/ /g, "")) === 0; });
  }

  function update() {
    var q = plain(input.value), squeezed = q.replace(/ /g, ""), hits = 0, best = null;
    rows.forEach(function (r) {
      var ok = (!q || r.q.indexOf(q) > -1 || r.n.replace(/ /g, "").indexOf(squeezed) > -1) && (!type || r.dataset.f.split("|").indexOf(type) > -1);
      if (ok) {
        hits++;
        var starts = q && r.n.replace(/ /g, "").indexOf(squeezed) === 0;
        if (starts && (!best || !best.starts)) best = { b: r.dataset.b, starts: true };
        else if (!best) best = { b: r.dataset.b, starts: false };
      }
      r.hidden = !ok || (!q && !type && !all && hits > FIRST);
    });
    var silent = silentMatch(q);
    count.textContent = hits + (hits === 1 ? " brand" : " brands");
    more.hidden = !!(q || type || all || hits <= FIRST);
    none.hidden = hits > 0;
    if (!hits) {
      none.textContent = "";
      none.append(el("p", silent ? silent + " has US sunscreen labels on file, but they don’t name a manufacturer."
        : "No US sunscreen label we read names a factory for “" + input.value.trim() + "”. Check the spelling, or clear the type you picked."));
    }
    if (q) {
      if (silent && !(best && best.starts)) panel(silent);
      else if (best) panel(best.b);
    }
  }

  input.addEventListener("input", update);
  chips.forEach(function (c) {
    c.addEventListener("click", function () {
      type = type === c.dataset.f ? "" : c.dataset.f;
      chips.forEach(function (x) { x.setAttribute("aria-pressed", String(x.dataset.f === type)); });
      update();
    });
  });
  document.querySelectorAll("[data-pick]").forEach(function (b) {
    b.addEventListener("click", function () { input.value = b.dataset.pick; update(); });
  });
  more.addEventListener("click", function () { all = true; update(); });
  panel("Round Lab");
  update();
})();
