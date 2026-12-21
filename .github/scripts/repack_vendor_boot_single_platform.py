#!/usr/bin/env python3
"""
Merge a two-fragment AOSP vendor_boot v4 image (PLATFORM + RECOVERY) into a
single PLATFORM ramdisk fragment (rtEnt=1, type=1, name='') matching the
stock RMX3511T2_13.F.89 vendor_boot_a.img layout required by Unisoc ums9230 uboot.

- Preserves exact CPIO newc metadata (mode, uid/gid, symlinks, devnodes)
  without requiring root/fakeroot.
- Keeps unique entries from Ramdisk[0] (e.g. first_stage_ramdisk/system/bin/snapuserd,
  e2fsck, linker64, lib64/*) and overlays Ramdisk[1] (TWRP recovery rootfs) on top.
- Compresses as a single LZ4 legacy stream (magic 02 21 4c 18).
- Rebuilds VNDRBOOT v4 header, DTB, single-entry vendor_ramdisk_table, and bootconfig.
"""

import hashlib
import os
import struct
import subprocess
import sys
import tempfile

MAX_VENDOR_BOOT_BYTES = 104857600
LZ4_LEGACY_MAGIC = b"\x02\x21\x4c\x18"
EXPECTED_DTB_SHA256_PREFIX = "d956392cd275"


def align_up(value: int, alignment: int) -> int:
    return ((value + alignment - 1) // alignment) * alignment


def parse_cpio_entries(cpio_bytes: bytes):
    """Parse a SVR4 newc/crc CPIO archive into ordered (name, raw_entry_bytes)."""
    entries = []
    pos = 0
    total = len(cpio_bytes)
    while pos + 110 <= total:
        magic = cpio_bytes[pos : pos + 6]
        if magic not in (b"070701", b"070702"):
            # Skip trailing NUL padding if any
            if not cpio_bytes[pos:].strip(b"\x00"):
                break
            raise ValueError(f"Unexpected CPIO magic at offset {pos}: {magic!r}")
        filesize = int(cpio_bytes[pos + 54 : pos + 62], 16)
        namesize = int(cpio_bytes[pos + 94 : pos + 102], 16)
        name_start = pos + 110
        name_end = name_start + namesize
        name = cpio_bytes[name_start:name_end].rstrip(b"\x00").decode("utf-8", errors="surrogateescape")
        data_start = align_up(name_end, 4)
        data_end = data_start + filesize
        entry_end = align_up(data_end, 4)
        if entry_end > total:
            raise ValueError(f"Truncated CPIO entry {name!r} at offset {pos}")
        if name == "TRAILER!!!":
            break
        entries.append((name, cpio_bytes[pos:entry_end]))
        pos = entry_end
    return entries


def build_cpio_trailer() -> bytes:
    name = b"TRAILER!!!\x00"
    hdr = (
        b"070701"
        + f"{0:08x}".encode() * 11
        + f"{len(name):08x}".encode()
        + f"{0:08x}".encode()
    )
    assert len(hdr) == 110
    raw = hdr + name
    pad = (-len(raw)) % 4
    return raw + b"\x00" * pad


def merge_cpio_archives(base_cpio: bytes, overlay_cpio: bytes) -> tuple[bytes, int, int, int]:
    """Merge base_cpio and overlay_cpio, keeping base-only entries and overlaying overlay_cpio."""
    base_entries = parse_cpio_entries(base_cpio)
    overlay_entries = parse_cpio_entries(overlay_cpio)

    merged = {}
    order = []
    for name, raw in base_entries:
        if name not in merged:
            order.append(name)
        merged[name] = raw

    kept_base_only = len(merged)
    for name, raw in overlay_entries:
        if name not in merged:
            order.append(name)
        else:
            kept_base_only -= 1
        merged[name] = raw

    out = bytearray()
    for name in order:
        out.extend(merged[name])
    out.extend(build_cpio_trailer())
    # Pad to 512-byte boundary like mkbootfs/cpio
    rem = len(out) % 512
    if rem:
        out.extend(b"\x00" * (512 - rem))
    return bytes(out), len(base_entries), len(overlay_entries), len(order)


def lz4_decompress(data: bytes) -> bytes:
    assert data[:4] == LZ4_LEGACY_MAGIC, f"Expected LZ4 legacy magic, got {data[:4].hex(' ')}"
    p = subprocess.run(["lz4", "-d", "-c"], input=data, capture_output=True, check=True)
    return p.stdout


def lz4_compress_legacy(data: bytes) -> bytes:
    p = subprocess.run(["lz4", "-l", "-9", "-c"], input=data, capture_output=True, check=True)
    out = p.stdout
    assert out[:4] == LZ4_LEGACY_MAGIC, f"Compressed output missing LZ4 legacy magic: {out[:4].hex(' ')}"
    return out


def repack_to_single_platform(in_path: str, out_path: str) -> None:
    with open(in_path, "rb") as f:
        data = f.read()

    if data[:8] != b"VNDRBOOT":
        raise ValueError(f"Bad magic: {data[:8]!r}")

    hdr_ver, page_sz, k_addr, r_addr, vr_sz = struct.unpack_from("<IIIII", data, 8)
    if hdr_ver != 4:
        raise ValueError(f"Expected header version 4, got {hdr_ver}")
    if page_sz != 4096:
        raise ValueError(f"Expected page size 4096, got {page_sz}")

    hdr_sz, dtb_sz, dtb_addr = struct.unpack_from("<IIQ", data, 2096)
    rt_sz, rt_num, rt_entry_sz, bc_sz = struct.unpack_from("<IIII", data, 2112)
    assert rt_entry_sz == 108, f"Expected 108-byte ramdisk table entries, got {rt_entry_sz}"

    hdr_end = align_up(hdr_sz, page_sz)
    vr_off = hdr_end
    dtb_off = vr_off + align_up(vr_sz, page_sz)
    rt_off = dtb_off + align_up(dtb_sz, page_sz)
    bc_off = rt_off + align_up(rt_sz, page_sz)

    dtb = data[dtb_off : dtb_off + dtb_sz]
    bootconfig = data[bc_off : bc_off + bc_sz]
    dtb_sha = hashlib.sha256(dtb).hexdigest()
    if not dtb_sha.startswith(EXPECTED_DTB_SHA256_PREFIX):
        raise ValueError(f"DTB SHA-256 mismatch: {dtb_sha}")

    if rt_num == 1:
        print(f"Input {in_path} already has rtEnt=1; copying as-is.")
        if os.path.abspath(in_path) != os.path.abspath(out_path):
            with open(out_path, "wb") as f:
                f.write(data)
        return

    if rt_num < 2:
        raise ValueError(f"Unexpected rtEnt={rt_num}")

    fragments = []
    for i in range(rt_num):
        ent_off = rt_off + i * rt_entry_sz
        r_size, r_offset, r_type = struct.unpack_from("<III", data, ent_off)
        r_name = data[ent_off + 12 : ent_off + 44].split(b"\x00", 1)[0].decode("utf-8", errors="replace")
        raw = data[vr_off + r_offset : vr_off + r_offset + r_size]
        print(f"Input Ramdisk[{i}]: type={r_type} name={r_name!r} offset=0x{r_offset:x} size=0x{r_size:x} ({r_size}) first4={raw[:4].hex(' ')}")
        fragments.append((r_type, r_name, raw))

    # Merge PLATFORM (type=1) base with RECOVERY (type=2) overlay
    plat = [raw for (t, _, raw) in fragments if t == 1]
    rec = [raw for (t, _, raw) in fragments if t == 2]
    if len(plat) != 1 or len(rec) != 1:
        raise ValueError(f"Expected 1 PLATFORM and 1 RECOVERY fragment, found {len(plat)} PLATFORM / {len(rec)} RECOVERY")

    print("Decompressing PLATFORM and RECOVERY LZ4 legacy fragments...")
    base_cpio = lz4_decompress(plat[0])
    overlay_cpio = lz4_decompress(rec[0])

    print("Merging CPIO archives (PLATFORM base + RECOVERY overlay)...")
    merged_cpio, n_base, n_overlay, n_merged = merge_cpio_archives(base_cpio, overlay_cpio)
    print(f"Merged CPIO: base={n_base}, overlay={n_overlay}, total={n_merged} entries ({len(merged_cpio)} bytes)")

    print("Compressing merged CPIO with LZ4 legacy (-l -9)...")
    merged_lz4 = lz4_compress_legacy(merged_cpio)
    print(f"Merged LZ4 size: 0x{len(merged_lz4):x} ({len(merged_lz4)} bytes)")

    # Rebuild header (2128 bytes padded to page_sz)
    new_hdr = bytearray(data[:hdr_end])
    struct.pack_into("<I", new_hdr, 24, len(merged_lz4))  # vendor_ramdisk_size
    struct.pack_into("<I", new_hdr, 2112, 108)              # vendor_ramdisk_table_size
    struct.pack_into("<I", new_hdr, 2116, 1)                # vendor_ramdisk_table_entry_num (rtEnt=1)
    struct.pack_into("<I", new_hdr, 2120, 108)              # vendor_ramdisk_table_entry_size
    struct.pack_into("<I", new_hdr, 2124, len(bootconfig))  # bootconfig_size

    # Single PLATFORM ramdisk table entry (type=1, name='', offset=0, board_id=0)
    new_rt = bytearray(108)
    struct.pack_into("<III", new_rt, 0, len(merged_lz4), 0, 1)

    def pad_page(b: bytes) -> bytes:
        rem = len(b) % page_sz
        return b if rem == 0 else b + b"\x00" * (page_sz - rem)

    out_bytes = bytearray()
    out_bytes.extend(new_hdr)
    out_bytes.extend(pad_page(merged_lz4))
    out_bytes.extend(pad_page(dtb))
    out_bytes.extend(pad_page(bytes(new_rt)))
    if bootconfig:
        out_bytes.extend(pad_page(bootconfig))

    if len(out_bytes) > MAX_VENDOR_BOOT_BYTES:
        raise ValueError(f"Repacked vendor_boot ({len(out_bytes)} bytes) exceeds max {MAX_VENDOR_BOOT_BYTES} bytes!")

    with open(out_path, "wb") as f:
        f.write(out_bytes)
    print(f"Wrote single-PLATFORM vendor_boot v4: {out_path} ({len(out_bytes)} bytes / max {MAX_VENDOR_BOOT_BYTES})")


def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <input_vendor_boot.img> <output_vendor_boot.img>", file=sys.stderr)
        raise SystemExit(2)
    repack_to_single_platform(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
