# Module

Zusatzfunktionen neben der Bestandsverwaltung, einzeln ein- und
ausschaltbar. Ausgeschaltet verschwindet ein Modul vollständig aus der
App, auch aus der Navigation – wer es nicht braucht, merkt nichts davon.
Alle Module stehen auf einer Seite:
[Einstellungen → Module](/einstellungen/module). Dort schaltest du sie ein
und aus (nur Admin-Konten, falls die Anmeldung eingeschaltet ist) und
siehst bei jedem, ob es aufs Internet zugreift und ob es ein anderes Modul
braucht. Nur die Anmeldung wird auf ihrer eigenen Seite eingerichtet und
geschaltet, weil dazu ein Benutzerkonto gehört.

## NFC

Ordnet einer Rolle einen NFC-Aufkleber zu. Hält man das Smartphone daran,
öffnet sich direkt diese Rolle in der App – ohne Tippen oder Suchen.

**Lesen/Scannen** (eine Rolle öffnen) funktioniert mit jedem NFC-fähigen
Smartphone, unabhängig vom Betriebssystem – ein einfaches Antippen des
Tags reicht, das ist kein Web-NFC und keine Browser-Funktion.

**Schreiben** (einer Rolle einen Tag zuordnen) braucht dagegen
Web-NFC-Unterstützung im Browser – bisher nur ein **Android**-Smartphone
mit NFC (Chrome). **iPhones/iOS unterstützen das grundsätzlich nicht**
(Apple-Einschränkung, keine App-Beschränkung). Alternativ geht Schreiben
auch über einen [USB-NFC-Leser am PC](/einstellungen/nfc-pc-helfer) –
siehe dort. Läuft die App nicht auf demselben PC, gibst du ihre Adresse
dort einmal mit „Diese Adresse freigeben“ frei; der Helfer fragt dazu in
einem eigenen Fenster nach.

Schreiben mit dem Smartphone braucht außerdem eine **sichere
Verbindung**: Die Adresse der App muss mit `https://` beginnen. Wird die
App im Heimnetz über `http://` oder nur über ihre IP-Adresse aufgerufen,
zeigt sie am Smartphone „NFC: braucht HTTPS“ – das ist eine Vorgabe des
Browsers, keine der App. Für HTTPS kommt ein Reverse-Proxy mit
Zertifikat vor die App (siehe Installationsanleitung). Ohne HTTPS geht
weiterhin: Tags lesen, und Tags schreiben mit dem USB-NFC-Leser am PC.

**Welche Rolle ist das?** Hast du eine Rolle mit Tag in der Hand und
weißt nicht, wohin sie gehört: In der [Rollenliste](/rollen) auf
„Tag lesen“ drücken und den Tag an den Leser oder das Smartphone halten.
Die App öffnet die Rollenseite mit Standort, Lager und Status. Gehört der
Tag zu keiner Rolle, sagt sie das. Eine Inventur braucht es dafür nicht.

Einen Tag von seiner Rolle lösen (etwa falsch zugeordnet oder verloren)
und alle Tags nach einem Umzug auf eine andere Adresse umschreiben:
siehe [Typische Abläufe](/hilfe/ablaeufe).

## Katalog

Durchsucht eine öffentliche Filament-Datenbank (SpoolmanDB) und übernimmt
beim Anlegen einer Sorte Hersteller, Material, Farbe und technische Daten
– spart Tipparbeit, ist aber nur ein Vorschlag, keine verbindliche Quelle.
Greift dafür aufs Internet zu. Deshalb ist der Katalog bei einer neuen
Installation ausgeschaltet. Wo er helfen würde – in den Ersten Schritten,
bei Herstellern, Materialien und einer neuen Sorte –, bietet die App ihn
an und sagt, wohin sie sich verbindet; ein Knopf schaltet ihn ein.
Ausgeschaltet lädt die App diese Liste nicht.

Der Katalog steht nicht im Menü. Zu finden ist er dort, wo eine Sorte
entsteht: über [Wareneingang](/wareneingang) und über
[Neue Sorte](/sorten/neu).

Zum Katalog gehört auch der Knopf „Vorschlag von Wikipedia holen“ beim
Bearbeiten eines Materials: Er holt für gängige Basismaterialien wie PLA
oder PETG eine Kurzbeschreibung von Wikipedia. Ist der Katalog
ausgeschaltet, gibt es den Knopf nicht – dann holt die App nichts mehr aus
öffentlichen Quellen im Internet.

## Etikettendruck

Sammelt Rollen mit offenem Etikett in einer Warteschlange
([Etiketten](/etiketten)) und exportiert sie gesammelt als CSV oder Excel
für den eigenen Drucker. Kein direkter Druck aus der App heraus – das
Drucken selbst übernimmt die eigene Drucker-Software.

Die Spalten der Datei heißen immer gleich (ID, QR-Code, Hersteller, Typ,
Farbe), egal in welcher Sprache die App gerade angezeigt wird. So passt
eine einmal eingerichtete Etiketten-Vorlage auf jedem Gerät.

## Anmeldung

Im Grundzustand gibt es genau einen Zugriff für alle, ganz ohne Konto.
Wer die App mit mehreren Personen oder von außen erreichbar nutzt, schaltet
die Anmeldung bewusst unter [Einstellungen → Anmeldung](/einstellungen/anmeldung)
ein: Benutzerkonten mit Rollen (Admin, Standard, Nur lesen), Sitzungsverwaltung, und ein
eigener Schalter, ob ein gescanntes Etikett (QR-Code) oder ein getipptes
NFC-Tag weiterhin ohne Anmeldung auf die jeweilige Rolle zugreifen darf.
Das Löschen einer Rolle verlangt dabei immer eine Anmeldung.
Bestehende Konten bleiben beim Abschalten gespeichert und stehen beim
erneuten Einschalten wieder bereit.

Ein Konto mit der Rolle „Nur lesen“ kann alles ansehen und exportieren,
aber nichts ändern – auch keine Tags schreiben. Alles, was etwas ändern
würde, bleibt für ein solches Konto sichtbar und ist gesperrt; oben auf
der Seite steht der Grund.

Ein neues Kennwort meldet die anderen Geräte ab: Setzt ein Admin das
Kennwort eines Kontos zurück, sind alle Geräte dieses Kontos abgemeldet.
Wer sein eigenes Kennwort neu setzt, bleibt nur an diesem Gerät
angemeldet.

Eine Anmeldung bleibt auf dem Gerät bestehen, solange es benutzt wird.
Wird sie 90 Tage nicht genutzt, endet sie von selbst – ein vergessenes
oder verlorenes Gerät verliert so den Zugang, auch wenn niemand daran
denkt. Ein Neustart des Rechners, auf dem die App läuft, meldet
niemanden ab. Benutzen mehrere Personen denselben PC oder Browser:
nach der Arbeit oben mit **⎋** abmelden – sonst arbeitet die nächste
Person unter deinem Konto.

## Konnektoren

Lesen eine extern erzeugte Datei ein und schlagen daraus Positionen zum
Erfassen vor, statt sie von Hand anzulegen – siehe
[Typische Abläufe](/hilfe/ablaeufe). Bisher ein Konnektor:
Bambu-Lab-Bestellmail (als `.eml`-Datei hochgeladen). Weitere Konnektoren
folgen demselben Muster. Was ein Konnektor einliest, landet für alle
gemeinsam unter [Offene Positionen](/wareneingang/positionen). Zu finden
über [Wareneingang](/wareneingang) – einzurichten gibt es nichts, das
Modul hat deshalb keinen Eintrag in den Einstellungen.

## Mail-Posteingang

Durchsucht ein oder mehrere eigene Postfächer (per IMAP, nur lesend) nach
Bestellmails und übergibt Treffer an einen Konnektor – statt die Mail als
Datei hochzuladen. Welche Mails gemeint sind, legst du über Regeln fest
(Absender, Betreff, Text). Abgerufen wird nur auf Knopfdruck. Braucht das
Modul Konnektoren; im Auslieferungszustand ausgeschaltet. Nach dem
Einschalten: Postfächer und Regeln einrichten unter
[Einstellungen → Mail-Posteingang](/einstellungen/posteingang) – zur
Regel gehört auch, wie viele Tage zurück gesucht wird und wohin die
gefundenen Mails gehen. Abrufen über [Wareneingang](/wareneingang) →
„Bestellmail aus dem Postfach“: Ein Knopf durchsucht alle aktiven
Regeln, darunter wählst du aus, welche der gefundenen Mails eingelesen
werden.

Das Kennwort eines Postfachs wird nach dem Speichern nicht mehr
angezeigt; beim Bearbeiten lässt du das Feld leer, um es zu behalten.
Ist die Anmeldung eingeschaltet, richten nur Admin-Konten Postfächer
ein. Regeln und das Abrufen bleiben für alle Konten offen, die ändern
dürfen.

## Inventur

Prüft, ob die Rollen, die ein Standort laut App hat, wirklich da sind.
Gestartet wird sie mit „Inventur starten“ in der Bestandsübersicht des
Standorts; es läuft immer nur eine. Nutzt der Standort Lager, wählst du
daneben, ob der ganze Standort oder nur ein Lager geprüft wird. Mehrere
Personen können gleichzeitig in dieselbe Inventur zählen; jede Rolle
zählt nur einmal.

Solange sie läuft, zählt jede Rolle als gefunden, deren Seite du öffnest
– per NFC-Tag, QR-Code oder Klick. Oben auf der Rollenseite steht dann,
wie weit die Inventur ist; „Doch nicht gefunden“ nimmt das zurück.
Rollen ohne Tag und Etikett bestätigst du auf der Inventurseite mit
„Vorhanden“.

Schneller geht es mit „Tag lesen“ direkt auf der Inventurseite (nur
mit dem Modul NFC): am Android-Handy den Tag ans Gerät halten, am PC
auf den USB-Leser legen. Die Rolle des Tags zählt sofort, ohne dass
sich ihre Seite öffnet. Ist „Nach jedem Tag weiterlesen“ angehakt,
liest die Seite einen Tag nach dem anderen, bis du „Lesen beenden“
drückst; ohne Haken liest sie einen Tag je Klick. Die Wahl merkt sich
das Gerät. Ein Tag, das eine andere Installation der App beschrieben
hat (etwa eine Testinstallation), wird gemeldet und nicht gezählt.

Liegt eine Rolle im Regal, die die App noch nicht kennt, erfasst du sie
mit „Rolle erfassen“ auf der Inventurseite: Standort und Lager sind
schon ausgewählt, und die neuen Rollen zählen gleich als gefunden.

Für jede Rolle, die nicht gefunden wurde, entscheidest du selbst:
verbraucht melden, an einen anderen Standort (bei einem Lager auch in
ein anderes Lager) umlagern oder so lassen. Eine Rolle, die du hier
findest, die aber woanders gebucht ist, lässt sich mit „Hierher
umlagern“ richtigstellen. Nichts
davon geschieht von selbst.

Eine Inventur darf auch über Tage offen bleiben. „Inventur abschließen“
merkt sich Datum und Ergebnis – es steht danach in der
Bestandsübersicht. „Inventur verwerfen“ löscht sie samt den Funden.

## Home Assistant und andere Programme

Kein eigenes Modul: Home Assistant liest den Bestand über den
[API-Zugang](/einstellungen/api-zugang), siehe Kapitel
[Einstellungen](/hilfe/einstellungen).

## Was noch kommt

Weitere Module sind möglich und teils schon angedacht, etwa eine Waage
für die Restmenge, Konnektoren für weitere Shops oder ein direkt
angesteuerter Etikettendrucker. Sie kommen nach und nach dazu; die
Grundfunktionen gehen vor.
