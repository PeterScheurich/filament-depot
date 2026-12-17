// Selection lists of master data (manufacturer, material, spool type,
// sort) that stay current while a form is open - one piece for every
// page that has them (O-92). Before that the sort form and the order
// positions each carried their own copy.
//
// Why at all: master data can be created in another tab ("Fehlt
// einer?"), and a full reload would wipe what was typed so far (Peter,
// 2026-11-13). So the lists are fetched again when one comes back to
// the tab, and at once when another tab reports a change (E-162).
//
// While reloading, the fields are locked with a visible hint instead of
// a click going nowhere ("like a black box", Peter, 2026-11-25). The
// hint appears only after a short delay (no flicker on fast answers) and
// then stays long enough to be read.
//
// Stammdaten.melden()  - in a page that changed master data.
// Stammdaten.auffrischen({
//   adresse:  JSON address to fetch,
//   felder:   the select fields locked while loading,
//   hinweis:  element shown while loading (optional),
//   aufbauen: function (daten) building the lists again,
// })
// Stammdaten.neuAufbauen(select, platzhalter, fuellen) - empties a select,
//   puts back the placeholder option (or none), lets fuellen(select,
//   werte) add options and note their values, and keeps the earlier
//   choice if it still exists.
window.Stammdaten = (function () {
  var KANAL = "filament-depot-stammdaten";
  var ZEIGE_VERZOEGERUNG_MS = 150;
  var MINDEST_ANZEIGEDAUER_MS = 400;

  function melden() {
    try { new BroadcastChannel(KANAL).postMessage(true); } catch (e) { /* old browser: switching back still refreshes */ }
  }

  function neuAufbauen(select, platzhalter, fuellen) {
    var bisher = select.value;
    var werte = [];
    select.innerHTML = "";
    if (platzhalter) select.appendChild(platzhalter);
    fuellen(select, werte);
    if (bisher && werte.indexOf(bisher) !== -1) {
      select.value = bisher;
    } else if (platzhalter) {
      platzhalter.selected = true;
    }
  }

  function auffrischen(opts) {
    var felder = Array.prototype.filter.call(opts.felder, Boolean);
    if (!felder.length) return;

    function sperren(gesperrt) {
      felder.forEach(function (feld) { feld.disabled = gesperrt; });
      if (opts.hinweis) opts.hinweis.hidden = !gesperrt;
    }

    function laden() {
      var zeigtHinweis = false;
      var gezeigtUm = 0;
      var zeigeTimer = setTimeout(function () {
        zeigtHinweis = true;
        gezeigtUm = Date.now();
        sperren(true);
      }, ZEIGE_VERZOEGERUNG_MS);

      fetch(opts.adresse)
        .then(function (antwort) { return antwort.json(); })
        .then(opts.aufbauen)
        .catch(function () {
          // Only a convenience - if it fails, the lists built on load stay.
        })
        .finally(function () {
          clearTimeout(zeigeTimer);
          if (!zeigtHinweis) return;
          var rest = MINDEST_ANZEIGEDAUER_MS - (Date.now() - gezeigtUm);
          if (rest > 0) setTimeout(function () { sperren(false); }, rest);
          else sperren(false);
        });
    }

    window.addEventListener("focus", laden);
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "visible") laden();
    });
    // As soon as another tab really changed something - in addition to
    // switching back, in case a message gets lost once.
    try {
      opts.kanal = new BroadcastChannel(KANAL);
      opts.kanal.onmessage = laden;
    } catch (e) { /* see melden */ }
  }

  return { melden: melden, auffrischen: auffrischen, neuAufbauen: neuAufbauen };
})();
