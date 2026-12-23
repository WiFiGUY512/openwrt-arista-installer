# Iterations of `arista-field.py`

Every entry below is a change forced by something that actually happened on a
unit, not a tidy-up. The commit ids are in the public repo
`WiFiGUY512/openwrt-arista-installer`, under `install/`.

## 2026-10-25 — first day, C-230

| # | What changed | Why |
|---|---|---|
| 1 | one script, `MODELS` per model | replaces the hand-run console procedure and the earlier `arista-net-install.py`, which needed a DHCP server of its own and served the payload over HTTP |
| 2 | backup over the network, the AP pushes | Arista's sshd accepts `exec` channels and returns nothing (rc 0, no output), so nothing can be pulled from the AP; it gzips each partition and POSTs it to this PC, and the PC compares against the AP's own `md5sum` of the same device |
| 3 | `md5sum`, not `sha256sum`, on stock | the factory image has no `sha256sum` |
| 4 | netboot as two short `fw_setenv` lines | a single ~700-character line is truncated by the AP's tty; the shell then waits for the rest of a quoted value and nothing runs |
| 5 | `sleep 5` + a second `tftpboot` | from a `bootcmd` U-Boot runs ~2 s after power-on and the AQR114C still reports the link Down; the same command typed at a prompt works |
| 6 | fallback rewrites `bootcmd`+`bootargs` and resets | a failed `tftpboot` leaves U-Boot's load address set; Arista's `ubootscript` then calls its own kernel bad, flips slots and loops (`Saving Environment to SPI Flash` every ~35 s) |
| 7 | verify the AP **by MAC** | the first verifier took the first Arista host it found and reported the C-260 at 192.168.1.168 as the C-230 |
| 8 | `ask()` refuses without a terminal | an `input()` with piped stdin blocked for ever and left a run looking alive while doing nothing |
| 9 | `--offline`, and a cache fallback | a site with no uplink failed even with the release already downloaded |
| 10 | C-260 as a `MODELS` entry | one script for both models |
| 11 | NOR decided by erase size, backup in either order | the C-230 lists NOR first and slots last, the C-260 the reverse; on a C-260 the old logic saw zero NOR partitions (refusing to run) and would have backed up the slots only — losing NOR and ART |
| 12 | tool moved to `tools\arista-field\`, releases to `firmware\releases\` | it outgrew a per-model folder; paths are discovered rather than assumed, so the same file runs from this project, from the published repo, or from a copy |
| 13 | ask the installer what it supports before calling it | the C-260's shipped script has no `--no-backup` and wants >512 MiB free for its own backup, while the RAM installer's `/tmp` reports 432 MiB: the dry run answered with a usage line. It now greps the script, passes the flag only if present, and otherwise stages on a 768M tmpfs |
| 14 | reconnect when the factory shell has expired | a 3.5 min backup plus a slow answer at the menu outlived Arista's one-minute helper, and the first `fw_setenv` hit `Socket is closed` |
| 15 | find the installer by its DHCP name before scanning | `OpenWrt` resolves through the DHCP server's lease names: 0.6 s against 60-80 s of /24 scanning. The MAC check decides, because a lease name can answer with a stale address |
| 16 | do not write the source file with an open-for-write patch script | one patch opened it with an invalid `newline` value, which truncates before raising: the file went to zero bytes and was recovered from the last push. Use an editor that replaces, never truncates |
| 17 | identify candidate hosts in parallel | measured on the bench /24: the port sweep is 0.9 s (128 threads), identifying the 19 hosts that answered was **35.5 s sequentially** and 2.4 s in parallel. nmap would not have been faster -- the sweep was never the cost, the one-at-a-time SSH probing was. `find_ap` now answers in 0.6 s via the DHCP name, or ~3 s by scan |
| 18 | C-360 support: `MODELS["c360"]` | its own numbers, not the C-260's: FIT `config@hk09` on main, **load address 0xA0000000** (the C-230/C-260 use 0x60000000), NAND slot 0 384 MiB (0x18000000, not 256), NOR 32 MiB with a 1 MiB ART, installer `arista-c360-install`, and a 1024M staging tmpfs because its backup is ~800 MiB of flash. Its way in is the same: `c360/rootfs/slot0/opt/bin/prep_upgrade.sh:487` evals the download command |
| 19 | the FIT configuration is read from the image | a model does not have one configuration: the C-360 is `config@1` in 25.12 and `config@hk09` in main, the C-260 `config@1`/`config@hk01`. The tool now scans the image for `config@...` and boots what is there, saying so when it differs from the model's default -- otherwise U-Boot answers "config not found" |
| 20 | `--files` accepts a plain folder of images | not everyone has a release to fetch; pointing at a folder that holds the four files plus SHA256SUMS now works, verified the same way |
| 21 | the release is chosen per model, not 'the latest' | releases come out one per build and not every one carries every model; without `--tag` the tool walks them newest-first by publication date and takes the first that has this AP's model. `index.json` (when present) is checked as well as `SHA256SUMS`; `--channel testing`, `--tag` pinning, `--list-releases` |
| 22 | two bugs found by that review | `download_firmware()` called `ensure_shell(run, ...)` with no `run` in scope -- any run taking a fresh backup died with NameError; and offline caching took `sorted(cands)[-1]`, i.e. tag *text*, which puts `-9-` after `-42-`. Both fixed |
| 23 | version-agnostic model detect and prompts (**tool 1.1**; `--version` added) | a C-260 on firmware 16.1.0-51.6 (not the 11.0.1-49 the tool was read on) answered `version` with "Invalid command", and its `upgrade` dialogue asks "Continue? [y]/n:" / "Confirm? [y]/n:" instead of 11.x's "([y]/n)". Fall back to `show device info` when `version` names no model; parse the colon firmware form; make the Continue/Confirm matchers accept optional parens. The upgrade script itself is unchanged across the two builds, so only the wording needed loosening |
| 24 | `upgrade` prompt order read per build, not assumed (**tool 1.2**) | 1.1's loosened wording still died on that same C-260: a tester's run showed 16.x asks for the server/host *before* "Continue?" ("Upgrade from Server/Host []"), with no build-version/vendor sub-prompts and no later "Confirm?" -- the reverse of 11.x's order (Continue? first, then the two optional sub-prompts, then the server address, then Confirm?). Left as 1.1 had it, the tool answered Continue? with the server field still blank, and the upgrade ran empty. Now waits for whichever of the two leading prompts appears first and drives the rest from that; Confirm? is answered only if it appears |
| 25 | root shell via `radartool`, not the `upgrade` eval (**tool 1.3**) | on a 16.1.0-51.6 C-260, `upgrade <url>` is rejected ("Invalid argument": the CLI's real grammar is `upgrade url <url>`, from `cli_commands.yaml`), and the "Upgrade from Server/Host []" line is an *echo* of the source, not a prompt -- a payload typed at it answers Continue? and starts an upgrade from nothing. The clean way in is `radartool params ;sh; radio 0`, which evals its arguments and drops to BusyBox ash (captured on a C-360 2026-10-05, confirmed on this C-260 2026-11-04, and documented for firmware 18 by Arista-AP-firmware). The tool now tries radartool first and keeps the upgrade wizard only as a fallback, its source passed as `upgrade url <url>` and believed only when the echo line shows our host |
| 23 | radartool first, for every model | the config CLI passes `radartool`'s arguments to a shell unquoted, so `radartool params ;sh; radio 0` is a root shell from a documented command rather than an eval in a download path. It is tried on every model, with the upgrade wizard as the fallback; of the units seen, only the C-230 (8.9.0-63.1) has no radartool and its CLI says so instantly, which is caught so the fallback costs a second rather than a timeout |
| 24 | it reads calmly now | one line per step (`3/7  Download this AP's own firmware`), the reasoning in the log and on screen only with `--verbose`; normal-but-alarming events (no sftp-server, an installer without `--no-backup`, a retried read-back, radartool absent) became hidden `note()`s; a stop prints `Couldn't continue:`, one or two lines of what to do, whether anything was written, and where the log is. Prompts are `yes` rather than `env` (a command name) or `restore` |
| 25 | ASCII only, and UTF-8 output | the step marker was a `U+25B8`, which crashed a Windows cp1252 console with UnicodeEncodeError -- the least calming thing possible. Markers are plain text, and stdout/stderr are UTF-8 with `errors="replace"`, so no byte from an AP can turn output into a traceback |
| 26 | the ways in are an ordered, named list | `ROOT_METHODS` with `MODELS[...]["root_order"]` per model: radartool first everywhere, Arista's upgrade wizard only if it fails. Each method returns True at a root shell, raises `MethodFailed` (the next is tried, after Ctrl-C gets the config shell back) or `ShellNotReady` (the AP is restarting; connect retries). The C-230 skips radartool because 8.9.0's CLI has none. `test-methods.py`: 9 checks against fake ptys, including that the wizard is never touched when radartool works |

## 2026-11-12 — C-460 (eMMC, Wi-Fi 7)

| # | What changed | Why |
|---|---|---|
| 27 | `MODELS["c460"]` and an eMMC code path | the first model whose slots are GPT partitions on eMMC, not UBI volumes in NAND, and the first that installs from a `sysupgrade.bin` rather than a `factory.ubi`. `storage: "emmc"` switches `verify_stock`, the backup set, the install and the revert onto eMMC branches; everything else (connect, the way in, the netboot, the report) is shared. Read off a real unit at firmware 18.2.0-32 on 2026-11-12, and checked by `test-c460.py` |
| 28 | layout verified by GPT, not `/proc/mtd` | eMMC partitions are read from `/sys/class/block/mmcblk0p*` (name, start LBA, blocks); `emmc_problems()` pins each slot partition's number and block count and `0:HLOS`'s start LBA `0x22` (the one the boot command reads). NOR (the env) is still `/proc/mtd`. A moved `0:HLOS` or a renumbered `rootfs` is refused before any write |
| 29 | install is `sysupgrade`, revert is `dd` | the RAM installer is our own OpenWrt initramfs, so the write is `sysupgrade -n` (kernel FIT to `0:HLOS`, squashfs to `rootfs`), preceded by one `fw_setenv` script that sets the boot command (OpenWrt from slot 0, Arista's slot 1 as the `pri=1` fallback). A revert `dd`s each saved slot-0 partition back — a block device needs no erase — and writes the NOR env back the NOR way. `sysupgrade -T` gates the image; the env is read back; the MAC is confirmed, as on the C-models |
| 30 | the backup saves firmware, not the whole disk | an eMMC backup is every NOR partition plus the two slots (`0:HLOS`/`rootfs`/`rootfs_data` and their `_1`), not `ramdump` (3.7 GiB), `panicdump` or `reserved1`, which hold no firmware and the install never touches. `--fast` still skips slot 1 |
| 31 | `netboot_env` takes the model's own boot command and fdt | the C-460's Arista `bootcmd` carries a trailing `;` (`run ubootscript;`), and its RAM boots want stock's `fdt_high` (`0x48500000`) left alone, so the clear-and-restore line and the optional `fdt_high` override are now parameters, defaulting to the C-230/C-260 behaviour |
| 32 | `--ramboot`: run from RAM, no install | boot OpenWrt into RAM over the network and stop — the netboot stage with nothing after it, so the eMMC is never touched. The only writes are the U-Boot env vars the netboot needs, written to restore Arista's own boot before the fetch, so a reboot or power-cycle returns the unit to stock on its own. `--image <build.itb>` RAM-boots a local build with no release needed; a console RAM boot (`tftpboot`+`bootm`) still writes nothing at all but needs the cable. Guards reject `--ramboot` mixed with install/restore/backup/verify before any network call; checked in `test-c460.py` |
| 33 | the C-460 netboot spans a wide, variable link window via a helper var | five RAM-boot attempts on the unit (2026-11-12) never fetched: the C-460's 10 G RTL8261N links slowly and unpredictably in U-Boot (18-129 s banner->fetch across the manual boots, median 35), `tftpboot` aborts hard ("No ethernet found") with no device up yet, and `netretry` does not help (ARP only). Fixes: leave `netretry` unset (as the stock env has it); don't single-shot. A 12-attempt inline `owrt_nb` (495 chars) overran the AP's radartool shell line and stalled `fw_setenv`, so the per-attempt `tftpboot && bootm; sleep` moved into a short `owrt_try` helper that `owrt_nb` runs N times (`use_helper`/`net_helper`), keeping every var < 400 chars. The eMMC was never touched and every attempt fell back to stock cleanly — but a **successful C-460 network RAM fetch is still not achieved**; the serial-console RAM boot (`tftpboot`+`bootm`, zero-write) remains the reliable path. The NAND models keep the proven inline form |
| 34 | the C-460's RAM installer starts by **kexec from Arista's firmware** (`ram_boot: kexec`) | U-Boot's 10 G netboot never fetched; stock's kernel loads unsigned modules, so `boot_installer_kexec` sends a kexec module + static kexec (`kexec/c460/`), builds the DTB in Python (`fdt_parse`/`fdt_build`, memory from the live DT, `no-map` for every `/proc/iomem` hole ours lacks, RPM off, SPI-QUP without DMA, eMMC without CQE) and jumps: no env or flash write. Bench: 9 jumps (c460/kexec/README.md), then `--ramboot` end to end 2026-11-13 14:28 (34 s, MAC match). `test-c460.py`: the Python DTB equals the one that booted, node for node |
| 35 | `show failsafe` at connect | Arista's failure detector (>5 warm boots in 30 min) resets the AP config and blocks the way in; the tool now says so instead of failing at radartool |
| 36 | from an installed OpenWrt the C-460's installer boots **from slot 0** (`openwrt_ram_boot: slot0`) | the revert needs a RAM installer and this U-Boot cannot netboot; the boot command already reads `0:HLOS` and `bootm`s whatever FIT is there, so `boot_installer_slot0` writes the initramfs there (layout, our bootcmd, size, sha256 before; read-back after) and reboots. No env write |
| 37 | `do_restore_emmc` stages one image at a time and refuses a live system | it staged 32 + 768 + 768 MiB in the installer's tmpfs without deleting (the third could not fit); now removed after each verified write, free space checked, read-back after `drop_caches`; refuses a system not running from RAM or a mounted target. `wait_installer` accepts only a RAM system (an installed OpenWrt answers to the same name and MAC) |
| 38 | a settings partition saved while mounted is **left blank**, not written back | first revert on the unit: slot 0 and env restored exactly and authenticated, then Arista's boot failed the ext4 journal replay of the restored `rootfs_data` and its `mkfs.ext4` stopped at `Proceed anyway? (y,N)` on the console, forever. `ext4_captured_mounted()` reads the saved superblock (INCOMPAT_RECOVER); such a copy is not written, the first 16 MiB are zeroed, and Arista formats it unprompted (proven on slot 1's blank overlay in the fallback test, then on the second revert) |

## 2026-11-15 -- one front door (tool 2.0)

The tool could do the job, but only for someone who already knew its flags, the
AP's address, which release to ask for and which of three documents to follow.
2.0 changes how it is started and what it shows, not how it installs.

| # | What changed | Why |
|---|---|---|
| 39 | run it with no options | it looks for the AP itself: a sweep of the PC's own /24 networks for SSH, then only the hosts whose MAC address carries one of these APs' prefixes are asked who they are. A default login is never tried against the rest of somebody's network. Measured on a /24 with eight APs: 6.5 s |
| 40 | the model is read at the AP's own CLI before anything else | `show device info` (or `version` on older firmware) names the model, build and MAC with no root shell, so the menu and the one question come before the shell whose helper expires after a minute. The old order asked at a menu while that clock ran, and a slow answer cost a restart of the AP |
| 41 | one question | the menu, then one yes/no that names the build and says the firmware is saved first. The three later prompts (type yes for the boot change, the installer's address, the last four of the MAC) are gone: the unit is already identified by MAC by the tool itself, and the installer is found by its MAC |
| 42 | "accepted" builds | without `--tag` it takes the newest release not marked pre-release that has the model; a model with no such release gets the newest testing one and the question says so. An AP already on OpenWrt is never offered an older build than it runs |
| 43 | the screen is one line per step | detail lines became log-only (`say`), a few became always-shown (`tell`), and slow steps show one progress line that replaces itself. A real install had printed 150 lines, 58 of them partition names. `--verbose` shows everything, with the clock. A stop still says what happened, what to do and what was written |
| 44 | it waits for the AP | finding the AP afterwards (by MAC) is the default and the last line gives its address and what to open. `--no-wait` skips it |
| 45 | `--update`, and "update" in the menu | an AP that already runs the port is updated with OpenWrt's own `sysupgrade` after its own `sysupgrade -T`, rather than reinstalled through the RAM installer. Written and checked against a fake; **not yet run on a unit** |
| 46 | everything this PC must offer is checked first | UDP 69 and TCP 8069 are tried before the AP is touched; a refused port is a sentence (on Linux, the `sudo` command) instead of a traceback after the AP's shell was already open. The release is fetched before the connect for the same reason |
| 47 | the C-460's kexec helper files come from the repository | a single downloaded file had none; they are fetched from `install/kexec/<model>/` and checked against its `SHA256SUMS`, before the AP is touched |
| 48 | files live next to the tool | `backups/`, `releases/` and `logs/` beside `arista-field.py`; a folder further up is used only if it already holds this tool's backups. The old default wrote to the parent folder and logs to wherever it was started |
| 49 | a question whose input has ended stops the run | found while testing the one-line installer: Windows calls its null device a terminal, `input()` raised EOF, the empty answer was not a valid choice and the question repeated for ever |
| 50 | a typed address with a foreign MAC is questioned first | the tool tried the factory login on whatever address it was given; now an address whose MAC is not one of these APs' prefixes gets a yes/no before any login |
| 51 | `get.ps1` and `get.sh` | one line to paste: they make a folder, a private Python environment with `paramiko`, fetch the tool and run it. The Windows one is tested; the Linux one is tested as far as a machine without `python3-venv` allows (it says what to install) |

`test-guided.py` (43 checks, no AP and no network) holds the order of all this
in place: nothing reaches an AP before the question is answered yes, the W-318
is refused before any shell is tried, a busy port is caught, piped output
carries headlines only.

### 2026-11-15, afternoon -- the first C-360, and what it found

A C-360 (Arista 20.0.0-179, running from slot 1) was installed with 2.0 on the
third attempt. The first two stopped in the backup, before any write, and each
showed a fault that the C-230 and C-260 had never met. `test-backup.py` (11
checks) holds these in place.

| # | change | why |
|---|---|---|
| 52 | a partition the running firmware writes to is saved as read | the backup hashed each partition on the AP, then read it again to send, and compared. Arista writes to the slot it runs from (its settings volume is inside it) and to LOGGING, so the two reads differed and the run stopped. `live_partitions()` finds them (the kernel's attached-UBI list, the kernel command line, `pri`); they are sent once, gzip's checksum covers the trip, and the manifest marks them `live`. Other partitions get one re-read before the run stops |
| 53 | UBI volumes are told by block size as well as name | a C-360 lists four (`ubi_rootfs`, `rootfs_data`, `rootfs_sig`, `ubi_logging`); only two names were known, and `ubi_logging` cannot be opened while Arista has it mounted. A volume's block is the slot's less two pages, never a power of two |
| 54 | a stopped run restarts the AP while the session is open | the restart was left to interpreter exit, which runs after the SSH library (imported later, so its exit hook runs first) has closed every session: nothing was sent, and the screen still said the AP was restarting. `die()` and the Ctrl-C ending now do it themselves, hold the session until the AP drops it, and say "restart the AP" when it could not be sent |
| 55 | a failed read on the AP is called that | "did not arrive (firewall?)" was printed for a partition the AP could not open, and the backup step's advice (free space, firewall) for a hash mismatch. `die(msg, hint=...)` lets a failure carry its own advice |

Seen and left alone:

- Build 42's image does not carry the build tag in its release string, so an AP
  just installed with it is offered "Update OpenWrt to build 42". It goes away
  when a later build becomes the accepted one.
- A question needs a terminal: answers piped in are refused, by design. The
  whole run without one is `--install --yes`.
- The test suites write their run logs into `logs/` beside real ones.

### 2026-11-15, evening -- the W-118

A W-118 on Arista 8.7.1-03.2 was installed over the network on the first
attempt (6 minutes), switched back to Arista by the tool, and installed again.
`test-w118.py` (18 checks) holds its path in place.

| # | change | why |
|---|---|---|
| 56 | an SSH server too old for the library is still reached | 8.7.1 offers one key exchange (diffie-hellman-group1-sha1) and one host-key type (ssh-rsa with SHA-1); current paramiko has neither, and the login failed before anything else could. `_old_ssh()` adds both to that one connection, after the ordinary attempt has failed, placed last so a current server never picks them |
| 57 | `get version`, and a wizard that asks for the server at once | 8.7.1 has neither `version` nor `show device info`; and its `upgrade` goes from Continue? straight to the server prompt, where 8.9 and 11.x ask two version questions first. The wizard now answers whatever comes, searching from one mark; waiting 30 s for each absent question had walked past the prompt that was already on screen |
| 58 | the W-118's path | no `radartool` in its CLI: the wizard is the way in. Its image is fetched to 0x84000000 and started with a bare `bootm` (`fit_cfg` None), `fdt_high` left alone. The install is the C-460's shape: one `fw_setenv` for the boot command, then OpenWrt's own `sysupgrade -n`, here into the upper half of the NAND, which Arista never uses. Neither Arista slot is written and `pri` is not changed |
| 59 | back to Arista on a model that keeps it | `keeps_arista`: one boot-command write from OpenWrt (Arista's own `bootcmd`, the install's variables removed, `bootargs` set to the slot `pri` names) and a restart. No RAM installer and no flash write |
| 60 | discovery looks at the W-118's MAC prefix | `88:b1:e1`, the older block; the three known ones did not cover it |

### 2026-11-15, night -- the W-318

A W-318 on Arista 18.0.0-176.12 was installed over the network, switched back
to Arista by the tool, and installed again unattended (6.7 minutes).
`test-w318.py` (18 checks) holds its path in place.

| # | change | why |
|---|---|---|
| 61 | a configuration name is read whole | `config@cp01-c3` was read as `config@cp01` (the pattern stopped at the hyphen), taken for the image's only configuration, and written into the boot variable. U-Boot fetched the image four times and refused each `bootm`. With no console on the unit, the cause was found by making U-Boot ask this PC for a differently named file after each step that succeeded (`tftpboot ... && tftpboot <marker>`): every step passed with the right name. The C-200 has the same name and would have failed the same way |
| 62 | a stock boot command with quotes of its own | the W-318's holds `"${default_env_version}"`. `owrt_clear` puts it back inside single quotes, so U-Boot stores it as written instead of expanding it |
| 63 | the W-318's path | `radartool` is the way in on 18.0.0. Its kernels are in NOR and its systems on the eMMC: the eMMC check gains `need_nor`, and what the running firmware has mounted for writing (its settings partition, CONFIG) is saved as read. The install is the image's own `arista-w318-install`, run with `--dry-run` and then `--yes` (`install_by: script`); it checks that slot 1 holds an Arista system with the radio files OpenWrt's first boot copies |
| 64 | back to Arista by the boot command, for a model that keeps one slot | `revert: bootcmd` with `revert_env`: Arista's own `bootcmd`, `pri=1`, slot 1's bootargs, `sr=0`, the install's two variables removed. OpenWrt stays in slot 0; nothing is written back there |

### 2026-11-15, late -- the C-200

A C-200 on Arista 11.0.0-36.19 was installed over the network on the first
attempt (6.5 minutes), switched back to Arista by the tool, and installed
again. `test-c200.py` (17 checks) holds its path in place. With it every
model in the table installs over the network.

| # | change | why |
|---|---|---|
| 65 | the C-200's path | 11.0.0 has no `radartool`; the upgrade wizard is the way in (`root_order`). Its flash is the C-230's scheme with its NOR kernels under the names `HL_backup0/1`, and `fdt_high` is left at Arista's own. Its image carries no installer script, so the tool makes the steps (`install_by: ubiformat`): it checks from the RAM installer that slot 1 holds a UBI and its kernel partition an image, writes the boot command first (OpenWrt, then Arista in slot 1), formats slot 0 with the factory image, and reads the `kernel` and `rootfs` volumes back against the release's install sums |
| 66 | a NOR partition mounted for writing is saved as read | Arista keeps CONFIG as jffs2, mounted read-write; like the running slot, two reads of it need not agree |

The same night the published one-line installer (`get.ps1` from GitHub, with
`--host ... --install --yes`) installed the W-318, on its third run. The first
two stopped before any write, and each is worth a line:

| # | change | why |
|---|---|---|
| 67 | the PC's address is the one on the AP's own network | the address was taken from the system's route towards the AP. A VPN on the PC came up during a run and took that route; the AP was told to post its backup to the VPN's address and could not reach it. An address of the PC on the AP's /24 is now preferred, and the failure names the address used and `--pc-ip` |
| 68 | FAILSAFE, and addresses, in the guide | a W-318 on 18.0.0 went into Arista's failsafe mode after an evening of warm restarts (six power cuts had not done it); the tool's check stopped the run, and `failsafe recover` + `y` in the AP's CLI took it out. The guide's table now says so, and that an AP's address can change across an install (Arista's firmware asks DHCP by plain MAC, OpenWrt by an RFC 4361 client id) |

### 2026-11-15, near midnight -- a C-130, as far as it goes without an image

| # | change | why |
|---|---|---|
| 69 | a model can be known before it has a build | `no_image`: the C-130 (Arista 13.0.2, way in by `radartool`) is checked and its firmware saved (`--verify-only`, `--backup-only`), and an install is refused with "there is no OpenWrt build for the C-130 yet". Its layout is two slots of two 32 MiB NAND partitions each (`rootfs`+`opt`, `rootfs2`+`opt2`) and a 256 KiB environment |
| 70 | discovery looks at the AirTight MAC prefix | `00:11:74`, a C-130's; older than the W-118's block |

Learned on that unit, for when it has an image: its U-Boot (2012.07, a 2022
build) has no `sleep` command, so the settle before the first fetch is an
unknown command there and is skipped; the fetch worked 14 s after the restart
without it (a probe that only fetched marker files, then reset). Its kernels
are FIT images, and a reset pressed while it is still starting does not take.

Seen that night and fixed the next morning (item 76): `test_releases.py` wrote
its made-up `index.json` and `release.json` (and, once, made-up images) into
the real release cache when a check got as far as a fetch. The tool verifies
every file against the release's checksums, so it refused them.

A lesson from the same evening, on the W-318: a unit whose `config` password
was changed cannot be entered at all, and with Arista running there is then no
way back over the network. Before a unit is sent to Arista for a test, give it
a way home that needs no login. On the W-118 that was a boot counter in the
environment (Arista for three boots, then OpenWrt again), removed afterwards.

### 2026-11-16, morning -- the C-130 installs

With a first image for it (the port's `mojo_c-130` device, build 201, not yet
published), a C-130 on Arista 13.0.2-28.402 was started from RAM with
`--ramboot`, restarted to Arista, and then installed with `--install --yes`
on the first attempt, in 7 minutes. `test-c130.py` holds its path in place.

| # | change | why |
|---|---|---|
| 71 | the C-130's path (replaces item 69's "no build yet") | the W-118's shape: one `fw_setenv`, then OpenWrt's own `sysupgrade -n`. OpenWrt takes Arista's slot 0 (`rootfs` + `opt`, as one 64 MiB UBI); slot 1 and both kernels in NOR are never written, and `pri=1` makes Arista's own boot, kept as the fallback, use slot 1. The boot command reads OpenWrt's kernel from the UBI, and on any failure clears OpenWrt's partition table and runs Arista's boot |
| 72 | a unit answering `mojo,c-130` is one of this port's | the port keeps the community device name, so the image names, the RAM installer and the installed system carry `mojo`, not `arista` (`port_board()`) |
| 73 | no `sleep` in the one-time network boot for this model | its boot loader has none; `net_settle` and `retry_sleep` of 0 now leave the command out. The fetch came on the first try both times |
| 74 | the image is fetched to 0x44000000, and why that is enough | the boot loader unpacks the kernel to 0x42208000 itself, so the unpacked kernel must end below the file being read (and below a region the port reserves at 0x44000000): 20.8 MiB of 31.4 in this build. A larger RAM image would need to shrink, not move |
| 75 | back to Arista on the C-200 no longer removes `pri` | the write set `pri 1` and then deleted `pri` in the same script, because `pri` is also among the install's variables. The C-200 came up on Arista all the same on 2026-11-15; which slot the boot loader chose without it was not looked at. A name that is being set is now never also removed, and `bootargs` follows the slot being set (`test-c200.py`) |
| 76 | the kept copy of Arista has its own settings | sent to Arista's slot 1 through the install's own fallback, the C-130 started there (a slightly older build of 13.0.2) and refused `config` / `config`, which the copy in slot 0 had accepted all night. The W-318 did the same on 2026-11-15. The "switch back" question on the W-318, C-200 and C-130 now says so, and that the reset button brings the factory login back |
| 77 | `test_releases.py` has its own release cache | it points the tool's default cache at a scratch folder before any check runs |
| 78 | `--make-stick DIR`: the C-360's installer files onto a USB drive | with no AP: the release's RAM installer and `factory.ubi` go to `c360/` on a FAT32 drive (or into a folder to copy to one) with the `SHA256SUMS` that `arista-c360-install` reads and a `README.txt` holding the U-Boot line, which powers the USB port before `usb start`. Each copy is read back; a drive Windows reports as not FAT stops it before the download. Against release 159 the images, the sums and the U-Boot line are byte for byte what the port's `c360-make-stick.py` writes. A stick install still starts at the console cable, and none has been done on a unit. `test-stick.py` (18 checks, a faked release, no drive) |
| 79 | a network boot that starts from OpenWrt falls back to OpenWrt, and the C-130 redoes its network port's setup first | `owrt_clear` saved Arista's boot command before the fetch whatever the AP was running, so a fetch that failed from OpenWrt (`--install` or `--ramboot` on an installed AP) left the AP starting the copy of Arista in its other slot, which keeps its own settings and has refused the factory login on a W-318 and a C-130. From OpenWrt the AP's own boot command is now kept word for word in `owrt_home` (written from Linux, read back before anything else is written) and what is saved is `setenv bootcmd "run owrt_home"; saveenv`: the same form as before, so no boot command is ever pasted into a U-Boot line. From Arista that part is unchanged. The C-130's boot loader takes its network port's speed in its first two seconds and, when the switch link is not up in time, sets the port up for 10 Mb/s and then passes nothing (2 of 8 restarts from OpenWrt, once after a power cut; its own `reset` does not clear it). `ethspeed 5 autoneg` redoes that setup, so the C-130's netboot runs it once before the first fetch (`net_prep`). Run on a unit 2026-11-22: `--ramboot` from OpenWrt build 219 (five variables written; the port came up at 1000 Mb/s, 12.3 MiB fetched in 6 s), then a restart that came back to the installed OpenWrt through `owrt_home`. `test-netboot-home.py` (30 checks) |
| 80 | `MODELS["o105"]`: the O-105 | IPQ4019, two 64 MiB NAND slots, U-Boot 2012.07; MAC prefix `30:b6:2d`. The install is the C-200's shape (the boot command, then slot 0 formatted with `factory.ubi` and its volumes read back): OpenWrt's own sysupgrade cannot do the first install, because Arista's two volumes stay in slot 0 and leave no room. Three things are new. **(1)** Arista's image names 0:DDRPARAMS in `/etc/fw_env.config` and corrects it at every start, so on this model `verify_stock` reads that file and stops unless it names the environment's partition (`env_config_check`). **(2)** Its boot loader has no `sleep` and fetches before its network link is up: `net_wait` makes a wait out of a command (`md.l 0x80000000 0x2000`, about 12 s of console output) in a variable `owrt_wait`, one try at once and three more with the wait before each. **(3)** Arista's "offline mode" refuses the upgrade wizard, the only way in on 8.8.2: the tool now says so and what to do (restart the AP, run again). The variables, the wait and the flash table are a unit's, installed by hand 2026-11-22; the way back (`do_restore_bootcmd`'s lines) and the way in again were run by hand on that unit on 2026-11-23. The first release that carries it is 225 (testing; `o105-install-SHA256SUMS` with both volume lines). The tool itself has not installed an O-105 yet. `test-o105.py` (35 checks) |
| 81 | the O-105's environment-config check reads the whole file | the check of item 80 took the first line of `/etc/fw_env.config` that was not a comment, and Arista's file has a blank line there, before its one entry: the first install from Arista with the tool stopped with "point at nothing" (2026-11-23, nothing written). The file is now read whole and the first line that is neither a comment nor blank is the entry. With that, on the same unit the same day: back to Arista from OpenWrt 225 with the tool, then an install of 226 from Arista 8.8.2 (backup of 16 partitions, the network boot's second try fetched 22 s after the restart, slot 0 written and read back, OpenWrt up 6 minutes after the start). `test-o105.py` (36 checks) |
| 82 | `--make-stick` removed | the port stopped making the C-360's USB stick image and its stick tools on 2026-11-25 (the network install replaces it); the tool's `--make-stick` (item 78) and `test-stick.py` go with it. The on-AP installers' own `--stick <dir>` option is a different thing and stays: the network install passes it to arista-c230/c260/c360-install, and older releases need it |
| 83 | the run asks which build: `stable`, `latest` or a build number | asked for on 2026-11-28: a specific build (such as 208), stable, or latest. Only builds that carry the AP's model are offered; Enter takes what an unattended run takes; `--tag`, `--channel` and `--yes` skip it. Every model is asked, even one with a single build (the C-460 too). 3f0370b |
| 84 | `--serial PORT`: the AP's firmware saved through its console cable (backup only) | the network way in does not work on Arista 22.x (a user downgraded to 18 to install; B242). The console only steers: the stop string once a boot banner shows, the model from U-Boot's `machid`, the release's installer started over TFTP with setenv/tftpboot/bootm (no saveenv), its address read from its console; the data goes over Ethernet (115200 baud is ~11 KB/s). Installing this way is off (`SERIAL_INSTALL`) until it has run on a unit. fd6b24d |
| 85 | the WatchGuard AP420 is taken as a C-130 | a forum user's AP420 on 13.0.2 stopped the run (B241): two-letter model name, WatchGuard's MAC block, "Device MAC :". 5add65a |
| 86 | installing through the console is on; a command typed at the installer's console is cleared and checked | asked for 2026-12-02 ("saving the firmware and installing openwrt"). The first full run found a fault: a command typed while the kernel was still loading modules lost characters, left an open quote, and every later command went into the shell's continuation prompt and never ran (no address read, nothing written). Each console command is now typed once the console is quiet, after a Ctrl-C that clears the line, and typed again if its end marker does not show. Then the install ran end to end on a C-360 |
| 87 | one model lookup everywhere; the C-130's way in falls back to the upgrade wizard | after item 85 the AP420 passed discovery and then stopped at "Connect to the AP and check it": that step looked for a model name of its own ("C-130") in the CLI's text, so the AP420 alias was not seen. Both steps now use `known_model()`. A WatchGuard build's full CLI command list has not been seen, so the C-130 gets the upgrade wizard after radartool, as the other models have; the screen names it "a WatchGuard AP420 (a C-130)" |
| 88 | `--extract-firmware`: a firmware-only copy of a backup, to share | 2026-12-03, a C-360 on Arista 16.1 that the network way in could not open (issue #2), and the Arista 22 units before it: a backup holds the owner's settings and keys, so it can't be sent as it is. The zip keeps each slot's kernel and its read-only system, chosen by what the bytes are (a kernel image; a squashfs, cut to its own length; a UBI static volume such as rootfs_sig), never writable volumes or other partitions, and leaves out any file that has the unit's MAC in it. This project's own OpenWrt in a slot is recognised (Linux 6 or later; OpenWrt's kernel and rootfs volume names) and left out. Run on a backup of every model; each squashfs it kept unpacked whole |
| 89 | the AP420 installs end to end; quieter sysupgrade lines | 2026-12-03, a forum user's run (log and console posted): found, radartool root shell on 13.0.2-28.902, its flash laid out as the C-130's, 21 partitions saved and verified, installer by TFTP, build 256 written, OpenWrt found again by its MAC in about 6 minutes. Its radios came up with the C-130's board data. From the log: sysupgrade's expected 'Command failed ... (Connection failed)' is now one plain line, the radartool line is not logged twice, and a sysupgrade model says 'image checked; sysupgrade is writing it' rather than 'written and checked' |
| 90 | Arista 22: said up front; the console path offers the older slot | 2026-12-05, from a secure-boot AP that went from Arista 19 to 22.3.1F: 22 quotes radartool's arguments (the way in is closed), and its new boot loader refuses unsigned images ("Booting restricted without authentication", then a reset), the RAM installer included. Network path: an AP on 22 or later stops before any way in is tried, with what to do; from a root shell on older firmware, a boot loader partition holding 22's boot loader stops an install or RAM boot before anything is written (an installed kernel would be refused too). Console path: the refusal is caught, the boot loader is stopped again after its reset, each slot's kernel build date is read (smeminfo, sf read, iminfo), and an older other slot is offered through Arista's own switch_pri_and_reset; then the version it runs is read over the network. An eMMC kernel (C-460) is not read, so not offered |
| 91 | a wizard-first model on newer Arista firmware gets radartool before `upgrade url` | 2026-12-07, a user's C-200 on Arista 13.0.0-67.10 (issue 1 on the port repository, log posted). The C-200's order is wizard first, for 11.0.0, which has no radartool. On 13.0.0 the wizard is the kind that echoes its source: the tool passed the source as `upgrade url <source>`, the AP answered "Upgrade has started" and handed no shell back, twice, and the run stopped with nothing written. radartool, the way in seen on 13.0.2 and 16.1, was never tried, because that stop is not a "try the next method" failure. Now the echo wizard hands over before anything starts: Continue? is declined, radartool is tried next on every model (the W-118 and O-105 included, whose order has only the wizard), and `upgrade url` comes last. A unit on 11.x or older is driven as before. The last stop now names the log and `--serial`. Also: the neighbour table is read with `arp -an` on macOS and Linux (no name lookups); that user's Mac found 10 SSH hosts and no Arista MAC prefix although the AP's MAC has one, and a slow `arp -a` is the suspected cause, not confirmed. Not run on a 13.0.0 unit here: the lab has none. `test-methods.py` (21 checks) |
| 92 | the C-250 | 2026-12-16, a lent unit: the C-260's board with two QCA8081 2.5G PHYs. Its own model entry (`arista_c-250` images, config@hk01, the C-260's flash map and RAM installer, arista-c260-install, which knows `arista,c-250`). It shares the C-260's U-Boot board id (0x8010000) and nothing in the environment tells them apart, so the console path asks which (or takes `--model c250`); the network path reads the model from the CLI. RAM-booted on it (build 272-g8ef4ded, TFTP), then installed from that RAM installer with arista-c260-install (build 274); the tool itself has not run on one yet |
| 93 | the O-435 | 2026-12-22, from a unit read and run in memory only: the C-460's eMMC slots, U-Boot branch and boot command on an IPQ5332, so its entry is the C-460's with its own names and board id (0x8060001). Its RAM installer starts by kexec with the C-460's helper files (Arista 19's kernel is the same 5.4.213, no module versions), found through a new model key, `kexec_files`; DMA also off the LED expander's I2C-QUP. Neither the install nor the kexec start has run on one yet, and the tool says so before its question, with a warning about Arista 22 in the kept slot |

Read on that unit before the install, because the kept slot depends on it:
Arista 13.x can rewrite the *other* slot by itself, from its management
server, but only when the boot environment says `ps=1`. That is set by the
boot loader when a slot's kernel fails its check or its retries run out, and by
Arista when its own running system fails an integrity check. The install sets
`pri` and never `ps`, so a fallback boot leaves OpenWrt alone.

The way home that needs no login (see the lesson above) was a three-boot
counter again, and it was needed: with the login refused, nothing over the
network gets into that copy of Arista.

## What is proven, and on what

- **C-230:** install and revert, both end to end, twice (2026-10-25).
- **C-260 (11.0.1-49.8):** all three paths on hardware, 2026-10-25:
  `--backup-only` (26 partitions, ART included, 63.6 MiB); a full install
  (`pri=1`, slot 0 written, three radios up -- ath10k_pci + 2x ath11k -- board
  data and Bluetooth PS keys copied from the Arista slot); and a full revert,
  slot 0 and `0:APPSBLENV` both reading back identical, back on Arista.
- **C-260 again, 2026-10-27:** installed with release 42 (whose C-260 installer
  takes `--no-backup`), resumed with `--installer-at` after an interrupted run.
- **C-460 (18.2.0-32), 2026-11-12 and 11-13:** the way in (`config`/`config`,
  then `radartool params ;sh; radio 0`), the eMMC+NOR layout verify, the backup
  of 29 partitions (84 MiB, each matching the AP's own md5), `--ramboot` by
  kexec, the install three times (about 3 minutes each), the fallback to
  Arista's slot 1 with OpenWrt's kernel broken on purpose, and the revert twice
  (from OpenWrt and from Arista's slot 1), slot 0 and the environment reading
  back identical to the backup.
- **2.0's own changes (2026-11-15):** finding and identifying APs ran against
  eight real units (read-only); the Windows one-line installer ran end to end
  as far as the first question.
- **C-360 (20.0.0-179, running from slot 1), 2026-11-15, with 2.0:** a full
  install with `--install --yes`, release 42: the way in by `radartool`, the
  layout check, the backup (28 partitions, 135 MiB, two kept as read), the
  network boot (22 MiB by TFTP in 8 s, `config@hk09` at 0xA0000000), the
  installer's own dry run (6.5 minutes on this model) and write, and OpenWrt
  answering 21 minutes after the start: four radios, boot command with the
  Arista fallback, `pri=1`. Also `--verify-only`. The menu and the yes/no were
  seen on the unit but not answered there (no terminal to type on).
- **W-118 (8.7.1-03.2), 2026-11-15:** `--verify-only`; a full install with
  release 157 twice (6 and 6.5 minutes: 13 partitions saved, the zImage
  initramfs by TFTP in 8 s, one `fw_setenv`, `sysupgrade -n`; three radios,
  Arista's second slot byte-identical to its backup afterwards); and the way
  back to Arista once (one boot-command write, Arista up 2.5 minutes later).
- **W-318 (18.0.0-176.12), 2026-11-15:** `--verify-only`; the install by the
  image's script on a running RAM installer (`--installer-at`); the way back to
  Arista (one boot-command write, Arista up from slot 1); and a full unattended
  `--install --yes` from Arista with release 42 (6.7 minutes: 26 partitions
  saved, 154 MiB; one fetch; dry run, write, read-back). Slot 1's kernel and
  system were byte-identical to their backup afterwards.
- **C-200 (11.0.0-36.19), 2026-11-15:** `--verify-only`; a full unattended
  `--install --yes` with release 157 twice (6.5 minutes: 24 partitions saved,
  66 MiB; one fetch; boot command, format, volumes read back; two radios), and
  the way back to Arista once (one boot-command write, Arista up from slot 1).
  Slot 1's kernel was byte-identical to its backup afterwards.
- **C-130 (13.0.2-28.402, running from slot 0), 2026-11-16:** `--ramboot` (the
  12 MiB initramfs FIT by TFTP on the first fetch, a bare `bootm` at
  0x44000000; a plain reboot returned it to Arista); a full unattended
  `--install --yes` from a local build (7 minutes: 21 partitions saved,
  three kept as read; one `fw_setenv`; `sysupgrade -n`; three radios). Every
  kept partition but the environment was byte-identical to its backup
  afterwards: slot 1, both kernels, the calibration, the boot loaders. The
  fallback was then run on purpose: Arista started from slot 1. Not yet on
  this model: the switch back with the tool, a second install, and an install
  from a published release.
- **O-105, 2026-11-23 (items 80, 81):** back to Arista with the tool from OpenWrt
  225 (one environment write), then an install of 226 from Arista 8.8.2 (seven
  environment writes in all, slot 0 the one flash write). Not yet: a fetch
  that fails on this model.
- **Not yet (item 79):** a fetch that really fails with the `owrt_home` fallback in
  place; a network boot from OpenWrt on any model but the C-130; a C-130 install
  from Arista with the `ethspeed` line in its netboot.
- **Not yet, with 2.0:** a restore on a C-230, C-260, C-360 or C-460; `--update` on a unit; an
  install on a C-230, C-260 or C-460 (their steps are 1.3's, called in the same
  order).
- **Not yet:** a unit whose
  factory password was changed (the question for it is untested on hardware);
  a full install on firmware 16.x end to end (its root shell is confirmed:
  `radartool params ;sh; radio 0` dropped a C-260 at 16.1.0-51.6 to BusyBox
  ash, 2026-11-04). (A unit
  whose password was changed was met on the W-318: nothing over the network
  gets in, six power cuts in 30 minutes did not reset it, and its reset
  button did.)

- **C-360 through its console (`--serial --backup-only`), 2026-12-02:** U-Boot stopped by the stop string, `machid` 8010008 read as the C-360, release 239's installer started over TFTP with nothing saved, its address read from its console, 28 partitions copied (the whole 32 MiB NOR and 1 GiB NAND) each matching the AP's own md5, then back on its own system. Nothing written.

- **C-360 installed through its console (`--serial --install`), 2026-12-02 evening:** the backup (28 partitions), the installer's own checks and its write of build 255 (one boot-loader write, `bootcmd` and `pri`, one NAND slot 0 write), then OpenWrt found again by its MAC. The boot command came out as it was before.

- **`--extract-firmware` on saved backups of all nine models' kinds (C-130, C-200, C-230, C-260, C-360 network and console, C-460, W-118, O-105, W-318), 2026-12-03:** kernels and read-only systems kept, every settings partition and writable volume left out, no MAC in any kept file; the C-130, C-360 and C-460 squashfs images list whole with `unsquashfs`.

- **WatchGuard AP420 installed by a forum user, 2026-12-03:** Arista 13.0.2-28.902, Platform Sub ID 2, flash and U-Boot environment the same as the C-130's (machid 1260); backup of 21 partitions, five environment writes and one NAND write, build 256 up in about 6 minutes; both QCA9994 radios and the QCA9882 started with the C-130's board data.

## Deliberate design points (do not "simplify" these away)

- **TFTP for the boot image only.** U-Boot speaks nothing else. Everything after
  that is SSH, where TCP gives ordering, retransmission and an end-to-end
  integrity check.
- **The AP never contacts GitHub.** It has no uplink by assumption. The PC
  fetches the release, the AP fetches from the PC.
- **Two independent reads per partition.** The AP's hash of the raw device and
  ours of the decompressed copy, compared. The exception is a partition the
  running firmware writes to (item 52): two reads of it cannot agree, so it is
  read once and marked `live` in the manifest.
- **Nothing is written before the backup verifies.** (Until 2.0 the menu came
  after the backup; it now comes first, so nobody waits at a prompt while
  Arista's shell expires. The order of the work on the AP is the same.)
- **The fallback is self-healing**, never a boot loop.
