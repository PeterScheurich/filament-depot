// Fills the placeholders of a text in the language of the page:
// Texte.fuellen("{anzahl} von {gesamt}", {anzahl: 3, gesamt: 9}).
// One piece for every script (O-92 - before that each place had its own
// .replace calls). A placeholder without a value stays as it is, so a
// missing value is noticed instead of silently disappearing.
window.Texte = {
  fuellen: function (text, werte) {
    return String(text).replace(/\{([a-z_]+)\}/g, function (ganz, platzhalter) {
      return werte && platzhalter in werte ? werte[platzhalter] : ganz;
    });
  },
};
