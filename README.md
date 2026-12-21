# TWRP Device Tree for Realme C35 (RMX3511 / RE87BAL1)

Generated from stock firmware dumps `RMX3511T2_13.F.89` (Android 13 OTA with Android 12 VNDK 31 vendor_boot / GKI kernel `5.4.254-android12-9-g3bdf085cac44-ab1209`).

## Verified Stock Image Details
- **Target image**: `vendorbootimage` (`vendor_boot.img`, max `104,857,600` bytes / 100 MB)
- **`boot_a.img`**: Header v4, 64 MB (`67,108,864` bytes), OS `13.0.0`, patch `2025-05`, GKI kernel (`31,584,768` bytes) + minimal 12-entry ramdisk (`1,470,144` bytes).
- **`vendor_boot_a.img`**: Header v4, 100 MB (`104,857,600` bytes), page size `4096`, `kernel_offset=0x00008000`, `ramdisk_offset=0x05400000`, `tags_offset=0x00000100`, `dtb_offset=0x01f00000`, cmdline `console=ttyS1,115200n8 buildvariant=user`, 1 PLATFORM ramdisk fragment (LZ4 legacy), `dtb` wrapped in `dt_table` (`163,878` bytes).
- **`vbmeta_a.img`**: AVB0 (`avbtool 1.2.0`), `SHA256_RSA4096`, `flags=0x0`.
- **`socko_a.img`**: 13 modules (camera, GPU `mali_kbase.ko`, WiFi/BT/FM, etc. — none missing from `vendor_boot_a.img`).
- **`odmko_a.img`**: Empty (only `lost+found`).

## Building `vendorbootimage`
This requires **~100–120 GB free disk** and **16 GB RAM** (or 8 GB RAM + 16 GB swap) — e.g. a Linux build server or GitHub Actions runner:

```bash
repo init --depth=1 -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-12.1
repo sync -c -j$(nproc) --force-sync --no-clone-bundle --no-tags

cp -r device/realme/RE87BAL1 <twrp_root>/device/realme/RE87BAL1
cd <twrp_root>
source build/envsetup.sh
export ALLOW_MISSING_DEPENDENCIES=true
lunch twrp_RE87BAL1-eng
mka vendorbootimage
```

## Flashing & Testing
1. Unlock bootloader (if not already unlocked).
2. Flash TWRP to `vendor_boot_a`:
   ```bash
   fastboot flash vendor_boot_a out/target/product/RE87BAL1/vendor_boot.img
   fastboot reboot recovery
   ```
3. **Real-Device Flashing Notes (`RMX3511T2_13.F.89`, slot `_a`):**
   - **Untouched stock `vbmeta_a.img`:** Works for Android boot through the platform ramdisk. Manually flipping `flags=0x03` (byte offset `123`) in stock `vbmeta_a.img` **without re-signing** invalidates its AVB signature and causes an immediate **logo → power off** on both normal and recovery boot. Restore untouched stock `vbmeta_a.img` if this occurs.
   - **`spd_dump.exe` fallback:** On Windows, `uboot` fastboot can hang depending on platform-tools version (`fastboot 37.0.3` hangs on `Fetching super`; `fastboot 33.0.3` hangs on `Writing 'vbmeta_a'`). When fastboot hangs, flash `vendor_boot_a` (and restore `vbmeta_a` if needed) via `spd_dump.exe` in BootROM mode, which completes cleanly in ~17s.
   - **USB controller (UDC):** verified live on a rooted `RMX3511T2_13.F.89` — `/sys/class/udc/musb-hdrc.1.auto` (`64900000.usb`), `getprop sys.usb.controller` = `musb-hdrc.1.auto`. The recovery ConfigFS gadget must bind to `musb-hdrc.1.auto`.
   - **Touchscreen firmware (`NVTCapacitiveTouchScreen`):** `sprd-nt36xxx.ko` requests `novatek_tm_fw.bin` at probe time. To enable touch in recovery, pull it from rooted stock Android and place it at `recovery/root/vendor/firmware/novatek_tm_fw.bin` (then rebuild or run **Fast Repack**):
     ```bash
     adb pull /vendor/firmware/novatek_tm_fw.bin device/realme/RE87BAL1/recovery/root/vendor/firmware/
     ```
4. Always keep your stock `vendor_boot_a.img` and untouched stock `vbmeta_a.img` backups to restore immediately if needed.
