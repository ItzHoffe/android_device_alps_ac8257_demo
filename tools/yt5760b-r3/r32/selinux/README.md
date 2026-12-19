# Offline SELinux review after R32

R31 was the latest installed build. The R32 folder contains a control capture from R31. There are no live R32 denials in this review. A folder number in access.tsv identifies the saved evidence, not proof of the installed version.

## Results

The saved R26 through R31 traces yielded 119 unique source, target, class and operation combinations. R32 still denies 93 at the base rule level. The other 26 have a matching allow rule, which does not establish access to a specific ioctl or an object with a different label. Counts are historical. The recent R31 logs cover only a small portion of the boot. No runtime policy was changed.

The separate candidate compiled with all neverallow checks active, no permissive domains and 220 passing assertions. The compiled diff contained exactly these additions.

| Source | Target and operation | Evidence |
| --- | --- | --- |
| bootanim | gpu_device directory search | Repeated failure traversing dri. The process already has GPU node access. |
| camhal3lite | gpu_device character file map | Repeated mmap denial at renderD128. The process already has read, write, open and ioctl. Mapping applies to devices sharing this label. |
| mtk_hal_camera | atc_backcar_prop file map | HAL already has read and open. The type covers runtime.backcar.status, runtime.backcar.type and runtime.arm2.finish. |

None of these is proven to cause the projection crash or GPS failure. Validate individually on hardware before integration. No reverse camera is fitted on the test unit.

## Held for diagnosis

- GPS socket denials in R26 used system_data_file. The current policy has agpsd_data_file mappings for the named SUPL sockets and directory. Both daemons have socket write on that type. Verify actual runtime labels and ownership before proposing a relabel. The vendor init mkdir for /data/gps_mnl encounters a generic directory setattr denial. The R32 mnld binary references /data/vendor/gps. No vendor bin or lib reference to the old path was found in the scan. Do not grant general directory access.
- The ACC ART lock and codec fork rules are present in R32. Do not grant the ACC helper kernel log writes or give the codec generic property access. The clock_nanosleep rule is part of seccomp.
- R30 graphics logs contain GED 0x6700 (LOG_BUF_GET) and 0x6709 (EVENT_NOTIFY) for system_app, platform_app and surfaceflinger, and 0x6700 for hal_graphics_composer_default. R32's base ioctl allows do not cover those command IDs in the extended rules. No new app-wide driver access is proposed.
- Audio HAL boot-mode reads and writes to audioserver pipes warrant correlation with an actual routing or playback failure. R31 local playback succeeded. No Bluetooth denial in the saved traces establishes the cause of the recurring controller interrupts.

## Recheck

Place candidate.cil in the audit subdirectory of the existing R32 staging directory, export R as the absolute staging path and run verify.sh from the Q source root. The script uses R32 policy inputs and prebuilt tools, and does not build an install ZIP. The expected candidate SHA-256 is c0c415eb4d12ad31af024e3d0695851069988b058efe078fb24133a6efefd517.
