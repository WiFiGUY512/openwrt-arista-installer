"""Checks for --extract-firmware.  No AP and no network: made-up backups.

    python test-extract.py

What it must do: keep Arista's kernels and read-only systems, and nothing that
could carry the owner's settings, keys or the unit's identity.
"""
import gzip
import importlib.util
import json
import os
import shutil
import struct
import sys
import tempfile
import zipfile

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


MAC = "02:00:5e:10:20:30"            # made up (locally administered)
MAC_RAW = bytes.fromhex("02005e102030")
PEB, VID_OFF, DATA_OFF = 0x20000, 2048, 4096
LEB = PEB - DATA_OFF


def squashfs(body, pad=0):
    """A squashfs-looking image: magic, bytes_used at 40, then body; pad bytes follow it."""
    head = bytearray(96)
    head[0:4] = b"hsqs"
    total = 96 + len(body)
    head[40:48] = struct.pack("<Q", total)
    return bytes(head) + body + b"\x00" * pad


def fit(text, size=4096):
    d = bytearray(b"\xd0\x0d\xfe\xed" + struct.pack(">I", size)) + text
    return bytes(d) + b"\x00" * (size - len(d))


def ubi(volumes):
    """volumes: [(name, data, static)] -> a raw UBI image."""
    pebs = []
    sq = [0]

    def peb(vol_id, lnum, payload, vtype, size):
        b = bytearray(b"\xff" * PEB)
        b[0:4] = b"UBI#"
        b[16:24] = struct.pack(">II", VID_OFF, DATA_OFF)
        v = bytearray(64)
        v[0:4] = b"UBI!"
        v[5] = vtype
        v[8:16] = struct.pack(">II", vol_id, lnum)
        v[20:24] = struct.pack(">I", size)
        sq[0] += 1
        v[40:48] = struct.pack(">Q", sq[0])
        b[VID_OFF:VID_OFF + 64] = v
        b[DATA_OFF:DATA_OFF + len(payload)] = payload
        pebs.append(bytes(b))

    table = bytearray(b"\x00" * (172 * 128))
    for i, (name, data, static) in enumerate(volumes):
        rec = bytearray(172)
        rec[0:4] = struct.pack(">I", 1)
        rec[12] = 2 if static else 1
        rec[14:16] = struct.pack(">H", len(name))
        rec[16:16 + len(name)] = name.encode()
        table[i * 172:(i + 1) * 172] = rec
    peb(af.UBI_LAYOUT_VOL, 0, bytes(table), 1, 0)
    for i, (name, data, static) in enumerate(volumes):
        for n in range(0, max(1, (len(data) + LEB - 1) // LEB)):
            chunk = data[n * LEB:(n + 1) * LEB]
            peb(i, n, chunk, 2 if static else 1, len(chunk))
    return b"".join(pebs)


def make_backup(root, model, parts, version="9.9.9-1", env=True):
    d = os.path.join(root, "%s-%s" % (model, MAC.replace(":", "")), "20261203-120000")
    os.makedirs(d)
    man = {"model": model, "name": model, "mac": MAC, "version": version, "host": "192.0.2.9",
           "partitions": []}
    for i, (name, data) in enumerate(parts):
        fn = "mtd%d_%s.bin.gz" % (i, name.replace(":", "_"))
        with gzip.open(os.path.join(d, fn), "wb") as f:
            f.write(data)
        man["partitions"].append({"dev": "mtd%d" % i, "name": name, "size": len(data), "file": fn})
    with open(os.path.join(d, "manifest.json"), "w") as f:
        json.dump(man, f)
    if env:
        with open(os.path.join(d, "u-boot-env.txt"), "w") as f:
            f.write("ethaddr=%s\neth1addr=02:00:5e:10:20:31\nbootcmd=run ubootscript\n" % MAC)
    return d


def run(d):
    path, kept, left = af.extract_firmware(d)
    z = zipfile.ZipFile(path)
    return path, z, {k["file"]: k for k in kept}, dict(left)


tmp = tempfile.mkdtemp(prefix="af-extract-")
try:
    # --- a NAND model on Arista's firmware: kernels in NOR, systems in UBI ------------
    arista_k = fit(b"ARM64 OpenWrt FIT (Flattened Image Tree)\0ARM64 OpenWrt Linux-4.4.60\0")
    sys0 = squashfs(b"ARISTA-SYSTEM-0" * 100, pad=LEB)        # its volume runs on past the image
    sys1 = squashfs(b"ARISTA-SYSTEM-1" * 100)
    overlay = b"\x31\x18\x10\x06" + b"wpa_passphrase=hunter2 cloud_key=SECRET" + b"\x00" * 100
    parts = [
        ("0:SBL1", b"boot loader" * 10),
        ("0:APPSBLENV", ("ethaddr=%s\0" % MAC).encode()),
        ("0:ART", MAC_RAW + b"calibration" * 10),
        ("0:HLOS", arista_k + b"\xff" * 8192),
        ("0:HLOS_1", arista_k + MAC.encode() + b"\xff" * 64),     # a kernel with the MAC in it
        ("CONFIG", b"wpa_passphrase=hunter2"),
        ("DEVCERT", b"-----BEGIN PRIVATE KEY-----"),
        ("rootfs", ubi([("ubi_rootfs", sys0, False), ("rootfs_data", overlay, False)])),
        ("rootfs_1", ubi([("ubi_rootfs", sys1, False), ("rootfs_data", overlay, False),
                          ("rootfs_sig", b"\x13\x00\x00\x00SIGNATURE", True)])),
    ]
    d = make_backup(tmp, "c360", parts)
    path, z, kept, left = run(d)
    names = set(z.namelist())
    check("the zip is in the backup's folder and its name has no MAC",
          os.path.dirname(path) == d and "5e1020" not in os.path.basename(path).lower()
          and os.path.basename(path) == "arista-c360-9.9.9-1-firmware.zip", path)
    check("kept: slot 0's kernel, both systems and the signature",
          {"0_HLOS.bin", "rootfs.ubi_rootfs.squashfs", "rootfs_1.ubi_rootfs.squashfs",
           "rootfs_1.rootfs_sig.bin"} <= names, sorted(names))
    check("a kernel that carries the unit's MAC is left out, and says why",
          "0_HLOS_1.bin" not in names and "MAC" in left.get("0:HLOS_1", ""), left.get("0:HLOS_1"))
    check("settings, keys, calibration, boot env: none of them in the zip",
          not any(n.lower().startswith(("config", "devcert", "0_art", "0_appsblenv", "0_sbl1")) for n in names)
          and all(n in left for n in ("CONFIG", "DEVCERT", "0:ART", "0:APPSBLENV", "0:SBL1")))
    check("the writable overlays are left out as writable",
          "writable" in left.get("rootfs.rootfs_data", "") and "writable" in left.get("rootfs_1.rootfs_data", ""))
    blob = b"".join(z.read(n) for n in names)
    check("nothing in the zip has a passphrase, a key, the MAC (any form) or the address",
          not any(x in blob for x in (b"hunter2", b"SECRET", b"PRIVATE KEY", MAC.encode(), MAC_RAW,
                                      MAC.replace(":", "").encode(), b"192.0.2.9")))
    check("a squashfs is cut to its own length; the volume's tail is not carried",
          z.read("rootfs.ubi_rootfs.squashfs") == sys0[:af._squashfs_len(sys0)]
          and len(z.read("rootfs.ubi_rootfs.squashfs")) == 96 + 1500)
    check("a kernel loses only its erased tail",
          z.read("0_HLOS.bin") == arista_k.rstrip(b"\x00"))
    check("a static volume is kept to its exact size", z.read("rootfs_1.rootfs_sig.bin") == b"\x13\x00\x00\x00SIGNATURE")
    sums = dict(l.split("  ")[::-1] for l in z.read("SHA256SUMS").decode().split("\n") if l)
    import hashlib
    check("SHA256SUMS covers every kept file and matches",
          set(sums) == names - {"FIRMWARE.txt", "SHA256SUMS"}
          and all(hashlib.sha256(z.read(n)).hexdigest() == h for n, h in sums.items()))
    txt = z.read("FIRMWARE.txt").decode()
    check("FIRMWARE.txt says what it is, the version, not to post it, and lists what was left out",
          "C-360" in txt and "9.9.9-1" in txt and "do not post" in txt and "rootfs.rootfs_data" in txt
          and "CONFIG" in txt and "5e" not in txt.lower().replace("left", ""), txt[:300])
    check("the backup itself is untouched (only the zip added)",
          sorted(os.listdir(d)) == sorted([p["file"] for p in json.load(open(os.path.join(d, "manifest.json")))
                                           ["partitions"]] + ["manifest.json", "u-boot-env.txt",
                                                              os.path.basename(path)]))

    # --- slot 0 holds this project's OpenWrt ------------------------------------------
    ours_k = fit(b"ARM64 OpenWrt FIT (Flattened Image Tree)\0ARM64 OpenWrt Linux-6.18.64\0")
    parts = [("0:HLOS", arista_k), ("0:HLOS_1", arista_k),
             ("rootfs", ubi([("kernel", ours_k, False), ("rootfs", squashfs(b"OWRT"), False),
                             ("rootfs_data", overlay, False)])),
             ("rootfs_1", ubi([("ubi_rootfs", sys1, False)]))]
    path, z, kept, left = run(make_backup(os.path.join(tmp, "b"), "c230", parts, version="?"))
    check("OpenWrt in slot 0 (kernel + rootfs volumes) is left out as this project's",
          "OpenWrt" in left.get("rootfs", "") and not any(n.startswith("rootfs.") for n in z.namelist()))
    check("no version recorded: the name says nothing rather than '?'",
          os.path.basename(path) == "arista-c230-firmware.zip"
          and "not recorded" in z.read("FIRMWARE.txt").decode(), path)

    # --- an eMMC model: kernels and systems as plain partitions -----------------------
    emmc_sys = squashfs(b"ARISTA-EMMC" * 50) + b"OVERLAY wpa_passphrase=hunter2" + b"\x00" * 4096
    parts = [("0:HLOS", ours_k), ("0:HLOS_1", b"\x7fELF" + b"\x01" * 60 + b"Linux-5.4.213" + b"\x00" * 64),
             ("rootfs", squashfs(b"OWRT" * 20)), ("rootfs_1", emmc_sys),
             ("rootfs_data", b"\x00" * 1024 + b"wpa_passphrase=hunter2"), ("rootfs_data_1", b"x" * 64)]
    path, z, kept, left = run(make_backup(os.path.join(tmp, "c"), "c460", parts))
    names = set(z.namelist())
    check("eMMC: the Arista slot's ELF kernel and system are kept",
          {"0_HLOS_1.bin", "rootfs_1.squashfs"} <= names, sorted(names))
    check("eMMC: a slot whose kernel is this project's OpenWrt is left out, system too",
          "0_HLOS.bin" not in names and "rootfs.squashfs" not in names
          and "OpenWrt" in left.get("rootfs", ""), left)
    check("eMMC: what follows the squashfs in its partition is not carried, nor rootfs_data",
          b"hunter2" not in b"".join(z.read(n) for n in names) and "rootfs_data" in left)

    # --- a backup with nothing of Arista's left --------------------------------------
    parts = [("0:HLOS", ours_k), ("rootfs", ubi([("kernel", ours_k, False), ("rootfs", squashfs(b"O"), False)])),
             ("CONFIG", b"x")]
    d = make_backup(os.path.join(tmp, "d"), "c200", parts)
    died = []
    saved_die = af.die
    af.die = lambda msg, hint=None: (_ for _ in ()).throw(SystemExit(msg))
    try:
        af.extract_firmware(d)
    except SystemExit as e:
        died.append(str(e))
    finally:
        af.die = saved_die
    check("nothing of Arista's to share: it stops and writes no zip",
          died and "none of Arista's firmware" in died[0]
          and not any(f.endswith(".zip") for f in os.listdir(d)), died)

    # --- names to slots ---------------------------------------------------------------
    check("slot from name: rootfs/opt/HLOS/HL_backup0 = 0; rootfs_1/rootfs2/opt2/HLOS_1/HLOS1/HL_backup1 = 1",
          [af._slot_of(n) for n in ("rootfs", "opt", "0:HLOS", "HL_backup0", "0:hlos")] == [0] * 5
          and [af._slot_of(n) for n in ("rootfs_1", "rootfs2", "opt2", "0:HLOS_1", "0:HLOS1",
                                        "HL_backup1", "0:hlos_1")] == [1] * 7)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("")
print("%d failed" % len(FAILED) if FAILED else "all extract checks pass")
sys.exit(1 if FAILED else 0)
