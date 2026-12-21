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

# Boot control HAL
PRODUCT_PACKAGES += \
    android.hardware.boot@1.1-impl \
    android.hardware.boot@1.1-impl.recovery \
    android.hardware.boot@1.1-service \
    android.hardware.boot@1.2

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

# Copy recovery configs & modules into vendor_boot ramdisk
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/recovery/root/first_stage_ramdisk/fstab.ums9230_nico:$(TARGET_COPY_OUT_VENDOR_RAMDISK)/first_stage_ramdisk/fstab.ums9230_nico \
    $(LOCAL_PATH)/recovery/root/first_stage_ramdisk/fstab.ums9230_nico_go:$(TARGET_COPY_OUT_VENDOR_RAMDISK)/first_stage_ramdisk/fstab.ums9230_nico_go \
    $(LOCAL_PATH)/recovery/root/system/etc/recovery.fstab:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/recovery.fstab \
    $(LOCAL_PATH)/recovery/root/system/etc/recovery.tmpfsdata.fstab:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/recovery.tmpfsdata.fstab \
    $(LOCAL_PATH)/recovery/root/system/etc/mke2fs.conf:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/mke2fs.conf \
    $(LOCAL_PATH)/recovery/root/system/etc/twrp.flags:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/twrp.flags \
    $(LOCAL_PATH)/recovery/root/system/bin/create_splloader_dual_slot_byname_path.sh:$(TARGET_COPY_OUT_RECOVERY)/root/system/bin/create_splloader_dual_slot_byname_path.sh \
    $(LOCAL_PATH)/recovery/root/system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so:$(TARGET_COPY_OUT_RECOVERY)/root/system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so \
    $(LOCAL_PATH)/recovery/root/system/lib64/hw/android.hardware.fastboot@1.1-impl.so:$(TARGET_COPY_OUT_RECOVERY)/root/system/lib64/hw/android.hardware.fastboot@1.1-impl.so \
    $(LOCAL_PATH)/recovery/root/system/lib64/vendor.sprd.hardware.boot@1.2.so:$(TARGET_COPY_OUT_RECOVERY)/root/system/lib64/vendor.sprd.hardware.boot@1.2.so \
    $(LOCAL_PATH)/recovery/root/init.recovery.ums9230_nico.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.ums9230_nico.rc \
    $(LOCAL_PATH)/recovery/root/init.recovery.ums9230_nico_go.rc:$(TARGET_COPY_OUT_RECOVERY)/root/init.recovery.ums9230_nico_go.rc \
    $(LOCAL_PATH)/recovery/root/ueventd.ums9230_nico.rc:$(TARGET_COPY_OUT_RECOVERY)/root/ueventd.ums9230_nico.rc \
    $(LOCAL_PATH)/recovery/root/ueventd.ums9230_nico_go.rc:$(TARGET_COPY_OUT_RECOVERY)/root/ueventd.ums9230_nico_go.rc

# Include all recovery kernel modules extracted from stock vendor_boot_a.img
PRODUCT_COPY_FILES += \
    $(call find-copy-subdir-files,*,$(LOCAL_PATH)/recovery/root/lib/modules,$(TARGET_COPY_OUT_VENDOR_RAMDISK)/lib/modules)

# Default properties
PRODUCT_PROPERTY_OVERRIDES += \
    sys.usb.controller=musb-hdrc.0.auto \
    ro.sf.lcd_density=480 \
    ro.hardware=ums9230_nico \
    ro.board.platform=ums9230 \
    ro.boot.dynamic_partitions=true \
    ro.virtual_ab.enabled=true \
    ro.virtual_ab.compression.enabled=true
