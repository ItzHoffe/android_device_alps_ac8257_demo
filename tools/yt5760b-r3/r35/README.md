# R35 hardware AVC and GNSS test

Use OrangeFox R2 with verified R34 system and vendor. Run the read-only preflight with system, vendor and userdata unmounted. Stop if ext4 metadata or any input hash differs. Compare affected ranges with the build baseline before proceeding. The install and rollback write only system and vendor. R25m rollback requires complete R35 images and restores the older permissive policy. It cannot repair arbitrary partial writes or revert Android settings.

## Scope

* The R34 projection activity showed solid green while Wi-Fi Direct, Vcodec and CMDQ counters advanced. Its RenderThread was denied GED GE_ALLOC. Add the single 0x6764 ioctl to untrusted_app on proc_ged alongside existing GE_GET and GE_SET. The rule covers other apps in that domain. No generic property, device directory or debugfs grants. Hardware codec selection, kernel, graphics libraries and codec XML stay unchanged.
* Request Android NTP assistance on interactive GNSS start at most once per ten minutes. While active, a high-rate foreground acquisition with no satellite or valid position reports for 45 seconds can restart navigation once. Handler uptime does not wake the unit. Stop cancels the callback. Emergency, ignored-settings, background and screen-off cases are excluded. Check ytGpsRecoveries in dumpsys location. Weak signals and missing antenna power need separate investigation if status continues without a fix.
* The first Android startup enables automatic network time once via Settings.Global and records yt5760b_network_time_initialized. Later manual choices are honored. Time zone stays unchanged. An internet connection is required to fetch NTP time. Rollback does not clear these settings.

## Offline build

Use the R34 staging procedure with a fresh r35 directory and verified R34 copies. Mount the matching source read-only at source, link tree to source and create the writable merged overlay. Reuse r34/framework.sh, cmds, dexcheck.py and manifest.inc. Copy r34/patch.py as base34.py. Run bash framework.sh, python3 test.py and bash build.sh with SIGNING_KEY defined locally. Verify the three ZIPs with verify_local.py from outputs/YT5760B-R35 next to the R34 and R25 outputs. The signature authenticates the SHA-256 manifest.

## Live checks pending

Verify enforcing mode and clock correction on an internet-connected network. Confirm OMX.MTK.VIDEO.DECODER.AVC remains selected, check the actual dashboard and watch for new denials. Measure first fix outdoors, GPS release on ACC OFF and reacquisition after same-boot wake. No installation was performed during preparation.
