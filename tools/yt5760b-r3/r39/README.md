# YT5760B R39 GPS test

From R38 with the R37 boot companion. No on-unit validation yet. The installer targets system and vendor. Keep the existing boot, recovery, vbmeta and userdata. Before installation run check-app.ps1 in Android to verify the inherited OpenHeadunit UID 10093 and enforcing state. Stop if the UID has changed. Check the signed manifest and use the read-only OrangeFox R2 preflight with RAM staging and data, system and vendor unmounted. R38 boot activity can change filesystem metadata. Investigate any input mismatch before writing.

For a full R25m rollback apply the R37-to-R21 boot rollback first, then the R39-to-R25m system/vendor rollback in the same recovery session. R25m uses permissive SELinux. These packages require their exact input and cannot recover arbitrary partial writes or roll back user settings.

## GPS

R38 denied vendor_init setattr on inode 1359918, /data/misc/gps. Its gps system 0770 state already matched. Remove the redundant mkdir in both init copies. The receiver uses /data/vendor/gps with gps_data_file. No changes to userdata labels. The active ODM script passes host_init_verifier. The alternate vendor script has inherited parser errors including chmod, mknod and user directives. Its only change is the same mkdir removal.

mtk_agpsd was denied default_prop read. The two legacy ro.mtk keys in props39 occur in the factory binary and otherwise fall through to default_prop. Give the service read access to these exact names under a dedicated type. No default_prop grant, property writes, synthetic values or GPS power changes. The audit line lacks the key name, so verify both denials after a fresh boot. Check for any new denials and test airplane mode and GNSS acquisition. No permissive domains detected. 331 baseline permission checks unchanged.

Five minutes of R38 open sky gave 294 status messages, peak two satellites, peak C/N0 27.4 dB-Hz, no ephemeris or position, one time injection and no receiver restart. R37 peaked at one. The counter tracks info.mSvCount directly. SHA-256 matched the saved stock vendor audit image for mnld, mtk_agpsd, libmnl.so, gps.default.so, vendor.mediatek.hardware.gnss@1.1-impl.so and agps_profiles_conf2.xml. GPIO 91 was high and mnld opened /dev/stpgps. This does not establish antenna connector voltage. Collect raw receiver GSV counts if available alongside Android reports. If both are low, repeat with a known-good compatible external antenna at the same spot and check the feed against board specifications. A stock comparison under the same conditions is still missing.

## Volume

Saved XYAuto dumps in YT5760B-V7-N4-camera/audio.txt and YT5760B-V7-power-v6/audio-idle.txt both show STREAM_MUSIC maximum 63, headphone 30. NewkeypadMonitor sends the stream maximum to Audio1701Settings. Stock libadau adau_vol branches on maximum and has different slopes below and above 50 for a maximum of 63. R22-DSP/live/media-001427.txt reports maximum 15, headphone 7. Slider fractions 30/63 and 42/63 correspond to about 7/15 and 10/15. Factory UI scaling may differ.

R38 and R39 yt5760b-media.jar SHA-256 is 9166a06607a5d750afc0bc117a3f91b295042d3dae8a8120b63dd825233a5bd3. R22Audio follows the media index and mute. At 10/15 Android applies its media curve plus DSP gain 2/3 of the captured tone limit 0x000ec1ce. At 15/15 it reaches that limit. The factory slider position of the captured tone is unknown. Matched low-level playback on the same route is needed to compare actual loudness. No gain changes.

## Rebuild on Ryzen

Start with fresh R38 R32.system.img and R32.vendor.img copies in a sibling r39 directory. Use R38 meta.json, manifest.inc and faster.py, R37 checks36.py and checks37.py, and the same parent build tree. Create empty sys, ven, original and source directories, link tree to source and run bash build.sh with SIGNING_KEY pointing to the protected DER signing key. OrangeFox.sha256 has a detached signature. Run verify_local.py alongside the transferred ZIPs and boot rollback with R38 and R25 sibling output folders.
