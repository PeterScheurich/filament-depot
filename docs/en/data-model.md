# Data model – Filament Manager

> Translation of the German [`docs/datenmodell.md`](../datenmodell.md), as of 2026-12-13. The German version is authoritative; references such as A-12 (requirement), E-37 (decision) and O-75 (open point) point into the German documents.

As of: 2026-12-13 · created in phase 2 (architecture, E-37), updated
alongside the build since then (O-75). The authoritative source for the
individual columns is the code under `app/models/`; this document
describes what each table is for and how the tables relate. Every table
of the database is named here (checked in `tests/test_datenmodell_doku.py`).

Generic core tables (shared across product groups) plus one extension
table per product group. The original of this document is in German; the table and
column names in the code are mostly English (E-33); tables of modules
added later partly carry German names (`mail_regel`, `modul_status`).

## Generic core

**Location** (`location`)
- id, name (e.g. "Stuttgart"), storage on/off (`storage_enabled`, E-142:
  the subdivision into storage applies per location)

**Product group** (`product_group`)
- id, key (e.g. `filament`), name
- First row: filament. Further groups (paints, accessories) later without
  a schema change at this point (A-14, requirements ch. 14).

**Filament** (`product`) – shared across product groups
- id, product group (FK), manufacturer (FK to `manufacturer`), name,
  color name, color as hex value (A-67; for multicolor filaments a fixed
  CSS color gradient is stored there instead, `MEHRFARBIG_FARBWERT` in
  `app/main.py` – longer than the column's 7 characters, SQLite allows
  this), image URL (A-68/A-69),
  catalog reference (SpoolmanDB ID, if taken over from the catalog,
  E-22), description (optional, free text, E-91)
- Fields specific to a product group are **not** stored here but in the
  extension table of the respective group (see below).

**Link per filament** (`product_link`) – any number, e.g. different
suppliers (O-32/E-109)
- id, filament (FK), label, URL
- Replaces the former single field `product.link` (E-91).

**Minimum stock per location** (`stock_setting`)
- filament (FK), location (FK), minimum stock, reorder quantity (A-40/A-41)

**Roll/item** (`item`) – the physical piece of a filament
- id (the unique ID, A-06), filament (FK), location (FK), storage (FK,
  optional, E-144)
- Status: packed / in use / used up (A-10, E-19)
- Supply form: spool / refill (A-05)
- Remaining amount, unit (grams/percent, A-16)
- Label status: pending / printed (A-21/A-22)
- Timestamps: added, start of "in use", "used up" (A-17)

**Tag** (`tag`) – the NFC sticker
- id (fixed tag ID), created at

**Tag assignment** (`tag_assignment`) – history tag → roll (A-11)
- tag (FK), roll (FK), assigned at, released at (NULL = currently valid)
- Exactly one open (current) entry per tag at any point in time.

**Installation settings** (`app_settings`) – exactly one row, not
per device (unlike theme/font size/default location)
- Settings that do not belong to any single module (e.g. QR/tag access
  without login, E-138). The former module switches in this table are
  no longer read since E-214.

**Module switches** (`modul_status`) – one row per module (E-214)
- Key of the module, on/off. This way a new module needs no change to
  the database structure.

## Filament extension (`filament_detail`, 1:1 to `product` of the filament group)

- Filament (FK, = `product.id`)
- Material (FK to `material`), diameter, net weight per roll,
  spool type (FK to `spool_type`, optional, E-118)
- Print values from–to: nozzle and bed temperature, print speed;
  plus their origin (`druckparameter_quelle`, e.g. from the catalog –
  cleared when edited by hand)

## Master data

- **`manufacturer`:** manufacturer, name only (unique).
- **`material`:** material as master data of its own (E-57), e.g. PLA.
  Manufacturer-specific variants ("PLA Silk+") are entries of their own
  that point to their base material via `base_material_id` (E-62). Also
  a description, a source link and a marker color for clips at the
  storage (E-187, base materials only).
- **`spool_type`:** spool type (E-118) – label, empty weight and
  dimensions of the empty spool, origin of the empty weight (as with the
  print values).

## Storage (E-142, E-291)

- **`storage`:** storage of a location, `is_default` = default storage of
  the location (at most one, enforced by application logic).
- **`storage_material_default`:** optionally a default storage per
  location and base material (unique per location + material), takes
  precedence over the location's default storage. Read only via
  `app/core/lager.py`.

## Inventory check (E-275)

- **`inventory_check`:** one inventory check run per location or per
  storage (`storage_id`, empty = whole location, E-279) – start, end, and
  after completion only the figures (expected, found). At most one is
  open at a time.
- **`inventory_find`:** one found roll per run, with timestamp –
  regardless of whether via the roll page, "Present" or a scanned tag
  (E-278). Unknown tags are not stored.

## History per roll (E-285)

- **`item_event`:** one entry per event on a roll – roll, timestamp
  (UTC), kind (`erfasst`, `ausgepackt`, `verpackt`, `verbraucht`,
  `umgelagert`, `lager`, `restmenge`, `lieferform`, `etikett_gedruckt`)
  and value before/after as text, as it was named at that moment. Covers
  the log when moving (A-32).
- Tag assignments (`tag_assignment`) and inventory check finds
  (`inventory_find`) already have their own timestamps and are read from
  there for the history, not stored twice.
- Who did something is not recorded (E-113).

## Goods received (E-119)

- **`staging_entry`:** an item that a connector has recognized
  (e.g. from an order mail), until it is taken over or discarded –
  connector, origin (e.g. order number), text of the item, raw data,
  status (`new`, `assigned`, `done`, `discarded`) and the assigned
  filament.

## Login (E-111–E-117, E-286)

- **`user`:** account – name, password only as a hash, role (admin,
  standard, read only), must change password, active.
- **`user_session`:** a login on one device – account, session
  token, created, last used, device (user agent), ended at.
  Expires after 90 days without use (E-235).
- **`api_token`:** access for programs such as Home Assistant – label,
  token only as a hash, write access yes/no, last used, revoked at.

## Mail inbox (E-188)

- **`mailbox`:** a mailbox – IMAP server, port, folder,
  user name, password (in plain text, the mail server needs it; never
  sent to the browser and not included in the backup, E-301/E-302), active.
- **`mail_regel`:** which mails of a mailbox are meant – sender,
  subject, text contains …, how many days back, to which connectors
  (`connectors`, several possible; the old column `connector` is no
  longer read), active.
- **`mail_fund`:** a fetched mail not yet processed – rule,
  sender, subject, date, the mail itself (`rohdaten`) and the
  connectors that are to read it.

## Appearance (E-282)

- **`color_scheme`:** a custom color scheme of the installation – name and
  the three base colors (background, text, accent) as `#rrggbb`. All
  other colors are derived when served
  (`app/core/farbschema.py`). Which scheme a device shows is not stored
  here but in the browser (like font size and width, E-281).

## Later, not yet part of the schema

- **Product-group-specific extension tables** for future groups (paints,
  accessories) – created when the respective group arrives.

## Why generic, but without building everything in advance

The generic core (product group, filament, roll, location, stock) costs
no extra effort now compared with a filament-only solution, but saves
a rework of the existing data later, as soon as a second product group
is added (E-37). Functions that do not yet exist in the first version
(such as a relocation history) are only specified when they are built – no anticipating
undecided matters.

## What belongs in the backup (E-301)

All tables except `user_session` and `mail_fund`; the password of
`mailbox` stays empty. List in the code: `EXPORT_TABELLEN` and
`EINRICHTUNG_TABELLEN` in `app/core/datensicherung.py`.

## How the database keeps up with updates (E-307)

The database remembers in `PRAGMA user_version` up to which numbered
step it has been rebuilt (`app/core/migrationen.py`). At start, all
later steps run in order, each completely or not at all – so any older
version reaches the newest state in one go. A new installation is
created in the newest structure right away. Every change to an existing
table needs a new step; `tests/test_migrationen.py` checks this against
the stored structure of every released version (`tests/daten/`).
