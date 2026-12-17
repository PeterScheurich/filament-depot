// Checks that run inside the page, in a real browser (called from
// tests/test_seitenpruefung.py). Returns a list of findings:
//   { regel, signatur, detail, kopf }
// "signatur" names the kind of element without ids or texts that change
// with the data, so the same finding is recognised again on the next run.
//
// optionen.teil selects what is checked:
//   "kontrast" - text contrast of everything visible (WCAG 1.4.3)
//   "struktur" - names of controls, headings, language, small targets,
//                internal reference numbers in visible text, fields of
//                one kind that look different (E-276), buttons that
//                look different, content width, way back, numbers in
//                tables (E-277)
//   "mobil"    - only meaningful at phone width: page wider than the
//                screen, touch targets below 44 px (E-51)
(optionen) => {
  const funde = [];

  function signatur(el) {
    let s = el.tagName.toLowerCase();
    const typ = el.getAttribute("type");
    if ((el.tagName === "INPUT" || el.tagName === "BUTTON") && typ) s += "[type=" + typ + "]";
    const klassen = Array.from(el.classList).sort().join(".");
    if (klassen) s += "." + klassen;
    const name = el.getAttribute("name");
    if (name) s += "[name=" + name + "]";
    if (el.id && !/\d/.test(el.id)) s += "#" + el.id;
    const umfeld = el.parentElement && el.parentElement.closest("[class]");
    if (umfeld) s = "." + umfeld.classList[0] + " " + s;
    return s;
  }

  function melde(regel, el, detail) {
    funde.push({
      regel: regel,
      signatur: typeof el === "string" ? el : signatur(el),
      detail: String(detail === undefined ? "" : detail),
      // Part of the header every page shares: counted once, not per page.
      kopf: typeof el !== "string" && !!el.closest("header.app-header"),
    });
  }

  function sichtbar(el) {
    const r = el.getBoundingClientRect();
    if (r.width <= 1 || r.height <= 1) return false; // also: visually hidden (.sr-only)
    const stil = getComputedStyle(el);
    return stil.visibility !== "hidden" && stil.display !== "none";
  }

  function kurztext(el) {
    return (el.textContent || el.value || "").replace(/\s+/g, " ").trim().slice(0, 40);
  }

  // --- contrast -------------------------------------------------------

  function farbe(text) {
    const z = text.match(/[\d.]+/g).map(Number);
    return { r: z[0], g: z[1], b: z[2], a: z.length > 3 ? z[3] : 1 };
  }

  function helligkeit(c) {
    const k = [c.r, c.g, c.b].map(function (v) {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2];
  }

  function ueberlagern(oben, unten) {
    return {
      r: oben.r * oben.a + unten.r * (1 - oben.a),
      g: oben.g * oben.a + unten.g * (1 - oben.a),
      b: oben.b * oben.a + unten.b * (1 - oben.a),
      a: 1,
    };
  }

  // Background actually behind an element: the nearest opaque colour, with
  // all half-transparent layers above it mixed in. null if a gradient or
  // picture is involved - that cannot be reduced to one colour.
  function hintergrund(el) {
    const schichten = [];
    let basis = null;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const stil = getComputedStyle(e);
      if (stil.backgroundImage !== "none") return null;
      const c = farbe(stil.backgroundColor);
      if (c.a >= 1) {
        basis = c;
        break;
      }
      if (c.a > 0) schichten.push(c);
    }
    if (!basis) {
      // Nothing opaque up to <html>: the browser's canvas, which follows
      // the colour scheme in use.
      basis = getComputedStyle(document.documentElement).colorScheme.indexOf("dark") === 0 ||
        (getComputedStyle(document.documentElement).colorScheme.indexOf("dark") > 0 &&
          matchMedia("(prefers-color-scheme: dark)").matches)
        ? { r: 18, g: 18, b: 18, a: 1 }
        : { r: 255, g: 255, b: 255, a: 1 };
    }
    for (let i = schichten.length - 1; i >= 0; i--) basis = ueberlagern(schichten[i], basis);
    return basis;
  }

  function kontrast(el) {
    const bg = hintergrund(el);
    if (!bg) return null;
    let deckkraft = 1;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      deckkraft *= parseFloat(getComputedStyle(e).opacity);
    }
    const roh = farbe(getComputedStyle(el).color);
    const vg = ueberlagern({ r: roh.r, g: roh.g, b: roh.b, a: roh.a * deckkraft }, bg);
    const h1 = helligkeit(vg);
    const h2 = helligkeit(bg);
    return (Math.max(h1, h2) + 0.05) / (Math.min(h1, h2) + 0.05);
  }

  function kontrast_pruefen() {
    const kandidaten = new Set();
    document.querySelectorAll("body *").forEach(function (el) {
      if (["SCRIPT", "STYLE", "OPTION", "OPTGROUP"].indexOf(el.tagName) >= 0) return;
      const eigener_text = Array.prototype.some.call(el.childNodes, function (k) {
        return k.nodeType === 3 && k.textContent.trim().length > 0;
      });
      const feld = ["INPUT", "SELECT", "TEXTAREA"].indexOf(el.tagName) >= 0 && el.type !== "hidden" &&
        ["checkbox", "radio", "color", "file", "range"].indexOf(el.type) < 0;
      if (eigener_text || feld) kandidaten.add(el);
    });
    kandidaten.forEach(function (el) {
      if (!sichtbar(el) || el.closest("[disabled], [aria-disabled=true]")) return;
      const wert = kontrast(el);
      if (wert === null) return;
      const stil = getComputedStyle(el);
      const groesse = parseFloat(stil.fontSize);
      const fett = parseInt(stil.fontWeight, 10) >= 700;
      const grenze = groesse >= 24 || (groesse >= 18.66 && fett) ? 3 : 4.5;
      // Compare what is shown (two decimals), so 4.498 does not count as 4.5.
      if (Math.round(wert * 100) / 100 < grenze) {
        melde("kontrast", el, (Math.round(wert * 100) / 100) + ":1 statt " + grenze + ":1 – „" + kurztext(el) + "“");
      }
    });
  }

  // --- structure ------------------------------------------------------

  function zugaenglicher_name(el) {
    const label = el.getAttribute("aria-label");
    if (label && label.trim()) return label;
    const verweis = el.getAttribute("aria-labelledby");
    if (verweis) {
      const text = verweis.split(/\s+/).map(function (id) {
        const ziel = document.getElementById(id);
        return ziel ? ziel.textContent : "";
      }).join(" ").trim();
      if (text) return text;
    }
    if (el.labels && el.labels.length) {
      const text = Array.from(el.labels).map(function (l) { return l.textContent; }).join(" ").trim();
      if (text) return text;
    }
    const ist_feld = ["INPUT", "SELECT", "TEXTAREA"].indexOf(el.tagName) >= 0;
    if (!ist_feld) {
      const text = el.textContent.trim();
      if (text) return text;
      const bild = el.querySelector("img[alt], svg[aria-label]");
      if (bild) return bild.getAttribute("alt") || bild.getAttribute("aria-label") || "";
    } else if (el.tagName === "INPUT" && ["submit", "button", "reset"].indexOf(el.type) >= 0 && el.value) {
      return el.value;
    }
    const titel = el.getAttribute("title");
    return titel && titel.trim() ? titel : "";
  }

  const BEDIENBAR = "a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button]";

  // The area a pointer can hit: for a checkbox or radio button inside its
  // label that is the whole label.
  function trefferflaeche(el) {
    if (el.tagName === "INPUT" && (el.type === "checkbox" || el.type === "radio")) {
      const umschliessend = el.closest("label");
      if (umschliessend) return umschliessend.getBoundingClientRect();
    }
    return el.getBoundingClientRect();
  }

  // A link inside running text is exempt from the minimum target size
  // (WCAG 2.5.8, exception "inline").
  function im_fliesstext(el) {
    if (el.tagName !== "A" || !el.parentElement) return false;
    const umgebung = el.parentElement.textContent.replace(/\s+/g, " ").trim();
    return umgebung.length > el.textContent.replace(/\s+/g, " ").trim().length + 3;
  }

  function struktur_pruefen() {
    if (!document.documentElement.getAttribute("lang")) melde("sprache", "html", "lang fehlt");

    const h1 = document.querySelectorAll("h1").length;
    if (h1 !== 1) melde("ueberschriften", "h1", h1 + " Hauptüberschriften statt genau einer");
    let vorige = 0;
    document.querySelectorAll("main h1, main h2, main h3, main h4, main h5, main h6").forEach(function (h) {
      const ebene = parseInt(h.tagName[1], 10);
      if (vorige && ebene > vorige + 1) {
        melde("ueberschriften", "h" + vorige + "→h" + ebene, "Ebene übersprungen vor „" + kurztext(h) + "“");
      }
      vorige = ebene;
    });

    document.querySelectorAll(BEDIENBAR).forEach(function (el) {
      if (!sichtbar(el)) return;
      if (!zugaenglicher_name(el).trim()) {
        melde("ohne-namen", el, el.getAttribute("placeholder") ? "nur Platzhaltertext" : "weder Beschriftung noch aria-label");
      }
      const r = trefferflaeche(el);
      if ((r.width < 24 || r.height < 24) && !im_fliesstext(el)) {
        melde("flaeche-unter-24", el, Math.round(r.width) + "×" + Math.round(r.height) + " px");
      }
    });

    document.querySelectorAll("label[for]").forEach(function (l) {
      const ziel = document.getElementById(l.getAttribute("for"));
      if (!ziel || ["INPUT", "SELECT", "TEXTAREA", "BUTTON", "METER", "OUTPUT", "PROGRESS"].indexOf(ziel.tagName) < 0) {
        melde("beschriftung-ohne-feld", "label[for=" + l.getAttribute("for").replace(/\d+/g, "N") + "]", kurztext(l));
      }
    });

    const gesehen = {};
    document.querySelectorAll("[id]").forEach(function (el) {
      if (gesehen[el.id]) melde("doppelte-id", "#" + el.id.replace(/\d+/g, "N"), "");
      gesehen[el.id] = true;
    });

    // Fields of one kind look alike on a page (E-276): the field is a
    // building block, its look must not depend on the container it is
    // in. A field that is locked (E-259) looks different on purpose, and
    // so does the preview of a colour scheme (E-282): it is `inert` - only
    // shown, never used - and drawn in the colours of that scheme.
    const arten = {};
    document.querySelectorAll("input:not([type=hidden]):not([type=checkbox]):not([type=radio]), select, textarea").forEach(function (el) {
      if (!sichtbar(el) || el.disabled || el.closest("[inert]")) return;
      const typ = (el.getAttribute("type") || "text").toLowerCase();
      let art = el.tagName.toLowerCase();
      if (art === "input") art = ["text", "search", "url", "email", "password", "tel"].indexOf(typ) >= 0 ? "input[text]" : "input[type=" + typ + "]";
      if (art === "select" && el.multiple) art = "select[multiple]";
      const s = getComputedStyle(el);
      let aussehen = [s.backgroundColor, s.borderTopStyle, s.borderTopWidth, s.borderTopColor,
        s.borderTopLeftRadius, s.paddingTop, s.paddingLeft, s.fontSize, s.color].join(" ");
      if (art === "input[type=number]") aussehen += " breite " + Math.round(el.getBoundingClientRect().width);
      (arten[art] = arten[art] || {})[aussehen] = (arten[art][aussehen] || []).concat([el]);
    });
    Object.keys(arten).forEach(function (art) {
      const varianten = Object.keys(arten[art]);
      if (varianten.length < 2) return;
      // Reported at the rarest look - that is usually the odd one out.
      varianten.sort(function (a, b) { return arten[art][a].length - arten[art][b].length; });
      melde("felder-uneinheitlich", arten[art][varianten[0]][0], varianten.length + " Varianten von " + art + ": " + varianten.join(" | "));
    });

    // Buttons look alike (E-254, E-277): a real <button> and a link that
    // looks like one must not differ in font, face or border - a <button>
    // otherwise keeps the browser's own font (Arial next to the page's).
    // Exempt on purpose: locked (E-259), the ones that look like a link and
    // the symbols of the menu (oberflaeche.md, "Keine Knopf-Fläche"), and
    // the preview of a colour scheme (`inert`, E-282).
    const knopfarten = {};
    document.querySelectorAll("button, a.button, input[type=submit]").forEach(function (el) {
      if (!sichtbar(el) || el.disabled || el.matches(".gesperrt, .knopf-als-link, .icon-nav-link") || el.closest("[inert]")) return;
      const s = getComputedStyle(el);
      const aussehen = [s.fontFamily, s.fontSize, s.fontWeight, s.backgroundColor,
        s.borderTopStyle, s.borderTopWidth, s.borderTopColor, s.borderTopLeftRadius, s.color].join(" | ");
      knopfarten[aussehen] = (knopfarten[aussehen] || []).concat([el]);
    });
    const knopfvarianten = Object.keys(knopfarten);
    if (knopfvarianten.length > 1) {
      knopfvarianten.sort(function (a, b) { return knopfarten[a].length - knopfarten[b].length; });
      melde("knoepfe-uneinheitlich", knopfarten[knopfvarianten[0]][0], knopfvarianten.length + " Varianten: " + knopfvarianten.join(" ‖ "));
    }

    // The content width the user chose holds on every page (E-63) - no
    // page takes the full width on its own (lesson of 2026-11-13).
    const inhalt = document.querySelector("main");
    const gewaehlt = getComputedStyle(document.documentElement).getPropertyValue("--content-max-width").trim();
    if (inhalt && gewaehlt && gewaehlt !== "none" && getComputedStyle(inhalt).maxWidth !== gewaehlt) {
      melde("inhaltsbreite", "main", "max-width " + getComputedStyle(inhalt).maxWidth + " statt " + gewaehlt);
    }

    // A page below a menu entry has the way back at the top (E-262). The
    // menu marks such a page with aria-current="true" (E-267).
    if (document.querySelector("header nav [aria-current=true]") && !document.querySelector("main .zurueck-link")) {
      melde("zurueck-fehlt", "main", "Seite unterhalb eines Menüpunkts ohne Zurück-Verweis");
    }

    // Numbers in a table stand right-aligned, and so does the head of
    // their column (E-272) - checked on the content, not on the class.
    document.querySelectorAll("table").forEach(function (tabelle) {
      const koepfe = tabelle.querySelectorAll("thead th");
      tabelle.querySelectorAll("tbody td").forEach(function (zelle) {
        if (!sichtbar(zelle)) return;
        const text = zelle.innerText.replace(/\s+/g, " ").trim();
        const zahl = /^-?\d[\d.,]*( ?(g|kg|%|mm|°C|mm\/s))?$/.test(text);
        const zahlenfeld = !text && zelle.querySelector("input[type=number]") && !zelle.querySelector("input:not([type=number]):not([type=hidden]), select, button, a");
        if (!zahl && !zahlenfeld) return;
        const kopf = koepfe[zelle.cellIndex];
        if (getComputedStyle(zelle).textAlign !== "right") melde("zahl-nicht-rechts", zelle, "„" + text + "“");
        else if (kopf && getComputedStyle(kopf).textAlign !== "right") melde("zahl-nicht-rechts", kopf, "Kopf „" + kurztext(kopf) + "“");
      });
    });

    // Internal decision numbers ("E-85", "O-59") do not belong in what
    // users read (O-70).
    const text = document.querySelector("main") ? document.querySelector("main").innerText : "";
    const kuerzel = text.match(/\b[EOA]-\d{1,3}[a-z]?\b/g) || [];
    Array.from(new Set(kuerzel)).forEach(function (k) { melde("internes-kuerzel", k, ""); });
  }

  // --- phone width ----------------------------------------------------

  function mobil_pruefen() {
    const breite = document.documentElement.clientWidth;
    if (document.documentElement.scrollWidth > breite + 1) {
      melde("ueberbreite", "html", "Seite " + document.documentElement.scrollWidth + " px breit bei " + breite + " px Bildschirm");
    }
    document.querySelectorAll("button, a.button, select, summary, input:not([type=hidden])").forEach(function (el) {
      if (!sichtbar(el)) return;
      const r = trefferflaeche(el);
      if (r.height < 44 || r.width < 44) {
        melde("flaeche-unter-44", el, Math.round(r.width) + "×" + Math.round(r.height) + " px");
      }
    });
  }

  if (optionen.teil === "kontrast") kontrast_pruefen();
  if (optionen.teil === "struktur") struktur_pruefen();
  if (optionen.teil === "mobil") mobil_pruefen();
  return funde;
}
