# Terms

The most important words that come up again and again in the app.

## Location

A place where filament is kept – for example “workshop” or “office”.
Stock and minimum stock are kept separately **per location**. Without at
least one location no roll can be added.

## Storage

A finer subdivision within a location, for example a box or a shelf.
**Optional:** storage is switched on per location
([Settings → Master data → Storage](/lager)). If you do not need it, you
will not notice it.

The storage of a roll is its “last known place”: it stays while the roll
is in use and only changes when you explicitly move the roll.

A new roll goes into the **default storage** of its location. If you
store by material, you can set a default storage per material, such as
“PLA in box A” (on the storage page under “Default storage per
material”). Variants like “PLA Silk+” follow their base material. This
applies when recording a roll, in goods receipt and when moving a roll to
another location.

## Manufacturer and material

Master data a filament is made up of – for example “Bambu Lab” and
“PLA”. A material can be based on another one, such as “PLA Silk+” on
“PLA”.

## Filament

A specific filament as you can buy it – for example “Bambu Lab PLA Basic,
Black, 1 kg”. You create a filament once, by hand or from the catalog,
and then add as many rolls of it as you like.

## Roll

A single item of a filament that you actually have. Every roll has a
number of its own and a state:

| State | Meaning |
|---|---|
| packed | still in its original packaging |
| in use | unpacked, being used |
| used up | empty – no longer counts as stock |

A roll that is used up is kept as history. It cannot be changed any more:
moving, label and tag are locked on its page.

## Supply type

Whether a roll came **with a spool of its own** or as a **refill** for a
reusable spool.

## Stock

How many rolls of a filament there are at a location, not counting the
used-up ones. Stock is **always counted from the individual rolls** – you
never enter it as a number, you add rolls.

## Minimum stock

The number below which a filament is marked as “⚠ below minimum stock”. It is set in
the stock overview per filament and location.

Only **packed** rolls count here: an opened roll may be nearly empty,
and one reorders for a supply. It still belongs to the stock – so stock
figures say how many of them are opened, for example “3 (1 opened)”.

## Tag

A small NFC sticker on the roll. Hold your smartphone to it and this roll
opens in the app. A tag always belongs to one roll at most.

## Label

A label with text and a QR code for a roll. Labels collect in a queue and
can be exported together as a file for your own printer.

## Module

An extra function that can be switched on, for example NFC, catalog or
label printing. Modules that are switched off disappear from the app
completely ([Settings → Modules](/einstellungen/module)).
