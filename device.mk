#
# Copyright (C) 2026 The Android Open Source Project
#
# SPDX-License-Identifier: Apache-2.0
#

LOCAL_PATH := device/realme/RE87BAL1

# A/B / Virtual A/B
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota/compression.mk)
ENABLE_VIRTUAL_AB := true
AB_OTA_POSTINSTALL_CONFIG += \
    RUN_POSTINSTALL_system=true \
    POSTINSTALL_PATH_system=system/bin/otapreopt_script \
    FILESYSTEM_TYPE_system=ext4 \
    POSTINSTALL_OPTIONAL_system=true

# Boot control HAL, F2FS tools & recovery e2fsprogs config
PRODUCT_PACKAGES += \
    android.hardware.boot@1.1-impl \
    android.hardware.boot@1.1-impl.recovery \
    android.hardware.boot@1.1-service \
    android.hardware.boot@1.2 \
    make_f2fs.recovery \
    sload_f2fs.recovery \
    fsck.f2fs.recovery \
    mke2fs.conf.recovery

# Fastbootd
PRODUCT_PACKAGES += \
    fastbootd

# Update engine sideload
PRODUCT_PACKAGES += \
    update_engine \
    update_engine_sideload \
    update_verifier

# Dynamic partitions
PRODUCT_USE_DYNAMIC_PARTITIONS := true

# API level (verified from stock prop.default)
PRODUCT_SHIPPING_API_LEVEL := 30
PRODUCT_TARGET_VNDK_VERSION := 31

# Copy board-specific recovery configs into vendor_boot ramdisk.
# Note: recovery/root/system/lib64/hw/android.hardware.{boot@1.0-impl-1.2,fastboot@1.1-impl}.so
# are intentionally overlaid post-build by patch_vendor_boot_ramdisk.py so Kati does not
# collide with AOSP's built-in base_rules.mk targets of the same path.
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/recovery/root/first_stage_ramdisk/fstab.ums9230_nico:$(TARGET_COPY_OUT_VENDOR_RAMDISK)/first_stage_ramdisk/fstab.ums9230_nico \
    $(LOCAL_PATH)/recovery/root/first_stage_ramdisk/fstab.ums9230_nico_go:$(TARGET_COPY_OUT_VENDOR_RAMDISK)/first_stage_ramdisk/fstab.ums9230_nico_go \
    $(LOCAL_PATH)/recovery/root/system/etc/recovery.fstab:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/recovery.fstab \
    $(LOCAL_PATH)/recovery/root/system/etc/recovery.tmpfsdata.fstab:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/recovery.tmpfsdata.fstab \
    $(LOCAL_PATH)/recovery/root/system/etc/vintf/manifest.xml:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/vintf/manifest.xml \
    $(LOCAL_PATH)/recovery/root/system/etc/twrp.flags:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/twrp.flags \
    $(LOCAL_PATH)/recovery/root/system/bin/create_splloader_dual_slot_byname_path.sh:$(TARGET_COPY_OUT_RECOVERY)/root/system/bin/create_splloader_dual_slot_byname_path.sh \
    $(LOCAL_PATH)/recovery/root/system/lib64/vendor.sprd.hardware.boot@1.2.so:$(TARGET_COPY_OUT_RECOVERY)/root/system/lib64/vendor.sprd.hardware.boot@1.2.so \
    $(LOCAL_PATH)/recovery/root/init.recovery.ums9230_nico.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.ums9230_nico.rc \
    $(LOCAL_PATH)/recovery/root/init.recovery.ums9230_nico_go.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.ums9230_nico_go.rc \
    $(LOCAL_PATH)/recovery/root/ueventd.ums9230_nico.rc:$(TARGET_COPY_OUT_RECOVERY)/root/ueventd.ums9230_nico.rc \
    $(LOCAL_PATH)/recovery/root/ueventd.ums9230_nico_go.rc:$(TARGET_COPY_OUT_RECOVERY)/root/ueventd.ums9230_nico_go.rc

# Include all recovery kernel modules extracted from stock vendor_boot_a.img
PRODUCT_COPY_FILES += \
    $(call find-copy-subdir-files,*,$(LOCAL_PATH)/recovery/root/lib/modules,$(TARGET_COPY_OUT_VENDOR_RAMDISK)/lib/modules)

# Optional touchscreen firmware (e.g. novatek_tm_fw.bin for sprd-nt36xxx.ko)
# Pull from rooted stock Android: adb pull /vendor/firmware/novatek_tm_fw.bin recovery/root/vendor/firmware/
ifneq ($(wildcard $(LOCAL_PATH)/recovery/root/vendor/firmware/*),)
PRODUCT_COPY_FILES += \
    $(call find-copy-subdir-files,*,$(LOCAL_PATH)/recovery/root/vendor/firmware,$(TARGET_COPY_OUT_VENDOR_RAMDISK)/vendor/firmware) \
    $(call find-copy-subdir-files,*,$(LOCAL_PATH)/recovery/root/vendor/firmware,$(TARGET_COPY_OUT_VENDOR_RAMDISK)/lib/firmware) \
    $(call find-copy-subdir-files,*,$(LOCAL_PATH)/recovery/root/vendor/firmware,$(TARGET_COPY_OUT_RECOVERY)/root/vendor/firmware) \
    $(call find-copy-subdir-files,*,$(LOCAL_PATH)/recovery/root/vendor/firmware,$(TARGET_COPY_OUT_RECOVERY)/root/lib/firmware)
endif

# Default properties
PRODUCT_PROPERTY_OVERRIDES += \
    sys.usb.controller=musb-hdrc.1.auto \
    ro.sf.lcd_density=480 \
    ro.hardware=ums9230_nico \
    ro.board.platform=ums9230 \
    ro.boot.dynamic_partitions=true \
    ro.virtual_ab.enabled=true \
    ro.virtual_ab.compression.enabled=true
