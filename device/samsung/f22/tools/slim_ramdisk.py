#!/usr/bin/env python3
"""Repack the TWRP recovery ramdisk without non-essential payloads.

The F22 recovery partition is exactly 32 MiB. The crypto-enabled ramdisk
grew past that, so mkbootimg produced a 33.7 MiB image and the flash was
truncated at the partition boundary, leaving a ramdisk that cannot unpack.
This script drops payloads that are not needed to bring up recovery,
decrypt /data, or run adb, then recompresses with a stronger gzip level.

Usage: slim_ramdisk.py <in-ramdisk> <out-ramdisk>
"""

import gzip
import sys

# Exact cpio member names, relative to the ramdisk root.
DROP = {
    # /odm/* symlinks point into /vendor/odm/*, and /vendor/odm is a symlink
    # back to /odm, forming a symlink loop. With no ODM partition mounted,
    # libvintf cannot read /odm/etc/vintf/manifest.xml and returns a null
    # device HAL manifest, which crashes keystore2 at boot. Leave /odm empty;
    # TWRP can still mount the odm partition itself later.
    #
    # Fastboot userspace daemon dropped to fit the 32 MiB recovery partition;
    # Fastboot button cannot work in this slim build.
    "system/bin/fastbootd",
    # Interactive shells/tools not used by recovery boot or crypto.
    "system/bin/bash",
    "system/bin/bash_twrp-timestamp",
    "system/bin/vim",
    "system/bin/nano",
    "system/bin/openvpn",
    "system/bin/lsof",
    "system/bin/htop",
    "system/bin/powertop",
    # Keep avbctl for AVB menu entries when it fits.
    # Keep ramdisk-files.txt / ramdisk-files.sha256sum for TWRP self-flash.
    # Orphaned shared objects: nothing in the ramdisk has a DT_NEEDED
    # reference to these (verified against the built image).
    "system/lib64/libclang_rt.ubsan_standalone-aarch64-android.so",
    "system/lib64/libssh.so",
    "system/lib64/libncurses.so",
}

REQUIRED = (
    "init",
    "system/bin/recovery",
    "system/bin/keystore2",
    "system/lib64/libc.so",
    "system/etc/vintf/manifest.xml",
)


def read_ramdisk(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data


def parse_cpio(buf):
    entries = []
    pos = 0
    while pos + 110 <= len(buf):
        magic = buf[pos:pos + 6]
        if magic not in (b"070701", b"070702"):
            raise SystemExit("bad cpio magic at offset %d" % pos)

        def field(off):
            raw = buf[pos + off:pos + off + 8].decode("ascii").strip()
            return int(raw or "0", 16)

        namesize = field(94)
        filesize = field(54)
        name_start = pos + 110
        name = buf[name_start:name_start + namesize - 1].decode(
            "utf-8", "replace")
        data_start = (name_start + namesize + 3) & ~3
        entry_end = (data_start + filesize + 3) & ~3
        entries.append((name, buf[pos:entry_end]))
        pos = entry_end
        if name == "TRAILER!!!":
            break
    if not entries or entries[-1][0] != "TRAILER!!!":
        raise SystemExit("cpio trailer not found")
    return entries


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: slim_ramdisk.py <in> <out>")

    src, dst = sys.argv[1], sys.argv[2]
    entries = parse_cpio(read_ramdisk(src))

    kept = []
    dropped = []
    for name, raw in entries:
        if name in DROP or name.startswith("odm/"):
            dropped.append(name)
        else:
            kept.append(raw)

    names = {name for name, _ in entries}
    missing = [name for name in REQUIRED if name not in names]
    if missing:
        raise SystemExit("required ramdisk members missing: %s" % missing)

    payload = b"".join(kept)
    packed = gzip.compress(payload, compresslevel=9, mtime=0)
    with open(dst, "wb") as fh:
        fh.write(packed)

    print("slim_ramdisk: %d -> %d bytes, dropped %d members" %
          (len(open(src, "rb").read()), len(packed), len(dropped)))
    for name in dropped:
        print("  - %s" % name)


if __name__ == "__main__":
    main()
