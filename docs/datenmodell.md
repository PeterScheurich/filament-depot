# Datenmodell – Filament Depot

Stand: 2026-12-13 · entstanden in Phase 2 (Architektur, E-37), seither
mit dem Bau nachgezogen (O-75). Maßgeblich für die einzelnen Spalten ist
der Code unter `app/models/`; hier steht, wozu eine Tabelle da ist und
wie sie zusammenhängt. Jede Tabelle der Datenbank ist hier genannt
(geprüft in `tests/test_datenmodell_doku.py`).

Generische Kern-Tabellen (produktgruppen-übergreifend) plus eine
Erweiterungstabelle je Produktgruppe. Beschrieben wird auf Deutsch, die
Tabellen- und Spaltennamen im Code sind meist englisch (E-33); Tabellen
von Modulen, die später dazukamen, tragen teils deutsche Namen
(`mail_regel`, `modul_status`).

## Generischer Kern

**Standort** (`location`)
- id, Name (z. B. „Stuttgart“), Lager an/aus (`storage_enabled`, E-142:
  die Feinunterteilung in Lager gilt je Standort)

**Produktgruppe** (`product_group`)
- id, Schlüssel (z. B. `filament`), Name
- Erste Zeile: Filament. Weitere Gruppen (Farben, Zubehör) später ohne
  Schemaänderung an dieser Stelle (A-14 Anforderungen Kap. 14).

**Sorte** (`product`) – produktgruppen-übergreifend
- id, Produktgruppe (FK), Hersteller (FK auf `manufacturer`), Name,
  Farbname, Farbe als Hex-Wert (A-67; bei mehrfarbigen Sorten steht dort
  stattdessen ein fester CSS-Farbverlauf, `MEHRFARBIG_FARBWERT` in
  `app/main.py` – länger als die 7 Zeichen der Spalte, SQLite lässt das
  zu), Bild-URL (A-68/A-69),
  Katalog-Referenz (SpoolmanDB-ID, falls aus dem Katalog übernommen,
  E-22), Beschreibung (optional, frei, E-91)
- Produktgruppen-eigene Felder liegen **nicht** hier, sondern in der
  Erweiterungstabelle der jeweiligen Gruppe (s. u.).

**Link je Sorte** (`product_link`) – beliebig viele, z. B. verschiedene
Lieferanten (O-32/E-109)
- id, Sorte (FK), Bezeichnung, URL
- Ersetzt das frühere einzelne Feld `product.link` (E-91).

**Mindestbestand je Standort** (`stock_setting`)
- Sorte (FK), Standort (FK), Mindestbestand, Nachbestellmenge (A-40/A-41)

**Rolle/Exemplar** (`item`) – das physische Stück einer Sorte
- id (die eineindeutige ID, A-06), Sorte (FK), Standort (FK), Lager (FK,
  optional, E-144)
- Status: verpackt / in_nutzung / verbraucht (A-10, E-19)
- Lieferform: Spule / Nachfüllung (A-05)
- Restmenge, Einheit (Gramm/Prozent, A-16)
- Etikett-Status: offen / gedruckt (A-21/A-22)
- Zeitpunkte: Aufnahme, Beginn „in Nutzung“, „verbraucht“ (A-17)

**Tag** (`tag`) – der NFC-Sticker
- id (feste Tag-ID), angelegt am

**Tag-Zuordnung** (`tag_assignment`) – Historie Tag → Rolle (A-11)
- Tag (FK), Rolle (FK), zugeordnet am, aufgehoben am (NULL = aktuell gültig)
- Genau ein offener (aktueller) Eintrag je Tag zu jedem Zeitpunkt.

**Installations-Einstellungen** (`app_settings`) – genau eine Zeile, nicht
je Gerät (anders als Theme/Schriftgröße/Standard-Standort)
- Einstellungen, die keinem einzelnen Modul gehören (z. B. QR-/Tag-Zugriff
  ohne Anmeldung, E-138). Die früheren Modul-Schalter in dieser Tabelle
  werden seit E-214 nicht mehr gelesen.

**Modul-Schalter** (`modul_status`) – eine Zeile je Modul (E-214)
- Schlüssel des Moduls, an/aus. Ein neues Modul braucht dadurch keine
  Änderung an der Datenbankstruktur.

## Erweiterung Filament (`filament_detail`, 1:1 zu `product` der Gruppe Filament)

- Sorte (FK, = `product.id`)
- Material (FK auf `material`), Durchmesser, Nettogewicht je Rolle,
  Spulentyp (FK auf `spool_type`, optional, E-118)
- Druckwerte von–bis: Düsen- und Betttemperatur, Druckgeschwindigkeit;
  dazu ihre Herkunft (`druckparameter_quelle`, z. B. aus dem Katalog –
  wird beim Ändern von Hand geleert)

## Stammdaten

- **`manufacturer`:** Hersteller, nur Name (eindeutig).
- **`material`:** Material als eigene Stammdaten (E-57), z. B. PLA.
  Herstellereigene Varianten („PLA Silk+“) sind eigene Einträge, die
  über `base_material_id` auf ihr Basismaterial zeigen (E-62). Dazu
  Beschreibung, Quell-Link und eine Kennfarbe für Klammern am Lager
  (E-187, nur bei Basismaterialien).
- **`spool_type`:** Spulentyp (E-118) – Bezeichnung, Leergewicht und
  Maße der leeren Spule, Herkunft des Leergewichts (wie bei den
  Druckwerten).

## Lager (E-142, E-291)

- **`storage`:** Lager eines Standorts, `is_default` = Standard-Lager des
  Standorts (höchstens eins, per Anwendungslogik).
- **`storage_material_default`:** optional je Standort und
  Basismaterial ein Standard-Lager (eindeutig je Standort + Material),
  geht dem Standard-Lager des Standorts vor. Gelesen nur über
  `app/core/lager.py`.

## Inventur (E-275)

- **`inventory_check`:** ein Inventurlauf je Standort oder je Lager
  (`storage_id`, leer = ganzer Standort, E-279) – Beginn, Ende, und nach
  dem Abschluss nur noch die Zahlen (erwartet, gefunden). Höchstens
  einer zur Zeit ist offen.
- **`inventory_find`:** eine gefundene Rolle je Lauf, mit Zeitpunkt –
  egal ob über die Rollenseite, „Vorhanden“ oder einen gelesenen Tag
  (E-278). Unbekannte Tags werden nicht gespeichert.

## Verlauf je Rolle (E-285)

- **`item_event`:** ein Eintrag je Ereignis an einer Rolle – Rolle,
  Zeitpunkt (UTC), Art (`erfasst`, `ausgepackt`, `verpackt`,
  `verbraucht`, `umgelagert`, `lager`, `restmenge`, `lieferform`,
  `etikett_gedruckt`) und Wert vorher/nachher als Text, so wie er in dem
  Moment hieß. Deckt das Protokoll beim Umlagern ab (A-32).
- Tag-Zuordnungen (`tag_assignment`) und Inventur-Funde
  (`inventory_find`) haben schon eigene Zeitpunkte und werden für den
  Verlauf dort gelesen, nicht doppelt gespeichert.
- Wer etwas getan hat, wird nicht festgehalten (E-113).

## Wareneingang (E-119)

- **`staging_entry`:** eine Position, die ein Konnektor erkannt hat
  (z. B. aus einer Bestellmail), bis sie übernommen oder verworfen ist –
  Konnektor, Herkunft (z. B. Bestellnummer), Text der Position, Rohdaten,
  Status (`new`, `assigned`, `done`, `discarded`) und die zugeordnete
  Sorte.

## Anmeldung (E-111–E-117, E-286)

- **`user`:** Konto – Name, Kennwort nur als Hash, Rolle (Admin,
  Standard, Nur lesen), muss Kennwort ändern, aktiv.
- **`user_session`:** eine Anmeldung auf einem Gerät – Konto, Sitzungs-
  Token, angelegt, zuletzt benutzt, Gerät (User-Agent), beendet am.
  Läuft nach 90 Tagen ohne Nutzung ab (E-235).
- **`api_token`:** Zugang für Programme wie Home Assistant – Bezeichnung,
  Token nur als Hash, schreibend ja/nein, zuletzt benutzt, widerrufen am.

## Mail-Posteingang (E-188)

- **`mailbox`:** ein Postfach – IMAP-Server, Port, Ordner,
  Benutzername, Kennwort (im Klartext, der Mailserver braucht es; geht
  nie an den Browser und nicht in die Sicherung, E-301/E-302), aktiv.
- **`mail_regel`:** welche Mails eines Postfachs gemeint sind – Absender,
  Betreff, Text enthält …, wie viele Tage zurück, an welche Konnektoren
  (`connectors`, mehrere möglich; die alte Spalte `connector` wird nicht
  mehr gelesen), aktiv.
- **`mail_fund`:** eine abgerufene, noch nicht verarbeitete Mail – Regel,
  Absender, Betreff, Datum, die Mail selbst (`rohdaten`) und die
  Konnektoren, die sie lesen sollen.

## Darstellung (E-282)

- **`color_scheme`:** ein eigenes Farbschema der Installation – Name und
  die drei Grundfarben (Hintergrund, Text, Akzent) als `#rrggbb`. Alle
  übrigen Farben werden beim Ausliefern abgeleitet
  (`app/core/farbschema.py`). Welches Schema ein Gerät zeigt, steht nicht
  hier, sondern im Browser (wie Schriftgröße und Breite, E-281).

## Später, noch nicht Teil des Schemas

- **Produktgruppen-eigene Erweiterungstabellen** für künftige Gruppen (Farben,
  Zubehör) – entstehen, wenn die jeweilige Gruppe kommt.

## Warum generisch, aber ohne alles vorab zu bauen

Der generische Kern (Produktgruppe, Sorte, Rolle, Standort, Bestand) kostet
jetzt keinen Mehraufwand gegenüber einer Filament-only-Lösung, erspart aber
später einen Umbau der bestehenden Daten, sobald eine zweite Produktgruppe
dazukommt (E-37). Funktionen, die es in der ersten Version noch nicht gibt
(etwa ein Umlagerungsverlauf), werden erst beim Bau konkretisiert – kein Vorgriff auf
Unentschiedenes.

## Was in die Datensicherung gehört (E-301)

Alle Tabellen außer `user_session` und `mail_fund`; das Kennwort von
`mailbox` bleibt leer. Liste im Code: `EXPORT_TABELLEN` und
`EINRICHTUNG_TABELLEN` in `app/core/datensicherung.py`.

## Wie die Datenbank mit Updates Schritt hält (E-307)

Die Datenbank merkt sich in `PRAGMA user_version`, bis zu welchem
nummerierten Schritt sie umgebaut ist (`app/core/migrationen.py`). Beim
Start laufen alle späteren Schritte der Reihe nach, jeder ganz oder gar
nicht – so kommt jede ältere Version in einem Zug auf den neuesten
Stand. Eine neue Installation wird gleich im neuesten Aufbau angelegt.
Jede Änderung an einer bestehenden Tabelle braucht einen neuen Schritt;
`tests/test_migrationen.py` prüft das gegen den gespeicherten Aufbau
jeder veröffentlichten Version (`tests/daten/`).
