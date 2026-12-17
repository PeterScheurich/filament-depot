# User interface – Filament Manager

> Translation of the German [`docs/oberflaeche.md`](../oberflaeche.md), as of 2026-12-13. The German version is authoritative; references such as A-12 (requirement), E-262 (decision) and O-83 (open point) point into the German documents.

As of: 2026-11-13 · Phase 3. Sections without a “draft” note are
confirmed (the E number names the decision).

## Basic structure / navigation (confirmed, E-42; changed by E-238)

> **As of 2026-11-28:** The menu is being rebuilt according to E-238 – “Open
> roll” is now called “Rolls” and is built, “Goods received” has been added
> as a menu entry of its own (E-239), “Catalog” is no longer a
> menu entry (E-243).
> The text below describes the draft of E-42.

- **Start page = stock overview by default** (E-40), adjustable per
  device/browser (A-55, E-41). No separate dashboard.
- **Menu** (modules only when switched on, E-36):
  - **Stock** (start) – list of filaments with stock per location, filters
    (A-63), notices of stock below minimum (A-42) and pending
    labels (A-21) directly in the list.
  - **Open roll** – choose by hand from a list (A-52); with the NFC module
    additionally by scan, with the QR code module later by camera.
  - **Labels** (label printing module) – queue “Label pending”,
    export as CSV/Excel (A-21/A-22).
  - **Settings** – locations, minimum stock/reorder quantity (A-61),
    modules on/off, language/interface (colors, light/dark, font size),
    Home Assistant connection (module).
- **Filament view** (detail, clicked from the stock overview): shows the
  filament (manufacturer, name, color, photo, A-67/A-68/A-69) and below it the
  **roll view** with all rolls of this filament (A-70/A-71): status,
  remaining amount, location, label status, supply type.
- **Inventory check** (A-72–A-74) is not a menu entry of its own but an action
  per location: a button in the stock overview (E-275). With the NFC module
  the inventory check page reads tags itself, optionally continuously (E-278).
  For locations with storage, optionally for one storage (E-279).
- **Moving** (A-32) is an action on the individual roll, not a menu entry
  of its own.

## Stock overview (confirmed, E-43)

Filter bar (manufacturer, material, color, location, A-63; takes effect
immediately, without a button, E-246) above a
table with **one row per filament and location**:

| Column | Content |
|---|---|
| Color swatch | color circle, strong border (E-44) |
| Filament | manufacturer, name/material (text, never color only, A-67) |
| Location | name of the location |
| Stock | number of rolls except “used up” (A-62) |
| Minimum | minimum stock, editable inline (A-61) |
| Reorder | reorder quantity, editable inline (A-61) |
| Notice | “⚠ Minimum stock” when below it (A-42) or “N labels pending” (A-21) |
| Actions | “+”/“–” for the stock (A-65/A-66) |

Below it a button “New filament” (by hand, A-03, or from the catalog, A-64).
“+” creates a new roll “without tag”; “–” opens the roll selection for
booking out (A-65/A-66, details follow with the roll view).

## Add roll – goods received (confirmed, E-45/E-46/E-47)

One form: filament (search, take over from the catalog or create new,
A-03/A-64), location, supply type spool/refill (A-05), quantity (default
1, E-45). Saving creates an ID of its own for each roll (A-06), status
“packed”, label status “Label pending” (A-21), and increases the stock of the
filament at the location by the quantity (A-08).

Directly after that follows a **result list** with the N new rolls and their
IDs, to be worked through one after another as a checklist (E-46, A-09) – regardless of
the identification method, otherwise none of the identical-looking rolls could be
matched to its ID any more:

- **With the NFC module:** one button per row “Write tag now” (A-07);
  only after writing does the row count as done.
- **With direct label printing/QR code per roll** (once available, the first
  version only has the collective CSV/Excel export, A-21/A-22): likewise an
  immediate action per row, as soon as this function is built.
- **Otherwise:** the ID stays clearly readable and visible until the row is marked
  as done by hand (e.g. after the ID has been transferred to the packaging).
  The roll becomes permanently identifiable through the label printed later
  (A-21).

## Roll view – single roll (confirmed, E-47)

Reachable from the roll list of a filament (A-70), by NFC scan or later
by QR code. Shows and allows:

- **Filament** as the heading (link to the filament view), below it the
  **ID** in normal text size (one-to-one identifier, A-06). Until E-290
  the ID was the heading and the filament small below it.
- **Status** (packed → in use → used up, A-10) with an action
  matching the current status: “Unpack” (→ in use, automatically sets the label
  back to “pending”, A-13/A-23) or “Mark as used up”
  (A-15; not reversible, therefore asks first, E-248). As long as
  the roll is “in use”, “Pack again” leads back to
  “packed” (E-249). Times per status are recorded (A-17), but only shown
  small.
- **Remaining amount**, unit grams/percent (A-16), directly changeable.
- **Location**, with the action “Move” (A-32).
- **Label status** pending/printed (A-21/A-22).
- **Tag**: current tag ID or “without tag”, with the action “Assign tag”
  (NFC module) – also for the case of a refill onto an existing spool
  (A-14: the old roll becomes “used up” in the process).

## Roll list of a filament (confirmed, E-47, A-70)

List below the filament view: ID, status (badge), location, remaining amount,
label status, supply type. Tapping opens the roll view.

## Design (confirmed, E-48 to E-52)

- **Responsive (E-48):** Below a certain screen width,
  table rows become cards (label above the value, full width for
  +/- areas). Solves O-23 for all data-rich tables, not only the
  stock overview.
- **Light/dark (E-49):** follows the device setting first
  (`prefers-color-scheme`), can be overridden in the settings per device/browser.
  Each built-in scheme has a fixed accent color; custom schemes with
  their own accent color exist since E-282. In addition, one version each with high
  contrast (“Light, high contrast”, “Dark, high contrast”, E-280).
  Color, font family and weights are only in the variables at the beginning
  of `style.css` – a scheme is another set of them.
- **Font size (E-50):** four fixed levels (small/normal/large/very large)
  in the settings, a base font size, everything else scales relative
  to it (rem). Browser zoom remains possible in addition.
- **Accessibility (E-51):** goal WCAG 2.2 level AA – contrast ≥ 4.5:1,
  full keyboard operability, visible focus, form errors clearly
  associated, icon buttons labeled (for screen readers), tap areas of
  approx. 44×44 px or more, color never the sole carrier of information.
- **Multilingualism (E-52):** German, English, simplified variant
  (plain/easy-to-read language, combined for now) as equal options.
  All texts via translation keys, simple text catalogs per language.
  Choice stored per device/browser, like start page/light-dark/font size.

Settings (light/dark, font size, language, start page) are all in the
menu entry “Settings” (see basic structure) and stored per device/browser,
as long as there is no login (A-90).

## Building blocks (layout round, part C; defined in one place)

- **Button (E-254):** blue-tinted area, border in a stronger blue,
  text in the normal text color; slightly stronger under the pointer.
  Applies to every button and every link that looks like a button
  (text and icon buttons). The colors are variables per scheme
  (`--button-bg`, `--button-bg-hover`, `--button-border` in
  `app/static/style.css`). Blue like the links: what is blue can be
  operated.
- **Field (E-255):** border without fill, in a color of its own
  (`--field-border`) that reaches at least 3:1 against the page in both
  schemes. Applies to input, search and selection fields.
  Dividing lines and card edges keep the lighter line color
  (`--border-strong`). The appearance is tied to the field itself, never to the
  form or the row around it; number fields have the same width
  everywhere. The page check reports fields of one kind that look
  different on one page (E-276).
- **Size (E-256):** buttons and fields are at least 44 px
  high everywhere, icon buttons also 44 px wide – on the PC as on the smartphone. A
  checkbox or radio button together with its text becomes a 44 px
  high tap area. The size is a variable (`--target-size`).
  The class `ziel-44` remains only for what is neither button nor field
  (a stand-alone link, the label around a checkbox).
- **Icon (E-257):** a drawing of its own in the text color,
  22 px in size (grows with the font size), the same on every device –
  no more characters from the device's font. All icons are
  in one place (`app/core/symbole.py`); a template writes
  `{{ symbol("loeschen") }}`. The button still carries its name
  (tooltip and for screen readers). The help shows the same
  drawings.
- **Icon or word (E-258):** An icon is used only where there is no room for a
  word – in the row of a list or table, in the
  status line of the roll, next to the heading of the thing it
  acts on, and in the menu. Every form ends with a word
  (“Save”, “Create” …). Replaces the rule from E-95.
- **Disabled (E-259):** What does not exist in this installation
  (module off) is absent. What exists but does not work right now or for this account
  stays visible and is disabled: gray dashed
  border, no fill, text in the gray secondary color – the same for button, field
  and a link into a form. The reason is given as a sentence next to it
  (class `sperr-grund`, dashed line on the left), the disabled
  element refers to it. For a “Read only” account, `base.html` disables
  in one place; a link or button that cannot be recognized there by its
  address carries `data-aendern`. Exception: the buttons for
  the status change of the roll change with the status.
- **State in a table (E-260):** yes/no as an icon – check mark for
  “present / done”, empty circle for “missing / pending” –, with its name
  as tooltip and for screen readers: `{{ zustand("offen", "Tag fehlt") }}`.
  The status of the roll remains a word.
- **Header (E-261):** on the left the app's logo in the text color,
  44×44 px, leads to the start page; no lettering.
- **Type (E-273):** four levels – title, section, text,
  secondary info (`--schrift-*`), no other size. Text below a
  heading is text in full color; gray and small (`hint`) only for genuine
  secondary info. Table headers and card titles bold in the text color.
- **Numbers (E-272):** right-aligned in tables and number fields (class
  `zahl`).
- **Menu (E-267):** The entry of the area you are in is bold and
  underlined and named for screen readers (`aria-current`). Which
  page belongs to which entry is defined in one place (`menue_bereich`).
  Before the menu is the skip link “Skip to content” (E-268).
- **Roll page (E-266):** status and remaining amount first, QR code as the
  last block – the same order on every device.
- **Have no button fill** on purpose: the sign-out icon in the menu and
  buttons that look like a link (`.knopf-als-link`).

## Operating rules (layout round, part B; apply on every page)

- **Filters take effect immediately**, without a button (E-246).
- **Save with a button.** Every form on a page of its own ends
  with the save bar (`{{ speichern_leiste(...) }}`): it stays
  at the bottom edge of the window and reports “Not saved yet” (E-247,
  E-263).
- **Display takes effect immediately** (E-281): What only changes the appearance of this
  device (scheme, font size, content width, language) applies
  without a button as soon as it is chosen – page “Display”. Everything that
  is data, including the presetting (default location), stays with the
  button. A page always belongs entirely to one of the two kinds.
- **Back** (`{{ zurueck(ziel, name) }}`) leads to where you came from;
  `ziel` is the fixed level above, in case the origin is missing (E-262).
  Every page below the menu has this link.
- **Deleting that is not possible is disabled** – entries in use in
  lists, rolls outside “packed” (E-264).
- **Confirmation** before every deletion and everything that cannot be
  undone – nowhere else (E-248, E-249).
- **Edit via the pencil ✏️** – in the row of an entry or
  next to the heading. A name as a link only leads to viewing. What
  can be created can also be edited (E-250). Exception:
  links to a mailbox or a rule lead directly into its
  form, because there is no page for viewing them (E-251).
- **One word and one icon per action** (E-252): ✏️ Edit,
  💾 Save, 🗑 Delete, ⎋ Sign out; “Create” has always been shown as a word
  since E-258. “Take over”
  brings a suggestion into a form (it is only saved there),
  “Add” creates rolls, “Read in” brings order mails into the
  open items, “Discard” removes an item from the list
  without deleting it.

## Where each rule is defined and what safeguards it (E-277)

A rule for “every page” only applies once it is in **one**
place in the code and a test notices when someone builds around it. This
table shows both. If a check is missing, it is stated here – not only
in memory.

“Page check” = `tests/seitenpruefung.js`, runs on every page from
`tests/seiten.py` (rule name in quotation marks). The other tests
are under `tests/`.

| Rule | Defined in one place | Safeguarded by |
|---|---|---|
| Button (E-254) | `style.css`: `.button, button` | `test_bausteine` (fill, border); page check “knoepfe-uneinheitlich” |
| No button fill | `.knopf-als-link`, `.icon-nav-link` | named as the only exception in “knoepfe-uneinheitlich” – every other button must look the same |
| Preview of a color scheme (E-282) | `inert` on `.schema-vorschau` | excluded in “knoepfe-uneinheitlich” and “felder-uneinheitlich”: only shown, never used, in the colors of the scheme |
| Field (E-255, E-276) | `style.css`: `:where(input…, select, textarea)` | `test_bausteine` (border color, not on the container); page check “felder-uneinheitlich” |
| Size 44 px (E-256) | `--target-size` | `test_bausteine`; page check “flaeche-unter-24”, “flaeche-unter-44” |
| Icon (E-257) | `app/core/symbole.py` | `test_bausteine`, `test_woerter` |
| Icon or word (E-258) | macros and `symbol()` | `test_bausteine` (icon only in rows and menu) |
| Disabled (E-259) | `style.css` `:disabled`/`.gesperrt`; `base.html` for “Read only” | `test_bausteine`, `test_bedienung` (read only) |
| State in tables (E-260) | `zustand()` in `app/core/symbole.py` | `test_sprache` (name of the state in German and English) |
| Header (E-261) | `base.html` | `test_bausteine` |
| Type (E-273) | `--schrift-*` | `test_bausteine` (four levels, no other size) |
| Font size (E-50) | `data-schriftgroesse`, levels in rem | `test_bausteine` (takes effect everywhere) |
| Numbers (E-272) | class `zahl` | page check “zahl-nicht-rechts” (recognized by the content, not by the class); `test_bedienung` (stock) |
| Menu, skip link (E-267, E-268) | `base.html`, `menue_bereich` | `test_bausteine`, `test_bedienung` |
| Roll page (E-266) | `rolle.html` | `test_kernablaeufe` |
| Smartphone (E-48) | `@media (max-width: 700px)` | page check “ueberbreite”, “flaeche-unter-44” |
| Light/dark (E-49), high contrast (E-280) | color variables per scheme | `test_bausteine` (same variables); page check contrast in six combinations |
| Custom scheme only from three base colors, the rest derived with minimum values (E-282) | `app/core/farbschema.py` | `test_farbschemata` (derivation for four color sets, blocked below 4.5:1) |
| Color, font family, weight only from variables (E-280) | variable blocks at the beginning of `style.css`; intentionally fixed colors as `--fest-…` | `test_bausteine` (no fixed color, font family or number as weight outside them) |
| Content width (E-63) | `--content-max-width` on `<main>` in `base.html` | page check “inhaltsbreite” |
| Accessibility (E-51) | – (cross-cutting) | page check: contrast, names, headings, labels |
| Languages (E-52) | `app/sprachen/`, `t()` | `test_sprache`, `noch_feste_texte*.json` (may only get shorter) |
| Filters take effect immediately (E-246) | `form[data-sofort]`, script in `base.html` | `test_bedienung` |
| Save bar (E-247, E-263) | `speichern_leiste()` in `_macros.html` | `test_bearbeiten` (every form on a page of its own), `test_bedienung` |
| Display takes effect immediately (E-281) | `einstellungen_darstellung.html` (the only page of this kind) | `test_bedienung` (`test_darstellung_wirkt_sofort_vorbelegung_braucht_den_knopf`) |
| Back (E-262) | `zurueck()` in `_macros.html`, script in `base.html` | page check “zurueck-fehlt” (every page below a menu entry); `test_bedienung` (target) |
| Deleting disabled (E-264) | `knopf_loeschen()`, `sperr_grund_verwendet()` in `_macros.html`; check `ist_verwendet()` in `core/verwendung.py` | `test_bearbeiten`, `test_kernablaeufe`, `test_bausteine` (no copy of its own in a list) |
| Confirmation (E-248, E-249) | `data-rueckfrage`, script in `base.html` | `test_rueckfrage` |
| Edit via the pencil (E-250, E-251) | `knopf_bearbeiten()` in `_macros.html` | `test_bearbeiten`, `test_bausteine` |
| Hidden stays hidden (E-300) | one rule `[hidden]` at the beginning of `style.css` | `test_bausteine` (no second `[hidden]` rule) |
| One word per action (E-252) | language files | `test_woerter` |

**Not automatically checkable**, remains for viewing: whether a page
can be operated sensibly by keyboard, whether texts are understandable, whether
color is anywhere the sole carrier of information, and whether a button is
in the place where it belongs (like the save button before E-276).

**New rule for “every page”:** only enter it once place and check
are settled.
