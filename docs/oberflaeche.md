# Oberfläche (UI/UX) – Filament Depot

Stand: 2026-11-13 · Phase 3. Abschnitte ohne „Entwurf“-Hinweis sind
bestätigt (E-Nr. nennt die Entscheidung).

## Grundstruktur / Navigation (bestätigt, E-42; geändert durch E-238)

> **Stand 2026-11-28:** Das Menü wird nach E-238 umgebaut – „Rolle
> aufrufen“ heißt „Rollen“ und ist gebaut, „Wareneingang“ ist als
> eigener Menüpunkt dazugekommen (E-239), „Katalog“ ist kein
> Menüpunkt mehr (E-243).
> Der Text unten beschreibt den Entwurf von E-42.

- **Startseite = Bestandsübersicht als Standard** (E-40), einstellbar je
  Gerät/Browser (A-55, E-41). Kein separates Dashboard.
- **Menü** (Module nur, wenn zugeschaltet, E-36):
  - **Bestand** (Start) – Liste der Sorten mit Bestand je Standort, Filter
    (A-63), Hinweise auf Mindestbestand-Unterschreitung (A-42) und offene
    Etiketten (A-21) direkt in der Liste.
  - **Rolle aufrufen** – von Hand aus einer Liste wählen (A-52); mit Modul
    NFC zusätzlich per Scan, mit Modul QR-Code später per Kamera.
  - **Etiketten** (Modul Etikettendruck) – Warteschlange „Etikett offen“,
    Export als CSV/Excel (A-21/A-22).
  - **Einstellungen** – Standorte, Mindestbestand/Nachbestellmenge (A-61),
    Module an/aus, Sprache/Oberfläche (Farben, hell/dunkel, Schriftgröße),
    Home-Assistant-Anbindung (Modul).
- **Sortenansicht** (Detail, aus der Bestandsübersicht angeklickt): zeigt die
  Sorte (Hersteller, Name, Farbe, Foto, A-67/A-68/A-69) und darunter die
  **Rollenansicht** mit allen Rollen dieser Sorte (A-70/A-71): Status,
  Restmenge, Standort, Etikett-Status, Lieferform.
- **Inventur** (A-72–A-74) ist kein eigener Menüpunkt, sondern eine Aktion
  je Standort: Knopf in der Bestandsübersicht (E-275). Mit dem Modul NFC
  liest die Inventurseite Tags selbst, wahlweise fortlaufend (E-278).
  Bei Standorten mit Lager wahlweise für ein Lager (E-279).
- **Umlagerung** (A-32) ist eine Aktion an der einzelnen Rolle, kein eigener
  Menüpunkt.

## Bestandsübersicht (bestätigt, E-43)

Filterleiste (Hersteller, Material, Farbe, Standort, A-63; wirkt
sofort, ohne Knopf, E-246) über einer
Tabelle mit **einer Zeile je Sorte und Standort**:

| Spalte | Inhalt |
|---|---|
| Farbfeld | Farbkreis, kräftiger Rahmen (E-44) |
| Sorte | Hersteller, Name/Material (Text, nie nur Farbe, A-67) |
| Standort | Name des Standorts |
| Bestand | Anzahl Rollen außer „verbraucht“ (A-62) |
| Mindest | Mindestbestand, inline editierbar (A-61) |
| Nachbest. | Nachbestellmenge, inline editierbar (A-61) |
| Hinweis | „⚠ Mindestbestand“ bei Unterschreitung (A-42) bzw. „N Etikett offen“ (A-21) |
| Aktionen | „+“/„–“ für den Bestand (A-65/A-66) |

Darunter ein Knopf „Neue Sorte“ (von Hand, A-03, oder aus dem Katalog, A-64).
„+“ legt eine neue Rolle „ohne Tag“ an; „–“ öffnet die Rollenauswahl zum
Ausbuchen (A-65/A-66, Details folgen bei der Rollenansicht).

## Rolle erfassen – Wareneingang (bestätigt, E-45/E-46/E-47)

Ein Formular: Sorte (suchen, aus Katalog übernehmen oder neu anlegen,
A-03/A-64), Standort, Lieferform Spule/Nachfüllung (A-05), Anzahl (Standard
1, E-45). Speichern legt je Rolle eine eigene ID an (A-06), Status
„verpackt“, Etikett-Status „Etikett offen“ (A-21), erhöht den Bestand der
Sorte am Standort um die Anzahl (A-08).

Direkt danach folgt eine **Ergebnisliste** mit den N neuen Rollen und ihren
IDs, als Checkliste nacheinander abzuarbeiten (E-46, A-09) – unabhängig vom
Erkennungsweg, sonst lässt sich keine der gleich aussehenden Rollen mehr
ihrer ID zuordnen:

- **Mit Modul NFC:** je Zeile ein Knopf „Tag jetzt beschreiben“ (A-07);
  erst nach dem Schreiben gilt die Zeile als erledigt.
- **Mit direktem Etikettendruck/QR-Code je Rolle** (sobald verfügbar, erste
  Version hat nur den CSV/Excel-Sammel-Export, A-21/A-22): ebenso eine
  Sofort-Aktion je Zeile, sobald diese Funktion gebaut wird.
- **Sonst:** die ID bleibt gut lesbar sichtbar, bis man die Zeile von Hand
  als erledigt markiert (z. B. nachdem die ID auf die Verpackung übertragen
  wurde). Endgültig lesbar wird die Rolle über das später gedruckte Etikett
  (A-21).

## Rollenansicht – Einzelrolle (bestätigt, E-47)

Erreichbar aus der Rollenliste einer Sorte (A-70), per NFC-Scan oder später
per QR-Code. Zeigt und erlaubt:

- **Sorte** als Überschrift (Link zur Sortenansicht), darunter die
  **ID** in normaler Textgröße (eineindeutige Kennung, A-06). Bis E-290
  war die ID die Überschrift und die Sorte klein darunter.
- **Status** (verpackt → in Nutzung → verbraucht, A-10) mit einer Aktion
  passend zum aktuellen Status: „Auspacken“ (→ in Nutzung, setzt Etikett
  automatisch wieder auf „offen“, A-13/A-23) bzw. „Verbraucht melden“
  (A-15; nicht umkehrbar, fragt deshalb vorher nach, E-248). Solange
  die Rolle „in Nutzung“ ist, führt „Wieder verpacken“ zurück zu
  „verpackt“ (E-249). Zeitpunkte je Status werden mitgeschrieben (A-17), aber nur klein
  angezeigt.
- **Restmenge**, Einheit Gramm/Prozent (A-16), direkt änderbar.
- **Standort**, mit Aktion „Umlagern“ (A-32).
- **Etikett-Status** offen/gedruckt (A-21/A-22).
- **Tag**: aktuelle Tag-ID oder „ohne Tag“, mit Aktion „Tag zuordnen“
  (Modul NFC) – auch für den Fall Nachfüllung auf eine vorhandene Spule
  (A-14: alte Rolle wird dabei „verbraucht“).

## Rollenliste einer Sorte (bestätigt, E-47, A-70)

Liste unterhalb der Sortenansicht: ID, Status (Badge), Standort, Restmenge,
Etikett-Status, Lieferform. Antippen öffnet die Rollenansicht.

## Gestaltung (bestätigt, E-48 bis E-52)

- **Responsive (E-48):** Unterhalb einer Bildschirmbreite werden
  Tabellenzeilen zu Karten (Beschriftung über dem Wert, volle Breite für
  +/- Flächen). Löst O-23 für alle datenreichen Tabellen, nicht nur die
  Bestandsübersicht.
- **Hell/Dunkel (E-49):** folgt zuerst der Geräteeinstellung
  (`prefers-color-scheme`), in den Einstellungen je Gerät/Browser übersteuerbar.
  Jedes mitgelieferte Schema hat eine feste Akzentfarbe; eigene Schemata
  mit eigener Akzentfarbe gibt es seit E-282. Dazu je eine Fassung mit hohem
  Kontrast („Hell, hoher Kontrast“, „Dunkel, hoher Kontrast“, E-280).
  Farbe, Schriftart und Gewichte stehen nur in den Variablen am Anfang
  von `style.css` – ein Schema ist ein weiterer Satz davon.
- **Schriftgröße (E-50):** vier feste Stufen (klein/normal/groß/sehr groß)
  in den Einstellungen, Basis-Schriftgröße, alles Weitere skaliert relativ
  dazu (rem). Zusätzlich bleibt Browser-Zoom möglich.
- **Barrierefreiheit (E-51):** Ziel WCAG 2.2 Stufe AA – Kontrast ≥ 4.5:1,
  vollständige Tastaturbedienbarkeit, sichtbarer Fokus, Formularfehler klar
  zugeordnet, Icon-Buttons beschriftet (für Screenreader), Tipp-Flächen ab
  ca. 44×44 px, Farbe nie alleiniger Informationsträger.
- **Mehrsprachigkeit (E-52):** Deutsch, Englisch und Leichte Sprache
  (E-306; nicht „Einfache Sprache“) als gleichrangige Optionen.
  Alle Texte über Übersetzungs-Schlüssel, einfache Textkataloge je Sprache.
  Wahl je Gerät/Browser gespeichert, wie Startseite/Hell-Dunkel/Schriftgröße.

### Regeln für Leichte Sprache (E-306)

Grundlage: Regeln des Netzwerks Leichte Sprache und DIN SPEC 33429.
Geschrieben nach diesen Regeln, **nicht** von einer Prüfgruppe geprüft –
die Hilfe sagt das, ein Gütesiegel gibt es nicht. Code-Kürzel der Sprache:
`de-leicht`; Hilfe unter `app/hilfe/de-leicht/`, Oberflächentexte (später)
in `app/sprachen/de-leicht.toml`.

- **Sätze:** kurz, ein Satz sagt eine Sache. Jeder Satz beginnt in einer
  neuen Zeile (in Markdown: eigener Absatz oder Zeilenumbruch).
- **Wörter:** bekannte, kurze Wörter. Für eine Sache immer dasselbe Wort.
  Ein Fachwort (Sorte, Rolle, Bestand, Standort, Tag, Modul …) wird beim
  ersten Vorkommen in jedem Kapitel erklärt.
- **„Tag“** (der NFC-Aufkleber) bleibt das Wort, weil es so auf den
  Knöpfen steht. Es klingt aber wie „der Tag“ im Kalender (Peter,
  2026-12-13). Deshalb beim ersten Vorkommen je Kapitel immer: was es
  ist (Aufkleber mit Chip), dass es Englisch ist, Aussprache „Täg“, und
  dass es nichts mit dem Tag im Kalender zu tun hat.
- **Lange Wörter** im eigenen Text mit Mediopunkt trennen:
  Filament·rolle, Mindest·bestand; nach dem Punkt klein weiter, bei Verben
  kein Punkt („einschalten“). **Nicht** in Namen, die so auf dem
  Bildschirm stehen – Knöpfe, Menüpunkte, Seitentitel stehen genau wie in
  der App, in „…“, damit man sie wiederfindet.
- **Grammatik:** aktiv statt Passiv, Verben statt Hauptwörter, kein
  Konjunktiv, kein Genitiv (lieber „von“), möglichst keine Verneinung.
- **Anrede:** „du“, wie überall in der App.
- **Zahlen** als Ziffern, keine Abkürzungen („zum Beispiel“ statt
  „z. B.“), keine Zeichen wie → oder ≥ im Text.
- **Schrift:** keine Kursivschrift; hervorheben nur mit **fett**, sparsam.
- **Aufbau:** kurze Überschriften; Schritte als nummerierte Liste;
  Aufzählungen als Liste statt im Satz. Ein Link sagt, wohin er führt.
- Keine internen Kürzel (E-…, O-…), wie in allen Texten der App.

Einstellungen (hell/dunkel, Schriftgröße, Sprache, Startseite) liegen alle
im Menüpunkt „Einstellungen“ (siehe Grundstruktur) und je Gerät/Browser
gespeichert, solange es keine Anmeldung gibt (A-90).

## Bausteine (Layout-Runde, Teil C; an einer Stelle festgelegt)

- **Knopf (E-254):** blau getönte Fläche, Rahmen in kräftigerem Blau,
  Text in der normalen Textfarbe; unter dem Zeiger etwas kräftiger.
  Gilt für jeden Knopf und jeden Link, der wie ein Knopf aussieht
  (Text- und Symbolknöpfe). Die Farben sind Variablen je Schema
  (`--button-bg`, `--button-bg-hover`, `--button-border` in
  `app/static/style.css`). Blau wie die Links: Was blau ist, lässt sich
  bedienen.
- **Feld (E-255):** Rahmen ohne Fläche, in einer eigenen Farbe
  (`--field-border`), die in beiden Schemata mindestens 3:1 gegen
  die Seite erreicht. Gilt für Eingabe-, Such- und Auswahlfelder.
  Trennlinien und Kartenränder behalten die hellere Linienfarbe
  (`--border-strong`). Das Aussehen hängt am Feld selbst, nie am
  Formular oder der Zeile drumherum; Zahlenfelder sind überall gleich
  breit. Die Seitenprüfung meldet Felder einer Art, die auf einer Seite
  verschieden aussehen (E-276).
- **Größe (E-256):** Knöpfe und Felder sind überall mindestens 44 px
  hoch, Symbolknöpfe auch 44 px breit – am PC wie am Smartphone. Ein
  Kästchen oder Auswahlpunkt wird zusammen mit seinem Text zur 44 px
  hohen Tippfläche. Die Größe ist eine Variable (`--target-size`).
  Die Klasse `ziel-44` bleibt nur für das, was weder Knopf noch Feld
  ist (allein stehender Link, Beschriftung um ein Kästchen).
- **Symbol (E-257):** eine eigene Zeichnung in der Farbe des Textes,
  22 px groß (wächst mit der Schriftgröße), auf jedem Gerät gleich –
  keine Zeichen aus der Schrift des Geräts mehr. Alle Symbole stehen
  an einer Stelle (`app/core/symbole.py`); eine Vorlage schreibt
  `{{ symbol("loeschen") }}`. Der Knopf trägt weiterhin seinen Namen
  (Tooltip und für Vorlesehilfen). Die Hilfe zeigt dieselben
  Zeichnungen.
- **Symbol oder Wort (E-258):** Ein Symbol steht nur dort, wo für ein
  Wort kein Platz ist – in der Zeile einer Liste oder Tabelle, in der
  Statuszeile der Rolle, neben der Überschrift des Dings, auf das es
  wirkt, und im Menü. Jedes Formular endet mit einem Wort
  („Speichern“, „Anlegen“ …). Ersetzt die Regel aus E-95.
- **Gesperrt (E-259):** Was es in dieser Installation nicht gibt
  (Modul aus), fehlt. Was es gibt, aber gerade oder für dieses Konto
  nicht geht, bleibt sichtbar und ist gesperrt: grauer gestrichelter
  Rahmen, keine Fläche, Text in der grauen Zweitfarbe – für Knopf, Feld
  und Verweis in ein Formular gleich. Der Grund steht als Satz dabei
  (Klasse `sperr-grund`, gestrichelte Linie links), das gesperrte
  Element verweist darauf. Für ein Konto „Nur lesen“ sperrt `base.html`
  an einer Stelle; ein Verweis oder Knopf, der sich dort nicht an seiner
  Adresse erkennen lässt, trägt `data-aendern`. Ausnahme: Die Knöpfe für
  den Status-Wechsel der Rolle wechseln mit dem Status.
- **Zustand in einer Tabelle (E-260):** Ja/Nein als Symbol – Haken für
  „da / erledigt“, leerer Kreis für „fehlt / offen“ –, mit seinem Namen
  als Tooltip und für Vorlesehilfen: `{{ zustand("offen", "Tag fehlt") }}`.
  Der Status der Rolle bleibt ein Wort.
- **Kopfbereich (E-261):** links das Zeichen der App in der Textfarbe,
  44×44 px, führt zur Startseite; kein Schriftzug.
- **Schrift (E-273):** vier Stufen – Titel, Abschnitt, Text,
  Nebeninfo (`--schrift-*`), keine weitere Größe. Text unter einer
  Überschrift ist Text in voller Farbe; grau und klein (`hint`) nur echte
  Nebeninfo. Tabellenköpfe und Kartentitel fett in Textfarbe.
- **Zahlen (E-272):** in Tabellen und Zahlenfeldern rechtsbündig (Klasse
  `zahl`).
- **Menü (E-267):** Der Punkt des Bereichs, in dem man ist, ist fett und
  unterstrichen und für Vorlesehilfen benannt (`aria-current`). Welche
  Seite zu welchem Punkt gehört, steht an einer Stelle (`menue_bereich`).
  Vor dem Menü steht der Sprunglink „Zum Inhalt springen“ (E-268).
- **Rollenseite (E-266):** Status und Restmenge zuerst, QR-Code als
  letzter Block – auf jedem Gerät dieselbe Reihenfolge.
- **Keine Knopf-Fläche haben** bewusst: das Abmelden-Symbol im Menü und
  Knöpfe, die wie ein Link aussehen (`.knopf-als-link`).

## Bedienregeln (Layout-Runde, Teil B; gelten auf jeder Seite)

- **Filter wirken sofort**, ohne Knopf (E-246).
- **Speichern per Knopf.** Jedes Formular auf einer eigenen Seite endet
  mit der Speichern-Leiste (`{{ speichern_leiste(...) }}`): Sie bleibt
  am unteren Fensterrand und meldet „Noch nicht gespeichert“ (E-247,
  E-263).
- **Darstellung wirkt sofort** (E-281): Was nur das Aussehen dieses
  Geräts ändert (Schema, Schriftgröße, Inhaltsbreite, Sprache), gilt
  ohne Knopf, sobald es gewählt ist – Seite „Darstellung“. Alles, was
  Daten sind, auch die Vorbelegung (Standard-Standort), bleibt beim
  Knopf. Eine Seite gehört immer ganz zu einer der beiden Arten.
- **Zurück** (`{{ zurueck(ziel, name) }}`) führt dorthin, woher man kam;
  `ziel` ist die feste Ebene höher, falls die Herkunft fehlt (E-262).
  Jede Seite unterhalb des Menüs hat diesen Verweis.
- **Löschen, das nicht geht, ist gesperrt** – verwendete Einträge in
  Listen, Rollen außerhalb von „verpackt“ (E-264).
- **Rückfrage** vor jedem Löschen und allem, was sich nicht rückgängig
  machen lässt – sonst nirgends (E-248, E-249).
- **Bearbeiten über den Stift ✏️** – in der Zeile eines Eintrags oder
  neben der Überschrift. Ein Name als Link führt nur zum Ansehen. Was
  sich anlegen lässt, lässt sich auch bearbeiten (E-250). Ausnahme:
  Verweise auf ein Postfach oder eine Regel führen direkt in deren
  Formular, weil es dafür keine Seite zum Ansehen gibt (E-251).
- **Ein Wort und ein Symbol je Aktion** (E-252): ✏️ Bearbeiten,
  💾 Speichern, 🗑 Löschen, ⎋ Abmelden; „Anlegen“ steht seit E-258
  immer als Wort. „Übernehmen“
  holt einen Vorschlag in ein Formular (gespeichert wird erst dort),
  „Erfassen“ legt Rollen an, „Einlesen“ holt Bestellmails in die
  offenen Positionen, „Verwerfen“ nimmt eine Position aus der Liste,
  ohne sie zu löschen.

## Wo jede Regel steht und was sie absichert (E-277)

Eine Regel für „jede Seite“ gilt erst, wenn sie im Code an **einer**
Stelle steht und ein Test merkt, wenn jemand an ihr vorbei baut. Diese
Tabelle zeigt beides. Fehlt eine Prüfung, steht das hier – nicht nur
im Gedächtnis.

„Seitenprüfung“ = `tests/seitenpruefung.js`, läuft auf jeder Seite aus
`tests/seiten.py` (Regelname in Anführungszeichen). Die übrigen Tests
liegen unter `tests/`.

| Regel | Steht an einer Stelle | Abgesichert durch |
|---|---|---|
| Knopf (E-254) | `style.css`: `.button, button` | `test_bausteine` (Fläche, Rahmen); Seitenprüfung „knoepfe-uneinheitlich“ |
| Keine Knopf-Fläche | `.knopf-als-link`, `.icon-nav-link` | als einzige Ausnahme in „knoepfe-uneinheitlich“ benannt – jeder andere Knopf muss gleich aussehen |
| Vorschau eines Farbschemas (E-282) | `inert` an `.schema-vorschau` | in „knoepfe-uneinheitlich“ und „felder-uneinheitlich“ ausgenommen: nur gezeigt, nie benutzt, in den Farben des Schemas |
| Feld (E-255, E-276) | `style.css`: `:where(input…, select, textarea)` | `test_bausteine` (Rahmenfarbe, nicht am Behälter); Seitenprüfung „felder-uneinheitlich“ |
| Größe 44 px (E-256) | `--target-size` | `test_bausteine`; Seitenprüfung „flaeche-unter-24“, „flaeche-unter-44“ |
| Symbol (E-257) | `app/core/symbole.py` | `test_bausteine`, `test_woerter` |
| Symbol oder Wort (E-258) | Makros und `symbol()` | `test_bausteine` (Symbol nur in Zeilen und Menü) |
| Gesperrt (E-259) | `style.css` `:disabled`/`.gesperrt`; `base.html` für „Nur lesen“ | `test_bausteine`, `test_bedienung` (Nur lesen) |
| Zustand in Tabellen (E-260) | `zustand()` in `app/core/symbole.py` | `test_sprache` (Name des Zustands auf Deutsch und Englisch) |
| Kopfbereich (E-261) | `base.html` | `test_bausteine` |
| Schrift (E-273) | `--schrift-*` | `test_bausteine` (vier Stufen, keine weitere Größe) |
| Schriftgröße (E-50) | `data-schriftgroesse`, Stufen in rem | `test_bausteine` (wirkt überall) |
| Zahlen (E-272) | Klasse `zahl` | Seitenprüfung „zahl-nicht-rechts“ (am Inhalt erkannt, nicht an der Klasse); `test_bedienung` (Bestand) |
| Menü, Sprunglink (E-267, E-268) | `base.html`, `menue_bereich` | `test_bausteine`, `test_bedienung` |
| Rollenseite (E-266) | `rolle.html` | `test_kernablaeufe` |
| Smartphone (E-48) | `@media (max-width: 700px)` | Seitenprüfung „ueberbreite“, „flaeche-unter-44“ |
| Hell/Dunkel (E-49), hoher Kontrast (E-280) | Farb-Variablen je Schema | `test_bausteine` (gleiche Variablen); Seitenprüfung Kontrast in sechs Kombinationen |
| Eigenes Schema nur aus drei Grundfarben, Rest abgeleitet mit Mindestwerten (E-282) | `app/core/farbschema.py` | `test_farbschemata` (Ableitung bei vier Farbsätzen, Sperre unter 4,5:1) |
| Farbe, Schriftart, Gewicht nur aus Variablen (E-280) | Variablen-Blöcke am Anfang von `style.css`; absichtlich feste Farben als `--fest-…` | `test_bausteine` (keine feste Farbe, Schriftart oder Zahl als Gewicht außerhalb) |
| Inhaltsbreite (E-63) | `--content-max-width` an `<main>` in `base.html` | Seitenprüfung „inhaltsbreite“ |
| Barrierefreiheit (E-51) | – (Querschnitt) | Seitenprüfung: Kontrast, Namen, Überschriften, Beschriftungen |
| Sprachen (E-52) | `app/sprachen/`, `t()` | `test_sprache`, `noch_feste_texte*.json` (darf nur kürzer werden) |
| Filter wirken sofort (E-246) | `form[data-sofort]`, Skript in `base.html` | `test_bedienung` |
| Speichern-Leiste (E-247, E-263) | `speichern_leiste()` in `_macros.html` | `test_bearbeiten` (jedes Formular einer eigenen Seite), `test_bedienung` |
| Darstellung wirkt sofort (E-281) | `einstellungen_darstellung.html` (einzige Seite dieser Art) | `test_bedienung` (`test_darstellung_wirkt_sofort_vorbelegung_braucht_den_knopf`) |
| Zurück (E-262) | `zurueck()` in `_macros.html`, Skript in `base.html` | Seitenprüfung „zurueck-fehlt“ (jede Seite unterhalb eines Menüpunkts); `test_bedienung` (Ziel) |
| Löschen gesperrt (E-264) | `knopf_loeschen()`, `sperr_grund_verwendet()` in `_macros.html`; Prüfung `ist_verwendet()` in `core/verwendung.py` | `test_bearbeiten`, `test_kernablaeufe`, `test_bausteine` (keine eigene Kopie in einer Liste) |
| Rückfrage (E-248, E-249) | `data-rueckfrage`, Skript in `base.html` | `test_rueckfrage` |
| Bearbeiten über den Stift (E-250, E-251) | `knopf_bearbeiten()` in `_macros.html` | `test_bearbeiten`, `test_bausteine` |
| Verborgen bleibt verborgen (E-300) | eine Regel `[hidden]` am Anfang von `style.css` | `test_bausteine` (keine zweite `[hidden]`-Regel) |
| Ein Wort je Aktion (E-252) | Sprachdateien | `test_woerter` |

**Nicht automatisch prüfbar**, bleibt beim Ansehen: ob eine Seite
sinnvoll per Tastatur bedienbar ist, ob Texte verständlich sind, ob
Farbe irgendwo alleiniger Informationsträger ist, und ob ein Knopf an
der Stelle steht, zu der er gehört (wie der Speichern-Knopf vor E-276).

**Neue Regel für „jede Seite“:** erst eintragen, wenn Ort und Prüfung
feststehen.
