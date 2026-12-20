# YT5760B R43 hotspot channel selection

R42 selected ap0 but the Pixel could not see the hotspot. The MediaTek driver reported automatic channel selection in MHz. Android 10 hostapd expected channel numbers and dropped the result.

R43 accepts both report formats, converts valid primary and secondary frequencies, and accepts a zero secondary frequency for a single channel. It also checks the correct attribute before reading the second VHT segment. The driver still chooses the channel. The patch does not change country rules, scanning, station authentication or Wi-Fi Direct.

## Build and verification

Use the existing private Ryzen build layout with the R42 inputs, R25m images, signing environment and device-specific OrangeFox metadata. Create an r43 directory alongside r42. Copy the two R42 R32.*img staging files and copy R32.sha256 as R42.sha256. Bring over R25m.sha256, check41.py, validate.sh, mount39.sh, manifest.inc, meta.json, faster.py and elf/ from r42. Create empty source, upper, work, merged, sys, ven and original directories.

Run bash compile.sh against the prepared LineageOS source image in a fresh overlay, then python3 test_acs.py while merged is mounted. Unmount merged and run bash build43.sh with SIGNING_KEY supplied externally. Run verify_local.py alongside the signed packages on Windows with the R42 package set and boot rollback available.

All ten ACS checks passed. The vendor file audit found only bin/hw/hostapd changed. The OrangeFox installer writes three vendor ranges. The offline rehearsal verified R43 and the return to R25m byte for byte. Keep the companion boot rollback available. The install guard requires exact baseline hashes including ext4 mount metadata.
