# Settings

The gear ⚙ at the top right leads to an overview. It is arranged by
**where** a setting applies.

## On this device

[Display](/einstellungen/darstellung): light/dark, font size, content
width and language. Here every choice acts **at once** – you see right
away how it looks and need not save anything. With another language the
page loads again.

[Defaults](/einstellungen/vorbelegung): the default location when adding
rolls. Like all data, you save it with the button.

Under “Theme” there is, besides Light and Dark, a version of each with
**high contrast**: black text on white or white on black, stronger
borders and notes. This helps with poor eyesight or in bright light.

**Own schemes** are created at the bottom of “Display” with “Create”: a
name and three base colours – background, text and accent (the colour
of the buttons). The app derives everything else from them; warning,
success and error keep their fixed colours. A preview shows all
building blocks, a table the measured contrast. If text on background
is weaker than 4.5:1, the scheme cannot be saved – the app would no
longer be readable with it. Own schemes apply to the whole installation:
every device finds them under “Theme”, but each device chooses for
itself.

About the language: without a choice of your own the app takes the
language of your browser (German or English). English is complete. In
Leichte Sprache (German easy-to-read) there is only the help so far;
the other pages are then shown in German. Your own
data – filaments, locations, color names – is never translated.

These settings are stored by **the browser on this device**, not by the
app. On every other device – your smartphone, for example – you set them
once more. That is why a location can be preselected on the PC and not on
the smartphone: this is intended.

The overview shows directly which default location is set on the device
you are sitting at.

## For all devices

Applies to the whole installation, no matter from which device you
change it:

| Area | What for |
|---|---|
| [Master data](/einstellungen/stammdaten) | Locations, storage, manufacturers, materials, spool types, filaments |
| [Modules](/einstellungen/module) | Switch all extra functions on or off in one place |
| [Login](/einstellungen/anmeldung) | Accounts and access, if several people use the app |
| [Mail inbox](/einstellungen/posteingang) | Set up mailboxes and rules for order mails; fetching is done under “Goods received” (module, only visible when switched on) |
| [API access](/einstellungen/api-zugang) | Tokens for other programs, e.g. Home Assistant |
| [Backup](/einstellungen/datensicherung) | Export all data or import it into an empty installation – with settings, modules, accounts and mailboxes. If there is data already, “Restore” replaces it with the backup after a question; the app keeps a copy of the data from before in the data folder under `sicherungen`. The password of a mailbox is not included – after an import enter it once more; a restore keeps it for a mailbox that was there already. |

If login is switched on, only admin accounts can change the modules, the
storage setting of a location, the login itself and the API access. The
backup (export and import) is reserved for them too, because the file
holds the accounts and API access.

**API access and Home Assistant:** A token is a long key another program
uses to query the stock – without an account, even when login is off. It
only opens the queries under `/api/v1/`, never the pages of the app, and
only reads. The app shows a new token exactly once; if it is lost,
delete it and create a new one. For Home Assistant the page offers a
ready-made block for `configuration.yaml` and the line for
`secrets.yaml`: afterwards Home Assistant has one sensor per location
with its stock and one with the filaments below minimum stock. Home
Assistant must be able to resolve and reach the address in the block
itself; a name only your PC knows is not enough. If the sensors stay
“unavailable”, Home Assistant's log (search “rest”) names the reason.
Whether requests arrive is shown by “Last used” next to the token.

## Saving

The same applies everywhere: a change only takes effect when you tap
“Save” (in the row of a table: **💾**). If you leave a page before that,
everything stays as it was. You create something new with “Create”.
In every form, also in a long one, the button stays at the lower edge
of the window and says “Not saved yet” as soon as you have changed
something.

## Buttons and fields

Whatever is blue can be operated: links and buttons. A button has a
face tinted blue, a field to fill in or to choose from has a grey
border and no face. What cannot be used right now, or not by your
account, stays visible and is locked: a grey dashed border and no face.
The reason stands next to it as a sentence. Buttons and
fields are at least 44 pixels high everywhere, on a PC as on a phone –
large enough for a finger.

## Symbols and words

Every symbol and every word means the same everywhere. A symbol only
stands where there is no room for a word: in the rows of lists and
tables and in the menu. Every form ends with a word.

| Symbol | Word | What happens |
|---|---|---|
| **✏️** | Edit | Opens the form of an entry |
| **💾** | Save | Applies your change |
| **🗑** | Delete | The entry is gone afterwards |
| **⎋** | Sign out | Ends a login |

In tables two signs show a state: **✓** means “there” or “done”, **○**
means “missing” or “still open” – for example the tag and the label of a
roll. The exact name appears when the mouse pointer rests on the sign.

Three words that are easily mixed up: **Take over** brings a suggestion
into a form, for example from the catalog – it is only saved there.
**Add** creates rolls in stock. **Read in** brings order mails into the
open items.

## Editing

The pencil **✏️** is the way to edit everywhere – in the row of an entry
or next to the heading. A name that is a link only leads to looking at
it, for example from the list of filaments to the filament. The only
exception: references between a mailbox and a rule in the mail inbox
lead straight into their form. Locations,
manufacturers and storage can be renamed this way too; rolls and
filaments stay where they are.

An entry that is still in use cannot be deleted – for example a location
with rolls or a filament with rolls. Its bin is locked then, and the
reason stands above the list.

## Back

At the top of a page the link with the arrow **←** leads back to where
you came from – with the filters that were set there. If you opened the
page directly, it leads one level up, for example from a filament to the
list of filaments, or from a settings page to “← Settings”.

In the menu the area you are in is bold and underlined. With the
keyboard the first press of the Tab key leads to “Skip to content” –
that takes you past the menu.

## Asking first

Whatever cannot be undone asks first: every deleting (**🗑**), “Mark as
used up” on a roll and resetting a password. Everything else happens
without a question – you can change it again afterwards.
