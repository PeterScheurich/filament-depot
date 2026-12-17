# Installing Filament Depot

This guide is for everyone who simply wants to use the app – no
programming knowledge needed. If you want to work on the code, see
`README.md`.

*Deutsche Fassung: `INSTALLATION.de.md`*

## Which way suits you?

| You have … | Way | Status |
|---|---|---|
| a Windows PC (Windows 10 or 11, 64-bit) | [Windows installer](#windows) | supported |
| Linux, a Raspberry Pi or a NAS with Docker | [Docker](#linux-raspberry-pi-and-nas-with-docker) | supported |
| a Mac, a Synology NAS or something else | [Docker](#linux-raspberry-pi-and-nas-with-docker) | expected to work, untested |

The app runs on **one** device. All other devices – PC, tablet,
smartphone – simply open it in the browser. Nothing is loaded from the
internet and nothing is sent there.

Ask yourself one question first: **do you want to use the app only on
this one PC, or from your smartphone too**, for example at the filament
shelf? For the smartphone, the device running the app has to be
switched on whenever you want to use it – a PC that is on most of the
time, a NAS or a Raspberry Pi suit this best.

---

## Windows

### Installing

1. Download the file `Filament-Depot-<version>-Setup.exe` (on the
   project's GitHub page under "Releases").
2. Double-click it. **Windows will probably warn you** with "Windows
   protected your PC". This is because the file has no paid signature,
   not because anything was found. Click **"More info"**, then **"Run
   anyway"**.
3. Confirm the request for administrator rights with "Yes". The app
   sets itself up as a background service and needs these rights once
   for that.
4. Choose **who should use the app**:
   - **"Only on this PC"** – the app opens only in this computer's
     browser.
   - **"Other devices in the home network as well"** – smartphone, tablet
     and other PCs at home can reach it as well. What exactly that
     means is explained [further down](#other-devices-in-the-home-network-as-well--what-does-that-mean).
5. Only change the **port** if 8000 is already taken on your computer.
   If you don't know: leave it.
6. Done. The browser opens the app. The start menu then has "Open
   Filament Depot" – it takes you back there at any time.

When you open it for the first time, **"First steps"** guide you through
creating a location, a filament and a spool. The help (question mark at
the top) explains everything else.

### What the installer creates

- The program in `C:\Program Files\Filament Depot`. It brings
  everything it needs – you don't have to install anything else.
- Your data, settings and a log (`filament.log`) in
  `C:\ProgramData\Filament Depot`.
- A background service: the app starts with Windows, even without
  anyone logging in. **After switching on it takes about two minutes**
  until it can be reached.

### Opening it from a smartphone or another PC

Only with the choice "Other devices in the home network as well". You need
the address of the PC the app runs on:

1. On this PC, open the command prompt (start menu, type "cmd") and
   enter `ipconfig`.
2. Under your connection (Wi-Fi or Ethernet) there is an **IPv4
   address**, for example `192.168.1.20`.
3. On the smartphone, open `http://192.168.1.20:8000` in the browser
   (your address and your port) and save it as a bookmark or to the
   home screen.

To keep the address the same for good, you can set your router to
always give this PC the same address (look for "static" or "fixed" IP
assignment in your router's device list).

### "Other devices in the home network as well" – what does that mean?

What happens, in concrete terms:

- **Exactly one door is opened: the app's.** Windows allows connections
  to a single port – the one you entered in the installer, normally
  8000. Your files, folders and other programs do **not** become
  reachable through this.
- **Only from your own network.** Only devices in the same network as
  this PC are let in – at home, devices on your router, by cable or
  Wi-Fi. **Nobody gets in from the internet**: the firewall lets only
  devices from your own network through, and your router does not
  forward anything from outside anyway unless you set up forwarding
  there yourself.
- **Whoever gets in sees the app just like you do.** Without login,
  every device in the network can also change data. That is fine in a
  household you trust. If guests use your Wi-Fi (not the guest Wi-Fi,
  which is usually separate), or others should only read: switch it on
  in the app under "Settings" → "Login".
- **Laptop on the road:** if you take the computer into other networks
  (hotel, café, train), the other devices there are "in the same
  network" and could open the app too. Then better choose "Only on this
  PC" or switch the login on.
- **You can change it at any time:** run the setup file again and make
  the other choice. Your data is kept.

For the technically minded: it is an inbound rule of the Windows
Firewall named "Filament Depot" – TCP, the chosen port, all
network profiles, remote addresses "Local subnet" only. "Only on this
PC" creates no rule, and the app then listens on `127.0.0.1` only.

### Installing a new version

Download and run the newer setup file – just like the first time. Your
data is kept. Before the new version adapts the data, it makes a copy
of the database by itself (in
`C:\ProgramData\Filament Depot\data\sicherungen\`). The running
version is shown in the app at the bottom of "Settings".

### Uninstalling

Windows Settings → "Apps" → "Installed apps" → "Filament Depot" →
"Uninstall". Program, service and firewall rule are removed. **Your
data stays** in `C:\ProgramData\Filament Depot`, so that a later
installation finds it again. If you want to be rid of everything,
delete that folder by hand afterwards.

---

## Linux, Raspberry Pi and NAS (with Docker)

### Requirements

Docker with "docker compose". On many NAS this is called "Container
Manager" or similar; on Linux and the Raspberry Pi install it following
Docker's guide (docs.docker.com, "Install Docker Engine"). A Raspberry
Pi 4 or newer is plenty.

### Installing

1. On the project's GitHub page under "Releases", download the source
   code of the latest version ("Source code (zip)" or "tar.gz") and
   unpack it into a folder, for example `~/filament-depot`.
2. In this folder, run:

   ```
   docker compose up -d --build
   ```

   The first time this takes a few minutes.
3. Open `http://<address of the device>:8000` in the browser, for
   example `http://192.168.1.30:8000`.

The app starts again by itself when the device restarts. Your data is
in the subfolder `data` next to `docker-compose.yml`.

**Different port:** in `docker-compose.yml`, change the line
`"8000:8000"`, for example to `"8080:8000"` (only the first number).

**Different time zone:** the app shows times in German time
(`Europe/Berlin`). Enter another zone in `docker-compose.yml` under
`environment:`, for example `TZ=Europe/London` – the lines for it are
already there as a comment.

### Installing a new version

1. Download the source code of the new version and unpack it over the
   old files. **Do not delete the `data` folder** – it holds your data.
2. Run again:

   ```
   docker compose up -d --build
   ```

Here too the app makes a copy of the database before adapting the data
(`data/sicherungen/`).

### Removing

Run `docker compose down` in the app's folder, then delete the folder –
and with it your data in the subfolder `data`.

---

## Backup

Whichever way you installed: in the app under **"Settings" →
"Backup"** you download all data as one file. Do this regularly and
keep the file somewhere other than the device the app runs on. The same
page restores a backup – also on a new device. With login switched on,
only administrator accounts may do this.

## NFC tags

The app can link spools to NFC stickers ("tags"). There are two ways to
write the tags:

- **USB NFC reader on the PC** (tested: ACS ACR122U): works with every
  installation, without further setup. Download the small helper
  program for it in the app under "Settings" → "USB NFC reader on the
  PC". Windows only. **Note:** Windows Defender at times reported the
  helper program as a trojan ("Bearfoos.B!ml") and removed it. We
  consider this a false alarm for a new, unsigned program; it has been
  reported to Microsoft, and signing is planned. If you get this warning,
  do not switch off your antivirus: update the Defender definitions or
  wait for a signed version. Everything else in the app works without the
  helper program.
- **Android smartphone with Chrome:** needs a secure connection (HTTPS,
  see the next section). iPhones can read tags but not write them – a
  limit set by Apple.

**Reading** works with any smartphone, even without HTTPS: a written
tag carries the address of its spool, and the smartphone opens it
directly.

## HTTPS – only for writing tags with a smartphone

**This part is for advanced users, and you don't need it** if you write
tags with the USB reader on the PC.

Browsers allow NFC only over a secure connection, i.e. with an address
starting with `https://`. The app itself speaks only `http://`. For
HTTPS, a second program goes in front of it, a so-called **reverse
proxy**. It accepts the secure connections and passes them on to the
app. For this it needs a certificate, and that in turn needs a domain
name of your own (such as `filament.my-domain.org`). How you get both
depends on your router, provider and existing setup; there is no guide
for every case here.

If you already run a reverse proxy (for example on your NAS), simply
add the app there. An example with [Caddy](https://caddyserver.com),
which gets the certificate by itself:

```
filament.my-domain.org {
    reverse_proxy 192.168.1.20:8000
}
```

The proxy has to tell the app two things:

- **`X-Forwarded-Proto`** (`https`), so that links in QR codes are
  right and the login cookie is only sent over HTTPS.
- **the name under which the app was called** – as `Host` or as
  `X-Forwarded-Host`. The app only carries out changes that come from
  one of its own pages. If the name is missing, older browsers get
  "Not carried out" when saving.

Caddy, Traefik and Nginx Proxy Manager do both on their own. For a
hand-written nginx this takes `proxy_set_header Host $host;` and
`proxy_set_header X-Forwarded-Proto $scheme;`.

On Windows: if the proxy runs on another device, the app has to be
installed with "Other devices in the home network as well".

## If something doesn't work

- **The page doesn't open after switching on:** wait about two minutes.
  The app only starts once Windows has finished starting up.
- **Not reachable from the smartphone:**
  - Did you choose "Other devices in the home network as well" during
    installation? If not, run the setup file again and change it.
  - Is the smartphone in the same Wi-Fi – not the guest Wi-Fi?
  - Are address and port right? `http://`, not `https://`.
- **The app does not start because another program already uses the
  port:** run the setup file again, choose another port (for example
  8080) and use it in the address.
- **Otherwise:** on Windows, the log
  `C:\ProgramData\Filament Depot\filament.log` shows what happened
  at start-up. With Docker, `docker compose logs` shows the same.

## Reporting problems

This is a **beta**: it works well for everyday use, but there will
still be bugs. What is already known is listed in `CHANGELOG.md`
under "Known limits". If you notice something, please report it on the
project's GitHub page under **"Issues"**. Helpful are:

- the version (in the app at the bottom of "Settings"),
- Windows or Docker, and which browser,
- what you did, what happened and what you expected,
- for start-up problems: the log (see above).

Make a [backup](#backup) before trying out bigger changes.
