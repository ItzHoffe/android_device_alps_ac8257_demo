# R36 YT5760B LineageOS 17.1 test

Requires the complete R35 baseline. Only system and vendor are package targets. Validate both the signature over OrangeFox.sha256 and the payload hashes. Run the OrangeFox R2 read-only preflight with system, vendor and userdata unmounted. Stop on mismatches, including mount metadata. The R25m rollback requires the completed R36 images, returns to permissive policy and cannot restore userdata settings or recover from arbitrary partial writes.

## Changes and evidence

R35 failed DHCP repeatedly with IpClient.wlan0 denied net_raw and packet socket creation returning EPERM. The Android 10 DHCP client also binds UDP port 68. Restore only net_raw and net_bind_service for network_stack. The existing packet and UDP socket permissions were checked against the compiled policy.

R35 streamed to OMX.MTK.VIDEO.DECODER.AVC with active Vcodec and CMDQ interrupts but displayed solid green. The installed 32-bit MediaTek decoder reads vendor.mtk.omxvdec.USANWInMetadata with default 0. Its SetParameter branch at 0x104e2 checks for 1 and reports the ANW metadata extension unsupported. Android 10 OMXNodeInstance can then negotiate the older metadata representation, with ACodec supporting preset native buffers. Enable this compatibility switch under its own exact property label. Decoder order and binaries remain unchanged. Other video apps using this MediaTek component may be affected. No software decoder override, generic debugfs permission or global property read grant.

R35 recycled GNSS at 45 seconds. Satellite reports only began around 97 seconds into the next acquisition. Give a cold start 180 seconds before one silent-session retry. When a SIM is explicitly absent and the framework would otherwise request MS-based mode, use standalone positioning for normal requests. Preserve emergency and settings-ignored behavior, NTP assistance and ACC cleanup. If the driver was already standalone, the fallback has no effect. New dumpsys location counters report current and peak satellite counts, attempted time injections, fallback and position mode. No fix is guaranteed by status callbacks alone.

## Reproduction

Stage as for R35 on Ryzen. Use copies of the R35 images and meta.json. Copy r34/patch.py as base34.py and r35/patch.py as base35.py. Reuse the archived graph, r34/framework.sh, dexcheck.py, manifest.inc and source overlay. Run framework.sh and build.sh with SIGNING_KEY restricted to the build account. Verify with verify_local.py beside the three packages in outputs/YT5760B-R36 with the previous R35 and R25 public files available.

## Parked tests pending

Check SELinux, DHCP lease and a populated network time cache on trusted Wi-Fi. Test GPS outdoors on LibreHU Home for at least three minutes with current and peak SV counts, time injections and a real location report. Verify projection on the Pixel, hardware AVC, usable dashboard and no crash, then repeat GPS after an ACC cycle. Do not rely on clock agreement alone to demonstrate synchronization.
