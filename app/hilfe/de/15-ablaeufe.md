# Typische Abläufe

Der Weg vom Wareneingang bis zum Verbrauch einer Rolle, Schritt für Schritt.
Je nach eingeschalteten Modulen (siehe [Module](/hilfe/module)) fallen
einzelne Schritte weg oder kommen Abkürzungen dazu.

## Wareneingang

Die Seite [Wareneingang](/wareneingang) im Menü ist der Einstieg, wenn
ein Paket gekommen ist: Sie führt zu allen Wegen, Rollen in den Bestand
zu nehmen, und zeigt, was noch wartet – offene Positionen aus einer
Bestellmail und Rollen, die noch zu markieren sind.

**Von Hand:** Erst die Sorte anlegen, falls noch nicht vorhanden
([Neue Sorte](/sorten/neu)) – mit Katalog-Modul wahlweise aus der
Filament-Datenbank übernehmen, dann sind Farbe und technische Daten schon
ausgefüllt. Danach die Rolle(n) erfassen ([Rolle erfassen](/rollen/neu)):
Sorte, Standort, Lieferform (Spule/Nachfüllung) und Anzahl – mehrere
gleiche Rollen auf einmal sind möglich. Merkst du erst beim Erfassen,
dass die Sorte fehlt: „Fehlt eine? Neue Sorte anlegen“ unter dem
Sortenfeld. Nach dem Speichern bist du wieder beim Erfassen, die neue
Sorte ist schon ausgewählt. Das gilt auch, wenn du die Sorte von dort
aus dem Katalog übernimmst; ist sie schon angelegt, wählst du sie im
Katalog mit „Bereits angelegt – auswählen“. Fehlt auch das Material,
legst du es im Sortenformular über „Fehlt eins?“ an.

Mit einer Rolle in der Hand geht es oft schneller über [Alle
Sorten](/sorten): ein paar Wörter in die Suche tippen (Hersteller, Name,
Farbe oder Material, Reihenfolge egal), dann in der Zeile der Sorte
„Rolle erfassen“.

**Per Konnektor** (Modul, z. B. Bambu-Lab-Bestellmail): Die Bestell-Mail
über [Wareneingang](/wareneingang) → „Bambu-Lab-Bestellmail als Datei“
hochladen – oder mit dem Modul Mail-Posteingang direkt aus dem Postfach
holen. Was die App darin erkennt, steht danach unter
[Offene Positionen](/wareneingang/positionen), egal auf welchem Weg es
hereinkam: je Bestellung mit Bestellnummer und Datum. Zu jeder Position
schlägt die App eine passende Sorte vor; passt noch keine, lässt sich die
Sorte direkt von dort aus manuell oder über den Katalog anlegen.
„Erfassen“ legt dann wie bei der Handeingabe die Rolle(n) an,
„Verwerfen“ nimmt eine Position aus der Liste.

Nach dem Erfassen zeigt die App eine Liste der neuen Rollen mit ihren
Nummern – als Checkliste nacheinander abzuarbeiten, unabhängig davon, wie
die Rollen weiter gekennzeichnet werden.

## Rolle kennzeichnen

Jede Rolle bleibt über ihre Nummer eindeutig auffindbar. Zwei
Zusatzwege, je nach Modul:

- **NFC-Tag zuordnen** (Modul NFC): Auf der Rollenseite „Tag schreiben“,
  dann den Aufkleber ans Smartphone halten (Android/Chrome, Web NFC)
  oder am PC auf den USB-Leser legen. Gehört der Tag noch zu einer
  anderen Rolle im Bestand, fragt die App vorher nach und zieht ihn erst
  dann um; von einer verbrauchten Rolle zieht er ohne Nachfrage um.
- **NFC-Tag lösen** (Modul NFC): Falscher Rolle zugeordnet oder Tag
  verloren? Auf der Rollenseite „Tag … von dieser Rolle lösen“
  aufklappen. „Tag leeren und lösen“: Tag auflegen, die App leert ihn
  und hebt die Zuordnung auf – nur, wenn es wirklich der Tag dieser
  Rolle ist. „Nur Zuordnung lösen“, wenn der Tag nicht zur Hand ist; er
  öffnet dann weiterhin diese Rolle, bis er geleert oder neu beschrieben
  wird. Die Rolle erscheint danach wieder unter „ohne Tag“.
- **Tags nach einem Umzug umschreiben** (Modul NFC): Auf jedem Tag steht
  die Adresse der App. Ziehen die Daten per Export/Import auf eine andere
  Adresse um, öffnet ein Tag am Handy sonst weiter die alte. Unter
  [Tags umschreiben](/tags/umschreiben) (auch über „Etiketten & Tags“)
  „Umschreiben starten“ und die Tags nacheinander auflegen; jeder bekommt
  die neue Adresse, Tags, die schon stimmen, bleiben unverändert. In der
  App selbst („Tag lesen“, Inventur) werden Tags mit alter Adresse auch
  vorher schon erkannt.
- **Etikett drucken** (Modul Etikettendruck): „Etikett drucken“ auf der
  Rollenseite stellt die Rolle in die
  [Etiketten-Warteschlange](/etiketten); dort sammeln sich alle offenen
  Etiketten zum gesammelten Export als CSV/Excel für den eigenen
  Drucker, danach „als gedruckt markieren“.

Ohne beide Module bleibt die Rollennummer selbst die Kennzeichnung, bis sie
von Hand auf die Verpackung übertragen wird.

Sind mehrere Rollen auf einmal zu kennzeichnen – z. B. direkt nach einem
Konnektor-Import – findet die
[Etiketten-&-Tags-Übersicht](/etiketten) alle Rollen ohne Tag und/oder mit
offenem Etikett, mit Textfilter nach Sorte, Standort oder Nummer.
Exportiert und als gedruckt markiert werden nur die Etiketten, die
angezeigt **und** angehakt sind – was die Suche ausblendet, bleibt
unberührt. „Alle auswählen“ und „Alle abwählen“ wirken ebenfalls nur auf
die angezeigten Zeilen; unter der Liste steht, wie viele gerade gewählt
sind.

## Eine Rolle suchen

Der [Bestand](/) zählt, wie viele Rollen es von einer Sorte gibt. Wo eine
bestimmte Rolle liegt, zeigt die Seite [Rollen](/rollen): jede einzelne
Rolle mit Standort, Lager, Status und Restmenge.

- **Suchen:** ein oder mehrere Stichwörter eintippen – Material, Farbe,
  Standort, Lager oder die Nummer der Rolle. Die Liste wird sofort
  kürzer. Bleibt genau eine Rolle übrig, öffnet die Eingabetaste sie.
  Von der geöffneten Rolle führt **← Rollen** zurück zur Liste mit
  demselben Suchtext und derselben Auswahl.
- **Material wählen:** zeigt auch die Ausprägungen eines Materials, bei
  „PLA“ also auch „PLA Silk+“ – der erste Blick, wenn die gewünschte
  Sorte fehlt.
- **Verbrauchte Rollen** sind ausgeblendet, lassen sich aber dazuholen.

## Im Gebrauch

- **Auspacken:** setzt die Rolle von „verpackt“ auf „in Nutzung“ und das
  Etikett automatisch wieder auf „offen“ – gedacht für den Fall, dass sich
  beim Auspacken noch etwas ändert (z. B. die Lieferform). Versehentlich
  ausgepackt? **Wieder verpacken** setzt die Rolle zurück auf „verpackt“.
- **Restmenge** pflegen (Gramm oder Prozent) – optional, aber hilfreich,
  um eine fast leere Rolle zu erkennen.
- **Umlagern:** Standort ändern, bei eingeschalteter Lager-Funktion
  zusätzlich das Lager (Kiste/Fach) innerhalb des Standorts.
- **Verbraucht melden:** Rolle zählt danach nicht mehr zum Bestand. Das
  lässt sich nicht rückgängig machen, deshalb fragt die App vorher nach.

Was mit einer Rolle passiert ist, steht unten auf ihrer Seite im
**Verlauf**, neuester Eintrag oben: erfasst, ausgepackt, umgelagert,
Restmenge, Lieferform, Etikett, Tag, Inventur. Der Verlauf lässt sich
nur lesen. Bei Rollen, die schon vor dieser Funktion da waren, fehlen
frühere Umlagerungen und Restmengen – die hat die App damals nicht
festgehalten.

## Bestand prüfen und nachbestellen

Die [Bestandsübersicht](/) zeigt je Sorte und Standort den aktuellen
Bestand sowie Mindestbestand und Nachbestellmenge, beide direkt in der
Tabelle änderbar. Sind weniger verpackte Rollen da als der
Mindestbestand, markiert ein Hinweis die Zeile; angebrochene Rollen
stehen beim Bestand dabei („3 (1 offen)“).

Ob das, was die App zählt, wirklich im Regal liegt, prüft die
**Inventur** (Modul Inventur): „Inventur starten“ in der
Bestandsübersicht des Standorts, dann jede Rolle bestätigen. Am
schnellsten geht das mit NFC-Tags direkt auf der Inventurseite:
„Tag lesen“ und die Rollen nacheinander auflegen bzw. ans Handy halten.
Einzelheiten im Kapitel [Module](/hilfe/module).
