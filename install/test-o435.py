"""Checks for the O-435's entry.  No AP and no network.

    python test-o435.py

The O-435 is the C-460's storage and boot on another SoC (IPQ5332): the same
eMMC slots, the same U-Boot branch and boot command, the same install.  What
is its own: the release names (target qualcommbe/ipq53xx), its board id, and
the kexec helpers, which are the C-460's (Arista 19's kernel on it is the same
5.4.213 build with the same vermagic).

Its partition table is a unit's own, as U-Boot's 'mmc part' listed it under
Arista 19.0.0 on 2026-12-04.
"""
import importlib.util
import os
import sys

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


M = af.MODELS["o435"]
C = af.MODELS["c460"]

# --- names -------------------------------------------------------------------------
f = af.files_for("o435", "install")
check("its release files: the RAM installer and the sysupgrade image",
      f == {"itb": "openwrt-qualcommbe-ipq53xx-arista_o-435-initramfs-uImage.itb",
            "sysupgrade": "openwrt-qualcommbe-ipq53xx-arista_o-435-squashfs-sysupgrade.bin"}, f)
check("an update takes the sysupgrade image",
      af.files_for("o435", "update") == {"sysupgrade": "openwrt-qualcommbe-ipq53xx-arista_o-435-squashfs-sysupgrade.bin"})
check("Arista's model name and the board name map to it",
      af.model_key("O-435") == "o435" and af.model_key("arista,o-435") == "o435")
check("its board id is its own", af.MACHIDS.get(0x8060001) == ("o435",))
check("no other model shares the board id",
      sum(1 for k, v in af.MACHIDS.items() if "o435" in v) == 1)

# --- the RAM installer ---------------------------------------------------------------
check("from Arista, the RAM installer starts by kexec; from OpenWrt, from slot 0",
      M["ram_boot"] == "kexec" and M["openwrt_ram_boot"] == "slot0")
check("with the C-460's helper files", af.kexec_files("o435") == "c460" and af.kexec_files("c460") == "c460")
check("the kexec command line keeps the radios' drivers out and one CPU",
      "maxcpus=1" in M["kexec"]["cmdline"] and "ath12k" in M["kexec"]["cmdline"])
check("DMA off SPI-QUP and the LED expander's I2C-QUP",
      set(M["kexec"]["no_dma"]) == {"qcom,spi-qup-v2.2.1", "qcom,i2c-qup-v2.2.1"})
check("the FIT is loaded where every RAM boot of the bring-up went",
      M["load_addr"] == "0x44000000" and M["fit_cfg"] == "config@1")

# --- storage and the install -----------------------------------------------------------
GPT = [  # U-Boot 'mmc part', Arista 19.0.0, 2026-12-04 (start, end inclusive)
    (1, "0:HLOS", 0x22, 0x10021), (2, "0:HLOS_1", 0x10022, 0x20021),
    (3, "rootfs", 0x20022, 0x1a0021), (4, "rootfs_1", 0x1a0022, 0x320021),
    (5, "rootfs_data", 0x320022, 0x4a0021), (6, "rootfs_data_1", 0x4a0022, 0x620021),
    (7, "panicdump", 0x620022, 0x624021), (8, "ramdump", 0x624022, 0xd8b021),
    (9, "reserved1", 0xd8b022, 0xe8b021)]
rows = [{"dev": "mmcblk0p%d" % n, "name": name, "num": n, "start": a, "blocks": b - a + 1}
        for n, name, a, b in GPT]
check("a unit's GPT is the layout it expects", af.emmc_problems(rows, M) == [],
      af.emmc_problems(rows, M))
moved = [dict(r) for r in rows]
moved[2]["blocks"] -= 1
check("a different rootfs size stops it", af.emmc_problems(moved, M) != [])
check("the boot command reads 0:HLOS where the GPT has it (LBA 0x22, 0x10000 blocks)",
      dict(M["install_env"])["owrt_load"] == "mmc read 0x44000000 0x22 0x10000")
check("the install writes the C-460's boot command, one fw_setenv",
      M["install_env"] == C["install_env"])
check("slots, env partition and stock boot command as the C-460's",
      all(M[k] == C[k] for k in ("slot0_parts", "slot1_parts", "appsblenv", "need_env",
                                 "stock_bootcmd", "nor_total", "overlay_part")))
check("a note before the question says it is unproven", bool(M.get("unproven")))

# --- Arista 22 ---------------------------------------------------------------------
check("Arista 22 is refused, 19 is not",
      af.arista_major("22.3.1F-20") == 22 and af.arista_major("19.0.0-132") == 19)

print("")
print("all O-435 checks pass" if not FAILED else "%d FAILED" % len(FAILED))
sys.exit(1 if FAILED else 0)
