# Status

Generated 2026-12-25 08:11 UTC from the releases, the field updater, the OpenWrt pull
requests and the port's bug ledger. Every build here is OpenWrt main
(Linux 6.18) with this port's patches (159 of them in build 284).

## At a glance

| | Progress | |
|---|---|---|
| Models with a stable (non-test) build | `████████░░` 83% | 10 of 12; the O-435 and C-330 have testing builds only |
| Models the field updater can install with no console (code-ready) | `█████████░` 92% | 11 of 12: C-230, C-260, C-250, C-360, W-318, W-118, C-200, C-130, O-105, C-460, O-435 |
| Field installs proven on real units | `████████░░` 75% | 9 of 12: C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 |
| Device support submitted to OpenWrt | `█████░░░░░` 50% | 6 of 12 pull requests; the C-130 and C-330 are other authors' devices |
| Device support merged into OpenWrt | `░░░░░░░░░░` 0% | 0 of 12; the pull requests are waiting for review |
| Known issues resolved | `███████░░░` 73% | 204 of 280 in the port's bug ledger ([below](#known-issues)) |

Done for all 12 models (C-230, C-260, C-250, C-360, W-318, W-118, C-200, C-130, O-105, C-460, O-435, C-330): published images.

## Published builds

The build number is the middle of the tag: `v2026.10.17.1-286-g07493f1` is build **286**, the
286th port commit after release v2026.10.17.1, from port commit `07493f1`.
From build 57 on, a unit names its build: `grep DISTRIB_DESCRIPTION
/etc/openwrt_release` ends in `(arista <tag>)`, as does LuCI's firmware version.

| Build | Released (UTC) | Channel | Models | What it brought |
|---|---|---|---|---|
| **[286](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-286-g07493f1)** | 2026-12-24 | testing | C-330 | A new model, the Arista C-330 (Wi-Fi 6E: IPQ6010 with two QCN9074 6 GHz cards), ported by Zigi, C-330 images only, for the review of that port: not yet started on a unit, the network installer does not support it yet, and going back to Arista is untested. |
| **[284](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-284-g2178a9b)** | 2026-12-25 | testing | C-230, C-260, C-250, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | ten models; Bluetooth without Arista's file; more radio crash recovery; right retry counters |
| [280](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-280-ge84e7d9) | 2026-12-22 | testing | O-435 | Arista O-435 images only, for testing: the radios' board data is in the image, the same data the test images ran in memory on one unit. Replaces 278, whose Wi-Fi does not start. Not yet installed on a unit. |
| [278](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-278-g697bc2a) | 2026-12-22 | testing, replaced by 280 | O-435 | A new model, the Arista O-435 (outdoor Wi-Fi 7: IPQ5332 with two QCN9224 cards), O-435 images only, for testing: all three bands, both Ethernet ports, the LEDs and the reset button worked on test images run in memory on one unit; not yet installed on a unit. Do not install it: its Wi-Fi does not start; use 280. |
| **[274](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-274-g611f42c)** | 2026-12-17 | **stable** | C-230, C-260, C-250, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | A new model, the Arista C-250 (the C-260's board with two 2.5 GbE ports): all three radios with Arista's board data from the AP's own Arista system, airscan on its scan radio, Bluetooth, Arista's PoE power policy; installs as the C-260 does. All ten models. |
| [271](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-271-g810ffc1) | 2026-12-14 | stable, replaced by 274 | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | nine models; newer OpenWrt base; radios recover from firmware crashes under load; C-460 channel-switch fix |
| [270](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-270-g6399972) | 2026-12-14 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | all nine models; the C-260 installs over Arista 8.9.0; logread and apk fixes |
| [267](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-267-gd0531e1) | 2026-12-09 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | all nine models; Wi-Fi 6 radios recover from a firmware crash under load |
| [265](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-265-g479f65f) | 2026-12-09 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | all nine models; Wi-Fi 7 radios recover from a firmware crash under load |
| [260](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-260-g1c15472) | 2026-12-08 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | all nine models; Wi-Fi 7 radios stay up through a firmware restart |
| [258](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-258-gde03951) | 2026-12-05 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105, C-460 | all nine models in one build; the C-460 on the new OpenWrt base with a Wi-Fi memory fix |
| [257](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-257-g5d5fb7f) | 2026-12-04 | testing, replaced by 284 | W-318, C-200 | Arista W-318 and C-200: no radio-wide pauses after an unanswered uplink trigger |
| [256](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-256-g9386bbb) | 2026-11-30 | testing, replaced by 284 | C-130 | Arista C-130 with its own QCA9994 board data, on OpenWrt main of 2026-11-29 |
| [255](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-255-g2b76dc0) | 2026-11-30 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200, O-105 | seven models on OpenWrt main of 2026-11-29 (Linux 6.18.64); lower latency under load on the ath11k models |
| [249](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-249-g6594f59) | 2026-11-29 | stable, replaced by 274, first public release | W-118, O-105 | W-118 and O-105 images only: the Ethernet receive work spread over all four cores on Linux 6.18 (upload +26 % on an O-105, download unchanged). |
| [247](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-247-gbf42a94) | 2026-11-28 | stable, replaced by 274, first public release | C-460 | A new model, the Arista C-460 (IPQ9574 Wi-Fi 7: three QCN9224 radios on Qualcomm's newest public firmware, a QCN9074 scan radio, 10G Ethernet on all four cores), C-460 images only; installs over the network from Arista's firmware with a kexec RAM installer. |
| [239](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-239-g4663d56) | 2026-11-27 | stable, replaced by 274, first public release | C-230, C-260, C-360, W-318, W-118, C-200, C-130, O-105 | All eight models in one build for the first time; lower latency under load on the 802.11ax radios (airtime queue limits, queue memory by channel width); the C-200 and W-318 IPQ6018 radios on Qualcomm's newer public firmware (02409) without its shutdown crash; the W-318's 6 GHz radio on Qualcomm's public firmware; a 6 GHz AP keeps its power; broadcasts after a channel switch; logread no longer hangs; replaces -159, -219 and -226. |
| [226](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-226-g9d492d0) | 2026-11-23 | testing, replaced by 284 | O-105 | Arista O-105: Bluetooth starts (its first-start copy of Arista's chip settings ran out of memory on -225), both LAN LEDs light by link again (a first-boot LED name migration broke them); replaces -225. |
| [225](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-225-gcb1f325) | 2026-11-23 | testing, replaced by 284 | O-105 | A new model, the Arista O-105 (IPQ4019; Tomasz Maciej Nowak's O-105E work as the base), O-105 images only: both radios on Qualcomm's firmware, Bluetooth with Arista's chip settings from the AP's own Arista system, the LEDs as Arista's. |
| [219](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-219-g0f0ca5c) | 2026-11-22 | testing, replaced by 284 | C-130 | Arista C-130: Qualcomm's newest public firmware on all three radios (512 clients a radio; the scan radio hears every network around), other APs' beacons at the level they are heard, Arista's PoE power policy. |
| [212](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-212-gf99029c) | 2026-11-22 | testing, replaced by 284 | C-130 | Arista C-130: the LEDs steady, as Arista's firmware has them (none blinks with traffic), USB storage in the image. |
| [208](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-208-ga314f1b) | 2026-11-21 | testing, replaced by 284 | C-130 | A new model, the Arista C-130 (IPQ8068; Tomasz Maciej Nowak's OpenWrt device, carried unchanged), C-130 images only: all three radios, airscan and dfs-look on its scan radio, installs over the network. |
| [159](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-159-ge6a703e) | 2026-11-20 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200 | Release candidate for the next stable release (two-week soak to 2026-11-29). A spare radio no longer resets the country on every Wi-Fi reload; no kernel warning when reading client rates on the 802.11ax radios. |
| [157](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-157-g0500cfe) | 2026-11-10 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200 | uploads use all the CPU cores; fast roams log no false error |
| [155](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-155-g9248ea3) | 2026-11-09 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200 | radios recover from firmware crashes; 6 GHz on all four chains; DHCP behind duplicating switches; OpenWrt main of 2026-11-08 |
| [112](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-112-g9bc295a) | 2026-11-04 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200 | Release candidate. netifd keeps an address two interfaces share (a down/up no longer strips the other's address or routes); W-318 5 GHz stops at channel 165, as its FCC grant; no IPQ60xx crypto-clock warning at boot. |
| [108](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-108-g6cc3c2f) | 2026-11-02 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118, C-200 | A new model, the Arista C-200 (IPQ6010; first install by console); W-318 and C-200 Ethernet no longer drops about 0.5% of sent frames (a port's TX clock ran from its UNIPHY's RX clock): W-318 uplink TCP 1.07 to 2.35 Gbit/s. |
| [105](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-105-g1f899dd) | 2026-11-02 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | New OpenWrt base (main of 2026-11-01, Linux 6.18.60); a VXLAN tunnel no longer vanishes when the bridge under it is rebuilt; FT roams to APs with sae_pwe set but no SAE work; 6 GHz switch_chan at 80 MHz; btmon. |
| [95](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-95-g9c8b99c) | 2026-11-01 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | Fast (802.11r) roams back to an AP no longer fail about one time in twenty (hostapd answered a repeated request with new keys); C-360 Bluetooth carries its public address. |
| [93](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-93-g68fb6e8) | 2026-11-01 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | Clients' TX retries are counted on the 802.11ax radios; W-118 iw shows the TX power actually sent; a protocol package installed after boot works after a network reload; uci batch is fast; four hostapd and wireless fixes. |
| [84](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-84-gc3bc51f) | 2026-11-01 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | With BSS colour off, spatial reuse is forbidden outright (he_spr_sr_control = 3, as the OpenWrt pull request now does); a hand-set SRG or non-SRG bit no longer makes hostapd advertise zeroed fields. Defaults unchanged. |
| [83](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-83-g439336f) | 2026-11-01 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | ucode moves to OpenWrt main's: fired uloop timers are freed and finished tasks close their pipes (long-running ucode daemons stop growing); W-118 socket receive timestamps keep their fractions. |
| [79](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-79-g1aba8ac) | 2026-10-31 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | An automatic 5 GHz channel starts outside DFS with a channel list of one channel per block, so 5 GHz serves at once instead of after a 60 s radar check; dfs-look rates such lists and can move to a better DFS block. |
| [77](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-77-g0f4b8de) | 2026-10-31 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | ath11k monitor interfaces hand up clean frames (C-360 scan radio): no stray FCS, signal level back, bad-checksum frames only where asked for. |
| [76](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-76-g858405e) | 2026-10-31 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | 5 GHz comes back after a configuration change on a DFS channel (hostapd skipped the radar check and the radio stayed off); hostapd and wpa_supplicant no longer crash on every stop; a forced channel switch goes where it was sent; no more "Unexpected Link measurement report" log flood; RADIUS, ucode and uclient fixes. |
| [63](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-63-g1f746ea) | 2026-10-31 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | Clients keep their uplink with BSS colour off (OpenWrt sent no Spatial Reuse element then, and phones ignored the AP's weaker frames); sent upstream as openwrt/openwrt#26326. |
| [62](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-62-ge144ddb) | 2026-10-29 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | Client signal levels read true on ath11k radios (C-360, C-260, C-230, W-318): they read up to 7 dB low on noisy channels. |
| [61](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-61-gefd854b) | 2026-10-29 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | 5 GHz keeps its speed after a channel change (C-360, C-260: it fell to a tenth after automatic channel moves). The C-360's QCN9072 offers both its streams. Images name their build. `dfs-look` works again. |
| [55](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-55-g876a7de) | 2026-10-28 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | Faster client joins on networks without PMF. 5 GHz starts outside DFS channels; `dfs-look` moves it to DFS later only where that is clearly better. A disabled radio no longer changes the country. RADIUS accounting sent once. No fake noise floor from the C-360's QCN9074/QCN9072 cards. HT/VHT on those cards' 5 GHz. |
| [46](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-46-g704bd6a) | 2026-10-28 | testing, replaced by 284 | C-230, C-260, C-360, W-318, W-118 | Daemons survive a ubusd restart. airscan probes far less. A sysupgrade's final reboot is watched. First W-118 images. |
| [42](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-42-g4949f0e) | 2026-10-26 | stable, replaced by 274 | C-230, C-260, C-360, W-318 | First C-360 and W-318 images. ath11k noise-floor, beacon-stats and monitor-mode fixes. |
| [41](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-41-gb4ecbba) | 2026-10-25 | stable, replaced by 274 | C-230, C-260 | Installer files (RAM installer, factory image, checksums) for both. |
| [40](https://github.com/WiFiGUY512/openwrt-arista-installer/releases/tag/v2026.10.17.1-40-g2a240ea) | 2026-10-25 | stable, replaced by 274 | C-230, C-260 | First build on OpenWrt main (sysupgrade images only). |

## By model

| Model | OpenWrt target | Stable build | Testing build | Field updater | OpenWrt pull request |
|---|---|---|---|---|---|
| C-230 | qualcommax/ipq807x | 274 | 284 | install and revert, proven | [#26136](https://github.com/openwrt/openwrt/pull/26136) (open) |
| C-260 | qualcommax/ipq807x | 274 | 284 | install and revert, proven | [#25937](https://github.com/openwrt/openwrt/pull/25937) (open) |
| C-250 | qualcommax/ipq807x | 274 | 284 | install and revert, code-ready, not yet run on a unit | none yet |
| C-360 | qualcommax/ipq807x | 274 | 284 | install proven; revert code-ready | [#25941](https://github.com/openwrt/openwrt/pull/25941) (open) |
| W-318 | qualcommax/ipq60xx | 274 | 284 | install and revert, proven | [#25947](https://github.com/openwrt/openwrt/pull/25947) (open) |
| W-118 | ipq40xx/generic | 274 | 284 | install and revert, proven | [#26028](https://github.com/openwrt/openwrt/pull/26028) (open) |
| C-200 | qualcommax/ipq60xx | 274 | 284 | install proven; revert code-ready | [#26410](https://github.com/openwrt/openwrt/pull/26410) (open) |
| C-130 | ipq806x/generic | 274 | 284 | install proven; revert code-ready | Tomasz Maciej Nowak's device, not yet in OpenWrt |
| O-105 | ipq40xx/generic | 274 | 284 | install and revert, proven | none yet |
| C-460 | qualcommbe/ipq95xx | 274 | 284 | install and revert, proven | none yet |
| O-435 | qualcommbe/ipq53xx | none yet | 280 | install and revert, code-ready, not yet run on a unit | none yet |
| C-330 | qualcommax/ipq60xx | none yet | 286 | images only; the field updater does not list it yet | Zigi's device, under review in openwrt-arista, not yet in OpenWrt |

## The field updater: `arista-field.py`

[`install/arista-field.py`](install/README.md), last changed 2026-12-22 (commit
`771c4fa`), needs no console cable: it checks the AP, saves its whole flash,
then installs OpenWrt or puts Arista's firmware back.

- **Stable channel** (default): the newest non-test release that carries the
  AP's model. Today that is build 274.
  A model with no stable build yet gets its newest testing build instead (the O-435).
- **Testing channel** (`--channel testing`): pre-releases too. Today that is
  build 284 (build 280 for the O-435).
- A run in a terminal asks which build to install: `stable`, `latest`, or a
  build number. `--tag`, `--channel`, `--yes` and `--offline` skip the question.
- It boots the FIT configuration it finds in the image rather than a fixed
  name, so a model whose configuration changed between OpenWrt trees (the
  C-360: `config@1` on 25.12, `config@hk09` on main) boots either.

| Model | Fetch and verify images | Back up the whole flash | Install OpenWrt, no console | Put Arista's firmware back | Run on real units |
|---|:---:|:---:|:---:|:---:|---|
| C-230 | ✅ | ✅ | ✅ | ✅ | install and revert, end to end, twice (2026-10-25) |
| C-260 | ✅ | ✅ | ✅ | ✅ | backup, install and revert (2026-10-25); install again (2026-10-27) |
| C-250 | ✅ | ✅ | ✅ | ✅ | not yet; code-ready |
| C-360 | ✅ | ✅ | ✅ | ✅ | install over the network from Arista's firmware with arista-field 2.0 (2026-11-15); the unit went to Arista's firmware by hand |
| W-318 | ✅ | ✅ | ✅ | ✅ | install over the network from Arista's firmware, unattended, then again with the published one-liner; back to Arista's firmware with the tool, twice (2026-11-15) |
| W-118 | ✅ | ✅ | ✅ | ✅ | install over the network from Arista's firmware, twice, with the tool taking it back to Arista's firmware between (2026-11-15) |
| C-200 | ✅ | ✅ | ✅ | ✅ | install over the network from Arista's firmware, twice (2026-11-15); the unit went to Arista's firmware by hand |
| C-130 | ✅ | ✅ | ✅ | ✅ | install over the network from Arista's firmware, unattended (2026-11-16); the tool's way home not yet run on a unit |
| O-105 | ✅ | ✅ | ✅ | ✅ | installed from Arista 8.8.2 with the tool (build 226) and switched back to Arista with it, on a unit, 2026-11-23 |
| C-460 | ✅ | ✅ | ✅ | ✅ | install over the network from Arista's firmware (RAM installer by kexec), twice, and back to Arista's firmware with the tool (2026-11-13) |
| O-435 | ✅ | ✅ | ✅ | ✅ | not yet; code-ready |
| C-330 | — | — | — | — | not yet: the updater does not list this model |

The updater does not list the C-330 yet; its images are published for the
updater's coming support and for updates of an AP already on OpenWrt.

## Upstream

- **Device support:** one OpenWrt pull request per model (table above).
- **Linux wireless fixes sent from this work:** ath11k monitor-mode buffer handling, 2 patches (2026-10-24); mac80211 key tailroom, the faster-joins fix in build 55 (2026-10-28); ath11k HT, VHT and every spatial stream for a QCN9074's 5 GHz band, 2 patches (2026-10-28); ath11k: stop every vdev before a channel switch starts them, the 5 GHz speed fix in build 61 (2026-10-29).

## Known issues

The port keeps a ledger of every problem these APs have had, on Arista's
firmware or on OpenWrt: drivers, radio firmware, hardware quirks, and
anything Arista worked around instead of fixing.

| | Count |
|---|---:|
| Fixed in published images | 157 |
| Fixed in the port, in the next release | 1 |
| Closed: a hardware or firmware limit, by design, or not this port's to fix | 47 |
| Open: seen on OpenWrt, or being worked on | 62 |
| Open: suspected only, from Arista's own workarounds and public release notes, not yet seen on OpenWrt | 13 |
| **Total** | **280** |

Limits worth knowing before you install:

- **6 GHz power** (C-360, W-318): OpenWrt runs 6 GHz as Low Power Indoor,
  about 19 dBm. Arista's firmware went higher with Standard Power through AFC,
  which OpenWrt does not have.
- **QCN9074/QCN9072 radio firmware** (C-360, W-318): every public Qualcomm
  firmware stalls at start-up on these cards, so the port runs Arista's own.
  Reported upstream.
- **C-330:** the field updater does not install it yet.
