# Typical workflows

The way from goods received to a used-up roll, step by step. Depending on
the modules that are switched on (see [Modules](/hilfe/module)), single
steps drop out or shortcuts are added.

## Goods received

The page [Goods received](/wareneingang) in the menu is where to start
when a parcel has arrived: it leads to all ways of taking rolls into
stock and shows what is still waiting – open items from an order mail and
rolls that still have to be marked.

**By hand:** First create the filament if it does not exist yet
([New filament](/sorten/neu)) – with the catalog module you can take it
from the filament database instead, then color and technical data are
already filled in. Then add the roll(s) ([Add roll](/rollen/neu)):
filament, location, supply type (spool/refill) and quantity – several
identical rolls at once are possible. If you only notice while adding
the roll that the filament is missing: “One missing? Create a new
filament” below the filament field. After saving you are back at adding
the roll, with the new filament already chosen. This also works when you
take the filament over from the catalog from there; if it already
exists, choose it in the catalog with “Already created – choose”. If the
material is missing as well, create it in the filament form via “One
missing?”.

With a roll in your hand, the way via [All filaments](/sorten) is often
quicker: type a few words into the search (manufacturer, name, color or
material, any order), then “Add roll” in the filament's row.

**With a connector** (module, e.g. Bambu Lab order mail): Upload the
order mail via [Goods received](/wareneingang) → “Bambu Lab order mail
as a file” – or, with the module Mail inbox, fetch it straight from the
mailbox. What the app recognizes in it then stands under
[Open items](/wareneingang/positionen), no matter which way it came in:
per order, with order number and date. For each item the app suggests a
matching filament; if none matches yet, the filament can be created
right from there, by hand or via the catalog. “Add” then creates
the roll(s) as if entered by hand, “Discard” removes an item from the
list.

After adding, the app shows a list of the new rolls with their numbers –
a checklist to work through one after the other, no matter how the rolls
are marked from there on.

## Marking a roll

Every roll can always be found by its number. Two additional ways,
depending on the module:

- **Assign an NFC tag** (module NFC): On the roll page choose “Write
  tag”, then hold the sticker to the smartphone (Android/Chrome, Web
  NFC) or put it on the USB reader at the PC. If the tag still belongs
  to another roll in stock, the app asks first and only then moves it;
  from a used up roll it moves without asking.
- **Remove an NFC tag** (module NFC): Assigned to the wrong roll, or tag
  lost? On the roll page unfold “Remove tag … from this roll”. “Erase
  and remove tag”: put the tag on, the app erases it and ends the
  assignment – only if it really is the tag of this roll. “Only remove
  assignment” when the tag is not at hand; it then keeps opening this
  roll until it is erased or written again. The roll shows up under
  “without tag” again afterwards.
- **Rewrite tags after a move** (module NFC): Every tag carries the
  address of the app. If the data moves to another address by export and
  import, a tag held to the phone would otherwise keep opening the old
  one. Under [Rewrite tags](/tags/umschreiben) (also via “Labels & tags”)
  choose “Start rewriting” and put the tags on one after another; each
  gets the new address, tags that are already right stay unchanged. In
  the app itself (“Read tag”, inventory) tags with the old address are
  recognized even before.
- **Print a label** (module label printing): “Print label” on the roll
  page puts the roll into the [label queue](/etiketten); all open labels
  collect there for a joint export as CSV/Excel for your own printer,
  followed by “Mark selected as printed”.

Without both modules the number of the roll itself is the marking, until
it is written on the packaging by hand.

If several rolls are to be marked at once – e.g. right after an import
with a connector – the [overview of labels & tags](/etiketten) finds all
rolls without a tag and/or with an open label, with a text filter by
filament, location or number.
Only the labels that are shown **and** ticked are exported and marked as
printed – what the search hides stays untouched. “Select all” and
“Deselect all” also act on the rows shown only; below the list you see
how many are selected right now.

## Finding a roll

[Stock](/) counts how many rolls of a filament there are. Where a
particular roll is, you see on the page [Rolls](/rollen): every single
roll with location, storage, state and remaining amount.

- **Search:** type one or more keywords – material, color, location,
  storage or the number of the roll. The list gets shorter at once. If
  exactly one roll is left, the Enter key opens it. From the opened
  roll, **← Rolls** leads back to the list with the same search text
  and the same choice.
- **Choose a material:** also shows the variants of a material, so “PLA”
  includes “PLA Silk+” – the first place to look when the filament you
  wanted is missing.
- **Used-up rolls** are hidden but can be shown as well.

## In use

- **Unpack:** sets the roll from “packed” to “in use” and the label back
  to “pending” automatically – meant for the case that something still
  changes when unpacking (e.g. the supply type). Unpacked by mistake?
  **Pack again** sets the roll back to “packed”.
- Keep the **remaining amount** up to date (grams or percent) – optional,
  but helpful to spot a roll that is nearly empty.
- **Move:** change the location and, if storage is switched on, also the
  storage (box/shelf) within the location.
- **Mark as used up:** after that the roll no longer counts as stock.
  This cannot be undone, so the app asks first.

What happened to a roll is listed at the bottom of its page under
**History**, newest entry first: recorded, unpacked, moved, remaining
amount, supply type, label, tag, inventory check. The history can only
be read. Rolls that existed before this feature lack earlier moves and
remaining amounts – the app did not record them back then.

## Checking stock and reordering

The [stock overview](/) shows the current stock per filament and location
as well as minimum stock and reorder quantity, both of which can be
changed right in the table. If there are fewer packed rolls than the
minimum stock, a note marks the line; opened rolls are shown with the
stock (“3 (1 opened)”).

Whether what the app counts is really on the shelf is checked by the
**inventory check** (module Inventory check): “Start inventory check” in
the stock overview of the location, then confirm each roll. Quickest
with NFC tags right on the inventory page: “Read tag” and put the rolls
on the reader, or hold them to the phone, one after the other. Details
in the chapter [Modules](/hilfe/module).
