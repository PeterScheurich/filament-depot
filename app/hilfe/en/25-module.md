# Modules

Extra functions next to stock management that can be switched on and off
one by one. A module that is switched off disappears from the app
completely, also from the navigation – if you do not need it, you will
not notice it. All modules are on one page:
[Settings → Modules](/einstellungen/module). There you switch them on and
off (admin accounts only, if login is switched on) and see for each one
whether it accesses the internet and whether it needs another module.
Only the login is set up and switched on its own page, because a user
account belongs to it.

## NFC

Assigns an NFC sticker to a roll. Hold your smartphone to it and this
roll opens in the app – without typing or searching.

**Reading/scanning** (opening a roll) works with any smartphone that has
NFC, whatever its operating system – simply tapping the tag is enough;
this is neither Web NFC nor a function of the browser.

**Writing** (assigning a tag to a roll), on the other hand, needs Web NFC
support in the browser – so far only an **Android** smartphone with NFC
(Chrome). **iPhones/iOS do not support this at all** (a restriction by
Apple, not by this app). Alternatively, writing also works with a
[USB NFC reader on the PC](/einstellungen/nfc-pc-helfer) – see there.
If the app does not run on the same PC, allow its address there once
with “Allow this address”; the helper asks in a window of its own.

Writing with the smartphone also needs a **secure connection**: the
address of the app has to start with `https://`. If the app is opened in
the home network via `http://` or only by its IP address, it shows “NFC:
needs HTTPS” on the smartphone – this is a rule of the browser, not of
the app. For HTTPS, a reverse proxy with a certificate is put in front of
the app (see the installation guide). Without HTTPS you can still read
tags, and write tags with the USB NFC reader on the PC.

**Which roll is this?** If you hold a roll with a tag and do not know
where it belongs: press "Read tag" in the [list of rolls](/rollen) and
hold the tag to the reader or the phone. The app opens the roll page with
location, storage and status. If the tag belongs to no roll, it says so.
No inventory check is needed for this.

Releasing a tag from its roll (e.g. assigned by mistake or lost) and
rewriting all tags after a move to another address: see
[Typical workflows](/hilfe/ablaeufe).

## Catalog

Searches a public filament database (SpoolmanDB) and, when you create a
filament, takes over manufacturer, material, color and technical data –
it saves typing but is only a suggestion, not a binding source. It
accesses the internet for this, which is why the catalog is switched off
on a new installation. Where it would help – in the first steps, for
manufacturers, materials and a new filament – the app offers it and says
where it connects to; one button switches it on. Switched off, the app
does not load this list.

The catalog is not in the menu. You find it where a filament is
created: via [Goods received](/wareneingang) and via
[New filament](/sorten/neu).

The catalog also includes the button “Fetch a suggestion from Wikipedia”
when editing a material: for common base materials such as PLA or PETG it
fetches a short description from Wikipedia. If the catalog is switched
off, the button is not there – the app then fetches nothing from public
sources on the internet any more.

## Label printing

Collects rolls with an open label in a queue ([Labels](/etiketten)) and
exports them together as CSV or Excel for your own printer. There is no
printing directly from the app – the printing itself is done by your own
printer software.

The columns of the file always have the same names (ID, QR-Code,
Hersteller, Typ, Farbe – manufacturer, type, color), whatever language
the app is shown in. This way a label template you have set up once fits
on every device.

## Login

In the basic state there is exactly one access for everyone, without any
account. If you use the app with several people or make it reachable from
outside, you deliberately switch the login on under
[Settings → Login](/einstellungen/anmeldung): user accounts with roles
(admin, standard, read only), a list of sessions, and a switch of its own
for whether a scanned label (QR code) or a tapped NFC tag may still open
its roll without signing in. Deleting a roll always needs a sign-in.
Existing accounts stay stored when the login is switched off and are
there again when it is switched back on.

An account with the role “read only” can look at and export everything
but change nothing – not write tags either. Everything that would change
something stays visible for such an account and is locked; the reason
stands at the top of the page.

A new password signs the other devices out: if an admin resets the
password of an account, all devices of this account are signed out. If
you set a new password for yourself, you only stay signed in on this
device.

A sign-in stays on the device as long as the device is used. If it is
not used for 90 days, it ends by itself – a forgotten or lost device
loses its access this way, even if nobody thinks of it. Restarting
the computer the app runs on signs nobody out. If several people use
the same PC or browser: sign out with **⎋** at the top when you are
done – otherwise the next person works under your account.

## Connectors

Read in a file created elsewhere and suggest items from it to add,
instead of creating them by hand – see
[Typical workflows](/hilfe/ablaeufe). So far there is one connector:
Bambu Lab order mail (uploaded as an `.eml` file). Further connectors
follow the same pattern. What a connector reads in ends up, for all of
them together, under [Open items](/wareneingang/positionen). To be found
via [Goods received](/wareneingang) – there is nothing to set up, so
the module has no entry in the settings.

## Mail inbox

Searches one or more mailboxes of your own (via IMAP, read only) for
order mails and hands matches to a connector – instead of uploading the
mail as a file. Which mails are meant is defined by rules (sender,
subject, text). Mails are only fetched at the push of a button. Needs the
module Connectors; switched off when delivered. Once switched on: set
up mailboxes and rules under
[Settings → Mail inbox](/einstellungen/posteingang) – a rule also says
how many days back to search and where the mails found go. Fetch via
[Goods received](/wareneingang) → “Order mail from the mailbox”: one
button searches with all active rules, below it you choose which of
the mails found are read in.

The password of a mailbox is not shown again once saved; when editing,
leave the field empty to keep it. If login is switched on, only admin
accounts set up mailboxes. Rules and fetching stay open to every
account that may make changes.

## Inventory check

Checks whether the rolls a location has according to the app are really
there. Start it with “Start inventory check” in the stock overview of
the location; only one runs at a time. If the location uses storages,
choose next to it whether the whole location or one storage is checked.
Several people can count into the same check at the same time; each
roll counts once.

While it runs, every roll whose page you open counts as found – by NFC
tag, QR code or click. The roll page then shows how far the check is;
“Not found after all” takes that back. Confirm rolls without tag and
label on the inventory page with “Present”.

It is quicker with “Read tag” right on the inventory page (only with
the NFC module): hold the tag to the Android phone, or put it on the USB
reader at the PC. The tag's roll counts at once, without its page
opening. With “Keep reading after each tag” ticked, the page reads one
tag after the other until you press “Stop reading”; without it, it reads
one tag per click. The device remembers the choice. A tag written by
another installation of the app (a test installation, say) is reported
and not counted.

If a roll on the shelf is not known to the app yet, add it with “Add
roll” on the inventory page: location and storage are already chosen,
and the new rolls count as found at once.

For every roll that was not found you decide yourself: mark it as used
up, move it to another location (when checking a storage, also to
another storage), or leave it as it is. A roll you find here but that is
booked elsewhere can be put right with “Move here”. None of this happens by itself.

A check may stay open for days. “Finish inventory check” keeps the date
and the result – it is shown in the stock overview afterwards. “Discard
inventory check” deletes it with its finds.

## Home Assistant and other programs

Not a module of its own: Home Assistant reads the stock through
[API access](/einstellungen/api-zugang), see the chapter
[Settings](/hilfe/einstellungen).

## What is still to come

Further modules are possible and partly already in mind, such as a scale
for the remaining amount, connectors for further shops or a label
printer controlled directly. They are added bit by bit; the basic
functions come first.
