# R41-HAL2 for YT5760B

This is a separate, cumulative OrangeFox R2 test candidate. It starts from R39 volume with the R37 boot image. Do not layer this ZIP over R40 or the first R41 candidate. Use check-app.ps1 from the output directory in Android first, then the read-only partition preflight in recovery. A mismatch means stop. The install changes system and vendor. For a full return to R25m from this candidate, apply the R37 to R21 boot rollback first and then the R41-HAL2 to R25m rollback in the same recovery session before rebooting. R25m returns to permissive SELinux.

## What the versions mean

Android 10 here consumes chip HAL 1.3, supplicant 1.2 and hostapd 1.1. The chip service retains the legacy executable name and calls the board's 32-bit libwifi-hal. The 64-bit hotspot service uses nl80211 and the MediaTek driver command library. Its standard interface replaces the obsolete private MediaTek hostapd 2.0 declaration. Private clients could regress. The vendor image retains the R41 supplicant backport. The system image, firmware, driver, scan scheduling, country configuration and enforcing policy are unchanged from R41.

The chip HAL maps the legacy 0x80000000 bit to P2P MAC randomization. Android WifiManager uses the same number for Easy Connect in a separate mask. SupplicantStaIfaceHal checks KeyMgmtMask.DPP, SAE, OWE and SUITE_B_192 separately. The module has an external authentication callback and OWE code. Only a live association and provisioning test can confirm these paths. Hostapd 1.1 adds channel selection controls and does not establish WPA3 hotspot support.

The driver feature list omits NAN (0x40), both RTT modes (0x80 and 0x100) and latency control (0x40000000). The legacy library does not install wifi_set_latency_mode. The private gaming path can change scans, so it remains unused.

## Reproduce

Use a fresh r41hal2 sibling of r41 with the original R41 staged R32.*img pair and R32.sha256 copied as R41.sha256. Copy meta.json, R25m.sha256, faster.py, mount39.sh, manifest.inc, check41.py and validate.sh from that workspace. Create empty source, sys, ven, original, upper, work and merged directories. Extract Ubuntu patchelf 0.18.0-1.4build1 in elf (deb SHA256 dd6cde91e0a77a73335a93a4ce41801f21dac36d2158539093c241e46e11b9fc). Run bash compile.sh once on a clean overlay, unmount merged, then run bash build-hal.sh with SIGNING_KEY supplied privately. The embedded RUNPATH limits the VNDK 29 dependencies to these services without relying on environment variables during a security transition. Run verify_local.py in the Windows output directory as for R41.

## On-unit checks still pending

Check enforcing mode, service registration and linker errors. Test WPA2, WPA3-only, Enhanced Open and Easy Connect individually. Check hotspot start and stop, then Wi-Fi Direct projection with the Pixel during periodic scans and after ACC wake. Offline checks cannot verify radio operation.

## Hardware results

The first R41-HAL image stalled because the vendor linker could not load libcgrouprc.so. HAL2 packages a private copy for both architectures. WPA3-only association, IPv4, network validation, repeated scans and hardware-decoded wireless Android Auto worked on the test unit with SELinux enforcing. The hotspot failed when hostapd tried wlan0 instead of the available ap0. R42 targets that failure. Tests on HAL2 do not establish R42 compatibility.

The R38 and R39 preflight scripts use ANDROID_SERIAL to select the target. Set that environment variable to the verified unit serial before running them.
