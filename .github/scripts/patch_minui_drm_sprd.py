#!/usr/bin/env python3
"""
Patch TWRP 12.1 bootable/recovery/minuitwrp/graphics_drm.cpp for Unisoc ums9230 sprd-drm:
1. Change DEFAULT_NUM_LMS from 2 (Qualcomm SDE dual-layer-mixer split) to 1 so the
   full 1080x2408 framebuffer is presented on a single primary plane.
2. Add legacy KMS drmModeSetCrtc fallback in drm_blank() and update_plane_fb()
   whenever drmModeAtomicCommit fails (matching stock librecovery_ui.so behavior).
3. Print diagnostic CRTC/plane/connector/fb_id details on failure for /tmp/recovery.log.
"""

import sys
from pathlib import Path


def patch_graphics_drm(path: Path) -> None:
    src = path.read_text()
    orig = src

    # 1. Single layer mixer (avoid splitting 1080px width into two 540px planes)
    old_lms = "#define DEFAULT_NUM_LMS 2"
    new_lms = "#define DEFAULT_NUM_LMS 1"
    if old_lms in src:
        src = src.replace(old_lms, new_lms, 1)
    elif new_lms not in src:
        raise RuntimeError("Could not find DEFAULT_NUM_LMS define in graphics_drm.cpp")

    # 2. Legacy drmModeSetCrtc fallback in drm_blank()
    old_blank = """  if (!ret) {
    printf("Atomic Commit succeed");
    current_blank_state = blank;
  } else {
    printf("Atomic Commit failed, rc = %d\\n", ret);
  }"""
    new_blank = """  if (!ret) {
    printf("Atomic Commit succeed\\n");
    current_blank_state = blank;
  } else {
    printf("Atomic Commit failed, rc = %d (crtc=%u conn=%u plane=%u fb=%u %ux%u); trying drmModeSetCrtc\\n",
           ret, main_monitor_crtc->crtc_id, main_monitor_connector->connector_id,
           plane_res[0].plane->plane_id, drm_surfaces[current_buffer]->fb_id,
           main_monitor_crtc->mode.hdisplay, main_monitor_crtc->mode.vdisplay);
    int lret = 0;
    if (blank) {
      lret = drmModeSetCrtc(drm_fd, main_monitor_crtc->crtc_id, 0, 0, 0, nullptr, 0, nullptr);
    } else {
      lret = drmModeSetCrtc(drm_fd, main_monitor_crtc->crtc_id,
                            drm_surfaces[current_buffer]->fb_id, 0, 0,
                            &main_monitor_connector->connector_id, 1,
                            &main_monitor_crtc->mode);
    }
    if (!lret) {
      printf("drmModeSetCrtc fallback succeed (blank=%d)\\n", blank ? 1 : 0);
      current_blank_state = blank;
    } else {
      printf("drmModeSetCrtc fallback failed, rc = %d\\n", lret);
    }
  }"""
    if old_blank not in src:
        if "drmModeSetCrtc fallback succeed" not in src:
            raise RuntimeError("Could not find drm_blank Atomic Commit block in graphics_drm.cpp")
    else:
        src = src.replace(old_blank, new_blank, 1)

    # 3. Legacy drmModeSetCrtc fallback in update_plane_fb()
    old_flip = """  if (ret)
    printf("Atomic commit failed ret=%d\\n", ret);"""
    new_flip = """  if (ret) {
    printf("Atomic commit failed ret=%d; trying drmModeSetCrtc fallback\\n", ret);
    int lret = drmModeSetCrtc(drm_fd, main_monitor_crtc->crtc_id,
                              drm_surfaces[current_buffer]->fb_id, 0, 0,
                              &main_monitor_connector->connector_id, 1,
                              &main_monitor_crtc->mode);
    if (lret)
      printf("drmModeSetCrtc flip fallback failed ret=%d\\n", lret);
  }"""
    if old_flip not in src:
        if "drmModeSetCrtc flip fallback failed" not in src:
            raise RuntimeError("Could not find update_plane_fb Atomic commit block in graphics_drm.cpp")
    else:
        src = src.replace(old_flip, new_flip, 1)

    if src == orig:
        print(f"Already patched: {path}")
    else:
        path.write_text(src)
        print(f"Successfully patched: {path}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path/to/graphics_drm.cpp>", file=sys.stderr)
        raise SystemExit(2)
    patch_graphics_drm(Path(sys.argv[1]))
