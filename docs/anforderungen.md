# Fachliche Anforderungen – Filament Depot

Stand: 2026-11-13 · Phase 1 (Fachanalyse) abgeschlossen · Maßgebliches Dokument

## 1. Ziel

Den Filamentbestand an mehreren Standorten jederzeit im Blick haben, ohne neue
Rollen von Hand erfassen zu müssen, und rechtzeitig nachbestellen.

## 1a. Aufbau: Basisprodukt und Module

- A-00 Das **Basisprodukt** ist eine Lagerverwaltung für Filamente, die
  **vollständig von Hand** bedienbar ist – ohne Schnittstellen und ohne NFC
  oder QR-Code. Alles, was zu Filamenten gehört, lässt sich darin hinterlegen.
- A-01a Alles Weitere sind **Module**: optional, einzeln zuschaltbar, ohne sie
  funktioniert das Basisprodukt voll (siehe A-96). Der Aufbau sieht vor, dass
  **später weitere Module** ergänzt werden können (z. B. eine direktere
  Druckeranbindung).
- A-01b **Grundfunktionen zuerst.** Vereinfachungen, Automatisierungen und
  technische Hilfen (z. B. Waage, weitere Konnektoren) kommen nach und nach
  dazu – als Modul oder als zusätzlicher Weg neben dem Weg von Hand, nie
  statt seiner. Die Hilfe sagt das den Nutzenden ausdrücklich (E-296).

| Modul | Zweck | Zeitpunkt |
|---|---|---|
| NFC | Rollen per NFC-Sticker erkennen (Smartphone, Web NFC) | erste Version |
| QR-Code | Rollen per QR-Code (Kamera) erkennen; allein oder mit NFC | später |
| Katalog | Filamentliste aus dem Internet holen, Sorten daraus übernehmen | erste Version |
| Etikettendruck | Etiketten mit QR-Code, Warteschlange, druckerunabhängig | erste Version als Export (CSV oder Excel); mehr später |
| Home Assistant | Bestand in HA anzeigen; später mehr Integration | gebaut als API-Zugang im Grundprodukt, Anbindung lebt in HA (E-286); mehr später |
| Anmeldung | Zugriff von außen | gebaut (E-111 ff.) |
| Konnektoren | Bestellungen einlesen statt Rollen einzeln erfassen | gebaut, erster: Bambu-Lab-Bestellmail (E-119) |
| Mail-Posteingang | Bestellmails per IMAP holen und an einen Konnektor geben | gebaut (E-188) |
| Inventur | Bestand eines Standorts mit dem Regal abgleichen (Kap. 9a, E-275) | mit der ersten Weitergabe |

## 2. Erfassung beim Wareneingang

- A-01 Neue Rollen werden **bei Ankunft** erfasst, nicht erst beim Einlegen ins AMS.
- A-02 Die Erfassung funktioniert **von Hand** (Basisprodukt). Mit dem Modul NFC
  zusätzlich über das **Smartphone** (Android, Web NFC); das Modul wird gleich
  mitentwickelt.
- A-03 Filamentsorten werden **von Hand** angelegt (Material, Farbe, Gewicht
  usw.). Mit dem Modul Katalog können sie stattdessen aus einer Filamentliste
  übernommen werden. Hersteller und Material sind dabei eigene Stammdaten
  mit Pflegeseite, aus einer Liste gewählt statt frei eingetippt (E-57,
  E-59). Farbe bleibt freier Text – siehe A-67a. Material kann eine
  herstellerbezogene Ausprägung eines Basismaterials sein (z. B. „PLA
  Silk+“ zu „PLA“) und trägt eine Beschreibung, wofür es gut ist (E-62).
- A-04 Zunächst Bambu-Lab-Filamente; weitere Hersteller später.
- A-05 Bei der Erfassung wird festgelegt, ob es sich um eine **Spule** oder eine
  **Nachfüllung** handelt.
- A-06 Jede erfasste Rolle erhält eine **eineindeutige ID**.
- A-07 Die ID wird auf einen **NFC-Sticker** (25 mm) geschrieben, zusammen
  mit einer URL, die beim Antippen direkt die Rollenansicht öffnet, ganz
  ohne vorher geöffnete App (E-61). Die ID bleibt zusätzlich auf dem Tag,
  als Rückfall, falls sich die Adresse der Installation einmal ändert.
- A-08 Die Erfassung einer Rolle erhöht den Bestand der Filamentsorte am
  gewählten Standort um eins.
- A-09 Bei einer **Sammel-Erfassung** (mehrere Rollen der gleichen Sorte in
  einem Vorgang, E-45) muss sich jede neu angelegte Rolle einzeln mit ihrer
  eigenen ID abarbeiten lassen – unabhängig davon, ob die ID per NFC-Tag,
  QR-Code/Etikett oder von Hand an der physischen Rolle angebracht wird. Nur
  so lässt sich jede physisch vorliegende Rolle der richtigen ID zuordnen
  (E-46).

## 3. Rolle, Tag und Lebenszyklus

- A-10 Eine Rolle hat einen **Status**: verpackt → in Nutzung → verbraucht.
  Verbrauchte Rollen bleiben gespeichert, damit sich später auswerten lässt,
  welches Material wie oft verbraucht wurde (E-19).
- A-17 Je Rolle werden die Zeitpunkte festgehalten: **Aufnahme in den Bestand**,
  **Beginn „in Nutzung“** und **„verbraucht“**.
- A-16 Zu einer Rolle kann eine **grobe Restmenge** von Hand erfasst werden. Die
  Einheit ist einstellbar: **Gramm oder Prozent** – die Nutzenden entscheiden.
  Bei Bambu-Rollen später ggf. aus Home Assistant/AMS, oder per Waage (Modul,
  siehe Kap. 14).
- A-11 Ein Tag ist höchstens **einer** Rolle zugeordnet. Die App speichert die
  Zuordnung Tag → Rolle; die Historie früherer Zuordnungen bleibt erhalten.
- A-12 **Lagerung:** Der Sticker (mit Schutzfolie) steckt in einem gedruckten
  Halter, der an der Folienkante der verpackten Rolle klemmt.
- A-13 **Auspacken:** Der Sticker wird direkt auf die Spulenflanke geklebt. Die
  Rolle behält ihre ID; Status wechselt auf „in Nutzung“.
- A-14 **Nachfüllung auf vorhandene Spule:** Der Tag auf der Spule wird der neuen
  Rolle zugeordnet; die bisherige Rolle wird „verbraucht“.
- A-15 **Verbrauch:** Eine Rolle kann als verbraucht gemeldet werden (Tag scannen
  oder manuell); der Bestand sinkt.

## 4. Etiketten

- A-20 Zu jeder Rolle gibt es ein **Etikett** mit lesbarem Text und **QR-Code**,
  über den die Rolle in der App aufgerufen werden kann (auch ohne NFC).
- A-21 Zum Erfassungszeitpunkt ist evtl. kein Drucker verfügbar. Rollen erhalten
  deshalb den Status **„Etikett offen“** und landen in einer Druckwarteschlange.
- A-22 Offene Etiketten können später gesammelt gedruckt werden. Danach Status
  „gedruckt“.
- A-23 Beim Auspacken und bei Zuordnung einer Nachfüllung setzt die App die Rolle
  automatisch wieder auf „Etikett offen“ (neues Etikett für die Spule).
- A-24 Der Etikettendruck ist **an keinen bestimmten Drucker gebunden**. Erster
  Zielfall sind die Brother-Geräte PT-P710BT und PT-D600; andere Drucker müssen
  möglich sein (E-16).

## 5. Standorte

- A-30 Es gibt mehrere **Standorte** (zunächst Stuttgart, Neunkirchen).
- A-31 Bestände werden je Standort **streng getrennt** geführt.
- A-32 Eine **Umlagerung** zwischen Standorten ist möglich und wird protokolliert.

## 6. Mindestbestand und Nachbestellung

- A-40 Je Filamentsorte und **Standort** kann ein **Mindestbestand** gepflegt
  werden. Standorte sind grundsätzlich unabhängig voneinander.
- A-41 Je Filamentsorte kann eine **Nachbestellmenge** gepflegt werden.
- A-42 Fällt der Bestand unter den Mindestbestand, erzeugt die App einen
  **Nachbestellvorschlag** mit der Nachbestellmenge. Verglichen werden dabei
  nur die verpackten Rollen; angebrochene gehören zum Bestand, zählen hier
  aber nicht (E-308).
- A-43 Ist die Nachbestellmenge **kleiner als der Mindestbestand**, weist die
  App darauf hin (Hinweis, kein Blockieren): Sonst wäre der Bestand nach
  einer Nachbestellung sofort wieder unter dem Mindestbestand.

## 7. Plattformen

- A-50 NFC-Funktionen primär über das Smartphone, aber nur mit einem
  **Android**-Gerät mit NFC und Web-NFC-fähigem Browser (Chrome). **iOS/iPhone
  unterstützt Web NFC grundsätzlich nicht** (E-03) – dort (bzw. ohne NFC-Modul)
  bleibt eine Rolle wie gewohnt von Hand aufrufbar (A-52).
- A-51 Für später vormerken: **NFC am PC** mit einem USB-NFC-Lese-/Schreibgerät,
  sofern technisch umsetzbar. Denkbar direkt aus der App oder über ein
  zusätzliches, eigenständiges Hilfsprogramm auf dem PC (Browser können
  USB-NFC-Geräte in der Regel nicht direkt ansprechen, siehe E-03). Nicht Teil
  der ersten Version; die Architektur soll es aber nicht verbauen (E-34).
- A-52 Eine Rolle wird **von Hand** aufgerufen (Auswahl in der App). Zusätzlich
  per **NFC** (Modul, erste Version) und/oder **QR-Code** per Kamera (Modul,
  später). Beide Module sind einzeln nutzbar und funktionieren auch zusammen
  (E-15).
- A-53 Die App ist **plattformunabhängig** nutzbar: im Browser auf PC,
  Smartphone und Tablet, unabhängig vom Betriebssystem. Ausnahme ist nur, was
  technisch an eine Plattform gebunden ist (Modul NFC in der ersten Version:
  Android/Chrome, E-03; NFC am PC später, A-51).
- A-102 Trotz Plattformunabhängigkeit (A-53) ist die App konzeptionell als
  **Desktop-/Größerer-Bildschirm-App** gedacht – dort liegt der Schwerpunkt bei
  Gestaltung und Bedienung (vgl. `docs/oberflaeche.md`). Das Smartphone ist ein
  **optionales, mobiles Zusatzgerät** für die einfache Verwaltung vor Ort (z. B.
  Tag scannen, Rolle kurz nachschlagen), nicht die primäre Arbeitsumgebung.
  Ursprünglich war das Smartphone zusätzlich der einzige Weg, NFC überhaupt
  ohne Installation zu nutzen (A-50/E-03) – mit dem USB-NFC-Leser am PC (A-51,
  umgesetzt E-174 ff.) ist das inzwischen nicht mehr die einzige Option.
- A-54 Auf Smartphone und Tablet lässt sich die App mit **eigenem Icon** auf
  den Startbildschirm legen und von dort wie eine App starten (E-32).
- A-55 Welche Seite beim Öffnen zuerst erscheint, ist **einstellbar**.
  Vorbelegt ist die Bestandsübersicht (E-40). Da es noch keine Anmeldung
  gibt (A-90), gilt die Wahl je Gerät/Browser, nicht für die Installation
  insgesamt (E-41).

## 8. Bestandsübersicht

- A-60 Anzeige der aktuellen **Lagerbestände** je Filamentsorte und Standort.
- A-61 In der Übersicht änderbar: **Mindestbestand** und **Nachbestellmenge**.
- A-62 Der Bestand wird immer **aus den einzelnen Rollen gezählt**, nie als freie
  Zahl gespeichert. Zum Bestand zählen alle Rollen außer „verbraucht“, also
  auch die in Nutzung.
- A-65 **Bestand erhöhen** in der Übersicht legt neue Rollen an. Sie bekommen wie
  jede Rolle eine ID, haben aber noch **keinen Tag** und sind als „ohne Tag“
  erkennbar. Ein Tag kann später zugeordnet werden (Sticker beschreiben/scannen).
- A-66 **Bestand verringern:** Die App zeigt alle vorhandenen Rollen der Sorte an;
  der Anwender wählt selbst, welche ausgebucht werden. Die App entscheidet das nie
  allein. Durch Scannen (NFC/QR) können vorhandene Rollen als „da“ markiert und
  so vor dem Ausbuchen geschützt werden.
- A-63 **Filter** u. a. nach Hersteller, Filamenttyp, Farbe, Standort.
- A-64 Aufnahme **neuer Filamentsorten** in den Bestand (aus dem Katalog).
- A-67 Die **Farbe** wird zusätzlich als Farbfeld dargestellt (aus dem Hex-Wert
  des Katalogs). Der Farbname bleibt immer als Text sichtbar – Farbe nie als
  einziger Informationsträger (Barrierefreiheit).
- A-67a Farbe ist **bewusst keine Stammdaten** (anders als Hersteller/
  Material, A-03): Farbdefinitionen unterscheiden sich je Hersteller. Beim
  manuellen Anlegen merkt sich die App zu Hersteller+Farbname den zuletzt
  verwendeten Hex-Wert und schlägt ihn beim nächsten Mal vor (E-58).
- A-68 Wo verfügbar, wird ein **Produktfoto** angezeigt. Fotos werden nicht mit
  der App ausgeliefert, sondern optional aus dem Web nachgeladen (E-14). Fehlt
  eines, genügt das Farbfeld. *(Herkunft der Bildadressen offen, siehe O-17.)*
- A-69 Optional können **eigene Fotos** zu einer Filamentsorte hinterlegt werden.

## 9. Rollenansicht

- A-70 Zu einer Filamentsorte lassen sich die einzelnen **Rollen mit ihren IDs**
  anzeigen.
- A-71 Je Rolle sichtbar und änderbar: Status (A-10), grobe Restmenge (A-16),
  Standort, Etikett-Status.

## 9a. Inventur

Als eigenes Modul (E-275); Ablauf siehe dort.

- A-72 Eine **Inventur** je Standort ist möglich: Alle vorhandenen Rollen werden
  gescannt (NFC oder QR) und damit als vorhanden bestätigt. Mit dem Modul
  NFC liest die Inventurseite Tags auch selbst, wahlweise fortlaufend
  (E-278). Nutzt der Standort Lager, geht die Inventur auch für ein
  einzelnes Lager (E-279).
- A-73 Rollen ohne Tag/Etikett werden in der Inventur von Hand bestätigt.
  Dafür reicht eine einfache Liste "Rollen ohne Tag" – deckt auch den Fall ab,
  dass das NFC-Modul (E-103) eine Weile aus war und Rollen ohne Tag
  dazugekommen sind; keine eigene Übersicht dafür nötig (Peter, 2026-11-14).
- A-74 Nach der Inventur zeigt die App: bestätigte Rollen, nicht gefundene Rollen
  und unbekannte Tags (unbekannte Tags als Meldung beim Lesen, Tags einer
  anderen Installation werden erkannt; eine unbekannte Rolle lässt sich
  direkt aus der Inventur erfassen, E-279). Was mit nicht gefundenen Rollen passiert (ausbuchen,
  anderem Standort zuordnen), entscheidet der Anwender.

## 10. Home Assistant

- A-79 Home Assistant ist ein **eigenes Modul** (A-96). *Geändert mit
  E-286:* Die Abfragen gehören zum Grundprodukt (API-Zugang mit Token);
  die Anbindung selbst lebt in Home Assistant. Die Schnittstelle wird so
  angelegt, dass spätere, weitergehende Integration möglich ist (A-81).
- A-80 Erste Version: **aktueller Lagerbestand in HA lesbar** (nur Anzeige).
- A-81 Später denkbar: Bestandsänderungen aus HA heraus, z. B. automatisch, wenn
  die Bambu-Integration eine leere AMS-Spule meldet; Restmenge von Bambu-Rollen
  aus HA übernehmen.

## 11. Anmeldung

- A-90 Erste Ausbaustufe: Nutzung **intern ohne Anmeldung**.
- A-91 Spätere Ausbaustufe: Zugriff **von außen**, dann mit Anmeldung.
  Die Architektur muss das von Anfang an vorsehen.

## 12. Eigenständigkeit

- A-95 Die App wird als **eigenständige Anwendung** entwickelt, unabhängig von
  MyTools, damit der Code später veröffentlicht werden kann (z. B. GitHub).
  Sie bekommt vor dem ersten Code einen eigenen Ordner und ein eigenes
  Repository (E-27).
- A-97 „Weitergeben“ heißt: Code zum **Selbsthosten**, eine Installation je
  Nutzer. Ausdrücklich **kein Mandantenbetrieb** (keine gehostete Lagerverwaltung
  für mehrere Kunden).
- A-96 Die App ist **modular**: Wer sie selbst hostet, entscheidet, welche
  Funktionen er nutzt. Kern ist die Bestandsverwaltung; zu- und abschaltbar sind
  z. B. NFC, QR-Code, Katalog, Etikettendruck, Home-Assistant-Anbindung,
  Anmeldung. Übersicht siehe Kap. 1a. Ohne ein Modul muss der Rest voll funktionieren.
- A-101 Die Installation **kapselt sich vom restlichen System ab** und hat
  keine Nebenwirkungen auf andere Software auf demselben Rechner: eigener,
  isolierter Python-/Laufzeitbereich statt globaler Installation, eigener
  Datenordner, eigener Port, eigener Dienst-/Prozessname. Keine geteilten
  Abhängigkeiten, keine globalen Systemänderungen außer dem einen eigenen
  Dienst. Docker (E-38) erfüllt das bereits vollständig; für den nativen
  Windows-Weg (E-53/O-24) ist es Leitplanke für den künftigen Installer.
- A-100 Die **Installation hat eine möglichst niedrige Einstiegshürde**: Die
  Grundinstallation muss ohne besondere technische Kenntnisse machbar sein,
  insbesondere ohne Kommandozeile. Technisches Vorwissen darf **nötig sein,
  um mehr zu können** (z. B. Docker, manuelle Installation per Python), aber
  nicht, um überhaupt zu starten. Betrifft vor allem den Windows-Weg (E-53),
  wo erfahrungsgemäß die wenigste technische Erfahrung vorausgesetzt werden
  kann (O-24).
- A-99 Zur **Veröffentlichung** liegt das Projekt auf **Englisch** vor (Code,
  README, Dokumentation). Wie das während der Entwicklung gehandhabt wird,
  regelt E-33.

## 12a. Vorgehen: Testphase

- A-98 Vor dem eigentlichen Ausbau gibt es eine **Testphase**, in der die
  Abläufe praktisch erprobt werden (Erfassen, Sticker, Halter, Auspacken,
  Nachfüllen, Inventur). Ergebnisse können dazu führen, dass Teile dieser
  Anforderungen grundlegend geändert werden. Das ist ausdrücklich erwünscht.

## 13. Allgemeine Anforderungen

Es gelten diese Standard-Anforderungen:

- **Mehrsprachig** von Anfang an: Deutsch (Standard), Englisch und Leichte
  Sprache (E-52).
- **Programminterne Hilfe**, während der Entwicklung mitgepflegt.
- **Anpassbare Oberfläche:** hell/dunkel (E-49), Schriftgröße (E-50),
  Startseite, Inhaltsbreite (E-63).
- **Barrierefreiheit:** WCAG 2.2 Stufe AA ist Grundvoraussetzung (E-51).
- **Speichern:** Daten immer per Knopf; die Darstellung auf diesem Gerät
  (Schema, Schrift, Breite, Sprache) wirkt sofort (E-281).
- **Einfache Nutzbarkeit** hat hohe Priorität bei Umsetzungsentscheidungen
  (E-60).

## 14. Später / Ideen (nicht Teil des ersten Umfangs)

- Weitere Kataloge neben SpoolmanDB (E-22) und weitere Hersteller.
- Import aus Bestellbestätigungen (Ware als „erwartet“ anlegen). *Teilweise
  gebaut: Konnektoren und offene Positionen (E-119, E-188).*
- Schreibende HA-Anbindung (siehe A-81).
- Eigene RFID-Lesestation (ESP32 + PN532) für Bambu-Tags.
- Katalog aus Hersteller-Datenbanken aktualisieren (zusätzlich zu SpoolmanDB).
- **Modul Waage:** Restmenge einer Rolle durch Wiegen ermitteln (Gewicht minus
  Leergewicht der Spule), z. B. über eine Waage in Home Assistant. Hängt mit
  O-18 zusammen.
- **Abgleich zwischen Standorten**, wenn diese nicht ständig verbunden sind
  (eigenes Modul). Bestände sind unabhängig; schwieriger sind die Stammdaten
  (Filamentsorten), die an beiden Standorten unterschiedlich sein können.
- Entität **„Lager“** innerhalb eines Standorts (z. B. Regal, Schrank).
  *Gebaut (E-142–E-144).*
- **Produktgruppen** neben Filament: z. B. Farben zum Bemalen, Druckerzubehör –
  alles rund um den 3D-Druck. Filament bleibt das Zentrum. *(Für Phase 2: im
  Datenmodell bedenken, damit das später ohne Umbau geht.)*
- **Warnung „zu wenig Material“** für einen geplanten Druck: Fast leere Rollen
  machen im AMS Probleme (letzte Windungen am Kern greifen nicht mehr sauber,
  Filament-Backup springt dann nicht an). Die App könnte anhand der Restmenge
  (A-16) davor warnen, eine solche Rolle für einen langen Druck zu nutzen.
  Wie die Restmenge genau genug ermittelt wird, ist offen (O-18).
