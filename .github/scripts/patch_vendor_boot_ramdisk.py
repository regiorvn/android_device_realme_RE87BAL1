#!/usr/bin/env python3
"""
Fast (~5s) CPIO overlay repacker for vendor_boot_RE87BAL1.img:
Takes an existing single-PLATFORM (or two-fragment) vendor_boot v4 image and
overlays all files from `recovery/root/` directly into the SVR4 newc CPIO
ramdisk with root:root (0:0) ownership and canonical Android permissions,
without running a 45-minute full AOSP rebuild.

Use this whenever only init/*.rc, fstab, twrp.flags, prebuilt HAL .so/.sh,
or kernel modules changed (i.e. compiled C++ recovery binaries did not change).
"""

import hashlib
import os
import stat
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repack_vendor_boot_single_platform as rp


def make_cpio_newc_entry(name: str, mode: int, data: bytes, ino: int) -> bytes:
    name_bytes = name.encode("utf-8") + b"\x00"
    filesize = len(data)
    hdr = (
        b"070701"
        + f"{ino:08x}".encode()
        + f"{mode:08x}".encode()
        + f"{0:08x}".encode()       # uid = 0 (root)
        + f"{0:08x}".encode()       # gid = 0 (root)
        + f"{1:08x}".encode()       # nlink = 1
        + f"{0:08x}".encode()       # mtime = 0
        + f"{filesize:08x}".encode()
        + f"{0:08x}".encode() * 4   # devmajor, devminor, rdevmajor, rdevminor
        + f"{len(name_bytes):08x}".encode()
        + f"{0:08x}".encode()       # check
    )
    assert len(hdr) == 110
    out = bytearray(hdr)
    out.extend(name_bytes)
    out.extend(b"\x00" * ((-len(out)) % 4))
    out.extend(data)
    out.extend(b"\x00" * ((-len(out)) % 4))
    return bytes(out)


def canonical_mode_for_path(rel_path: str, st_mode: int) -> int:
    if stat.S_ISLNK(st_mode):
        return 0o120777
    if stat.S_ISDIR(st_mode):
        return 0o040755
    if rel_path.startswith("init.recovery.") and rel_path.endswith(".rc"):
        return 0o100750
    if rel_path.startswith("system/bin/") or rel_path.startswith("vendor/bin/") or rel_path.endswith(".sh") or (st_mode & 0o111):
        return 0o100755
    return 0o100644


def collect_overlay_entries(root_dir: str, start_ino: int = 900000):
    entries = []
    ino = start_ino
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames.sort()
        filenames.sort()
        rel_dir = os.path.relpath(dirpath, root_dir).replace("\\", "/")
        if rel_dir != ".":
            entries.append((rel_dir, True, make_cpio_newc_entry(rel_dir, 0o040755, b"", ino)))
            ino += 1
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root_dir).replace("\\", "/")
            lst = os.lstat(full)
            mode = canonical_mode_for_path(rel, lst.st_mode)
            if stat.S_ISLNK(lst.st_mode):
                payload = os.readlink(full).encode("utf-8")
            else:
                with open(full, "rb") as f:
                    payload = f.read()
            entries.append((rel, False, make_cpio_newc_entry(rel, mode, payload, ino)))
            ino += 1
    return entries


def patch_vendor_boot(base_img: str, recovery_root: str, out_img: str) -> None:
    # First ensure base_img is normalized to single PLATFORM (rtEnt=1)
    tmp_single = out_img + ".single.tmp"
    rp.repack_to_single_platform(base_img, tmp_single)

    with open(tmp_single, "rb") as f:
        data = f.read()
    os.remove(tmp_single)

    hdr_ver, page_sz, k_addr, r_addr, vr_sz = struct.unpack_from("<IIIII", data, 8)
    hdr_sz, dtb_sz, dtb_addr = struct.unpack_from("<IIQ", data, 2096)
    rt_sz, rt_num, rt_entry_sz, bc_sz = struct.unpack_from("<IIII", data, 2112)
    assert rt_num == 1

    hdr_end = rp.align_up(hdr_sz, page_sz)
    vr_off = hdr_end
    dtb_off = vr_off + rp.align_up(vr_sz, page_sz)
    rt_off = dtb_off + rp.align_up(dtb_sz, page_sz)
    bc_off = rt_off + rp.align_up(rt_sz, page_sz)

    dtb = data[dtb_off : dtb_off + dtb_sz]
    bootconfig = data[bc_off : bc_off + bc_sz]
    r_size, r_offset, r_type = struct.unpack_from("<III", data, rt_off)
    raw_lz4 = data[vr_off + r_offset : vr_off + r_offset + r_size]

    base_cpio = rp.lz4_decompress(raw_lz4)
    base_entries = rp.parse_cpio_entries(base_cpio)
    overlay_entries = collect_overlay_entries(recovery_root)

    # Remove stale duplicate VINTF fragment XMLs (declared in vendor/etc/vintf/manifest.xml)
    remove_paths = {
        "vendor/etc/vintf/manifest/manifest_trusty.xml",
        "vendor/etc/vintf/manifest/android.hardware.gatekeeper@1.0-service.trusty.xml",
        "vendor/etc/vintf/manifest/android.hardware.security.keymint@1.0-unisoc.service.xml",
        "vendor/etc/vintf/manifest/vendor.sprd.hardware.boot@1.2.xml",
        # Unisoc's boot impl shadows AOSP's android.hardware.boot@1.0-impl-1.1.so in the HIDL
        # passthrough lookup (highest minor first) and registers vendor.sprd.hardware.boot@1.2
        # as android.hardware.boot@1.0::IBootControl/default -> LegacySupport error + getService loop.
        "system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so",
        # AOSP android.hardware.boot@1.0-impl-1.1.so implements @1.1::IBootControl, NOT @1.2;
        # keep only android.hardware.boot@1.1.xml and boot-hal-1-1.
        "vendor/etc/vintf/manifest/android.hardware.boot@1.2.xml",
        "system/bin/android.hardware.boot@1.2-service",
        "system/etc/init/android.hardware.boot@1.2-service.rc",
        # Relocated to vendor/lib64/hw/ for HIDL passthrough lookup
        "vendor/lib64/vendor.sprd.hardware.trusty@1.0-impl.so",
    }

    merged = {}
    order = []
    for name, raw in base_entries:
        if name in remove_paths:
            continue
        if name not in merged:
            order.append(name)
        merged[name] = raw
    replaced = 0
    added = 0
    for name, is_dir, raw in overlay_entries:
        if is_dir and name in merged:
            continue
        if name in merged:
            replaced += 1
        else:
            order.append(name)
            added += 1
        merged[name] = raw

    out_cpio = bytearray()
    for name in order:
        out_cpio.extend(merged[name])
    out_cpio.extend(rp.build_cpio_trailer())
    rem = len(out_cpio) % 512
    if rem:
        out_cpio.extend(b"\x00" * (512 - rem))

    print(f"Patched CPIO: base={len(base_entries)}, replaced={replaced}, added={added}, total={len(order)}")
    merged_lz4 = rp.lz4_compress_legacy(bytes(out_cpio))

    new_hdr = bytearray(data[:hdr_end])
    struct.pack_into("<I", new_hdr, 24, len(merged_lz4))
    struct.pack_into("<I", new_hdr, 2112, 108)
    struct.pack_into("<I", new_hdr, 2116, 1)
    struct.pack_into("<I", new_hdr, 2120, 108)
    struct.pack_into("<I", new_hdr, 2124, len(bootconfig))

    new_rt = bytearray(108)
    struct.pack_into("<III", new_rt, 0, len(merged_lz4), 0, 1)

    def pad_page(b: bytes) -> bytes:
        r = len(b) % page_sz
        return b if r == 0 else b + b"\x00" * (page_sz - r)

    out_bytes = bytearray()
    out_bytes.extend(new_hdr)
    out_bytes.extend(pad_page(merged_lz4))
    out_bytes.extend(pad_page(dtb))
    out_bytes.extend(pad_page(bytes(new_rt)))
    if bootconfig:
        out_bytes.extend(pad_page(bootconfig))

    if len(out_bytes) > rp.MAX_VENDOR_BOOT_BYTES:
        raise ValueError(f"Patched vendor_boot ({len(out_bytes)}) exceeds {rp.MAX_VENDOR_BOOT_BYTES}!")

    with open(out_img, "wb") as f:
        f.write(out_bytes)
    print(f"Wrote patched single-PLATFORM vendor_boot: {out_img} ({len(out_bytes)} bytes)")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <base_vendor_boot.img> <recovery_root_dir> <out_vendor_boot.img>", file=sys.stderr)
        raise SystemExit(2)
    patch_vendor_boot(sys.argv[1], sys.argv[2], sys.argv[3])
