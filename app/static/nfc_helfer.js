// The NFC PC helper (USB reader at the PC, O-38/E-174-E-178): its address
// and the status request, in one place (O-92). Used by the badge in the
// header (base.html), the reader of a page (nfc_leser.js), the settings
// overview and the helper's own settings page. Loaded only while the NFC
// module is on.
//
// NfcHelfer.ADRESSE  - where the helper listens.
// NfcHelfer.status() - promise of its answer ({bereit, leser, version}),
//                      rejected when it does not answer in time (not
//                      installed or not started), and rejected with the
//                      message "nicht_freigegeben" when it runs but has
//                      not released this address yet (O-90).
// NfcHelfer.freigabeLink() - the link that asks the helper to release
//                      the address of this page.
// NfcHelfer.VERSION  - the helper version this app expects; must match
//                      HELFER_VERSION in nfc-pc-helfer/nfc_pc_helfer.py.
// NfcHelfer.veraltet(daten) - true when a helper answers with another
//                      version (an old .exe still running).
window.NfcHelfer = (function () {
  // The port must match the default in nfc-pc-helfer/nfc_pc_helfer.py.
  var ADRESSE = "http://127.0.0.1:51823";
  // A helper on this PC answers at once; waiting longer only delays the
  // "nicht verfügbar" for everyone without one.
  var STATUS_TIMEOUT_MS = 800;
  var VERSION = "7";

  function status() {
    var zeitueberschreitung = new Promise(function (_, reject) {
      setTimeout(function () { reject(new Error("timeout")); }, STATUS_TIMEOUT_MS);
    });
    return Promise.race([fetch(ADRESSE + "/status"), zeitueberschreitung])
      .then(function (antwort) { return antwort.json(); })
      .then(function (daten) {
        // Everyone who only asks "can I use it?" treats this like "not
        // there"; the helper's settings page offers the release.
        if (daten.freigegeben === false) throw new Error("nicht_freigegeben");
        return daten;
      });
  }

  function freigabeLink() {
    // Own URL scheme of the helper; it asks in a dialog before it
    // notes the address (nfc-pc-helfer/nfc_pc_helfer.py, adresse_freigeben).
    return "nfc-pc-helfer:freigeben/" + encodeURIComponent(location.origin);
  }

  function nichtFreigegeben(fehler) {
    return !!fehler && fehler.message === "nicht_freigegeben";
  }

  function veraltet(daten) {
    return !!daten && !!daten.version && daten.version !== VERSION;
  }

  return {
    ADRESSE: ADRESSE, VERSION: VERSION, status: status, freigabeLink: freigabeLink,
    nichtFreigegeben: nichtFreigegeben, veraltet: veraltet
  };
})();
