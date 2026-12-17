# Overview

Filament Depot keeps track of the 3D printing filament you have,
across several locations: how much of which filament is where, which roll
is in use right now and when it is time to reorder.

## The basic idea

A **filament** (e.g. “Bambu Lab PLA Basic, Black”) describes a filament as
you can buy it – created once, by hand or from the catalog. Every **roll**
of it that you actually have gets a number of its own when you add it and
passes through three states: packed → in use → used up. The **stock** of a
filament at a **location** is never a number someone typed in; it follows
from the number of rolls that are not used up yet – counted, not estimated.

More about the individual terms in the chapter [Terms](/hilfe/begriffe),
about the way from goods received to a used-up roll in the chapter
[Typical workflows](/hilfe/ablaeufe).

## Basic product and modules

**Stock management** – locations, manufacturers, materials, filaments,
rolls, minimum stock – works completely by hand, without any extra
function, even without a smartphone or internet access.

On top of that there are optional **modules** that can be switched on one
by one, see the chapter [Modules](/hilfe/module):

- **NFC** – open a roll in the app directly from a sticker (any NFC
  smartphone); assigning a tag works with an Android smartphone or a USB
  NFC reader on the PC.
- **Catalog** – take filaments from a public filament database instead of
  typing them in.
- **Label printing** – export labels for rolls together as a file.
- **Login** – user accounts, if several people have access or the app can
  be reached from outside.
- **Connectors** – e.g. read in an order mail automatically instead of
  creating filaments and rolls by hand.
- **Mail inbox** – fetch order mails straight from your own mailbox and
  hand them to a connector.
- **Inventory check** – check whether the rolls of a location are really
  there.

If a module is switched off, its function disappears from the app
completely – if you do not need it, you will not notice it.

## What is still to come

The basic functions come first: everything can be done by hand, and that
stays so. Bit by bit, simplifications, automation and technical aids
are added – for example a scale that works out the remaining amount of
a roll by itself, or further shops whose orders can be read in. Such
additions come as a module or as an extra way next to the existing one;
if you do not use them, you keep working as before.

## Who it is meant for

The app is meant to be passed on as code: one installation per user, not
several households sharing one installation. Every installation decides
for itself which modules it needs.

## Best on a PC or laptop

Designed first of all for a larger screen (PC, laptop) – that is where
the focus of design and operation lies. The smartphone is a handy
**additional device** for on the go or right where the filament is kept
(e.g. to look up a roll or scan a tag), not the main way of working. The
app works there just the same, but on small screens with noticeably more
scrolling.
