// Default location of this device (Einstellungen -> Vorbelegung, E-43).
// It lives in the browser, not in the database: every device has its own.
// One place for reading, saving and preselecting it (O-92) - before,
// eight pages each had their own copy, with different fallbacks.
// Loaded in the <head> of every page (base.html).
(function () {
  "use strict";
  var SCHLUESSEL = "standardStandort";

  function lesen() {
    try {
      return localStorage.getItem(SCHLUESSEL) || null;
    } catch (e) {
      return null; // storage blocked - as if nothing was set
    }
  }

  // Throws if the browser refuses to store - the caller says so.
  function setzen(id) {
    if (id) localStorage.setItem(SCHLUESSEL, id);
    else localStorage.removeItem(SCHLUESSEL);
  }

  function hatOption(auswahl, wert) {
    return !!(wert && auswahl && auswahl.querySelector('option[value="' + CSS.escape(wert) + '"]'));
  }

  // Selects the default location in a selection list, if it is offered
  // there. With change: true the list's "change" listeners learn about it
  // (a value set by script does not fire the event). Returns whether it
  // was selected.
  function vorbelegen(auswahl, optionen) {
    var standard = lesen();
    if (!hatOption(auswahl, standard)) return false;
    auswahl.value = standard;
    if (optionen && optionen.change) auswahl.dispatchEvent(new Event("change"));
    return true;
  }

  // Pages that show one location (stock overview, summary): without
  // location_id in the address, reload with the default location - or,
  // without one, with the first location of the visible list.
  function inAdresseErgaenzen(auswahl) {
    if (!auswahl || new URLSearchParams(location.search).has("location_id")) return;
    var wert = lesen();
    if (!hatOption(auswahl, wert)) {
      var erste = auswahl.querySelector('option[value]:not([value=""])');
      wert = erste ? erste.value : null;
    }
    if (!wert) return;
    var ziel = new URL(location.href);
    ziel.searchParams.set("location_id", wert);
    location.replace(ziel.toString());
  }

  window.StandardStandort = {
    lesen: lesen,
    setzen: setzen,
    vorbelegen: vorbelegen,
    inAdresseErgaenzen: inAdresseErgaenzen
  };
})();
