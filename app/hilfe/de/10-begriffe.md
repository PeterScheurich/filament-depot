# Begriffe

Die wichtigsten Wörter, die in der App immer wieder vorkommen.

## Standort

Ein Ort, an dem Filament liegt – zum Beispiel „Werkstatt“ oder „Büro“.
Bestände und Mindestbestände werden **je Standort** getrennt geführt.
Ohne mindestens einen Standort lässt sich keine Rolle erfassen.

## Lager

Eine feinere Unterteilung innerhalb eines Standorts, zum Beispiel eine
Kiste oder ein Regalfach. **Optional:** Die Lager-Funktion wird je
Standort eingeschaltet ([Einstellungen → Stammdaten → Lager](/lager)). Wer sie nicht
braucht, merkt von ihr nichts.

Das Lager einer Rolle gilt als „zuletzt bekannter Ort“: Es bleibt stehen,
während die Rolle in Benutzung ist, und ändert sich erst, wenn du sie
ausdrücklich umlagerst.

Eine neue Rolle kommt in das **Standard-Lager** ihres Standorts. Lagerst
du nach Material, kannst du je Material ein eigenes Standard-Lager
festlegen, etwa „PLA in Kiste A“ (auf der Lager-Seite unter „Standard-Lager
je Material“). Varianten wie „PLA Silk+“ folgen dabei ihrem Basismaterial.
Das gilt beim Erfassen, im Wareneingang und beim Umlagern an einen anderen
Standort.

## Hersteller und Material

Stammdaten, aus denen eine Sorte zusammengesetzt ist – zum Beispiel
„Bambu Lab“ und „PLA“. Ein Material kann auf einem anderen aufbauen,
etwa „PLA Silk+“ auf „PLA“.

## Sorte

Ein bestimmtes Filament, wie man es kaufen kann – zum Beispiel
„Bambu Lab PLA Basic, Schwarz, 1 kg“. Eine Sorte legst du einmal an, von
Hand oder aus dem Katalog, und erfasst dann beliebig viele Rollen davon.

## Rolle

Ein einzelnes, tatsächlich vorhandenes Exemplar einer Sorte. Jede Rolle
hat eine eigene Nummer und einen Zustand:

| Zustand | Bedeutung |
|---|---|
| verpackt | noch originalverpackt |
| in Nutzung | ausgepackt, wird verbraucht |
| verbraucht | leer – zählt nicht mehr zum Bestand |

Eine verbrauchte Rolle bleibt als Historie erhalten. Ändern lässt sie
sich nicht mehr: Umlagern, Etikett und Tag sind auf ihrer Seite gesperrt.

## Lieferform

Ob eine Rolle **mit eigener Spule** kam oder als **Nachfüllung** für eine
wiederverwendbare Spule.

## Bestand

Wie viele Rollen einer Sorte an einem Standort vorhanden sind, ohne die
verbrauchten. Der Bestand wird **immer aus den einzelnen Rollen
gezählt** – du trägst ihn nie als Zahl ein, sondern erfasst Rollen.

## Mindestbestand

Ab welcher Anzahl eine Sorte als „⚠ unter Mindestbestand“ markiert wird. Wird in
der Bestandsübersicht je Sorte und Standort eingestellt.

Gezählt werden dabei nur **verpackte** Rollen: Eine angebrochene Rolle
kann fast leer sein, und nachbestellt wird für den Vorrat. Zum Bestand
gehört sie trotzdem – deshalb steht bei Bestandszahlen, wie viele Rollen
davon angebrochen sind, zum Beispiel „3 (1 offen)“.

## Tag

Ein kleiner NFC-Aufkleber auf der Rolle. Hält man das Smartphone daran,
öffnet sich direkt diese Rolle in der App. Ein Tag gehört immer zu
höchstens einer Rolle.

## Etikett

Ein Schild mit Text und QR-Code für eine Rolle. Etiketten sammeln sich in
einer Warteschlange und lassen sich gesammelt als Datei für den eigenen
Drucker exportieren.

## Modul

Eine zuschaltbare Zusatzfunktion, zum Beispiel NFC, Katalog oder
Etikettendruck. Ausgeschaltete Module verschwinden vollständig aus der
App ([Einstellungen → Module](/einstellungen/module)).
