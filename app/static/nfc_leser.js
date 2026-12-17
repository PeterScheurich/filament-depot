// Reading and writing NFC tags - one piece for every page that does it
// (E-278): the roll page writes a tag, the inventory page reads tags.
// Before E-278 this lived only inside rolle.html.
//
// Two ways, chosen by what the device can do:
//   - Web NFC (smartphone, Chrome under Android, only over https)
//   - USB NFC reader on the PC via the local helper program
//     (nfc-pc-helfer/, O-38/E-174)
//
// A page calls NfcLeser.einrichten({...}) with its own button, hint and
// texts; once a way is ready, `bereit(weg)` is called with that way. A way
// offers lesen() (one tag, returns its tag ID), schreiben(url, tagId),
// leeren() (erases the tag just read, E-293) and
// dauerlesen(beiTag, beiFehler), which keeps reading until the returned
// function is called; beiTag(tagId, adresse) also gets the address on the
// tag (E-279: it shows which installation wrote it; null when unknown,
// e.g. from a USB helper older than version 3).
//
// The texts come from the page (rendered by Jinja in its language), see
// app/templates/_nfc_leser.html for the keys.
window.NfcLeser = (function () {
  // Address and status request of the USB helper: nfc_helfer.js.
  var HELFER_URL = NfcHelfer.ADRESSE;
  var ERWARTETE_HELFER_VERSION = NfcHelfer.VERSION;
  var NEUSTART_PRUEF_INTERVALL_MS = 1500;
  var NEUSTART_MAX_VERSUCHE = 14; // about 21 seconds
  // Pause after a tag was read by the USB reader, before it reads again -
  // a tag still lying on the reader is otherwise read without a break.
  var USB_PAUSE_NACH_TAG_MS = 800;

  // A text with its placeholders filled: text(texte, "usb_gefunden", {leser: "x"})
  function text(texte, name, werte) {
    return Texte.fuellen(texte[name], werte);
  }

  // The text record of a tag (its tag ID, E-61) or its URL record (the
  // address of the roll).
  function eintragLesen(message, art) {
    for (var i = 0; i < message.records.length; i++) {
      var eintrag = message.records[i];
      if (eintrag.recordType === art) {
        try {
          return new TextDecoder(eintrag.encoding || "utf-8").decode(eintrag.data);
        } catch (e) {}
      }
    }
    return null;
  }
  function tagIdAusNachricht(message) { return eintragLesen(message, "text"); }
  function adresseAusNachricht(message) { return eintragLesen(message, "url"); }

  // Way 1: Web NFC (smartphone, Android/Chrome).
  function webNfcWeg(texte) {
    return {
      art: "web",
      haltenHinweis: texte.web_halten,
      schreibenHinweis: texte.web_schreiben,
      lesen: function () {
        var ndef = new NDEFReader();
        this._ndef = ndef;
        return new Promise(function (resolve, reject) {
          ndef.scan().catch(reject);
          ndef.addEventListener("readingerror", function () {
            reject(new Error(texte.tag_nicht_lesbar));
          });
          ndef.addEventListener("reading", function (event) {
            resolve(tagIdAusNachricht(event.message));
          }, { once: true });
        });
      },
      schreiben: function (url, tagId) {
        return this._ndef.write({
          records: [
            { recordType: "url", data: url },
            { recordType: "text", data: tagId },
          ],
        });
      },
      // Erase (E-293): one empty record, as the phone itself does it.
      // Right after lesen(), on the same tap, like schreiben().
      leeren: function () {
        return this._ndef.write({ records: [{ recordType: "empty" }] });
      },
      // Every tap counts - the phone reports a tag once per tap. The
      // reader is kept, so beiTag may write to the tag just read
      // (schreiben(), "Tags umschreiben", E-295).
      dauerlesen: function (beiTag, beiFehler) {
        var ndef = new NDEFReader();
        this._ndef = ndef;
        var abbruch = new AbortController();
        ndef.addEventListener("readingerror", function () {
          beiFehler(new Error(texte.tag_nicht_lesbar), false);
        });
        ndef.addEventListener("reading", function (event) {
          beiTag(tagIdAusNachricht(event.message), adresseAusNachricht(event.message));
        });
        ndef.scan({ signal: abbruch.signal }).catch(function (fehler) {
          if (!abbruch.signal.aborted) beiFehler(fehler, true);
        });
        return function () { abbruch.abort(); };
      },
    };
  }

  // Way 2: USB NFC reader on the PC via the local helper (O-38/E-174) -
  // a standalone program that has to be started by itself (see
  // nfc-pc-helfer/README.md). Fallback where Web NFC does not work, e.g.
  // desktop browser or iPhone.
  function usbLeserWeg(texte) {
    function einmalLesen() {
      return fetch(HELFER_URL + "/lesen", { method: "POST" }).then(function (response) {
        // 408: the helper waited 15 seconds and no tag came.
        if (response.status === 408) return { keinTag: true };
        if (!response.ok) throw new Error(texte.usb_lesen_fehler);
        return response.json();
      });
    }
    return {
      art: "usb",
      haltenHinweis: texte.usb_halten,
      schreibenHinweis: texte.usb_schreiben,
      lesen: function () {
        return einmalLesen().then(function (daten) {
          if (daten.keinTag) throw new Error(texte.usb_lesen_fehler);
          return daten.vorhandene_id;
        });
      },
      schreiben: function (url, tagId) {
        return fetch(HELFER_URL + "/schreiben", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: url, tag_id: tagId }),
        }).then(function (response) {
          if (!response.ok) throw new Error(texte.usb_schreiben_fehler);
        });
      },
      // Erase (E-293) - needs helper version 5; an older one answers 404.
      leeren: function () {
        return fetch(HELFER_URL + "/leeren", { method: "POST" }).then(function (response) {
          if (!response.ok) throw new Error(texte.usb_leeren_fehler);
        });
      },
      // Asks the helper again and again. A tag that stays on the reader
      // is reported only once, until another one is put on. If beiTag
      // returns a promise (e.g. it writes the tag, E-295), reading goes
      // on only after it - reading and writing never meet at the reader.
      dauerlesen: function (beiTag, beiFehler) {
        var beendet = false;
        var letzte = null;
        (function schleife() {
          if (beendet) return;
          einmalLesen()
            .then(function (daten) {
              if (beendet) return;
              if (daten.keinTag) { schleife(); return; }
              var tagId = daten.vorhandene_id;
              var fertig = null;
              if (tagId !== letzte) {
                letzte = tagId;
                fertig = beiTag(tagId, daten.adresse || null);
              }
              return Promise.resolve(fertig).catch(function () {}).then(function () {
                setTimeout(schleife, USB_PAUSE_NACH_TAG_MS);
              });
            })
            .catch(function (fehler) {
              if (!beendet) beiFehler(fehler, true);
            });
        })();
        return function () { beendet = true; };
      },
    };
  }

  var helferStatusAbfragen = NfcHelfer.status;

  // Finds the way this device can use and prepares the page for it.
  // opts: knopf, hinweis (elements of the page), texte, bereit(weg).
  // The three elements of _nfc_leser.html are found by their IDs.
  function einrichten(opts) {
    var knopf = opts.knopf;
    var hinweis = opts.hinweis;
    var texte = opts.texte;
    var neustartKnopf = document.getElementById("usb-helfer-neustart-knopf");
    var einrichtenLink = document.getElementById("usb-helfer-einrichten-link");
    var httpsLink = document.getElementById("nfc-https-hilfe-link");

    if ("NDEFReader" in window) {
      opts.bereit(webNfcWeg(texte));
      return;
    }

    // Android phone without https: the browser hides Web NFC (O-82). Say
    // why and where to read on; the USB helper belongs to a PC, so its
    // two ways are not offered here. Same condition as in base.html.
    if (!window.isSecureContext && /Android/i.test(navigator.userAgent)) {
      hinweis.textContent = texte.nfc_braucht_https;
      knopf.disabled = true;
      if (httpsLink) httpsLink.hidden = false;
      return;
    }

    var bereitGemeldet = false;
    function alsBereitAnzeigen(daten) {
      hinweis.textContent = text(texte, "usb_gefunden", { leser: daten.leser });
      // Version note (feedback from Peter, 2026-11-26) - purely
      // informative, does not block use.
      if (daten.version && daten.version !== ERWARTETE_HELFER_VERSION) {
        hinweis.textContent += " " + text(texte, "usb_version", { ist: daten.version, soll: ERWARTETE_HELFER_VERSION });
      }
      if (neustartKnopf) neustartKnopf.hidden = true;
      if (einrichtenLink) einrichtenLink.hidden = true;
      knopf.disabled = false;
      if (!bereitGemeldet) {
        bereitGemeldet = true;
        opts.bereit(usbLeserWeg(texte));
      }
      // The header badge (base.html) checks by itself; it would not
      // notice a change of state from here otherwise (Peter, 2026-11-26).
      if (window.nfcBadgeAktualisieren) window.nfcBadgeAktualisieren(daten);
    }

    function pruefenUndReagieren() {
      return helferStatusAbfragen()
        .then(function (daten) {
          if (!daten.bereit) {
            // The service runs, only no reader is plugged in - a restart
            // would not help, just plug one in.
            hinweis.textContent = texte.usb_kein_leser;
            if (neustartKnopf) neustartKnopf.hidden = true;
            if (einrichtenLink) einrichtenLink.hidden = true;
            if (window.nfcBadgeAktualisieren) window.nfcBadgeAktualisieren(daten);
            return;
          }
          alsBereitAnzeigen(daten);
        })
        .catch(function (fehler) {
          if (NfcHelfer.nichtFreigegeben(fehler)) {
            // Runs, but does not know this address yet (O-90): a restart
            // would not help - the release is on the helper's page.
            hinweis.textContent = texte.usb_nicht_freigegeben;
            if (neustartKnopf) neustartKnopf.hidden = true;
            if (einrichtenLink) einrichtenLink.hidden = false;
            return;
          }
          // The service does not answer - never set up, or ended (e.g. no
          // reader at Windows start, O-38/E-174). Offer both ways.
          hinweis.textContent = texte.nfc_nicht_unterstuetzt;
          if (neustartKnopf) neustartKnopf.hidden = false;
          if (einrichtenLink) einrichtenLink.hidden = false;
          if (window.nfcBadgeAktualisieren) window.nfcBadgeAktualisieren({ bereit: false });
        });
    }

    if (neustartKnopf) {
      neustartKnopf.addEventListener("click", function () {
        hinweis.setAttribute("role", "status");
        // Own URL scheme, registered when the .exe is set up (O-38/E-174);
        // the browser asks once before it starts the local program.
        location.href = "nfc-pc-helfer:start";
        neustartKnopf.disabled = true;
        neustartKnopf.textContent = texte.wird_gestartet;
        hinweis.textContent = texte.warte_auf_helfer;
        var versuch = 0;
        (function pruefenSchleife() {
          versuch++;
          helferStatusAbfragen()
            .then(function (daten) {
              if (daten.bereit) {
                neustartKnopf.disabled = false;
                neustartKnopf.textContent = texte.helfer_erneut_starten;
                alsBereitAnzeigen(daten);
                return;
              }
              weiterOderAufgeben();
            })
            .catch(weiterOderAufgeben);

          function weiterOderAufgeben() {
            if (versuch < NEUSTART_MAX_VERSUCHE) {
              setTimeout(pruefenSchleife, NEUSTART_PRUEF_INTERVALL_MS);
              return;
            }
            neustartKnopf.disabled = false;
            neustartKnopf.textContent = texte.helfer_erneut_starten;
            hinweis.textContent = texte.helfer_antwortet_nicht;
          }
        })();
      });
    }

    hinweis.textContent = texte.pruefe_leser;
    knopf.disabled = true;
    pruefenUndReagieren();
  }

  // The start/stop button of a page that reads tags one after another
  // (roll list, inventory, rewriting tags; O-92 - before that each page
  // carried its own copy). One click starts reading and turns the button
  // into "stop", the next click stops it. A final error stops by itself.
  // opts: weg, knopf, hinweis, startText, stoppText,
  //   beiTag(tagId, adresse, steuerung) - may return a promise; the USB
  //     helper reads on only after it (E-295),
  //   beiFehler(fehler) - shows the error,
  //   beimStart() and beimStopp(vonHand) - page-specific extras (optional).
  // Returns the steuerung: stoppen(vonHand) stops reading and resets the
  // button; lesenBeenden() only stops reading, e.g. while a single tag is
  // still being handled.
  function knopfSteuern(opts) {
    var beenden = null;
    var steuerung = {
      lesenBeenden: function () {
        if (beenden) beenden();
        beenden = null;
      },
      stoppen: function (vonHand) {
        steuerung.lesenBeenden();
        opts.knopf.textContent = opts.startText;
        if (opts.beimStopp) opts.beimStopp(Boolean(vonHand));
      },
    };
    opts.knopf.addEventListener("click", function () {
      if (beenden) { steuerung.stoppen(true); return; }
      // From now on the hint answers this button - a screen reader
      // announces it (O-71).
      opts.hinweis.setAttribute("role", "status");
      opts.hinweis.textContent = opts.weg.haltenHinweis;
      opts.knopf.textContent = opts.stoppText;
      if (opts.beimStart) opts.beimStart();
      beenden = opts.weg.dauerlesen(
        function (tagId, adresse) { return opts.beiTag(tagId, adresse, steuerung); },
        function (fehler, endgueltig) {
          opts.beiFehler(fehler);
          if (endgueltig) steuerung.stoppen(false);
        }
      );
    });
    return steuerung;
  }

  // Which roll a tag belongs to (/tags/finden, module NFC): a promise of
  // the server's answer; rejected when the server cannot be asked.
  function tagFinden(tagId, adresse, fehlerText) {
    var abfrage = new URLSearchParams();
    abfrage.set("tag_id", tagId || "");
    if (adresse) abfrage.set("adresse", adresse);
    return fetch("/tags/finden?" + abfrage.toString(), { headers: { "Accept": "application/json" } })
      .then(function (antwort) {
        if (!antwort.ok) throw new Error(fehlerText);
        return antwort.json();
      });
  }

  return { einrichten: einrichten, text: text, knopfSteuern: knopfSteuern, tagFinden: tagFinden };
})();
