# Begriffsliste Deutsch–Englisch

Stand: 2026-11-13 · vor dem ersten Code angelegt (E-33). Legt fest, wie
deutsche Fachbegriffe im Code (Bezeichner, Tabellen-/Spaltennamen) heißen.
Wächst bei Bedarf weiter; Code bleibt Englisch, Doku/Besprechung Deutsch.

| Deutsch | Englisch (Code) | Hinweis |
|---|---|---|
| Produktgruppe | `product_group` | E-37 |
| Sorte / Filamentsorte | `product` | generisch, nicht `filament` (E-37) |
| Rolle / Exemplar | `item` | das physische Stück (A-06) |
| Standort | `location` | |
| Bestand | `stock` | immer gezählt, nie gespeichert (A-62) |
| Mindestbestand | `minimum_stock` | je Sorte+Standort (A-40); verglichen nur mit verpackten Rollen (E-308) |
| Nachbestellmenge | `reorder_quantity` | A-41 |
| Nachbestellvorschlag | `reorder_suggestion` | A-42 |
| Tag (NFC-Sticker) | `tag` | trägt nur eine feste ID (A-07) |
| Tag-Zuordnung | `tag_assignment` | Historie Tag→Rolle (A-11) |
| Etikett | `label` | |
| Lieferform | `supply_type` | Spule/Nachfüllung (A-05) |
| Spule | `spool` | Wert von `supply_type` |
| Nachfüllung | `refill` | Wert von `supply_type` |
| Status (Rolle) | `status` | `packed` / `in_use` / `consumed` (E-19) |
| Restmenge | `remaining_amount` | Gramm/Prozent (A-16) |
| Hersteller | `manufacturer` | |
| Material | `material` | PLA, PETG, … |
| Farbe (Name) | `color_name` | nie nur Farbfeld (A-67) |
| Farbe (Hex) | `color_hex` | |
| Umlagerung | `relocation` | A-32, Tabelle folgt beim Bau |
| Inventur | `inventory_check`, `inventory_find` | A-72–A-74, E-275 |
| Modul | `module` | |

## Englisch in der Oberfläche (E-221)

Wie die Fachbegriffe in der englischen Oberfläche heißen – nicht
dasselbe wie die Bezeichner im Code oben (dort ist eine Sorte ein
generisches `product`). Von Peter bestätigt am 2026-11-27 (E-222).
Amerikanische Schreibweise.

| Deutsch | Englisch (Oberfläche) | Hinweis |
|---|---|---|
| Sorte | filament | nicht „sort“, nicht „type“ (stößt mit „spool type“ zusammen und meint im 3D-Druck meist das Material); mit künftigen Produktgruppen (E-37) ggf. „product“ |
| Rolle | roll | nicht „spool“ – das ist die Lieferform Spule |
| Spule / Nachfüllung | spool / refill | |
| Bestand | stock | |
| Standort / Lager | location / storage | |
| Hersteller / Material / Farbe | manufacturer / material / color | |
| Etikett / Tag | label / tag | |
| Katalog | catalog | |
| Modul | module | |
| Konnektor | connector | |
| Mail-Posteingang | mail inbox | |
| Anmeldung | login | Modul und Seite; die Handlung: „Anmelden“ = „sign in“, „Abmelden“ = „sign out“ |
| Benutzer / Rolle eines Kontos / Kennwort / Sitzung | user / role / password / session | „Rolle“ des Kontos nie „roll“ (E-229) |
| Einstellungen / Hilfe | settings / help | |
| verpackt / in Nutzung / verbraucht | packed / in use / used up | Status einer Rolle; „Auspacken“ = „Unpack“, „Verbraucht melden“ = „Mark as used up“ (E-224, von Peter bestätigt am 2026-11-27) |
| Etikett offen / gedruckt | pending / printed | (E-224) |
| Umlagern | move | (E-224) |
| Spulentyp / Leergewicht | spool type / empty weight | (E-224) |
| Stammdaten | master data | (E-224) |
