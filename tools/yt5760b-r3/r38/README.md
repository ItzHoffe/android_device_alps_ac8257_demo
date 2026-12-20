# YT5760B R38 projection test

This is a device-specific update from R37 with its boot companion already installed. No boot image is required for the forward update. The two changed files are /odm/yt5760b-init.ac8257.rc inside system and /vendor/etc/init/hw/init.ac8257.rc inside vendor. The former is imported by /init.rc line 10 and runs during post-fs-data. Both set /dev/sw_sync to mode 0660, owner 10093, group graphics. The app opened 20 timelines under this ownership during R37 testing. The initial green screen changed to a working dashboard using OMX.MTK.VIDEO.DECODER.AVC with SELinux enforcing. The new rules still need validation from a fresh boot.

## Scope and order

1. From Android, run check-app.ps1 before recovery. This check is separate because the recovery ZIP does not mount userdata. The numeric owner is the observed user 0 OpenHeadunit UID on this installation. A wipe or app reinstall can change or reassign that UID. Do not use this build with another assignment. Recheck after package changes.
2. Verify OrangeFox.sha256 against OrangeFox.sig using the R25 public key and check each ZIP hash. Use OrangeFox R2 with system, vendor and userdata unmounted and RAM staging. Run the R38 preflight. Stop on any mismatch, including ordinary mount metadata changes, and compare the affected ranges to R37. The signed install ZIP checks all 242 input ranges, verifies payloads and writes only the changed system and vendor ranges. It checks the R37 boot and existing vbmeta without writing either.
3. For a full rollback, restore the included R21 boot via the R37 boot rollback first. Then apply the R38 to R25m rollback in the same recovery session. The latter requires the R21 boot digest. R25m uses permissive SELinux. These packages do not roll back userdata, repair arbitrary partial writes or revert OrangeFox.
4. After a normal R38 boot, verify enforcing, the node owner and mode, a fresh wireless projection session and another after ACC wake. Check hardware decoding and the physical dashboard. Do not change node permissions during this test.

## GPS investigation

Stock V7-post-rollback-diagnostics/stock-dmesg.txt reports host LNA control on GPIO 91. The R37 kernel AC8257 device tree defines high and low states on GPIO 91. WMT selects the host LNA state when GNSS starts. The pinctrl driver prints mode, direction, output and input first. The R37 sample 091: 0111 is GPIO output with both latch and input high. Earlier LineageOS and stock logs also report the shared FM/GPS VCN28 regulator being enabled. These are control signals and log messages. They do not measure antenna bias at the connector.

R37 outdoors recorded 287 status messages over 305 seconds, one satellite at peak, peak C/N0 26.1 dB-Hz, no ephemeris, no fixes, one time injection and no receiver restart. No valid stock satellite count under identical conditions was available. A weak signal path, antenna bias fault, interference and incomplete vendor reporting remain possible. No blind voltage or GPIO changes. Next compare a known-good compatible antenna in the same position with the same software. If still limited, compare raw receiver status against Android and have antenna bias checked against the board specification.

## Offline build

Stage verified copies of R37 R32.system.img and R32.vendor.img in r38 alongside r37 on Ryzen. Copy meta.json, manifest.inc and faster.py from R37. Create empty sys, ven, original and source directories. With the signing key path in SIGNING_KEY run bash build.sh. The helper and parent directories match R37. Run verify_local.py alongside the transferred ZIPs and boot rollback with R37 and R25 sibling output folders.
