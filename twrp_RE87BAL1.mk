#
# Copyright (C) 2026 The Android Open Source Project
#
# SPDX-License-Identifier: Apache-2.0
#

# Inherit from common AOSP config
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)

# Inherit TWRP common stuff
$(call inherit-product, vendor/twrp/config/common.mk)

# Inherit device configuration
$(call inherit-product, device/realme/RE87BAL1/device.mk)

# Device identifiers (verified from stock prop.default)
PRODUCT_NAME := twrp_RE87BAL1
PRODUCT_DEVICE := RE87BAL1
PRODUCT_MANUFACTURER := realme
PRODUCT_BRAND := realme
PRODUCT_MODEL := RMX3511

PRODUCT_GMS_CLIENTID_BASE := android-realme

PRODUCT_BUILD_PROP_OVERRIDES += \
    PRIVATE_BUILD_DESC="ums9230_nico_Natv-user 12 SP1A.210812.016 1209 release-keys"

BUILD_FINGERPRINT := realme/RMX3511/RE87BAL1:12/SP1A.210812.016/S.R.202505231816:user/release-keys
