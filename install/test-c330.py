"""Checks for the C-330's path.  No AP and no network.

    python test-c330.py

The C-330 is the W-318's twin -- the same IPQ6010, eMMC and 32 MiB NOR -- with
two QCN9074 6 GHz cards in place of one, and a 2023 boot loader that is not
gated.  It installs the same way: the image's own arista-c330-install script,
run from the RAM system, writes the kernel to NOR 0:HLOS and the root to the
eMMC, keeping Arista in slot 1 as the fallback.  (Its firmware backup straight
from the boot loader over the serial console is checked in test-serial.py.)
"""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("af", os.path.join(HERE, "arista-field.py"))
af = importlib.util.module_from_spec(spec)
sys.modules["af"] = af
spec.loader.exec_module(af)

FAILED = []


def check(name, ok, detail=""):
    print("%s  %s%s" % ("ok  " if ok else "FAIL", name, ("   (%s)" % (detail,)) if detail and not ok else ""))
    if not ok:
        FAILED.append(name)


M = af.MODELS["c330"]

# --- the model entry ---------------------------------------------------------
check("board id 0x8030004 is the C-330", "c330" in af.MACHIDS.get(0x8030004, ()))
check("it is an eMMC model installed by the image's own script",
      af.is_emmc("c330") and af.field_install("c330") and M["install_by"] == "script"
      and M["installer"] == "arista-c330-install" and M.get("image") == "sysupgrade"
      and not M.get("no_image"))
check("its kernel is in NOR, its systems on the eMMC, the kernels apart",
      M["slot0_parts"] == ("rootfs", "rootfs_data") and M["slot1_parts"] == ("rootfs_1", "rootfs_data_1")
      and M["need_nor"][0] == "0:HLOS_1" and M["storage"] == "emmc")
check("its stock boot command is Arista's bare 'run ubootscript'", M["stock_bootcmd"] == "run ubootscript")

# --- the configuration name (a hyphen, read whole) --------------------------
d = tempfile.mkdtemp()
one = os.path.join(d, "one.itb")
open(one, "wb").write(b"\xd0\x0d\xfe\xed" + b"\0" * 64 + b"config@cp01-c5\0" + b"\0" * 32 + b"config@cp01-c5\0")
check("the configuration name config@cp01-c5 is read whole",
      af.fit_config_for(one, "config@cp01-c5") == ("config@cp01-c5", ["config@cp01-c5"]),
      af.fit_config_for(one, "config@cp01-c5"))

# --- the one-time network boot ----------------------------------------------
env = dict(af.netboot_env("192.168.1.20", "192.168.1.230", "c330.itb", M["fit_cfg"],
                          M.get("load_addr", "0x60000000"), M["stock_bootcmd"],
                          M.get("fdt_high", "0x4A3E0000"), M.get("net_settle", 5),
                          M.get("net_tries", 2), M.get("retry_sleep", 3), M.get("netretry", "no"),
                          M.get("net_helper", False)))
check("the image is started with its full configuration name",
      env["owrt_try"] == "tftpboot 0x60000000 c330.itb && bootm 0x60000000#config@cp01-c5; sleep 3",
      env["owrt_try"])
check("four short attempts, fdt_high left alone, and a reset at the end",
      env["owrt_nb"].count("run owrt_try;") == 4 and "fdt_high" not in env["owrt_nb"]
      and env["owrt_nb"].rstrip().endswith("reset"), env["owrt_nb"])
check("the way back to Arista is its own boot command, put back unexpanded",
      env["owrt_clear"] == 'setenv bootcmd "run ubootscript"; saveenv', env["owrt_clear"])
check("no line pasted into Arista's shell is long", max(len(v) for v in env.values()) < 260,
      max(len(v) for v in env.values()))

# --- its flash --------------------------------------------------------------
GPT = """mmcblk0p1 rootfs 34 262144
mmcblk0p2 rootfs_1 262178 262144
mmcblk0p3 rootfs_data 524322 524288
mmcblk0p4 rootfs_data_1 1048610 524288
mmcblk0p5 panicdump 1572898 10240
mmcblk0p6 ramdump 1583138 6148096
"""
rows = af.emmc_table(GPT)
check("its eMMC layout is the one the model entry expects", af.emmc_problems(rows, M) == [],
      af.emmc_problems(rows, M))
moved = af.emmc_table(GPT.replace("rootfs 34 ", "rootfs 2048 "))
check("a system partition that starts elsewhere is refused",
      any("starts at LBA" in p for p in af.emmc_problems(moved, M)), af.emmc_problems(moved, M))


# --- the install: the image's own script, dry first -------------------------

class Run:
    installer = object()
    yes = yes_install = True

    def __init__(self):
        self.env_writes, self.flash_writes = [], []


def install(dry_ok=True, real_ok=True):
    """Drive do_install_script against a stand-in arista-c330-install."""
    ran = []
    bootcmd = ["bootcmd=stock"]

    def ssh_exec(con, cmd, timeout=0):
        ran.append(cmd)
        if cmd.startswith("command -v"):
            return "ok\n", 0
        if cmd.startswith("sha256sum"):
            return af.sha256_file(img) + "\n", 0
        if "--dry-run" in cmd:
            return ("c330-install: checks\nC330-INSTALL-RESULT: OK (dry run, nothing written)\n" if dry_ok
                    else "C330-INSTALL-RESULT: FAILED: slot 1 holds no Arista system\n"), 0
        if "--yes" in cmd:
            if real_ok:
                bootcmd[0] = "bootcmd=run owrt_boot; run arista_boot"
                return "C330-INSTALL-RESULT: OK: OpenWrt is in slot 0; reboot to start it\n", 0
            return "C330-INSTALL-RESULT: FAILED: rootfs did not read back\n", 1
        if cmd.startswith("fw_printenv bootcmd"):
            return bootcmd[0] + "\n", 0
        return "", 0

    img = os.path.join(d, "sysupgrade.bin")
    open(img, "wb").write(b"image")
    saved = (af.ssh_exec, af.ssh_must, af._send_file, af.die)
    af.ssh_exec = ssh_exec
    af.ssh_must = lambda con, cmd, timeout=0: ""
    af._send_file = lambda con, local, remote, what: None

    class Died(Exception):
        pass

    def die(msg, hint=None):
        raise Died(msg)
    af.die = die
    run = Run()
    died = None
    try:
        af.do_install_script(run, {"model": "c330"}, "192.0.2.9", img, None)
    except Died as e:
        died = str(e)
    finally:
        af.ssh_exec, af.ssh_must, af._send_file, af.die = saved
    return ran, run, died


ran, run, died = install()
order = [("dry" if "--dry-run" in c else "real" if "--yes" in c else "reboot" if "reboot" in c else "")
         for c in ran]
order = [o for o in order if o]
check("the installer is run dry, then for real, then the AP is restarted",
      died is None and order == ["dry", "real", "reboot"], (order, died))
check("its one boot-command write and its flash write are counted",
      run.env_writes == ["boot command (installer)"] and len(run.flash_writes) == 1,
      (run.env_writes, run.flash_writes))
ran, run, died = install(dry_ok=False)
check("a failed dry run stops before anything is written",
      died and "nothing was written" in died and not any("--yes" in c for c in ran)
      and not run.env_writes and not run.flash_writes, died)
ran, run, died = install(real_ok=False)
check("a stopped install says so, and that Arista still boots", died and "slot 1" in died, died)
check("a note before the question says the tool has not installed one", bool(M.get("unproven")))


# --- back to Arista ----------------------------------------------------------

def revert():
    """Drive do_restore_bootcmd against an installed C-330's environment."""
    sent = []
    env = ("bootcmd=run owrt_boot; run arista_boot\npri=1\nsr=0\nubootscript=x\n"
           "owrt_boot=sf probe\narista_boot=setenv bootargs\n"
           "bootargs=console=ttyMSM0,115200n8 root=/dev/mmcblk0p1 rootwait panic=10\n")

    def ssh_exec(con, cmd, timeout=0):
        if cmd.startswith("printf"):
            sent.append(cmd)
            return "", 0
        if cmd.startswith("fw_printenv bootcmd"):
            return ("bootcmd=run ubootscript\n" if sent else "bootcmd=x\n"), 0
        if cmd.startswith("fw_printenv"):
            return env, 0
        return "", 0

    class Con:
        def close(self):
            pass

    saved = (af.ssh_open, af.ssh_exec)
    af.ssh_open = lambda *a, **k: Con()
    af.ssh_exec = ssh_exec
    run = Run()
    try:
        af.do_restore_bootcmd(run, {"ip": "192.0.2.9"}, M)
    finally:
        af.ssh_open, af.ssh_exec = saved
    return sent, run


check("back to Arista is the boot command alone, never a slot 0 restore", M.get("revert") == "bootcmd")
sent, run = revert()
payload = sent[0] if sent else ""
check("it puts back Arista's own boot command and picks the slot the install kept",
      "bootcmd run ubootscript\n" in payload and "\npri 1\n" in payload and "\nsr 0\n" in payload,
      payload)
# The same bootargs as arista_boot in arista-c330-install (openwrt-arista).
check("OpenWrt's bootargs are replaced by the ones the install's fallback uses",
      "\nbootargs console=ttyMSM0,115200n8 cnss2.bdf_integrated=0x32 cnss2.bdf_pci0=0xa9 "
      "cnss2.bdf_pci1=0xaa\n" in payload and "mmcblk0p1" not in payload, payload)
check("the install's two variables are removed",
      "\nowrt_boot\n" in payload and "\narista_boot\n" in payload, payload)
check("it is one environment write, counted, and no flash write",
      len(sent) == 1 and run.env_writes == ["boot command back to Arista's"] and not run.flash_writes,
      (len(sent), run.env_writes, run.flash_writes))

print("")
print("%d failed" % len(FAILED) if FAILED else "all C-330 checks pass")
sys.exit(1 if FAILED else 0)
