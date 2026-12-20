# YT5760B R42 hotspot test

Use only with OrangeFox R2 on the R41-HAL2 baseline with R37 boot. This candidate is offline only. Android can change ext4 metadata during use. Run check-app.ps1 from Android and the read-only recovery preflight before installation. If a hash changes, stop and compare with the baseline. Do not ignore a mismatch.

The R41-HAL2 driver exposed ap0 while WifiNative requested wlan0 for AP mode. Hostapd failed with "nl80211: Could not configure driver mode". R42 modifies only the Wi-Fi chip HAL executable. It uses driver-owned ap0 exclusively for AP mode and fails cleanly if missing or occupied. It never requests deletion of that interface. Station, P2P, scan settings, firmware, supplicant, hostapd, system and SELinux policy are unchanged. Low-latency mode stays off.

The installer verifies system and vendor and restricts writes to vendor. The full R25m rollback requires the R37-to-R21 boot rollback first and then the R42-to-R25m rollback in the same recovery session before rebooting. R25m is permissive. Check the current metadata before beginning rollback.

## Verification

The mock test exercises the compiled selection condition with eight interface availability and occupancy combinations. The image audit compares file contents and metadata with R41-HAL2. The offline rehearsal checks rejection of changed input, preflight, installation and return to R25m. See build.log, ap-test.log and rehearsal.log. Live acceptance requires a protected hotspot on ap0, Pixel association and DHCP, stopping and restarting the hotspot, then WPA3-only reconnection, background scans and hardware-decoded wireless projection.

The 158-second ACC test was on R41-HAL2. WLAN timeout and bt_drv blocked one attempt. The automatic retry recorded 162.43 s asleep with EINT 144 pending on wake, same boot ID and responsive touch. Repeat after any Wi-Fi service change.

## Ryzen rebuild

Use a fresh r42 directory alongside the verified r41hal2 tree. Copy the two original R32.*img staging files and R32.sha256 as HAL2.sha256, plus R25m.sha256, check41.py, validate.sh, mount39.sh, manifest.inc, meta.json, faster.py and elf/ from r41hal2. Create empty source, upper, work, merged, sys, ven and original directories. Run bash compile.sh to apply the patch in the overlay and compile the service. Unmount merged after compilation. Run python3 test_ap.py and bash build42.sh with SIGNING_KEY provided outside the repo. Use verify_local.py on Windows against the previous signed package set.
