# Überblick

Filament Depot behält den Überblick über vorhandenes 3D-Druck-Filament
über mehrere Standorte hinweg: wie viel von welcher Sorte wo liegt, welche
Rolle gerade benutzt wird und wann nachbestellt werden sollte.

## Die Grundidee

Eine **Sorte** (z. B. „Bambu Lab PLA Basic, Schwarz“) beschreibt ein
Filament, wie man es kaufen kann – einmal angelegt, von Hand oder aus dem
Katalog. Jede tatsächlich vorhandene **Rolle** davon bekommt beim Erfassen
eine eigene Nummer und durchläuft drei Zustände: verpackt → in Nutzung →
verbraucht. Der **Bestand** einer Sorte an einem **Standort** ist nie eine
eingetragene Zahl, sondern ergibt sich aus der Anzahl noch nicht
verbrauchter Rollen – gezählt, nicht geschätzt.

Mehr zu den einzelnen Begriffen im Kapitel [Begriffe](/hilfe/begriffe), zum
Weg vom Wareneingang bis zum Verbrauch einer Rolle im Kapitel
[Typische Abläufe](/hilfe/ablaeufe).

## Basis und Module

Die **Bestandsverwaltung** – Standorte, Hersteller, Materialien, Sorten,
Rollen, Mindestbestand – funktioniert vollständig von Hand, ganz ohne
Zusatzfunktion, auch ganz ohne Smartphone oder Internetzugang.

Darüber hinaus gibt es optionale **Module**, die sich einzeln dazuschalten
lassen, siehe Kapitel [Module](/hilfe/module):

- **NFC** – eine Rolle per Aufkleber direkt in der App öffnen (jedes
  NFC-Smartphone); einen Tag zuordnen geht mit einem Android-Smartphone
  oder einem USB-NFC-Leser am PC.
- **Katalog** – Sorten aus einer öffentlichen Filament-Datenbank
  übernehmen, statt sie abzutippen.
- **Etikettendruck** – Etiketten für Rollen gesammelt als Datei exportieren.
- **Anmeldung** – Benutzerkonten, wenn mehrere Personen zugreifen oder die
  App von außen erreichbar ist.
- **Konnektoren** – z. B. eine Bestellmail automatisch einlesen, statt
  Sorten und Rollen von Hand anzulegen.
- **Mail-Posteingang** – Bestellmails direkt aus dem eigenen Postfach
  holen und an einen Konnektor geben.
- **Inventur** – prüfen, ob die Rollen eines Standorts wirklich da sind.

Ist ein Modul ausgeschaltet, verschwindet seine Funktion vollständig aus
der App – wer es nicht braucht, merkt nichts davon.

## Was noch kommt

Zuerst sind die Grundfunktionen dran: Alles lässt sich von Hand
erledigen, und das bleibt so. Nach und nach kommen Vereinfachungen,
Automatisierungen und technische Hilfen dazu – zum Beispiel eine Waage,
die die Restmenge einer Rolle selbst ermittelt, oder weitere Shops,
deren Bestellungen sich einlesen lassen. Solche Ergänzungen kommen als
Modul dazu oder als zusätzlicher Weg neben dem bisherigen; wer sie
nicht nutzt, arbeitet wie gewohnt weiter.

## Für wen das gedacht ist

Die App ist als Code zum Weitergeben gedacht: eine Installation je
Nutzerin oder Nutzer, kein gemeinsamer Betrieb mehrerer Haushalte auf
einer Installation. Jede Installation entscheidet selbst, welche Module
sie braucht.

## Am besten am PC/Laptop

Gedacht und gestaltet in erster Linie für einen größeren Bildschirm
(PC, Laptop) – dort liegt der Schwerpunkt bei Gestaltung und Bedienung.
Das Smartphone ist ein praktisches **Zusatzgerät** für unterwegs oder
direkt am Lagerort (z. B. eine Rolle kurz nachschlagen oder einen Tag
scannen), nicht als Hauptweg gedacht. Die App funktioniert dort zwar
genauso, auf kleinen Bildschirmen aber mit spürbar mehr Gescrolle.
