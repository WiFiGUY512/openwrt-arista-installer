# OpenWrt for Arista access points

OpenWrt for the Arista C-130, C-200, C-230, C-250, C-260, C-360, C-460, O-105, O-435,
W-118 and W-318 Wi-Fi access points: the built images, and an installer that puts them
on an AP over the network. Not affiliated with Arista Networks. Installing
replaces part of the AP's firmware, at your own risk; the installer saves the
AP's own firmware first and can put it back.

> **There are two repositories.**
> - **This one, `openwrt-arista-installer`, is where you install from:** the
>   network installer (in `install/`) and the built images (the releases).
> - **[openwrt-arista](https://github.com/WiFiGUY512/openwrt-arista) is the
>   source code** the images are built from. You do not need it to install.

## Install

On a PC on the same network as the AP. No console cable.

**Windows** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/WiFiGUY512/openwrt-arista-installer/main/install/get.ps1 | iex
```

**macOS or Linux:**

```sh
curl -fsSL https://raw.githubusercontent.com/WiFiGUY512/openwrt-arista-installer/main/install/get.sh | sh
```

It finds the AP, reads its model, asks which build you want (Enter takes the
stable one), asks you to confirm, and runs to the end. Every model below
installs this way. **[install/README.md](install/README.md)** shows what you
will see, what it needs, and what to do if it stops.

> **Arista firmware 22 and later:** Arista 22 closed the network installer's
> way in, and on APs with secure boot its new boot loader starts only firmware
> Arista signed, so OpenWrt cannot start there, not even through the console
> cable. Downgrading the AP to Arista 20 or older first (a user went to 18)
> makes it work. With a console cable the tool can also start the older Arista
> firmware still in the AP's other slot. **Check the Arista version before you
> buy an AP for OpenWrt, and install OpenWrt before upgrading one to 22:** an
> AP or model that has only ever had Arista 22 may have no way to OpenWrt. See
> [install/README.md](install/README.md#arista-firmware-22-and-later). What
> that means for reusing these APs: [ARISTA-22-AND-REUSE.md](ARISTA-22-AND-REUSE.md).

## After the install: run them as one Wi-Fi system

Each AP is now an ordinary OpenWrt device, set up one at a time in its own web
page. To run several together, use [Aeolus](https://github.com/WiFiGUY512/aeolus),
a free manager for OpenWrt access points made alongside this port. With it you
get the same networks on every AP, roaming between them, channels and power
planned by the APs, and a view of every client: how it joined and why it left.

- It runs on this port and on stock OpenWrt 25.12, so Aristas and other OpenWrt
  APs can share one fleet.
- On the C-360 and C-260, the third radio becomes a scan radio. It tests each
  network the way a client would and surveys the air, without taking a serving
  radio off its channel.
- No cloud and no license. The manager runs on a small Linux host or a Proxmox
  container on your own network, and the APs keep serving Wi-Fi if it is down.

[Try the demo](https://wifiguy512.github.io/aeolus/tour.html) in a browser, or
follow the [quick start](https://wifiguy512.github.io/aeolus/guide.html).

## Models

| OpenWrt target | Models |
|---|---|
| qualcommax / ipq807x | C-230, C-250, C-260, C-360 |
| qualcommax / ipq60xx | C-200, W-318, C-330 (in testing: no build published yet) |
| qualcommbe / ipq95xx | C-460 |
| qualcommbe / ipq53xx | O-435 (no build to install right now: the testing builds are withdrawn) |
| ipq40xx | O-105, W-118 |
| ipq806x | C-130 (and the WatchGuard AP420, the same AP under WatchGuard's name) |

[STATUS.md](STATUS.md) has the build, install proof and upstream progress for
each model.

## Update

An AP that already runs this port is an ordinary OpenWrt device. Run the same
command and choose "Update OpenWrt"; settings are kept.

Or do it on the AP, with `sysupgrade` and that model's
`...-squashfs-sysupgrade.bin` from a release (check it against the release's
`SHA256SUMS` first). The AP is back in about two minutes; if it is not back
after five, power-cycle it.

To see what an AP runs:

```
cat /tmp/sysinfo/board_name; grep DISTRIB_DESCRIPTION /etc/openwrt_release
```

An AP that says `OpenWrt 25.12` runs the older 25.12 port. Its port names
changed since, so update it without its settings (`sysupgrade -n`).

## Back to Arista's firmware

Run the same command: the menu offers it for any AP whose firmware that PC
saved.

## Builds

**[STATUS.md](STATUS.md)** lists every published build, which models it
carries, upstream progress and the known issues. Builds 239, 247 and 249 are
the first public release. New builds are published as pre-releases (testing)
and promoted to stable once they have run for a while.

The installer asks which build you want: `stable` (the newest promoted build
for your model, and what Enter takes), `latest` (the newest build, testing
included) or a build number such as `239`. Only builds that carry your model
are offered. To skip the question, name the build with `--tag` or
`--channel stable|testing`.

You do not need to download anything from a release yourself: the installer
fetches and checks what it needs. The one file you may want is a model's
`...-squashfs-sysupgrade.bin`, for updating by hand (see Update above).

## If the installer cannot reach an AP

[install/BY-HAND.md](install/BY-HAND.md) points to each model's console-cable
procedure. Most installs never need it.

## Source

Built from OpenWrt main with the port's patches, which are in
[openwrt-arista](https://github.com/WiFiGUY512/openwrt-arista); the device
support is going upstream as OpenWrt pull requests. The corresponding source
for any image here is available on request: open an issue in this
repository.
