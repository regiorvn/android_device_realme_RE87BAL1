#!/usr/bin/env python3
"""
Targeted patch for TeamWin android_system_vold (android-12.1) for RE87BAL1 / ums9230_nico.

Root cause observed on RMX3511T2_13.F.89 (v1.13-twrp-12.1):
- Stock fstab uses `fileencryption=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized`
  with NO `wrappedkey` flag.
- In FsCrypt.cpp:
  1) `if (options->version == 1 || !retry)` skips syncing `options->use_hw_wrapped_key`
     from `fstab_default` on FBE v2 initial attempts.
  2) On `install_storage_key()` failure, `if (retry)` flips `options.use_hw_wrapped_key`
     to `true` and retries via `exportWrappedStorageKey()` (Trusty Cmd 24 EXPORT_KEY),
     which fails with KM_ERROR_INVALID_KEY_BLOB (-33, "Blob is modified").
- In KeyStorage.cpp:
  `mkdir("/tmp/keymaster_key_blob/", 0700)` logs spurious EEXIST on every call.
- In KeyUtil.cpp:
  Add diagnostic logging on `FS_IOC_ADD_ENCRYPTION_KEY` failure (errno, spec type, raw_size, flags).
"""

import os
import sys


def replace_once(path: str, old: str, new: str, label: str) -> None:
    with open(path, "r", encoding="utf-8") as f:
        src = f.read()
    if new in src:
        print(f"[already patched] {path}: {label}")
        return
    count = src.count(old)
    if count != 1:
        raise RuntimeError(
            f"Expected exactly 1 match for {label} in {path}, found {count}"
        )
    with open(path, "w", encoding="utf-8") as f:
        f.write(src.replace(old, new, 1))
    print(f"[patched] {path}: {label}")


def patch_vold(vold_dir: str) -> None:
    fscrypt = os.path.join(vold_dir, "FsCrypt.cpp")
    keystorage = os.path.join(vold_dir, "KeyStorage.cpp")
    keyutil = os.path.join(vold_dir, "KeyUtil.cpp")

    # 1) Always initialize use_hw_wrapped_key from fstab_default (including FBE v2).
    replace_once(
        fscrypt,
        """    if (options->version == 1 || !retry) {
        options->use_hw_wrapped_key =
            GetEntryForMountPoint(&fstab_default, DATA_MNT_POINT)->fs_mgr_flags.wrapped_key;
    }""",
        """    options->use_hw_wrapped_key =
        GetEntryForMountPoint(&fstab_default, DATA_MNT_POINT)->fs_mgr_flags.wrapped_key;
    LOG(INFO) << "fscrypt data options: version=" << options->version
              << " flags=" << options->flags
              << " use_hw_wrapped_key=" << options->use_hw_wrapped_key;""",
        "always sync use_hw_wrapped_key from fstab",
    )

    # 2) Never flip into wrappedkey mode when fstab does not declare wrappedkey.
    replace_once(
        fscrypt,
        """    if (!install_storage_key(DATA_MNT_POINT, options, device_key, &device_policy)) {
        if (retry) {
            printf("Trying %s wrappedkey\\n", options.use_hw_wrapped_key ? "without" : "with");
            GetEntryForMountPoint(&fstab_default, DATA_MNT_POINT)->fs_mgr_flags.wrapped_key =
                options.use_hw_wrapped_key = !options.use_hw_wrapped_key;
            retry = false;
            goto install;
        }
        return false;
    }""",
        """    LOG(INFO) << "install_storage_key(DE): version=" << options.version
              << " flags=" << options.flags
              << " use_hw_wrapped_key=" << options.use_hw_wrapped_key
              << " device_key_size=" << device_key.size();
    if (!install_storage_key(DATA_MNT_POINT, options, device_key, &device_policy)) {
        if (retry && options.use_hw_wrapped_key) {
            printf("Trying without wrappedkey\\n");
            GetEntryForMountPoint(&fstab_default, DATA_MNT_POINT)->fs_mgr_flags.wrapped_key =
                options.use_hw_wrapped_key = false;
            retry = false;
            goto install;
        }
        LOG(ERROR) << "install_storage_key(DE) failed (wrappedkey retry suppressed when not in fstab)";
        return false;
    }""",
        "suppress bogus wrappedkey retry when not in fstab",
    )

    # 3) Silence benign EEXIST on /tmp/keymaster_key_blob/.
    replace_once(
        keystorage,
        """    if (TEMP_FAILURE_RETRY(mkdir(temp_dir.c_str(), 0700)) == -1) {
        PLOG(ERROR) << "key mkdir " << temp_dir;
    }""",
        """    if (TEMP_FAILURE_RETRY(mkdir(temp_dir.c_str(), 0700)) == -1 && errno != EEXIST) {
        PLOG(ERROR) << "key mkdir " << temp_dir;
    }""",
        "ignore EEXIST on /tmp/keymaster_key_blob/",
    )

    # 4) Log ioctl details if FS_IOC_ADD_ENCRYPTION_KEY fails.
    replace_once(
        keyutil,
        """    if (ioctl(fd, FS_IOC_ADD_ENCRYPTION_KEY, arg) != 0) {
        PLOG(ERROR) << "Failed to install fscrypt key to " << mountpoint;
        return false;
    }""",
        """    if (ioctl(fd, FS_IOC_ADD_ENCRYPTION_KEY, arg) != 0) {
        PLOG(ERROR) << "Failed to install fscrypt key to " << mountpoint
                    << " (type=" << arg->key_spec.type
                    << " raw_size=" << arg->raw_size
                    << " flags=" << arg->__flags << ")";
        return false;
    }""",
        "log FS_IOC_ADD_ENCRYPTION_KEY failure details",
    )

    # 5) Create the "fscrypt" session keyring on demand if missing (ENOKEY).
    # On v1.14, FS_IOC_ADD_ENCRYPTION_KEY succeeded (key installed in fscrypt-dm-10),
    # then installProvisioningKey() failed with "Unable to find device keyring: Required key not available".
    replace_once(
        keyutil,
        """static bool fscryptKeyring(key_serial_t* device_keyring) {
    *device_keyring = keyctl_search(KEY_SPEC_SESSION_KEYRING, "keyring", "fscrypt", 0);
    if (*device_keyring == -1) {
        PLOG(ERROR) << "Unable to find device keyring";
        return false;
    }
    return true;
}""",
        """static bool fscryptKeyring(key_serial_t* device_keyring) {
    *device_keyring = keyctl_search(KEY_SPEC_SESSION_KEYRING, "keyring", "fscrypt", 0);
    if (*device_keyring == -1 && errno == ENOKEY) {
        *device_keyring = add_key("keyring", "fscrypt", nullptr, 0, KEY_SPEC_SESSION_KEYRING);
        if (*device_keyring != -1) {
            LOG(INFO) << "Created missing fscrypt device keyring " << *device_keyring;
            return true;
        }
    }
    if (*device_keyring == -1) {
        PLOG(ERROR) << "Unable to find device keyring";
        return false;
    }
    return true;
}""",
        "create missing fscrypt session keyring on demand",
    )

    # 6) Do not fail installKey() after FS_IOC_ADD_ENCRYPTION_KEY already succeeded
    # if optional session-keyring caching fails.
    replace_once(
        keyutil,
        """    if (!installProvisioningKey(key, ref, arg->key_spec)) return false;
    return true;""",
        """    if (!installProvisioningKey(key, ref, arg->key_spec)) {
        LOG(WARNING) << "installProvisioningKey failed for " << ref
                     << "; continuing because FS_IOC_ADD_ENCRYPTION_KEY succeeded";
    }
    return true;""",
        "make installProvisioningKey non-fatal after FS_IOC_ADD_ENCRYPTION_KEY succeeds",
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path/to/system/vold>", file=sys.stderr)
        raise SystemExit(2)
    patch_vold(sys.argv[1])
