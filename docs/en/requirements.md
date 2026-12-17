# Requirements – Filament Manager

> Translation of the German [`docs/anforderungen.md`](../anforderungen.md), as of 2026-12-13. The German version is authoritative; references such as A-12 (requirement), E-37 (decision) and O-48 (open point) point into the German documents.

As of: 2026-11-13 · Phase 1 (domain analysis) completed · Authoritative document

## 1. Goal

Keep track of the filament stock at several locations at all times, without
having to record new rolls by hand, and reorder in good time.

## 1a. Structure: base product and modules

- A-00 The **base product** is a stock management for filaments that can be
  operated **completely by hand** – without interfaces and without NFC
  or QR code. Everything that belongs to filaments can be stored in it.
- A-01a Everything else is a **module**: optional, can be switched on
  individually; without them the base product works fully (see A-96). The
  structure provides for **further modules to be added later** (e.g. a more
  direct printer connection).
- A-01b **Basic functions first.** Simplifications, automations and
  technical aids (e.g. scale, further connectors) are added step by step
  – as a module or as an additional way alongside the manual way, never
  instead of it. The help tells users this explicitly (E-296).

| Module | Purpose | Timing |
|---|---|---|
| NFC | Recognize rolls by NFC sticker (smartphone, Web NFC) | first version |
| QR code | Recognize rolls by QR code (camera); alone or together with NFC | later |
| Catalog | Fetch a filament list from the internet, take over filaments from it | first version |
| Label printing | Labels with QR code, queue, independent of the printer | first version as export (CSV or Excel); more later |
| Home Assistant | Show stock in HA; more integration later | built as API access in the base product, the connection lives in HA (E-286); more later |
| Login | Access from outside | built (E-111 ff.) |
| Connectors | Read in orders instead of recording rolls one by one | built, first one: Bambu Lab order mail (E-119) |
| Mail inbox | Fetch order mails via IMAP and pass them to a connector | built (E-188) |
| Inventory check | Compare the stock of a location with the shelf (ch. 9a, E-275) | with the first release to others |

## 2. Recording at goods receipt

- A-01 New rolls are recorded **on arrival**, not only when loaded into the AMS.
- A-02 Recording works **by hand** (base product). With the NFC module,
  additionally via **smartphone** (Android, Web NFC); the module is developed
  right along with it.
- A-03 Filaments are created **by hand** (material, color, weight,
  etc.). With the catalog module they can instead be taken over from a filament
  list. Manufacturer and material are separate master data
  with a maintenance page, chosen from a list instead of typed freely (E-57,
  E-59). Color remains free text – see A-67a. A material can be a
  manufacturer-specific variant of a base material (e.g. “PLA
  Silk+” for “PLA”) and carries a description of what it is good for (E-62).
- A-04 Bambu Lab filaments first; further manufacturers later.
- A-05 During recording it is specified whether it is a **spool** or a
  **refill**.
- A-06 Every recorded roll receives a **unique (one-to-one) ID**.
- A-07 The ID is written to an **NFC sticker** (25 mm), together
  with a URL that opens the roll view directly when tapped, entirely
  without a previously opened app (E-61). The ID additionally stays on the tag,
  as a fallback in case the address of the installation ever changes.
- A-08 Recording a roll increases the stock of the filament at the
  chosen location by one.
- A-09 In a **batch recording** (several rolls of the same filament in
  one operation, E-45), every newly created roll must be processable individually
  with its own ID – regardless of whether the ID is attached to the physical
  roll by NFC tag, QR code/label or by hand. Only
  this way can every physically present roll be matched to the correct ID
  (E-46).

## 3. Roll, tag and life cycle

- A-10 A roll has a **status**: packed → in use → used up.
  Used-up rolls remain stored so that it can later be evaluated
  which material was used up how often (E-19).
- A-17 For each roll the points in time are recorded: **addition to stock**,
  **start of “in use”** and **“used up”**.
- A-16 A **rough remaining amount** can be recorded by hand for a roll. The
  unit is configurable: **grams or percent** – users decide.
  For Bambu rolls possibly later from Home Assistant/AMS, or by scale (module,
  see ch. 14).
- A-11 A tag is assigned to at most **one** roll. The app stores the
  assignment tag → roll; the history of earlier assignments is kept.
- A-12 **Storage:** The sticker (with protective film) sits in a printed
  holder that clips onto the edge of the wrapping film of the packed roll.
- A-13 **Unpacking:** The sticker is stuck directly onto the side of the spool. The
  roll keeps its ID; the status changes to “in use”.
- A-14 **Refill on an existing spool:** The tag on the spool is assigned to the new
  roll; the previous roll becomes “used up”.
- A-15 **Consumption:** A roll can be reported as used up (scan the tag
  or manually); the stock decreases.

## 4. Labels

- A-20 For every roll there is a **label** with readable text and a **QR code**,
  through which the roll can be opened in the app (even without NFC).
- A-21 At the time of recording, a printer may not be available. Rolls therefore
  receive the status **“Label pending”** and end up in a print queue.
- A-22 Pending labels can be printed together later. After that the status is
  “printed”.
- A-23 When unpacking and when assigning a refill, the app automatically sets the roll
  back to “Label pending” (new label for the spool).
- A-24 Label printing is **not tied to any particular printer**. The first
  target case are the Brother devices PT-P710BT and PT-D600; other printers must
  be possible (E-16).

## 5. Locations

- A-30 There are several **locations** (initially Stuttgart, Neunkirchen).
- A-31 Stock is kept **strictly separate** per location.
- A-32 A **move** between locations is possible and is logged.

## 6. Minimum stock and reordering

- A-40 A **minimum stock** can be maintained per filament and **location**.
  Locations are fundamentally independent of each other.
- A-41 A **reorder quantity** can be maintained per filament.
- A-42 If the stock falls below the minimum stock, the app creates a
  **reorder suggestion** with the reorder quantity. Only packed rolls are
  compared; opened ones belong to the stock but do not count here (E-308).
- A-43 If the reorder quantity is **smaller than the minimum stock**, the
  app points this out (a notice, no blocking): otherwise the stock would be
  below the minimum stock again immediately after a reorder.

## 7. Platforms

- A-50 NFC functions primarily via the smartphone, but only with an
  **Android** device with NFC and a browser capable of Web NFC (Chrome). **iOS/iPhone
  does not support Web NFC at all** (E-03) – there (or without the NFC module)
  a roll can still be opened by hand as usual (A-52).
- A-51 Note for later: **NFC on the PC** with a USB NFC reader/writer,
  if technically feasible. Conceivable directly from the app or via an
  additional, standalone helper program on the PC (browsers usually cannot
  address USB NFC devices directly, see E-03). Not part
  of the first version; but the architecture should not rule it out (E-34).
- A-52 A roll is opened **by hand** (selection in the app). Additionally
  via **NFC** (module, first version) and/or **QR code** by camera (module,
  later). Both modules can be used individually and also work together
  (E-15).
- A-53 The app can be used **independently of platform**: in the browser on PC,
  smartphone and tablet, regardless of the operating system. The only exception is what
  is technically bound to a platform (NFC module in the first version:
  Android/Chrome, E-03; NFC on the PC later, A-51).
- A-102 Despite platform independence (A-53), the app is conceptually intended
  as a **desktop/larger-screen app** – that is where the focus of
  design and operation lies (cf. [user-interface.md](user-interface.md)). The smartphone is an
  **optional, mobile additional device** for simple management on site (e.g.
  scanning a tag, briefly looking up a roll), not the primary working environment.
  Originally the smartphone was also the only way to use NFC at all
  without installation (A-50/E-03) – with the USB NFC reader on the PC (A-51,
  implemented E-174 ff.) this is no longer the only option.
- A-54 On smartphone and tablet the app can be placed on the home screen with its **own icon**
  and launched from there like an app (E-32).
- A-55 Which page appears first on opening is **configurable**.
  The default is the stock overview (E-40). Since there is no login yet
  (A-90), the choice applies per device/browser, not to the installation
  as a whole (E-41).

## 8. Stock overview

- A-60 Display of the current **stock levels** per filament and location.
- A-61 Editable in the overview: **minimum stock** and **reorder quantity**.
- A-62 Stock is always **counted from the individual rolls**, never stored as a free
  number. All rolls except “used up” count toward stock, i.e.
  also those in use.
- A-65 **Increasing stock** in the overview creates new rolls. Like
  every roll they get an ID, but have **no tag** yet and are recognizable as “without tag”.
  A tag can be assigned later (write/scan the sticker).
- A-66 **Decreasing stock:** The app shows all existing rolls of the filament;
  the user chooses which ones are booked out. The app never decides this
  on its own. By scanning (NFC/QR), existing rolls can be marked as “present” and
  thus protected from being booked out.
- A-63 **Filters** by manufacturer, filament type, color, location, among others.
- A-64 Adding **new filaments** to the stock (from the catalog).
- A-67 The **color** is additionally shown as a color swatch (from the hex value
  of the catalog). The color name always remains visible as text – color never as the
  sole carrier of information (accessibility).
- A-67a Color is **deliberately not master data** (unlike manufacturer/
  material, A-03): color definitions differ per manufacturer. When
  creating manually, the app remembers the last used hex value for
  manufacturer+color name and suggests it next time (E-58).
- A-68 Where available, a **product photo** is shown. Photos are not shipped with
  the app but optionally loaded from the web (E-14). If
  one is missing, the color swatch is sufficient. *(Source of the image addresses open, see O-17.)*
- A-69 Optionally, **own photos** can be stored for a filament.

## 9. Roll view

- A-70 For a filament, the individual **rolls with their IDs** can
  be displayed.
- A-71 Visible and editable per roll: status (A-10), rough remaining amount (A-16),
  location, label status.

## 9a. Inventory check

As a separate module (E-275); for the procedure see there.

- A-72 An **inventory check** per location is possible: all existing rolls are
  scanned (NFC or QR) and thereby confirmed as present. With the NFC
  module, the inventory check page also reads tags itself, optionally continuously
  (E-278). If the location uses storage, the inventory check also works for a
  single storage (E-279).
- A-73 Rolls without tag/label are confirmed by hand in the inventory check.
  A simple list “rolls without a tag” is enough for this – it also covers the case
  that the NFC module (E-103) was off for a while and rolls without a tag
  were added; no separate overview needed for it (Peter, 2026-11-14).
- A-74 After the inventory check the app shows: confirmed rolls, rolls not found
  and unknown tags (unknown tags as a message when reading, tags of
  another installation are recognized; an unknown roll can be recorded
  directly from the inventory check, E-279). What happens to rolls not found (book out,
  assign to another location) is decided by the user.

## 10. Home Assistant

- A-79 Home Assistant is a **separate module** (A-96). *Changed with
  E-286:* The queries belong to the base product (API access with token);
  the connection itself lives in Home Assistant. The interface is
  designed so that later, more extensive integration is possible (A-81).
- A-80 First version: **current stock readable in HA** (display only).
- A-81 Conceivable later: stock changes from within HA, e.g. automatically when
  the Bambu integration reports an empty AMS spool; taking over the remaining amount of Bambu rolls
  from HA.

## 11. Login

- A-90 First expansion stage: use **internally without login**.
- A-91 Later expansion stage: access **from outside**, then with login.
  The architecture must provide for this from the start.

## 12. Independence

- A-95 The app is developed as a **standalone application**, independent of
  MyTools, so that the code can be published later (e.g. GitHub).
  It gets its own folder and its own repository before the first code
  (E-27).
- A-97 “Passing on” means: code for **self-hosting**, one installation per
  user. Explicitly **no multi-tenant operation** (no hosted stock management
  for several customers).
- A-96 The app is **modular**: whoever hosts it decides which
  functions they use. The core is stock management; things that can be switched on and off
  include NFC, QR code, catalog, label printing, Home Assistant connection,
  login. For an overview see ch. 1a. Without a module, the rest must work fully.
- A-101 The installation **is isolated from the rest of the system** and has
  no side effects on other software on the same computer: its own,
  isolated Python/runtime environment instead of a global installation, its own
  data folder, its own port, its own service/process name. No shared
  dependencies, no global system changes except the one own
  service. Docker (E-38) already fulfills this completely; for the native
  Windows path (E-53/O-24) it is a guideline for the future installer.
- A-100 The **installation has the lowest possible entry barrier**: the
  basic installation must be feasible without special technical knowledge,
  in particular without a command line. Technical background knowledge may **be required
  to do more** (e.g. Docker, manual installation via Python), but
  not to get started at all. This mainly concerns the Windows path (E-53),
  where experience shows the least technical experience can be assumed
  (O-24).
- A-99 For **publication** the project is available in **English** (code,
  README, documentation). How this is handled during development is
  governed by E-33.

## 12a. Approach: test phase

- A-98 Before the actual build-out there is a **test phase** in which the
  procedures are tried out in practice (recording, stickers, holders, unpacking,
  refilling, inventory check). Results may lead to parts of these
  requirements being changed fundamentally. This is explicitly desired.

## 13. General requirements

These standard requirements apply:

- **Multilingual** from the start: German (default), English and Leichte
  Sprache, German easy-to-read language (E-52).
- **Built-in help**, kept up to date during development.
- **Customizable interface:** light/dark (E-49), font size (E-50), start
  page, content width (E-63).
- **Accessibility:** WCAG 2.2 level AA is a basic requirement (E-51).
- **Saving:** data always by button; the display on this device (scheme,
  font, width, language) takes effect at once (E-281).
- **Ease of use** has high priority in implementation decisions (E-60).

## 14. Later / ideas (not part of the first scope)

- Further catalogs besides SpoolmanDB (E-22) and further manufacturers.
- Import from order confirmations (create goods as “expected”). *Partly
  built: connectors and open items (E-119, E-188).*
- Writing HA connection (see A-81).
- Own RFID reading station (ESP32 + PN532) for Bambu tags.
- Update the catalog from manufacturer databases (in addition to SpoolmanDB).
- **Scale module:** determine the remaining amount of a roll by weighing (weight minus
  empty weight of the spool), e.g. via a scale in Home Assistant. Related to
  O-18.
- **Synchronization between locations** when they are not permanently connected
  (separate module). Stocks are independent; the master data
  (filaments) is more difficult, as it may differ between the two locations.
- Entity **“storage”** within a location (e.g. shelf, cabinet).
  *Built (E-142–E-144).*
- **Product groups** besides filament: e.g. paints for painting, printer accessories –
  everything around 3D printing. Filament remains the center. *(For phase 2: consider in the
  data model so that this is possible later without restructuring.)*
- **Warning “not enough material”** for a planned print: almost empty rolls
  cause problems in the AMS (the last windings at the core no longer grip cleanly,
  filament backup then does not kick in). The app could use the remaining amount
  (A-16) to warn against using such a roll for a long print.
  How the remaining amount can be determined accurately enough is open (O-18).
