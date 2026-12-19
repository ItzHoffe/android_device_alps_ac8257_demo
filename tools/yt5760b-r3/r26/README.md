# YT5760B R26 enforcing test

This is an offline system and vendor experiment against R25m revision 2. The R25m signing identity and APKs are retained. The head unit still runs R25m. Do not mix the pair with a different system, vendor, boot or recovery. Verify the detached SHA-256 manifest using the pinned R25 release certificate. The signature covers the manifest and does not change recovery trust.

## Changes and remaining risks

* The bootloader supplies androidboot.selinux=permissive. Rebuild Android 10 second-stage init with ALLOW_PERMISSIVE_SELINUX=0. The original build reproduced the installed init SHA-256 before changing this flag. No boot image edit. Verify getenforce and the live policy after a future boot, including any KernelSU policy changes.
* Use the Android 10 exported public policy and 29.0 mapping alongside 28.0 vendor declarations and mapping. This replaces the Android 9 public rules, including their old assertions. It is a broader compatibility change than the device-specific grants alone. Keep Android 10 neverallow validation enabled. Exclude mediacodec from the public default fork grant as required by the mapped OMX role. Check the installed policy compiled from CIL against the precompiled policy.
* Restrict GPU commands per client. Scope the ACC UART to ttyS2. Remove the permissive-only readiness condition, retain Android boot and executable checks, and use an explicit media domain for the two mute commands and gain writes. Label the legacy AGPS directory and named sockets for the existing AGPS type. Android init can relabel this runtime directory at boot. Remove the absent usbdaemon label and the unsupported stdio_to_kmsg option in the two helper definitions.
* This does not grant every audit request. App probes of private properties, debug files and unrelated device nodes may still be denied. No runtime enforcement test has been done. Pay particular attention to early startup, framework command execution, GPS, ADB, radio, audio and wake. No CTS or VTS pass is claimed.

## Offline build notes

Use the isolated Ryzen R25 tree and matching R25m and live R25m image copies. Keep private inputs, device identifiers, archives and signing material outside Git. The scripts are build fragments that depend on the original project directories, not a standalone ROM build. R is the exported absolute scratch directory next to the mounted Android build tree. Require an isolated mount namespace for all loop mounts.

1. Supply cmd from the matching Ninja init target commands filtered to libinit, init_second_stage and init/selinux.cpp. Run init.py at the Android tree root with the prebuilt Python 2 interpreter on PATH for the legacy toolchain. Verify baseline/init against the original. Build the ACC adapter with the R23 clang-16 and LLD-16 script against the pinned Android libc. Run the parent run-tests.sh.
2. Run compile.sh from the tree with next.cil staged in R. Use the original verified R25m live copies, including the zeroed free blocks checked in base26.py. Apply patch26.py, integration.py and extra26.py to offline loop-mounted copies only. Stage the recompiled next.bin, the rebuilt adapter and matching mapping files first. Unmount and run e2fsck -fn.
3. Run verify26.sh from the Android tree. Check both edited service files with host_init_verifier. Compare final.bin and next.bin. Run assertNext.sh and require all allow and deny expectations to match. Package using pack.py and the unit-specific R25m OrangeFox template and full image hashes. Run test26.py on disposable images. Sign the manifest only on the private builder.
4. A future install requires a fresh read-only preflight in OrangeFox. Both images must be unmounted along with userdata. Keep the rollback off the device too. The rollback restores system and vendor only. Normal Android writes and labels in userdata are outside that pair. If block hashes change again after boot or trimming, recheck the inputs before proceeding.

## Radio comparison

The LibreHU rc-4.19.325 and rc-4.19.325-vulkan heads both pointed at 75f5ab4e2f. Compared with fddc34448e, gen4m matched before the R24 Wi-Fi change. The local Bluetooth and WMT sources add 32-bit ioctl compatibility. CONSYS_8257 uses the modified mt6761 platform with chip ID 0x8257. A generic MediaTek 4.19 module is not a verified replacement. The three active R25m module checksums match the R26 ODM overlay.
