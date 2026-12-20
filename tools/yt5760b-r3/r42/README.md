# YT5760B R42 hotspot test

Use only with OrangeFox R2 on the R41-HAL2 baseline with R37 boot. Android can change ext4 metadata during use. Set ANDROID_SERIAL for the target device and run check-app.ps1 from Android and the read-only recovery preflight before installation. If a hash changes, stop and compare with the baseline. Do not ignore a mismatch.

The R41-HAL2 driver exposed ap0 while WifiNative requested wlan0 for AP mode. Hostapd failed with "nl80211: Could not configure driver mode". R42 modifies only the Wi-Fi chip HAL executable. It uses driver-owned ap0 exclusively for AP mode and fails cleanly if missing or occupied. It never requests deletion of that interface. Station, P2P, scan settings, firmware, supplicant, hostapd, system and SELinux policy are unchanged. Low-latency mode stays off.

The installer verifies system and vendor and restricts writes to vendor. The full R25m rollback requires the R37-to-R21 boot rollback first and then the R42-to-R25m rollback in the same recovery session before rebooting. R25m is permissive. Check the current metadata before beginning rollback.

## R42 hardware results

OrangeFox R2 wrote one 16 MiB vendor range. Before writing, we verified the mount metadata and inode access-time differences from the packaged baseline and adjusted the temporary input checks and unchanged system digest. All 242 ranges passed. Vendor readback matched R42 and system, boot, recovery and vbmeta remained unchanged. Android booted with SELinux enforcing.

- The Pixel could not see the hotspot on either attempt. Android selected `ap0` both times. The previous driver-mode error disappeared. The driver selected channel 1, but hostapd stopped at automatic channel selection offload. Android reported frequency -1, no carrier and zero associated clients. DHCP for hotspot clients remains untested.
- The likely next fix is in the ACS result parser. MediaTek's `kalP2pIndicateAcsResult` emits primary and secondary frequencies (attributes 12 and 13). The Android 10 `driver_nl80211_event.c` handler requires channel numbers (attributes 1 and 2). Verify event delivery and conversion before changing the driver.
- WPA3-Personal passed on an SAE-only network with IPv4 and validated internet. Scans detected WPA3 on 2.4 and 5 GHz.
- Wireless Android Auto displayed a usable dashboard over 5 GHz Wi-Fi Direct. The MediaTek AVC hardware decoder stayed active through a nonempty background scan. This was a short test.

## Verification

The mock test exercises the compiled selection condition with eight interface availability and occupancy combinations. The image audit compares file contents and metadata with R41-HAL2. The offline rehearsal checks rejection of changed input, preflight, installation and return to R25m. See build.log, ap-test.log and rehearsal.log. Live acceptance requires a protected hotspot on ap0, Pixel association and DHCP, stopping and restarting the hotspot, then WPA3-only reconnection, background scans and hardware-decoded wireless projection.

The 158-second ACC test was on R41-HAL2. WLAN timeout and bt_drv blocked one attempt. The automatic retry recorded 162.43 s asleep with EINT 144 pending on wake, same boot ID and responsive touch. Repeat after any Wi-Fi service change.

## Ryzen rebuild

Use a fresh r42 directory alongside the verified r41hal2 tree. Copy the two original R32.*img staging files and R32.sha256 as HAL2.sha256, plus R25m.sha256, check41.py, validate.sh, mount39.sh, manifest.inc, meta.json, faster.py and elf/ from r41hal2. Create empty source, upper, work, merged, sys, ven and original directories. Run bash compile.sh to apply the patch in the overlay and compile the service. Unmount merged after compilation. Run python3 test_ap.py and bash build42.sh with SIGNING_KEY provided outside the repo. Use verify_local.py on Windows against the previous signed package set.
