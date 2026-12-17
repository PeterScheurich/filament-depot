# Einstellungen

Das Zahnrad ⚙ oben rechts führt zu einer Übersicht. Sie ist danach
gegliedert, **wo** eine Einstellung gilt.

## Auf diesem Gerät

[Darstellung](/einstellungen/darstellung): hell/dunkel, Schriftgröße,
Inhaltsbreite und Sprache. Hier wirkt jede Auswahl **sofort** – du siehst
gleich, wie es aussieht, und musst nichts speichern. Bei einer anderen
Sprache lädt die Seite neu.

[Vorbelegung](/einstellungen/vorbelegung): der Standard-Standort beim
Erfassen von Rollen. Den speicherst du wie alle Daten mit dem Knopf.

Unter „Theme“ gibt es neben Hell und Dunkel je eine Fassung mit **hohem
Kontrast**: Text schwarz auf weiß bzw. weiß auf schwarz, Rahmen und
Hinweise kräftiger. Das hilft bei schlechten Augen oder in grellem Licht.

**Eigene Schemata** legst du unten auf „Darstellung“ mit „Anlegen“ an:
einen Namen und drei Grundfarben – Hintergrund, Text und Akzent (die
Farbe der Knöpfe). Alles Weitere leitet die App daraus ab, Warnung,
Erfolg und Fehler behalten ihre festen Farben. Eine Vorschau zeigt alle
Bausteine, eine Tabelle den gemessenen Kontrast. Ist Text auf
Hintergrund schwächer als 4,5:1, lässt sich das Schema nicht speichern –
sonst wäre die App damit nicht mehr lesbar. Eigene Schemata gelten für
die ganze Installation: Jedes Gerät findet sie unter „Theme“, ausgewählt
wird aber je Gerät.

Zur Sprache: Ohne eigene Wahl nimmt die App die Sprache deines Browsers
(Deutsch oder Englisch). Englisch ist vollständig. In Leichter Sprache
gibt es bisher nur die Hilfe; die übrigen Seiten erscheinen dann auf
Deutsch. Deine eigenen Daten – Sorten, Standorte,
Farbnamen – werden nie übersetzt.

Diese Einstellungen speichert **der Browser auf diesem Gerät**, nicht die
App. Auf jedem weiteren Gerät – zum Beispiel dem Smartphone – stellst du sie
dort noch einmal ein. Deshalb kann es sein, dass am PC ein Standort
vorausgewählt ist und auf dem Smartphone nicht: Das ist so gewollt.

Auf der Übersicht siehst du direkt, welcher Standard-Standort auf dem
Gerät gerade eingestellt ist, an dem du sitzt.

## Für alle Geräte

Gilt für die ganze Installation, egal von welchem Gerät aus du sie
änderst:

| Bereich | Wofür |
|---|---|
| [Stammdaten](/einstellungen/stammdaten) | Standorte, Lager, Hersteller, Materialien, Spulentypen, Sorten |
| [Module](/einstellungen/module) | Alle Zusatzfunktionen an einer Stelle ein- oder ausschalten |
| [Anmeldung](/einstellungen/anmeldung) | Konten und Zugriff, wenn mehrere Personen die App nutzen |
| [Mail-Posteingang](/einstellungen/posteingang) | Postfächer und Regeln für Bestellmails einrichten; abgerufen wird unter „Wareneingang“ (Modul, nur sichtbar, wenn eingeschaltet) |
| [API-Zugang](/einstellungen/api-zugang) | Tokens für andere Programme, z. B. Home Assistant |
| [Datensicherung](/einstellungen/datensicherung) | Alle Daten exportieren oder in eine leere Installation importieren – mit Einstellungen, Modulen, Konten und Postfächern. Sind schon Daten da, ersetzt „Wiederherstellen“ sie nach einer Rückfrage durch die Sicherung; eine Kopie der Daten von vorher legt die App dabei selbst im Datenordner unter `sicherungen` an. Das Kennwort eines Postfachs kommt nicht mit – nach einem Import wird es einmal neu eingegeben, beim Wiederherstellen bleibt es für ein schon vorhandenes Postfach erhalten. |

Ist die Anmeldung eingeschaltet, können nur Admin-Konten die Module, die
Lager-Funktion eines Standorts, die Anmeldung selbst und den API-Zugang
ändern. Auch die Datensicherung (Export und Import) ist ihnen vorbehalten,
weil die Datei die Konten und API-Zugänge enthält.

**API-Zugang und Home Assistant:** Ein Token ist ein langer Schlüssel,
mit dem ein anderes Programm den Bestand abfragt – ohne Konto, auch wenn
die Anmeldung aus ist. Es öffnet nur die Abfragen unter `/api/v1/`, nie
die Seiten der App, und liest nur. Die App zeigt ein neues Token genau
einmal; wer es verliert, löscht es und legt ein neues an. Für Home
Assistant steht auf der Seite ein fertiger Block für
`configuration.yaml` und die Zeile für `secrets.yaml`: Danach gibt es in
Home Assistant je Standort einen Sensor mit dem Bestand und einen mit den
Sorten unter Mindestbestand. Home Assistant muss die Adresse im Block
selbst auflösen und erreichen können; ein Name, den nur dein PC kennt,
reicht nicht. Bleiben die Sensoren „nicht verfügbar“, steht der Grund im
Protokoll von Home Assistant (Suche „rest“). Ob Anfragen ankommen, zeigt
„Zuletzt benutzt“ beim Token.

## Speichern

Überall gilt dasselbe: Eine Änderung gilt erst, wenn du auf
„Speichern“ tippst (in der Zeile einer Tabelle auf **💾**). Verlässt du
eine Seite vorher, bleibt alles wie es war. Neues legst du mit „Anlegen“
an.
In jedem Formular, auch in einem langen, bleibt der Knopf am unteren
Rand des Fensters stehen und meldet „Noch nicht gespeichert“, sobald du
etwas geändert hast.

## Knöpfe und Felder

Was blau ist, lässt sich bedienen: Links und Knöpfe. Ein Knopf hat eine
blau getönte Fläche, ein Feld zum Ausfüllen oder Auswählen einen
grauen Rahmen ohne Fläche. Was gerade nicht geht oder dein Konto nicht darf, bleibt sichtbar und
ist gesperrt: grauer gestrichelter Rahmen, keine Fläche. Der Grund steht
als Satz dabei. Knöpfe
und Felder sind überall mindestens 44 Pixel hoch, am PC wie am
Smartphone – groß genug für einen Finger.

## Symbole und Wörter

Jedes Symbol und jedes Wort bedeutet überall dasselbe. Ein Symbol steht
nur dort, wo für ein Wort kein Platz ist: in den Zeilen von Listen und
Tabellen und im Menü. Jedes Formular endet mit einem Wort.

| Symbol | Wort | Was passiert |
|---|---|---|
| **✏️** | Bearbeiten | Öffnet das Formular zu einem Eintrag |
| **💾** | Speichern | Deine Änderung gilt ab jetzt |
| **🗑** | Löschen | Der Eintrag ist danach weg |
| **⎋** | Abmelden | Beendet eine Anmeldung |

In Tabellen zeigen zwei Zeichen einen Zustand: **✓** heißt „ist da“ oder
„erledigt“, **○** heißt „fehlt“ oder „noch offen“ – zum Beispiel beim Tag
und beim Etikett einer Rolle. Der genaue Name erscheint, wenn der
Mauszeiger auf dem Zeichen steht.

Drei Wörter, die leicht zu verwechseln sind: **Übernehmen** holt einen
Vorschlag in ein Formular, zum Beispiel aus dem Katalog – gespeichert
wird erst dort. **Erfassen** legt Rollen im Bestand an. **Einlesen**
holt Bestellmails in die offenen Positionen.

## Bearbeiten

Der Stift **✏️** ist überall der Weg zum Bearbeiten – in der Zeile eines
Eintrags oder neben der Überschrift. Ein Name, der ein Link ist, führt
nur zum Ansehen, zum Beispiel von der Sortenliste zur Sorte. Einzige
Ausnahme: Verweise zwischen Postfach und Regel im Mail-Posteingang
führen direkt in deren Formular. Auch
Standorte, Hersteller und Lager lassen sich so umbenennen; Rollen und
Sorten bleiben dabei, wo sie sind.

Ein Eintrag, der noch verwendet wird, lässt sich nicht löschen – zum
Beispiel ein Standort mit Rollen oder eine Sorte mit Rollen. Sein
Papierkorb ist dann gesperrt, der Grund steht über der Liste.

## Zurück

Oben auf einer Seite führt der Verweis mit dem Pfeil **←** dorthin
zurück, woher du gekommen bist – samt den Filtern, die dort eingestellt
waren. Hast du die Seite direkt geöffnet, führt er eine Ebene höher, zum
Beispiel von einer Sorte zur Liste der Sorten, oder von einer
Einstellungsseite zu „← Einstellungen“.

Im Menü ist der Bereich, in dem du gerade bist, fett und unterstrichen.
Mit der Tastatur führt der erste Druck auf die Tabulator-Taste zu „Zum
Inhalt springen“ – damit überspringst du das Menü.

## Rückfrage

Was sich nicht rückgängig machen lässt, fragt vorher nach: jedes Löschen
(**🗑**), „Verbraucht melden“ bei einer Rolle und das Zurücksetzen eines
Kennworts. Alles andere geschieht ohne Rückfrage – du kannst es danach
wieder ändern.
