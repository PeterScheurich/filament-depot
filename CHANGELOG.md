# Changes

What changes from version to version. The newest is at the top.
Please report bugs and wishes on the project's GitHub page under
"Issues".

*Deutsche Fassung: `CHANGELOG.de.md`*

## 0.10.0 – first beta (2026-12-17)

The first version for testers. It works well for everyday use, but
there will still be bugs. Installation: see `INSTALLATION.md`.

### What the app does

- **Stock across several locations:** create filaments, manufacturers,
  materials and locations by hand; record every spool on its own, with
  status (packed, in use, used up), remaining amount, history and
  moving between locations. Only packed spools count as stock; opened
  ones are shown next to it.
- **Minimum stock and reordering** per filament and location.
- **Overview** per location, summed up by material or colour.
- **Storage places** as a finer division within a location (optional).
- **Backup:** download all data as one file and restore it, also over
  existing data (with a copy made first).
- **Display:** light, dark, high contrast and custom colour schemes,
  font size, content width, start page.
- **Languages:** German and English; the help also in Leichte Sprache
  (German easy-to-read language).
- **Built-in help** with "First steps".

Modules that can be switched on one by one:

- **NFC:** link spools to NFC stickers; read and write tags with an
  Android smartphone or a USB reader on the PC.
- **Catalog:** take over filaments from SpoolmanDB.
- **Label printing:** labels with QR code as CSV/Excel.
- **Stocktaking:** check the stock of a location spool by spool.
- **Login:** accounts with the roles admin, standard and read-only.
- **Mail inbox:** fetch order confirmations via IMAP and create them
  as expected spools (so far Bambu Lab only).
- **API:** stock readable for other programs such as Home Assistant.

### Known limits

- The **setup file is not signed** – Windows warns when it is run
  ("More info" → "Run anyway").
- **Writing tags with a smartphone** works only with Android and
  Chrome, and only over HTTPS. iPhones can read tags but not write
  them. The USB NFC reader on the PC works on Windows only.
- **Antivirus on Windows:** Windows Defender at times reported the helper
  program for the USB NFC reader as "Trojan:Win32/Bearfoos.B!ml" and
  removed it. We consider this a false alarm, as happens with new,
  unsigned programs, and have reported it to Microsoft; the answer is
  still pending. With current definitions (1.467.45.0, 2026-12-17)
  Defender no longer reports it here, but the warning may come back. The
  app itself and the setup file were not affected. Without a USB reader
  you do not need the helper program.
- **Leichte Sprache** is so far only available for the help, not for
  the whole interface.
- **No notice of new versions** in the app: new versions appear on the
  GitHub page under "Releases".
- **Docker:** there is no ready-made image yet; it is built from the
  source code when installing. Mac and Synology are untested.
- **Mail inbox:** the mailbox password is stored in plain text; so far
  only order mails from Bambu Lab are recognised. Fetching by hand
  only, no sending of mail.
- **Home Assistant** reads the stock through the API; there is no
  integration of its own.
- A login stays on the device until you sign out or it is unused for
  90 days – sign out on shared PCs.
