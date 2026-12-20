# Offline startup review against R32B revision 8

Base 94ad70b. No device or live revision 8 logs were used. The R27–R30 dmesg files show the same missing imports and invalid swappiness request. The R30 permission denials match paths and commands still present in the revision 8 images. The edits are candidates for the current board and image layout only.

## Candidate

- Remove two failing relative imports in yt-project.rc and merged_hal_service.rc. R30 shows init parsing the correct absolute USB script via the active ODM script and the power HAL script through /vendor/etc/init. The candidate keeps those paths, USB rules, HAL services and modem import order intact.
- Remove five imports of absent scripts from the ODM file. These are FWUpgradeInit.rc, both AEE scripts, init.volte.rc and init.mal.rc. The active init.volte_imsm_93.rc and one-second modem delay remain intact. Revisit these omissions if the optional components return.
- Remove the rejected global swappiness write of 150. The Lineage 4.19.325 kernel sysctl table uses a 0–100 range. R30 logged Invalid argument. Leave the kernel setting alone and preserve the three memory cgroup values of 100, lz4 and swapon_all.
- Drop mkdir and chmod requesting mode 0777 on /mnt/media_rw/internal_sdcard. R30 audit 5 shows create denied. The board fstab uses sdcard1 and usbotg and contains no internal_sdcard mount. No directory is deleted.
- Drop the denied legacy mkdir for /data/misc/log. R30 audit 24 shows setattr denied. The current logging configuration uses /data/misc/logd. Do not modify log files or grant new access.

## Checks

Place review.py in a disposable directory with revision 8 system and vendor images mounted read-only with noload,nodev,nosuid,noexec at sys and ven. Set POLICY_BIN to the host tool directory. Run python3 review.py with assertions enabled. It pins the policy and input scripts, checks the mount and import assumptions, verifies ten denied permission combinations and writes only scratch copies below candidate. Both original and proposed files passed host_init_verifier. This parser does not test actual hardware or service behavior.

Candidate SHA-256 values

- sys/odm/yt5760b-init.ac8257.rc 23fcf402f42d91a592b62de5e8e0a361c9694b8e3f4ccc952963b6506ca0e1f4
- sys/odm/yt-project.rc a18e435708d7adc334f6d18500136d28e0f529c250aebb6408557a8a19ee0ee4
- ven/etc/init/merged_hal_service.rc f14f83ce8990248c011def30a8f86470231cf57ffb3e03efe84e4b419e121789
- ven/etc/init/hw/init.ago.rc 062983dfd5ab0382b52b1eb86d64b3692ee29e11a05d3ec0018c57cea3ff9570

## Deferred

Keep the eMMC sw_wp_en request under investigation. A denied debugfs operation is insufficient evidence to change storage protection. USB controller EBUSY requires event ordering evidence. Missing CPU properties and update_verifier_nonencrypted need separate build configuration checks. The host tool also flagged parse_apex_configs in the unchanged root init.rc. Do not remove that command on host-tool evidence alone.

Future checks should cover boot logs, logging, storage access, zram, USB ADB, power HAL, cellular service and ACC resume. No startup improvement is established.
