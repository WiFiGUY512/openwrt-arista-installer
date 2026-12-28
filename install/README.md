# Install OpenWrt on an Arista access point, over the network

One command, on a PC on the same network as the AP. No console cable, nothing
to open.

**Windows** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/WiFiGUY512/openwrt-arista-installer/main/install/get.ps1 | iex
```

**macOS or Linux:**

```sh
curl -fsSL https://raw.githubusercontent.com/WiFiGUY512/openwrt-arista-installer/main/install/get.sh | sh
```

It needs Python 3.8 or newer and tells you how to get it if it is missing.
Everything it downloads or saves stays in one folder, `arista-openwrt` in your
home folder.

## What happens

```
OpenWrt for Arista access points -- network installer 2.0

Found on your network:

   1  192.168.1.50     C-260 on Arista firmware 11.0.1-49.8

Which one? [1, or type another AP's address] 1

192.168.1.50 is a C-260 on Arista firmware 11.0.1-49.8, MAC 30:86:2d:..

What would you like to do?

   1  Install OpenWrt
   2  Only save this AP's own firmware to this PC (changes nothing)
   3  Nothing; leave it as it is

Choice [1-3]: 1

Which build of OpenWrt for this C-260?

  stable  build 239  accepted, 2026-11-27
  latest  build 255  testing, 2026-11-30
  or type a build number: 159, 157, 155, 112, 108, 105

Build [stable]:

Ready to install OpenWrt, build 239 (2026-11-27), on this C-260.

  - Its own firmware is saved to this PC first, so it can be put back.
  - Arista's firmware also stays in the AP's second slot as a fallback.
  - The AP restarts a few times and serves no Wi-Fi for about 10 minutes.
    Keep it powered and plugged in.

Go ahead? [y/N] y

1/6  Get the OpenWrt build
2/6  Connect to the AP and check it
3/6  Save this AP's own firmware
4/6  Start the installer
5/6  Install OpenWrt
6/6  Wait for OpenWrt to start

Done.  OpenWrt is running on this C-260, at 192.168.1.51.

  Next:  open http://192.168.1.51 in a browser (user root, no password yet --
         set one first).  Wi-Fi is off until you turn it on there.
  Kept:  this AP's original firmware, in ...\arista-openwrt\backups\c260-...
         Run this tool again to put it back.
```

It finds the AP, reads the model from the AP itself, asks which build you want
(Enter takes the stable one), and asks you to confirm. After that it runs to
the end by itself.
From then on the AP is an ordinary OpenWrt device: update it from its own web
page or with `sysupgrade`, or run this tool again and it offers the update.

To run several of these APs as one Wi-Fi system, with shared networks, roaming
and a view of every client, see [Aeolus](https://github.com/WiFiGUY512/aeolus)
([demo](https://wifiguy512.github.io/aeolus/tour.html)).

## Which models

| Model | What has been tried on a unit |
|---|---|
| C-230 | installed and put back to Arista on a unit, twice each |
| C-260 | installed and put back on a unit (Arista 11.0.1); the way in is confirmed on 16.1.0 |
| C-250 | the C-260's board with two 2.5 GbE ports; installed on a unit (Arista 18.0.0) with the C-260's installer from OpenWrt started in memory; this tool has not run on one yet |
| C-360 | installed on a unit (Arista 20.0.0); putting Arista back with the tool has not been run on one yet |
| C-460 | installed and put back on a unit (Arista 18.2.0) |
| O-435 | **testing build, not yet installed on a unit.** The C-460's storage and install on an IPQ5332; test images ran in memory on a unit (Arista 19.0.0). Arista 22 must be downgraded to 20 or older first. Read [its page](https://github.com/WiFiGUY512/openwrt-arista/blob/main/o435/README.md#installing) before you install, above all if the AP ever ran Arista 22 |
| W-118 | installed on a unit twice and switched back to Arista once (Arista 8.7.1); OpenWrt goes into flash Arista does not use, so Arista's firmware is never replaced |
| C-330 | **in testing, no build published yet.** Its install script has run on one unit, started by hand; this tool has not installed one, and neither the fallback to Arista's second slot nor switching back has been seen on one |
| W-318 | installed on a unit twice and switched back to Arista once (Arista 18.0.0); Arista's copy in the second slot is kept |
| C-200 | installed on a unit twice and switched back to Arista once (Arista 11.0.0); Arista's copy in the second slot is kept |
| C-130 | installed on a unit (Arista 13.0.2); Arista's copy in the second slot is kept and was seen to start; switching back with the tool has not been run on one yet |
| WatchGuard AP420 | the C-130 under WatchGuard's name; installed by a user (Arista 13.0.2-28.902), the tool treating it as a C-130 |
| O-105 | installed and switched back to Arista on a unit (Arista 8.8.2, build 226); Arista's copy in the second slot is kept |

Every model installs over the network. An AP of any of these models that
already runs this OpenWrt port can be **updated** with the same tool.

## What it needs

- The PC and the AP on the same network, with a DHCP server on it (any home
  router is one). The temporary installer takes its address that way.
- The AP on Arista's firmware, started and reachable. The factory login is
  `config` / `config`; if a previous owner's management system changed it, the
  tool asks for the password, or reset the AP to its factory defaults.
- This PC allowed to accept connections from the AP while it runs: the AP sends
  its firmware to the PC (TCP 8069) and fetches the installer from it (UDP 69;
  on the C-460, TCP 8069-8079). **On Windows, click Allow** if the firewall asks
  about Python. On Linux, opening UDP 69 needs `sudo`; the tool prints the
  exact command if it comes to that.
- About 15 minutes.

## What it changes on the AP

- OpenWrt goes into the AP's **first firmware slot**. Arista's firmware in the
  second slot is not touched and stays as the fallback: if OpenWrt cannot be
  loaded, the boot loader starts Arista's instead.
- One boot setting, so the AP tries OpenWrt first.
- Nothing else: the boot loader, the radio calibration and the MAC addresses
  stay as they are.

Before any of that, the AP's whole flash is copied to this PC and every part of
it is checked against the AP's own checksum. Nothing is written until that
copy is complete. **Keep the `backups` folder:** it is the only copy of that
AP's own firmware.

## Putting Arista's firmware back

Run the same command. For an AP whose firmware this PC saved, the menu offers
"Put Arista's firmware back". It writes the saved slot and boot settings back
and checks them byte for byte.

On the W-118, W-318, C-200 and C-130 the same choice is quicker: it changes
the boot setting only, and the AP starts the copy of Arista's firmware the
install left in place. On the W-318, C-200 and C-130 that is the copy in the
second slot, and it keeps its own settings: if it refuses `config` /
`config`, press the AP's reset button once it has finished starting.

## If something goes wrong

The tool stops with one sentence saying what happened, what to do, and whether
anything was written. Until step 5 nothing on the AP has changed: a run that
stops before then leaves the AP on its own firmware, and running it again costs
nothing.

| It says | What to do |
|---|---|
| No Arista access point answered | Type the AP's address when asked. It is on your router's list of clients. The AP needs two or three minutes after power-on. |
| The default login was refused | The AP's password was changed. Type it when asked, or reset the AP to factory defaults with its reset button; turning its power off and on does not do it. |
| The AP is in Arista's FAILSAFE mode | Arista's firmware puts itself there after several restarts in a short time. Log in to the AP (`ssh config@<address>`, password `config`), type `failsafe recover` and answer `y`; it restarts, and then run this again. |
| Cannot open UDP 69 / TCP 8069 | Another program uses that port (a TFTP server, or a second copy of this tool); close it. On Linux, run it with `sudo` as shown. |
| A partition did not arrive / the installer never answered | The PC's firewall is blocking the AP. Allow Python through it and run again. If the PC has a VPN on, turn it off for the install, or give the PC's address on the AP's network with `--pc-ip`. |
| The AP has a different address afterwards | Expected. Arista's firmware and OpenWrt ask the router for an address in different ways, so the router may give each its own. The tool follows the AP by its MAC and prints where it is. |
| The installer never answered, and the firewall is open | The AP's network needs a DHCP server. |

Every run writes a full log; its path is on the last line. Open an issue with
that file if you are stuck.

## Arista firmware 22 and later

Arista 22 closed the way in this installer uses over the network, so on an AP
running 22.x it stops before trying anything and says why. On an AP with secure
boot, the 22 upgrade also writes a new boot loader that starts only firmware
Arista signed: OpenWrt cannot start on that AP, not even through the console
cable, until the old boot loader is back. Arista 20 and older are fine.

- **Downgrade the AP to Arista 20 or older** with Arista's own upgrade, which
  puts the old boot loader back, then run the installer as usual. A user with
  an AP on 22 has installed this way (down to 18). The downgrade needs the
  older Arista firmware file for your model. Only Arista supplies it; this
  project cannot ship it.
- **With a console cable**, `--serial` sees whether the boot loader refuses.
  If it does, the tool reads the build date of the firmware in each of the
  AP's two slots, and if the other slot holds an older build (usually what the
  AP ran before 22), it offers to start it with Arista's own slot switch, one
  boot-loader setting. That gives back the older Arista firmware and the
  network way in, but not the old boot loader: installing OpenWrt still waits
  for the downgrade. On an AP whose boot loader does not refuse, the console
  path saves and installs as usual, whatever Arista version it runs.

**Before you buy an AP for OpenWrt, or update one:**

- **Check the Arista version first.** An AP on Arista 20 or older installs as
  usual. An AP on 22 needs the downgrade above before anything else.
- **Do not upgrade an AP you plan to convert to Arista 22.** Install OpenWrt
  first. Arista can also close the downgrade in a later release, so sooner is
  safer than later.
- **An AP that has only ever had Arista 22 may have no way to OpenWrt.** The
  downgrade works by putting an older Arista boot loader back. A model or
  hardware revision whose first Arista firmware is 22 has no older one, and
  OpenWrt cannot be installed on it. An AP that left the factory on 22 can be
  downgraded only if an older Arista build supports its hardware; no such AP
  has been tried yet.
- **Why OpenWrt cannot bring its own boot loader:** on an AP with secure boot,
  the chip checks the boot loader against a key set at the factory and starts
  only one Arista signed. Only Arista can change that.

Through the console cable:

```sh
python arista-field.py --serial COM5                  # Windows: asks install or save
python arista-field.py --serial /dev/ttyUSB0          # Linux
python arista-field.py --serial COM5 --backup-only    # only save the AP's firmware
```

It needs a console cable from the AP's console port to the PC, the AP's
network port on the same network as the PC, and the `pyserial` library (the
tool offers to install it). Turn the AP off and on when it asks. It stops the
boot loader, starts the installer from memory over the network (nothing is
saved in the boot loader for that), copies the AP's whole flash to this PC and
checks every part of it. Then it either installs OpenWrt as the network install
does, or, with `--backup-only`, restarts the AP on its own firmware with
nothing written. The copy goes in the same `backups` folder as a network
install's. The console only steers; the images and the copy go over Ethernet,
so the AP's network port must be on this PC's network too.

The one-line commands above leave `arista-field.py` in the `arista-openwrt`
folder in your home folder; run it from there.

## Sharing an AP's firmware so we can look into it

If the installer can't get into your AP (Arista 22, or another version it
doesn't know yet), its firmware tells us how to get in. Save it (`--backup-only`,
through the network or the console cable), then make a copy that holds only
Arista's firmware:

```sh
python arista-field.py --extract-firmware                  # the newest backup
python arista-field.py --extract-firmware backups/c360-<mac>/<date>
```

That writes `arista-<model>-<version>-firmware.zip` in the backup's folder. It
holds each slot's kernel and read-only system and nothing else: no settings,
Wi-Fi passphrases, certificates or keys, radio calibration or boot loader
settings. Every file in it is checked for the AP's MAC addresses, and one that
has them is left out. `FIRMWARE.txt` in the zip lists what was kept and what was
left out. The backup itself is not changed.

It is Arista's firmware, so don't attach it to a public issue: say in your
issue that you have one and we'll arrange a private way to send it.

## Running it directly

The one-line commands above download `arista-field.py` into
`arista-openwrt` and run it. You can also run it yourself:

```sh
python arista-field.py                               # find the AP and ask
python arista-field.py --host 192.168.1.50           # this AP, then ask
python arista-field.py --host 192.168.1.50 --backup-only     # save its firmware, change nothing
python arista-field.py --host 192.168.1.50 --install --yes   # no questions
python arista-field.py --host 192.168.1.51 --update          # an AP already on OpenWrt
python arista-field.py --host 192.168.1.51 --restore backups/c260-<mac>/<date>
python arista-field.py --list-releases               # what each release carries
python arista-field.py --extract-firmware            # Arista's firmware only, to share
python arista-field.py --verbose ...                 # every detail on screen
```

`python arista-field.py --help` lists the rest (a pinned release with `--tag`,
`--offline` for a site with no internet, `--no-wait`, and so on).

**Which build it asks for.** Run in a terminal, before the final "Go ahead?"
it asks which build to install: `stable` (the newest accepted build for that
AP), `latest` (the newest of any, test builds included) or a build number such
as `208`. Only builds that carry that AP's model are offered; Enter takes the
default described next. It is not asked when the build is named with `--tag` or
`--channel`, or with `--yes`. Every model gets the same question, even one that
has a single build so far (then stable, latest and its number name the same build).

**Which build it takes by default.** The newest release that is not marked as a
pre-release (a build that has finished its soak), for that AP's model. Where a
model has no such release yet, the newest test build, and the question says
"testing". `--channel testing` always takes the newest build;
`--channel stable` never takes a test build. An AP already on a test build is
offered newer test builds, and is never offered an older build.
[STATUS.md](../STATUS.md) lists every build.

**Where things are kept**, next to `arista-field.py`:

```
backups/<model>-<mac>/<date>/    that AP's own firmware, with checksums
releases/<tag>/                  downloaded OpenWrt builds, checked
logs/field-run-<date>/run.log    everything a run did, with the time
```

## More

- Each model's notes for after the install (which port to cable, the Wi-Fi
  country, and so on) are in the port's repository:
  [C-200](https://github.com/WiFiGUY512/openwrt-arista/blob/main/c200/INSTALL.md),
  [C-230](https://github.com/WiFiGUY512/openwrt-arista/blob/main/c230/INSTALL.md),
  [C-260](https://github.com/WiFiGUY512/openwrt-arista/blob/main/c260/INSTALL.md),
  [C-360](https://github.com/WiFiGUY512/openwrt-arista/blob/main/c360/INSTALL.md),
  [C-460](https://github.com/WiFiGUY512/openwrt-arista/blob/main/c460/INSTALL.md),
  [W-118](https://github.com/WiFiGUY512/openwrt-arista/blob/main/w118/INSTALL.md),
  [W-318](https://github.com/WiFiGUY512/openwrt-arista/blob/main/w318/INSTALL.md).
- [BY-HAND.md](BY-HAND.md): the console-cable procedure, for an AP this tool
  cannot reach or log in to.
- [INTERNALS.md](INTERNALS.md): how the tool gets in, what it writes, and the
  per-model details.
- [ITERATIONS.md](ITERATIONS.md): what changed in the tool and why.
