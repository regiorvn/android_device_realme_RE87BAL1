#
# Copyright (C) 2026 The Android Open Source Project
#
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/realme/RE87BAL1

# Architecture (Unisoc T616 / ums9230 / ARMv8-A 64-bit)
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_ABI2 :=
TARGET_CPU_VARIANT := generic
TARGET_CPU_VARIANT_RUNTIME := cortex-a55

TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv8-a
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi
TARGET_2ND_CPU_VARIANT := generic
TARGET_2ND_CPU_VARIANT_RUNTIME := cortex-a55

# Bootloader / Platform
TARGET_BOOTLOADER_BOARD_NAME := ums9230_nico
TARGET_NO_BOOTLOADER := true
TARGET_BOARD_PLATFORM := ums9230

# A/B & Virtual A/B
AB_OTA_UPDATER := true
AB_OTA_PARTITIONS += \
    boot \
    vendor_boot \
    dtbo \
    vbmeta \
    vbmeta_system \
    vbmeta_system_ext \
    vbmeta_vendor \
    vbmeta_product \
    system \
    system_ext \
    vendor \
    product \
    vendor_dlkm

# Vendor Boot / Boot Image Header v4 (verified from stock dumps)
# boot_a.img:        67,108,864 bytes (64 MB),  header v4, GKI kernel 5.4.254-android12-9
# vendor_boot_a.img: 104,857,600 bytes (100 MB), header v4, PLATFORM ramdisk w/ recovery
BOARD_BOOT_HEADER_VERSION := 4
BOARD_VENDOR_BOOT_HEADER_VERSION := 4
BOARD_USES_RECOVERY_AS_BOOT := false
BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT := true
BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT := true
BOARD_EXCLUDE_KERNEL_FROM_RECOVERY_IMAGE := true

# Page size and offsets (verified from vendor_boot_a.img header)
BOARD_KERNEL_PAGESIZE := 4096
BOARD_KERNEL_BASE := 0x00000000
BOARD_KERNEL_OFFSET := 0x00008000
BOARD_RAMDISK_OFFSET := 0x05400000
BOARD_KERNEL_TAGS_OFFSET := 0x00000100
BOARD_DTB_OFFSET := 0x01f00000

BOARD_KERNEL_CMDLINE := console=ttyS1,115200n8
BOARD_MKBOOTIMG_ARGS := --header_version $(BOARD_BOOT_HEADER_VERSION)
BOARD_MKBOOTIMG_ARGS += --pagesize $(BOARD_KERNEL_PAGESIZE)
BOARD_MKBOOTIMG_ARGS += --kernel_offset $(BOARD_KERNEL_OFFSET)
BOARD_MKBOOTIMG_ARGS += --ramdisk_offset $(BOARD_RAMDISK_OFFSET)
BOARD_MKBOOTIMG_ARGS += --tags_offset $(BOARD_KERNEL_TAGS_OFFSET)
BOARD_MKBOOTIMG_ARGS += --dtb_offset $(BOARD_DTB_OFFSET)

# Prebuilt DTB (extracted from stock vendor_boot_a.img)
BOARD_INCLUDE_DTB_IN_BOOTIMG := true
BOARD_PREBUILT_DTBIMAGE_DIR := $(DEVICE_PATH)/prebuilt/dtb

# Kernel (not packed into vendor_boot; reference only for GKI v4)
TARGET_FORCE_PREBUILT_KERNEL := true
TARGET_KERNEL_ARCH := arm64
TARGET_KERNEL_HEADER_ARCH := arm64
BOARD_KERNEL_IMAGE_NAME := Image

# Compression (stock ramdisk uses LZ4 legacy 0x184c2102)
BOARD_RAMDISK_USE_LZ4 := true
LZ4_RAMDISK_FORMAT := legacy

# Partition Sizes (verified from stock dumps; update super size from live GPT if needed)
BOARD_FLASH_BLOCK_SIZE := 262144 # (BOARD_KERNEL_PAGESIZE * 64)
BOARD_BOOTIMAGE_PARTITION_SIZE := 67108864
BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE := 104857600
BOARD_DTBOIMG_PARTITION_SIZE := 8388608

# Dynamic Partitions (exact list from stock first_stage_ramdisk/fstab.ums9230_nico; super = 8000 MB from ums9230_nico BMAConfig)
BOARD_SUPER_PARTITION_SIZE := 8388608000
BOARD_SUPER_PARTITION_GROUPS := realme_dynamic_partitions
BOARD_REALME_DYNAMIC_PARTITIONS_PARTITION_LIST := system system_ext vendor product vendor_dlkm
BOARD_REALME_DYNAMIC_PARTITIONS_SIZE := 8384413696 # (BOARD_SUPER_PARTITION_SIZE - 4MB)
BOARD_USERDATAIMAGE_FILE_SYSTEM_TYPE := f2fs
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := erofs
BOARD_SYSTEM_EXTIMAGE_FILE_SYSTEM_TYPE := erofs
BOARD_VENDORIMAGE_FILE_SYSTEM_TYPE := erofs
BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := erofs
BOARD_VENDOR_DLKMIMAGE_FILE_SYSTEM_TYPE := erofs

TARGET_COPY_OUT_VENDOR := vendor
TARGET_COPY_OUT_SYSTEM_EXT := system_ext
TARGET_COPY_OUT_PRODUCT := product
TARGET_COPY_OUT_VENDOR_DLKM := vendor_dlkm

# Recovery
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery/root/system/etc/recovery.fstab
# Display: lcd_NT36672C_tm_mipi_hd 1080x2408, logo_bpix=24, sprd-drm (31000000.dpu + 31100000.dsi)
# DRM dumb buffers (32bpp XRGB) -> RGBX_8888; RECOVERY_GRAPHICS_USE_LINELENGTH only applies to fbdev, not DRM.
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888
TARGET_SCREEN_WIDTH := 1080
TARGET_SCREEN_HEIGHT := 2408
TARGET_SCREEN_DENSITY := 480
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true
BOARD_HAS_LARGE_FILESYSTEM := true
BOARD_USES_METADATA_PARTITION := true
BOARD_USES_VENDOR_DLKMIMAGE := true
BOARD_USES_EROFS := true

# AVB (stock vbmeta_a.img: AVB0, avbtool 1.2.0, SHA256_RSA4096)
BOARD_AVB_ENABLE := true
BOARD_AVB_MAKE_VBMETA_IMAGE_ARGS += --flags 3
BOARD_AVB_VENDOR_BOOT_KEY_PATH := external/avb/test/data/testkey_rsa4096.pem
BOARD_AVB_VENDOR_BOOT_ALGORITHM := SHA256_RSA4096
BOARD_AVB_VENDOR_BOOT_ROLLBACK_INDEX := 1
BOARD_AVB_VENDOR_BOOT_ROLLBACK_INDEX_LOCATION := 18

# Crypto / FBE (verified from stock recovery.fstab: aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized)
# Temporarily disabled for initial v1.1 bringup (Trusty/Unisoc keymaster & gatekeeper HALs
# are not yet bundled/started in recovery). Re-enable once basic TWRP + ADB + touch boot cleanly.
BOARD_USES_QCOM_FBE_DECRYPTION := false
TW_INCLUDE_CRYPTO := false
TW_INCLUDE_CRYPTO_FBE := false
TW_INCLUDE_FBE_METADATA_DECRYPT := false
TW_USE_FSCRYPT_POLICY := 2
PLATFORM_SECURITY_PATCH := 2025-05-01
VENDOR_SECURITY_PATCH := 2025-05-01
PLATFORM_VERSION := 12
PLATFORM_VERSION_LAST_STABLE := 12

# TWRP Configuration
TW_THEME := portrait_hdpi
TW_EXTRA_LANGUAGES := true
TW_SCREEN_BLANK_ON_BOOT := false
TW_INPUT_BLACKLIST := "hbtp_vm"
TW_USE_TOOLBOX := true
TW_INCLUDE_REPACKTOOLS := true
TW_INCLUDE_RESETPROP := true
TW_INCLUDE_LIBRESETPROP := true
TW_INCLUDE_FASTBOOTD := true
TW_EXCLUDE_APEX := true
# Temporarily disable MTP for v1.3 bringup so TWRP does not tear down sys.usb.config=adb
# at startup (GKI 5.4.254 uses FunctionFS ffs.mtp, not legacy mtp.gs0).
TW_HAS_MTP := false
TW_NO_SCREEN_BLANK := true
TW_BRIGHTNESS_PATH := "/sys/class/backlight/sprd_backlight/brightness"
TW_MAX_BRIGHTNESS := 255
TW_DEFAULT_BRIGHTNESS := 128

# Battery & CPU temperature (verified live on v1.5/v1.6 / RMX3511T2_13.F.89):
# - /sys/class/power_supply/battery reports percent (e.g. 77), whereas sc27xx-fgu reports deci-percent (746).
# - thermal_zone1 (soc-thmzone) & thermal_zone2 (cputop0-tzone0) return EINVAL in recovery without
#   Android thermald/CP, so use thermal_zone15 (battery sensor, millidegrees, e.g. 33200 = 33.2 C).
TW_CUSTOM_BATTERY_PATH := "/sys/class/power_supply/battery"
TW_CUSTOM_CPU_TEMP_PATH := "/sys/class/thermal/thermal_zone15/temp"

# USB / ConfigFS (verified LIVE on RMX3511T2_13.F.89: /sys/class/udc/musb-hdrc.1.auto @ 64900000.usb;
# the stock prop.default index-0 controller name does NOT exist on this hardware)
# Driven by recovery/root/init.recovery.ums9230_nico.rc
TW_EXCLUDE_DEFAULT_USB_INIT := true

# Debug / Logging
TWRP_INCLUDE_LOGCAT := true
TARGET_USES_LOGD := true

# Fix Unisoc/Android 12.1 vendor_boot build flags
TARGET_NO_KERNEL_OVERRIDE := true
ALLOW_MISSING_DEPENDENCIES := true
BUILD_BROKEN_ELF_PREBUILT_PRODUCT_COPY_FILES := true
