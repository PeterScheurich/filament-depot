// Text search over the rows of a table already on the page - one piece
// for every list that has it (rolls, labels, sorts; E-294). Before that
// each page carried its own copy.
//
// Several words, order does not matter, each must occur somewhere in the
// row - "PLA Schw" thus also finds "PLA Basic, Schwarz" (feedback from
// Peter, 2026-11-26). Purely in the browser: no request per key stroke.
//
// TabellenSuche.einrichten({
//   feld:        the search field,
//   zeilen:      the rows (NodeList or array),
//   keinTreffer: element shown when no row is left (optional),
//   jeZeile:     function (zeile, treffer) for page-specific extras (optional),
//   danach:      function () called after every filtering (optional),
//   formular:    form whose Enter opens the only row left (optional),
// }) – returns the function that filters again.
window.TabellenSuche = (function () {
  function einrichten(opts) {
    var zeilen = Array.prototype.slice.call(opts.zeilen);

    function sichtbare() {
      return zeilen.filter(function (zeile) { return !zeile.hidden; });
    }

    function anwenden() {
      var suchworte = opts.feld.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      zeilen.forEach(function (zeile) {
        var text = zeile.textContent.toLowerCase();
        var treffer = suchworte.every(function (wort) { return text.indexOf(wort) !== -1; });
        zeile.hidden = !treffer;
        if (opts.jeZeile) opts.jeZeile(zeile, treffer);
      });
      if (opts.keinTreffer) opts.keinTreffer.hidden = sichtbare().length !== 0;
      if (opts.danach) opts.danach();
    }

    // A search field with a name (e.g. "q" on the roll list) is part of
    // the address: the text is written into it without reloading, and
    // links that carry this list as their way back ("zurueck=") follow.
    // So "Zurück" on the roll page brings back the search text as well
    // (Peter, 2026-12-12). The server puts it back into the field.
    function adresseNachfuehren() {
      if (!opts.feld.name || !window.history.replaceState) return;
      var adresse = new URL(location.href);
      var text = opts.feld.value.trim();
      if (text) adresse.searchParams.set(opts.feld.name, text);
      else adresse.searchParams.delete(opts.feld.name);
      history.replaceState(history.state, "", adresse.pathname + adresse.search + adresse.hash);
      var hierher = adresse.pathname + adresse.search;
      document.querySelectorAll("a[href*='zurueck=']").forEach(function (link) {
        var ziel = new URL(link.href);
        if (!ziel.searchParams.has("zurueck")) return;
        ziel.searchParams.set("zurueck", hierher);
        link.href = ziel.pathname + ziel.search + ziel.hash;
      });
    }

    opts.feld.addEventListener("input", function () {
      anwenden();
      adresseNachfuehren();
    });
    if (opts.formular) {
      // Enter never sends this form (nothing is saved by searching). If
      // exactly one row is left, it opens that row's first link.
      opts.formular.addEventListener("submit", function (event) {
        event.preventDefault();
        var uebrig = sichtbare();
        var link = uebrig.length === 1 && uebrig[0].querySelector("a[href]");
        if (link) location.href = link.href;
      });
    }
    // Coming back with the browser's back button, the field may still
    // hold the search text - apply it again.
    anwenden();
    return anwenden;
  }

  return { einrichten: einrichten };
})();
