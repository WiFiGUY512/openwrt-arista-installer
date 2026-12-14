"""Checks for the console path (--serial).  No AP, no cable, no network.

    python test-serial.py

A fake console plays an Arista boot loader and the RAM installer's shell; the
SSH side (the backup and the install) is mocked.  What is checked: the boot
loader is stopped only after a boot banner, the model is read from its
environment, the installer is started with setenv/tftpboot/bootm alone (never
saveenv), every partition is saved and checked, and a backup-only run writes
nothing to the AP.
"""
import contextlib
import gzip
import hashlib
import importlib.util
import io
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("af", os.path.join(HERE, "arista-field.py"))
af = importlib.util.module_from_spec(spec)
sys.modules["af"] = af
spec.loader.exec_module(af)

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append(bool(cond))
    print("%s  %s%s" % ("ok  " if cond else "FAIL", name, ("\n        " + str(detail)[-600:]) if detail and not cond else ""))


C360_ENV = ("baudrate=115200\nbootcmd=run ubootscript\nbootdelay=2\nethaddr=0:3:7f:0:0:2\n"
            "machid=8010008\npri=1\nubootscript=run ba1\n")
W318_ENV = ("bootcmd=env default default_env_version; run ubootscriptv2\nethaddr=e4:d1:24:0:0:3\n"
            "machid=8030002\nbootargs=console=ttyMSM0,115200n8 root=/dev/mmcblk0p2 rootwait\n")
C200_ENV = "bootcmd=run ubootscript\nethaddr=e4:d1:24:0:0:6\nmachid=8030002\n"
W118_ENV = "bootcmd=run ubootscript\nethaddr=88:b1:e1:0:0:4\nmachid=8010001\n"
O105_ENV = "bootcmd=run ubootscript\nethaddr=30:b6:2d:0:0:5\nmachid=8010001\n"


class FakeAP:
    """A serial port with an Arista boot loader and then OpenWrt's RAM installer
    behind it.  `boots` says how each power-on goes: 'stop' (the stop string
    is taken) or 'miss' (it boots its firmware before being stopped)."""

    PROMPT = "IPQ807x# "

    def __init__(self, env=C360_ENV, boots=("stop",), at_prompt=False, tftp_fail=0, garble=0):
        self.env = env
        self.boots = list(boots)
        self.state = "uboot" if at_prompt else "off"
        self.out = ""
        self.line = ""
        self.typed_uboot = []
        self.typed_linux = []
        self.keys = ""
        self.reads = 0
        self.tftp_fail = tftp_fail
        self.garble = garble          # shell lines that lose characters and leave an open quote
        self.sent_before_banner = ""

    # pyserial's side
    def read(self, n):
        self.reads += 1
        if self.state == "off" and self.reads > 3:
            self._power_on()
        chunk, self.out = self.out[:n], self.out[n:]
        return chunk.encode("latin-1")

    def flush(self):
        pass

    def close(self):
        pass

    def _power_on(self):
        how = self.boots.pop(0) if self.boots else "stop"
        self.state = "banner-" + how
        self.keys = ""
        self.out += "\r\nFormat: Log Type - Time(microsec) - Message\r\n\r\nU-Boot 2016.01 (Arista)\r\nDRAM:  1 GiB\r\n"

    def write(self, data):
        s = data.decode("latin-1")
        if self.state == "off":
            self.sent_before_banner += s
            return
        if self.state.startswith("banner-"):
            self.keys += s
            if self.state == "banner-miss" and len(self.keys) > 40:
                self.out += "## Booting kernel from FIT Image at 44000000 ...\r\nStarting kernel ...\r\n"
                self.state = "off"
                self.reads = 0
            elif self.state == "banner-stop" and af.STOP_KEY in self.keys:
                self.state = "uboot"
                self.out += "\r\n" + self.PROMPT
            return
        for ch in s:
            self._key(ch)

    def _key(self, ch):
        if ch == "\x03":
            self.line = ""
            if self.state == "linux-cont":
                self.state = "linux"
            self.out += "^C\r\n" + (self.PROMPT if self.state == "uboot" else "root@OpenWrt:/# ")
            return
        if ch != "\r":
            self.line += ch
            self.out += ch                        # echo
            return
        line, self.line = self.line, ""
        self.out += "\r\n"
        if self.state == "uboot":
            self._uboot(line)
        elif self.state == "linux-wait":
            self.state = "linux"
            self.out += "root@OpenWrt:/# "
        elif self.state == "linux-cont":
            self.typed_linux.append("(continued) " + line)
            self.out += "> "                       # an open quote: nothing runs
        elif self.state == "linux":
            if self.garble > 0 and line.startswith("echo"):
                self.garble -= 1                   # characters lost under kernel messages
                self.typed_linux.append("(garbled) " + line)
                self.state = "linux-cont"
                self.out += "> "
                return
            self._linux(line)

    def _uboot(self, line):
        self.typed_uboot.append(line)
        cmd = line.strip()
        if cmd == "printenv":
            self.out += self.env.replace("\n", "\r\n") + "\r\nEnvironment size: 1234/65532 bytes\r\n"
        elif cmd.startswith("tftpboot"):
            if self.tftp_fail > 0:
                self.tftp_fail -= 1
                self.out += "TFTP from server 192.168.1.20\r\nT T T \r\nRetry count exceeded; starting again\r\n"
            else:
                self.out += "Loading: ##########\r\n done\r\nBytes transferred = 23068672 (1600000 hex)\r\n"
        elif cmd.startswith("bootm"):
            self.out += ("## Loading kernel from FIT Image at a0000000 ...\r\nStarting kernel ...\r\n\r\n"
                         "[    0.000000] Booting Linux on physical CPU 0x0\r\n"
                         "Please press Enter to activate this console.\r\n")
            self.state = "linux-wait"
            return
        elif cmd and not cmd.startswith(("setenv", "ethspeed", "md")):
            self.out += "Unknown command '%s' - try 'help'\r\n" % cmd
        self.out += self.PROMPT

    def _linux(self, line):
        self.typed_linux.append(line)
        mm = re.match(r'echo "__A""(\d+)__"; (.*); echo "__B""\1__"$', line)
        if not mm:
            self.out += "root@OpenWrt:/# "
            return
        n, cmd = mm.group(1), mm.group(2)
        res = ""
        if cmd == "cat /tmp/sysinfo/board_name":
            res = "arista,c-360"
        elif cmd.startswith("ip -4 -o addr"):
            res = "5: br-lan    inet 192.168.1.53/24 brd 192.168.1.255 scope global br-lan"
        elif cmd == "ls /sys/class/net":
            res = "br-lan eth0 lo"
        self.out += "__A%s__\r\n%s%s__B%s__\r\nroot@OpenWrt:/# " % (n, res, "\r\n" if res else "", n)


def console(fake):
    return af.Console("FAKE", ser=fake)


@contextlib.contextmanager
def patched(**kw):
    saved = {k: getattr(af, k) for k in kw}
    for k, v in kw.items():
        setattr(af, k, v)
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(af, k, v)


class Died(Exception):
    pass


def raising_die(msg, hint=None):
    raise Died(str(msg) + ("\n" + hint if hint else ""))


quiet = dict(tell=lambda *a, **k: None, say=lambda *a, **k: None)
af.time.sleep = lambda s: None          # nothing in here needs real waiting
af.console_quiet = lambda con, secs=2.0, timeout=30: True     # the fake console is never noisy

# ------------------------------------------------------------- the boot loader --

fake = FakeAP()
with patched(**quiet):
    af.catch_uboot(console(fake), minutes=0.05)
check("stops the boot loader with Arista's stop string, after the banner", fake.state == "uboot")
check("  nothing but a bare Enter goes out before a boot banner is seen",
      set(fake.sent_before_banner) <= {"\r"}, repr(fake.sent_before_banner))

fake = FakeAP(boots=("miss", "stop"))
said = []
with patched(tell=lambda *a, **k: said.append(a[0] if a else ""), say=lambda *a, **k: None):
    af.catch_uboot(console(fake), minutes=0.05)
check("a missed window says so and waits for the next power-on",
      fake.state == "uboot" and any("before it could be stopped" in x for x in said), said)

fake = FakeAP(boots=())
fake.state = "off"
fake.reads = -10 ** 9                   # never powers on
with patched(die=raising_die, **quiet):
    try:
        af.catch_uboot(console(fake), minutes=0.0005)
        ok = False
    except Died as e:
        ok = "not stopped" in str(e) and "Nothing was written" in str(e)
check("no boot at all: stops in time and says nothing was written", ok)

fake = FakeAP(at_prompt=True)
c = console(fake)
with patched(**quiet):
    af.catch_uboot(c, minutes=0.05)
    env, text = af.uboot_env(c)
check("an AP already at the prompt is used as it is; printenv is read",
      env.get("machid") == "8010008" and "printenv" in fake.typed_uboot, env)

# --------------------------------------------------------------- which model --

def model_of(env_text, want=None):
    env = dict(l.split("=", 1) for l in env_text.strip().splitlines())
    return af.serial_model(env, want)


check("board id 8010008 is the C-360", model_of(C360_ENV) == "c360")
check("8030002 with an eMMC boot is the W-318", model_of(W318_ENV) == "w318")
check("8030002 without one is the C-200", model_of(C200_ENV) == "c200")
check("8010001 with the 88:b1:e1 block is the W-118", model_of(W118_ENV) == "w118")
check("8010001 with the 30:b6:2d block is the O-105", model_of(O105_ENV) == "o105")
with patched(die=raising_die):
    try:
        model_of(C360_ENV, "w318")
        ok = False
    except Died as e:
        ok = "not a W-318" in str(e)
check("--model that disagrees with the boot loader is refused", ok)
with patched(die=raising_die):
    try:
        model_of("machid=deadbeef\n")
        ok = False
    except Died as e:
        ok = "--model" in str(e)
check("an unknown board id without --model asks for it (unattended)", ok)
check("an unknown board id with --model takes it", model_of("machid=deadbeef\n", "c360") == "c360")

# --------------------------------------------------------- start the installer --

tmp = tempfile.mkdtemp(prefix="af-serial-")
itb = os.path.join(tmp, "openwrt-arista_c-360-initramfs-uImage.itb")
with open(itb, "wb") as f:
    f.write(b"\0" * 64 + b"config@hk09\0" + b"\0" * 64)


class NoTftp:
    def __init__(self, files, port=69):
        self.files = files


fake = FakeAP(at_prompt=True, tftp_fail=2)
c = console(fake)
run = af.Run()
with patched(Tftp=NoTftp, **quiet):
    booted = af.serial_ramboot(c, run, "c360", itb, "192.168.1.20", "192.168.1.230")
typed = fake.typed_uboot
check("the installer is fetched and started: setenv, tftpboot (retried), bootm",
      any(t.startswith("setenv serverip 192.168.1.20") for t in typed)
      and sum(t.startswith("tftpboot 0xA0000000 c360.itb") for t in typed) == 3
      and typed[-1] == "bootm 0xA0000000#config@hk09", typed)
check("  nothing is saved: no saveenv, no fw_setenv, no write to flash",
      not any(re.search(r"saveenv|env save|nand write|mmc write|erase|sf write", t) for t in typed), typed)
check("  and the run counts no environment or flash writes", not run.env_writes and not run.flash_writes)

with patched(**quiet):
    ip, board = af.serial_find_installer(c, "192.168.1.230", mk=booted)
check("the installer's console gives its address and board", ip == "192.168.1.53" and board == "arista,c-360",
      (ip, board))
check("  kernel messages are silenced before anything is read", fake.typed_linux
      and "dmesg -n 1" in fake.typed_linux[0], fake.typed_linux[:1])

# The failure of 2026-12-02 (C360AP, build 255): the first command typed under a
# burst of kernel messages lost characters, left an open quote, and every later
# command went into the shell's continuation prompt and never ran.
fake = FakeAP(at_prompt=True, garble=1)
c = console(fake)
run = af.Run()
with patched(Tftp=NoTftp, **quiet):
    booted = af.serial_ramboot(c, run, "c360", itb, "192.168.1.20", "192.168.1.230")
    ip, board = af.serial_find_installer(c, "192.168.1.230", mk=booted)
check("a garbled first line (open quote, continuation prompt) is cleared with Ctrl-C and typed again",
      ip == "192.168.1.53" and board == "arista,c-360"
      and any(t.startswith("(garbled)") for t in fake.typed_linux), (ip, board, fake.typed_linux[:4]))

# -------------------------------------------------------------- the backup --

PARTS = {"mtd0": b"\x11" * 4096, "mtd1": b"\x22" * 8192, "mtd2": bytes(range(256)) * 64}
MTD = ('dev:    size   erasesize  name\nmtd0: 00001000 00010000 "0:SBL1"\n'
       'mtd1: 00002000 00010000 "0:HLOS"\nmtd2: 00004000 00020000 "rootfs"\n'
       'mtd3: 00003e00 0001f000 "ubi_rootfs"\n')
commands = []


def fake_exec(target, cmd, timeout=120):
    commands.append(cmd)
    if cmd == "cat /proc/mtd":
        return MTD, 0
    mm = re.match(r"md5sum /dev/(\w+)", cmd)
    if mm:
        return hashlib.md5(PARTS[mm.group(1)]).hexdigest() + "\n", 0
    return "", 0


def fake_stream(target, cmd, path, timeout=3600):
    commands.append(cmd)
    dev = re.search(r"/dev/(\w+)", cmd).group(1)
    with open(path, "wb") as f:
        f.write(gzip.compress(PARTS[dev]))
    return os.path.getsize(path), "", 0


out = os.path.join(tmp, "backup")
card = {"model": "c360", "mac": "30:86:2d:00:00:01", "host": "192.168.1.53"}
with patched(exec_t=fake_exec, stream=fake_stream, **quiet):
    man = af.serial_backup(object(), card, out, C360_ENV)
names = [p["name"] for p in man["partitions"]]
check("the backup saves every partition, not the UBI volume views",
      names == ["0:SBL1", "0:HLOS", "rootfs"], names)
check("  each one checked against the AP's own md5", all(
    p["md5"] == hashlib.md5(PARTS[p["dev"]]).hexdigest() for p in man["partitions"]))
check("  with a manifest, SHA256SUMS, the boot loader's environment and /proc/mtd",
      all(os.path.exists(os.path.join(out, n)) for n in
          ("manifest.json", "SHA256SUMS", "u-boot-env.txt", "proc-mtd.txt"))
      and json.load(open(os.path.join(out, "manifest.json")))["via"] == "serial")
check("  and it only reads: no write command was run", not any(
    re.search(r"\b(dd|mtd write|flash_erase|nandwrite|ubiformat|fw_setenv|sysupgrade)\b", x) for x in commands),
    commands)

bad = dict(PARTS)


def flaky_stream(target, cmd, path, timeout=3600):
    dev = re.search(r"/dev/(\w+)", cmd).group(1)
    with open(path, "wb") as f:
        f.write(gzip.compress(PARTS[dev][:-1] + b"X" if dev == "mtd1" else PARTS[dev]))
    return 0, "", 0


with patched(exec_t=fake_exec, stream=flaky_stream, die=raising_die, **quiet):
    try:
        af.serial_backup(object(), card, os.path.join(tmp, "bad"), C360_ENV)
        ok = False
    except Died as e:
        ok = "does not match" in str(e) and "Nothing was written" in str(e)
check("a copy that does not match the AP's read stops the run, nothing written", ok)

# ------------------------------------------------------------ the whole run --


class Args:
    def __init__(self, **kw):
        self.serial, self.model, self.pc_ip, self.ap_ip = "FAKE", None, "192.168.1.20", None
        self.backup_only = self.install = self.yes = self.no_wait = self.offline = False
        self.tag, self.channel, self.backup_dir, self.files = None, None, None, tmp
        self.__dict__.update(kw)


def whole_run(fake, args, interactive=False, answers=()):
    calls = []
    ans = list(answers)
    out_buf = io.StringIO()
    p = dict(
        Console=lambda port, baud=115200, ser=None: af.Console.__new__(af.Console),
        ensure_pyserial=lambda i: None,
        release_files=lambda a, model: (itb, "f.ubi", "sums", "v2026.10.17.1-239-g4663d56"),
        resolve_release=lambda a, model: {"tag": "v2026.10.17.1-239-g4663d56", "testing": False,
                                          "published": "2026-11-27", "newer": None},
        choose_build=lambda model, rel: None,
        check_ports=lambda t, s: calls.append("check_ports"),
        Tftp=NoTftp,
        check_installer=lambda ip, timeout=8, mac=None: (object(), "arista,c-360", "tmpfs", "30:86:2d:00:00:01"),
        exec_t=fake_exec, stream=fake_stream,
        do_install=lambda run, card, ip, ubi, sums: calls.append(("do_install", ip)),
        finish_install=lambda a, run, card, prefix, bdir, work: calls.append(("finish", bdir)),
        ask=lambda prompt, hint: ans.pop(0),
        BACKUPS=os.path.join(tmp, "backups"),
    )
    con = af.Console("FAKE", ser=fake)
    p["Console"] = lambda port, baud=115200, ser=None: con
    died = None
    with patched(**p), contextlib.redirect_stdout(out_buf):
        try:
            af.serial_main(args, af.Run(), interactive)
        except SystemExit as e:
            died = e.code
    return calls, out_buf.getvalue(), died


fake = FakeAP()
calls, text, died = whole_run(fake, Args(backup_only=True, yes=True))
check("--serial --backup-only --yes: stops U-Boot, starts the installer, saves, restarts; no install",
      not died and not any(isinstance(c, tuple) and c[0] == "do_install" for c in calls)
      and "Nothing on the AP was written" in text, text[-500:])
check("  the boot loader was never told to save", not any("saveenv" in t for t in fake.typed_uboot))
check("  the backup is filed under the model and the installer's MAC",
      os.path.isdir(os.path.join(tmp, "backups", "c360-30862d000001")), os.listdir(os.path.join(tmp, "backups")))

af.SERIAL_INSTALL = False
fake = FakeAP()
calls, text, died = whole_run(fake, Args(install=True, yes=True))
af.SERIAL_INSTALL = True
check("with the switch off: --serial --install is refused; the AP is reset",
      died and not any(isinstance(c, tuple) for c in calls) and "check_ports" not in calls
      and fake.typed_uboot[-1:] == ["reset"] and "not available yet" in text, (calls, text[-300:]))

fake = FakeAP()
calls, text, died = whole_run(fake, Args(install=True, yes=True))
inst = [c for c in calls if isinstance(c, tuple)]
check("--serial --install --yes: the backup first, then the install, then the wait",
      not died and [c[0] for c in inst] == ["do_install", "finish"] and inst[0][1] == "192.168.1.53"
      and inst[1][1] and os.path.exists(os.path.join(inst[1][1], "manifest.json")), (calls, text[-400:]))

fake = FakeAP()
calls, text, died = whole_run(fake, Args(), interactive=True, answers=["3"])
check("the menu's 'nothing': the boot loader is told to reset, nothing else",
      not died and fake.typed_uboot[-1:] == ["reset"] and "Nothing was changed" in text
      and "check_ports" not in calls, (fake.typed_uboot, text[-300:]))

fake = FakeAP()
calls, text, died = whole_run(fake, Args(), interactive=True, answers=["2", "n"])
check("answering no at 'Go ahead?': nothing fetched, the AP is reset to its firmware",
      not died and "check_ports" not in calls and fake.typed_uboot[-1:] == ["reset"], (calls, fake.typed_uboot))

fake = FakeAP()
calls, text, died = whole_run(fake, Args(), interactive=True, answers=["3"])
check("the menu offers install, save and nothing", "Install OpenWrt" in text
      and "Only save this AP's own firmware" in text, text[-400:])
af.SERIAL_INSTALL = False
fake = FakeAP()
calls, text, died = whole_run(fake, Args(), interactive=True, answers=["2"])
af.SERIAL_INSTALL = True
check("  and with the switch off, no install in it", "Install OpenWrt" not in text
      and "Only save this AP's own firmware" in text, text[-400:])

# ------------------------------------------------ Arista 22's boot loader (B242) --
# Read on a secure-boot AP that went 19.0.0 -> 22.3.1F (2026-12-05): with it on,
# bootm of anything unsigned prints the refusal and resets.  The firmware it ran
# before is still in the other slot; Arista's switch_pri_and_reset starts it.

check("arista_major reads 22.3.1F-20, [11.0.0-36.19] and 13.0.2-28.902",
      af.arista_major("22.3.1F-20") == 22 and af.arista_major("[11.0.0-36.19]") == 11
      and af.arista_major("13.0.2-28.902") == 13 and af.arista_major(None) is None
      and af.arista_major("?") is None)
check("md.b output is read as bytes, not its text column",
      af._md_bytes("44000000: 17 00 00 00 03 00 00 00 de ad be ef 00 00 00 00    ................\n"
                   "44000010: d0 0d fe ed 00 3e aa d8 00 00 00 38 00 3e a7 1c    de ad be ef  \n")
      == bytes.fromhex("1700000003000000deadbeef00000000d00dfeed003eaad8000000380" "03ea71c"))
check("iminfo's 'Created:' is read as a time",
      str(af._fit_created("   FIT description: ARM64 OpenWrt FIT\n   Created:         2025-11-17   5:13:30 UTC\n"))
      == "2025-11-17 05:13:30" and af._fit_created("no FIT here") is None)
SMEM = ("No.: Name             Attributes            Start             Size\r\n"
        "  0: 0:SBL1           0x0000ffff              0x0          0xc0000\r\n\r\n"
        " 18: 0:HLOS           0x0000ffff         0x7a0000         0x800000\r\n\r\n"
        " 19: 0:HLOS_1         0x0000ffff         0xfa0000         0x800000\r\n")
check("smeminfo is read into names, starts and sizes",
      af._uboot_parts(SMEM) == {"0:sbl1": (0, 0xc0000), "0:hlos": (0x7a0000, 0x800000),
                                "0:hlos_1": (0xfa0000, 0x800000)})

C360_22_ENV = ("bootcmd=run ubootscript\nethaddr=0:3:7f:0:0:2\nmachid=8010008\npri=1\n"
               "switch_pri_and_reset=if test ${pri} = 0; then setenv pri 1; else setenv pri 0; fi; "
               "setenv ps 1; saveenv; reset\nubootscript=run bootkernel\n")


class Fake22(FakeAP):
    """Arista 22's boot loader: refuses bootm, resets; its slots built on two dates."""

    def __init__(self, dates=("2024-03-01   1:02:03", "2025-11-17   5:13:30"), smem=SMEM, **kw):
        FakeAP.__init__(self, env=C360_22_ENV, boots=("stop", "stop", "stop"), **kw)
        self.dates, self.smem, self.at = dates, smem, None
        self.switched = False

    def _uboot(self, line):
        cmd = line.strip()
        if cmd.startswith("bootm"):
            self.typed_uboot.append(line)
            self.out += "Booting restricted without authentication!!\r\nresetting ...\r\n"
            self.state = "off"
            self.reads = 0
            return
        if cmd == "smeminfo":
            self.typed_uboot.append(line)
            self.out += self.smem + self.PROMPT
            return
        if cmd.startswith("sf read"):
            self.typed_uboot.append(line)
            self.at = int(cmd.split()[3], 16)
            self.out += "SF: 8388608 bytes @ 0x%x Read: OK\r\n" % self.at + self.PROMPT
            return
        if cmd.startswith("sf probe"):
            self.typed_uboot.append(line)
            self.out += "SF: Detected MX25U25635F\r\n" + self.PROMPT
            return
        if cmd.startswith("md.b"):
            self.typed_uboot.append(line)
            self.out += ("44000000: 17 00 00 00 03 00 00 00 00 00 00 00 28 00 00 44    ............(..D\r\n"
                         "44000010: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00    ................\r\n"
                         "44000020: 00 00 00 00 00 00 00 00 d0 0d fe ed 00 3e aa d8    .............>..\r\n"
                         "44000030: 00 00 00 38 00 3e a7 1c 00 00 00 28 00 00 00 11    ...8.>.....(....\r\n"
                         + self.PROMPT)
            return
        if cmd.startswith("iminfo"):
            self.typed_uboot.append(line)
            slot = 0 if self.at == 0x7a0000 else 1
            self.out += ("## Checking Image at 44000028 ...\r\n   FIT image found\r\n"
                         "   FIT description: ARM64 OpenWrt FIT (Flattened Image Tree)\r\n"
                         "   Created:         %s UTC\r\n" % self.dates[slot] + self.PROMPT)
            return
        if cmd == "run switch_pri_and_reset":
            self.typed_uboot.append(line)
            self.switched = True
            self.out += ("Saving Environment to SPI Flash...\r\nPartition switched to 0\r\nRebooting..\r\n"
                         "resetting ...\r\n\r\nU-Boot 2016.01 (Arista)\r\nStarting kernel ...\r\n")
            self.state = "gone"
            return
        if cmd == "reset":
            self.typed_uboot.append(line)
            self.state = "gone"
            return
        FakeAP._uboot(self, line)


def run22(fake, answers, found=("192.168.1.61", "Device MAC     : 00:03:7F:00:00:02\n"
                                                 "Device Version : 19.0.0\nDevice Build   : 19.0.0-132\n")):
    calls, said = [], []
    with patched(find_stock=lambda prefix, timeout, mac=None: (calls.append(("find_stock", mac)) or found)):
        c2, text, died = whole_run(fake, Args(backup_only=True), interactive=True, answers=list(answers))
    return calls + c2, text, died


fake = Fake22()
calls, text, died = run22(fake, ["y", "y"])
typed = fake.typed_uboot
check("22's boot loader refuses the installer: said in plain words, the AP is stopped again, no saveenv by us",
      not died and af.ARISTA_GATE in text and "cannot start" in text
      and not any(t.strip() == "saveenv" or t.startswith("setenv pri") for t in typed), (text[-900:], typed))
check("  each slot's kernel build is read (smeminfo, sf read, iminfo), and both dates are shown",
      any(t == "smeminfo" for t in typed) and sum(t.startswith("iminfo") for t in typed) == 2
      and "built 2025-11-17" in text and "built 2024-03-01" in text, text[-900:])
check("  the older slot is offered, and on yes it is started with Arista's own switch (one env write)",
      fake.switched and typed.count("run switch_pri_and_reset") == 1
      and "Environment writes this run: 1" not in text            # say() is the log, not the screen
      and ("find_stock", "00:03:7f:00:00:02") in calls, (calls, typed[-6:]))
check("  then its version is read over the network and the way forward is said",
      "runs Arista 19.0.0-132 from slot 0" in text and "Arista downgrade" in text, text[-700:])
check("  nothing was saved or installed (the installer never ran)",
      not any(isinstance(c, tuple) and c[0] in ("do_install", "finish") for c in calls)
      and not os.path.isdir(os.path.join(tmp, "backups", "c360-00037f000002")))

fake = Fake22()
calls, text, died = run22(fake, ["y", "n"])
check("answering no: no switch, the AP is reset to the firmware it runs",
      not fake.switched and fake.typed_uboot[-1:] == ["reset"] and "starting its own firmware" in text,
      fake.typed_uboot[-4:])

fake = Fake22(dates=("2026-11-17   5:13:30", "2025-11-17   5:13:30"))
calls, text, died = run22(fake, ["y"])
check("the other slot is not older: not offered, the AP is reset",
      not fake.switched and "not older" in text and fake.typed_uboot[-1:] == ["reset"], text[-500:])

fake = Fake22(smem=" 0: 0:SBL1   0x0000ffff   0x0   0xc0000\r\n")
calls, text, died = run22(fake, ["y"])
check("kernels not in the NOR listing (an eMMC kernel): no dates, so no offer; reset",
      not fake.switched and "could not be read" in text and fake.typed_uboot[-1:] == ["reset"]
      and not any(t.startswith("sf read") for t in fake.typed_uboot), text[-500:])

# ---------------------------------------------- the network path on Arista 22 --


class FakePty:
    def __init__(self, info):
        self.text, self.sent, self.info = "[config]$ ", [], info

    def wait(self, pat, timeout, mark=0, fail=None):
        return re.search(pat, self.text[mark:])

    def mark(self):
        return len(self.text)

    def since(self, mk):
        return self.text[mk:]

    def send(self, s):
        self.sent.append(s)
        self.text += s + "\r\n" + (self.info if s == "show device info" else "Invalid command\r\n") + "[config]$ "


class FakeClient:
    def invoke_shell(self, **kw):
        return None

    def close(self):
        pass


def ssh_open(host, user, password, **kw):
    if user == "root":
        raise Exception("Authentication failed")
    return FakeClient()


INFO22 = ("Device Model   : C-360\r\nDevice MAC     : 30:86:2D:00:00:01\r\nPlatform Sub ID: 1\r\n"
          "Device Version : 22.3.1F\r\nDevice Build   : 22.3.1F-20\r\n")
pty = FakePty(INFO22)
with patched(ssh_open=ssh_open, Pty=lambda chan: pty, die=raising_die, **quiet):
    try:
        af._connect_once("192.0.2.9")
        ok, msg = False, ""
    except Died as e:
        ok, msg = True, str(e)
check("network path on Arista 22: stops before any way in is tried, says why and what to do",
      ok and "Arista 22" in msg and "--serial" in msg and "downgrade" in msg and "Nothing was written" in msg
      and not any("radartool" in s or s == "upgrade" for s in pty.sent), (msg, pty.sent))


class GatePty:
    def __init__(self, hits):
        self.hits, self.cmds = hits, []

    def run(self, cmd, timeout=60):
        self.cmds.append(cmd)
        dev = cmd.split("/dev/")[1].split()[0]
        return ("3" if dev in self.hits else "0"), 0


rows = af.mtd_table('dev:    size   erasesize  name\nmtd12: 00100000 00010000 "0:APPSBL"\n'
                    'mtd13: 00100000 00010000 "0:APPSBL_1"\nmtd14: 00010000 00010000 "0:APPSBLENV"\n'
                    'mtd20: 00800000 00010000 "0:HLOS"\n')
gp = GatePty({"mtd12"})
check("from a root shell: an APPSBL holding 22's boot loader is found; the env and kernels are not read",
      af.boot_loader_gated(gp, rows) == ["0:APPSBL"] and len(gp.cmds) == 2
      and all("grep -c" in c for c in gp.cmds), gp.cmds)
check("  and the words for it say nothing was written and what puts the old one back",
      "Nothing was written" in af.gated_words({"version": "19.0.0-132"}, ["0:APPSBL"])
      and "downgrade" in af.gated_words({}, ["0:APPSBL"]))

# ------------------------------------------------- the C-330 and U-Boot backup --
# The C-330 is a normal installable eMMC model (its own arista-c330-install
# script, like the W-318).  The U-Boot boot-loader backup it first exercised
# (no_image + uboot_backup: --serial reads the flash straight from U-Boot, sf
# read for the NOR, mmc read for the eMMC, each chunk crc32-checked on the AP)
# stays as a general capability for any recognised board with no build yet.

C330_ENV = ("baudrate=115200\nbootcmd=run ubootscript\nethaddr=e4:d1:24:a:b:c\n"
            "machid=8030004\npri=1\nubootscript=run ba1\n")
C330_SMEM = ("No.: Name             Attributes            Start             Size\r\n"
             "  0: 0:SBL1           0x0000ffff              0x0           0x1000\r\n"
             "  1: 0:APPSBL         0x0000ffff           0x1000           0x1000\r\n"
             "  2: 0:HLOS           0x0000ffff           0x2000           0x2000\r\n"
             "  3: 0:HLOS_1         0x0000ffff           0x4000           0x2000\r\n")
C330_MMC = ('Partition Map for MMC device 0  --   Partition Type: EFI\r\n\r\n'
            'Part\tStart LBA\tEnd LBA\t\tName\r\n'
            '  1\t0x00000022\t0x00000025\t"rootfs"\r\n'
            '  2\t0x00000026\t0x00000029\t"rootfs_1"\r\n'
            '  3\t0x0000002a\t0x0000002d\t"rootfs_data"\r\n'
            '  4\t0x0000002e\t0x00000031\t"rootfs_data_1"\r\n'
            '  5\t0x00000032\t0x00000033\t"panicdump"\r\n'
            '  6\t0x00000034\t0x0000003f\t"ramdump"\r\n')          # not kept


class FakeC330(FakeAP):
    """The C-330 at its prompt: a small NOR and eMMC the boot loader reads into
    RAM, crc32's, and 'tftpput's.  Deterministic bytes, so a chunk's crc is
    stable; the fake TFTP sink hands back whatever was last read."""

    PROMPT = "IPQ6018# "

    def __init__(self, **kw):
        FakeAP.__init__(self, env=C330_ENV, at_prompt=True, **kw)
        self.nor = bytes((i * 7 + 3) & 0xFF for i in range(0x6000))
        self.emmc = bytes((i * 5 + 1) & 0xFF for i in range(0x40 * 512))
        self.last = b""

    def _uboot(self, line):
        self.typed_uboot.append(line)
        cmd = line.strip()
        if cmd == "printenv":
            self.out += self.env.replace("\n", "\r\n") + "\r\nEnvironment size: 1/2 bytes\r\n"
        elif cmd == "smeminfo":
            self.out += C330_SMEM
        elif cmd == "mmc part":
            self.out += C330_MMC
        elif cmd in ("mmc info", "version", "sf probe"):
            self.out += cmd + " ok\r\n"
        elif cmd.startswith("sf read"):
            _, _, _addr, off, n = cmd.split()
            off, n = int(off, 16), int(n, 16)
            self.last = self.nor[off:off + n]
            self.out += "device 0 offset 0x%x, size 0x%x\r\nSF: OK\r\n" % (off, n)
        elif cmd.startswith("mmc read"):
            _, _, _addr, lba, cnt = cmd.split()
            lba, cnt = int(lba, 16), int(cnt, 16)
            self.last = self.emmc[lba * 512:(lba + cnt) * 512]
            self.out += "MMC read: dev # 0, block # %d, count %d ... OK\r\n" % (lba, cnt)
        elif cmd.startswith("crc32"):
            self.out += "==> %08x\r\n" % (af.zlib.crc32(self.last) & 0xFFFFFFFF)
        elif cmd.startswith("tftpput"):
            self.out += "TFTP to server\r\nBytes transferred = %d\r\n" % len(self.last)
        elif cmd == "reset":
            self.state = "gone"
        self.out += self.PROMPT


class FakeSink:
    """Stands in for TftpSink: returns the bytes the fake AP last read."""

    def __init__(self, fake, port=69):
        self.fake = fake

    def take(self, name, timeout=30):
        return self.fake.last

    def close(self):
        pass


check("board id 8030004 is the C-330", model_of(C330_ENV) == "c330")

# The U-Boot boot-loader backup (serial_uboot_backup) stays as a general
# capability for any recognised board with no build of its own yet.  The C-330
# now installs normally, so serial_main no longer routes it here; exercise the
# capability directly against a C-330's flash layout.
fake = FakeC330()
bdir = os.path.join(tmp, "uboot-backup")
with patched(TftpSink=lambda port=69, _f=fake: FakeSink(_f), **quiet):
    con = af.Console("FAKE", ser=fake)
    af.serial_uboot_run(con, af.Run(), "c330", {"ethaddr": "e4:d1:24:a:b:c"},
                        C330_ENV, "e4:d1:24:0a:0b:0c", "192.168.1.20", "192.168.1.230",
                        Args(backup_only=True, yes=True, backup_dir=bdir), interactive=False)
typed = fake.typed_uboot
man = json.load(open(os.path.join(bdir, "manifest.json"))) if os.path.isfile(os.path.join(bdir, "manifest.json")) else {}
names = {p["name"] for p in man.get("partitions", [])}
check("serial_uboot_backup: saved from the boot loader, nothing written",
      man.get("via") == "serial-uboot"
      and not any(re.search(r"saveenv|sf write|mmc write|erase", t) for t in typed), typed[-5:])
check("  the NOR is read whole and cut into its partitions",
      any(t == "sf read 0x44000000 0x0 0x6000" for t in typed)
      and os.path.getsize(os.path.join(bdir, "nor-full.bin")) == 0x6000
      and {"0:SBL1", "0:HLOS", "0:HLOS_1"} <= names, (names, [t for t in typed if "sf read" in t]))
check("  the eMMC GPT and the firmware partitions are read (slot 1 and panicdump kept, ramdump not)",
      {"rootfs", "rootfs_1", "rootfs_data", "rootfs_data_1", "panicdump"} <= names
      and "ramdump" not in names
      and any(t.startswith("mmc read 0x44000000 0x22 ") for t in typed), names)
check("  every saved partition's sha256 matches the file on disk, and SHA256SUMS lists them",
      all(hashlib.sha256(open(os.path.join(bdir, p["file"]), "rb").read()).hexdigest() == p["sha256"]
          for p in man["partitions"])
      and open(os.path.join(bdir, "SHA256SUMS")).read().count("\n") == len(man["partitions"]) + 1, bdir)
check("  the AP is reset at the end", typed and typed[-1] == "reset", typed[-3:])

print()
print("%d checks, %d failed" % (len(RESULTS), RESULTS.count(False)))
sys.exit(1 if False in RESULTS else 0)
