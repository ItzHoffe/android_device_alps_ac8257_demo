# YT5760B R63 · LineageOS 17.1

This is an offline, device-specific OrangeFox R2 test build. R63 combines
the [R62 ACC and R61B bezel work](../sleep/R62.md) with the R62P system
image and a small policy update to the R44 vendor image used on R60.
The installer starts from the matched R60 images with the R59 kernel.
It rejects an already installed R62P system.

R62P restores the original Android init that honors the bootloader's
SELinux setting. On the target this is expected to give **Permissive**
at runtime. Denials are logged without enforcement in that mode.
No individual domain is marked permissive and the compiler still runs
all neverallow checks. R60 rollback restores the previous enforcing init.
The runtime mode, suspend, cameras and bezel lights need hardware testing.

## LibreHU changes reviewed

* [SELinux](https://github.com/LibreHU/android_device_alps_ac8257_demo/commit/a7a16cbd6c34841c51a4584022e22b02fde5e2a4).
  Of 1,093 proposed mappings, 1,012 were already present. The full
  generated policy produced 75 neverallow diagnostics against this vendor.
  Even binding just the three camera and recorder domains in full produced
  four conflicts. [r63.cil](r63.cil) selects 41 individual launch,
  registration and service-manager permissions for the installed backcar,
  AVM and DVR HALs. Nine GED ioctl pairs for six domains cover observed
  commands 0x6700 and 0x6709. No generic privileged-app grants for UART,
  I²C, MFi or FM and no extra lk_env or perf commands. The R59 kernel
  has no LibreHU dummy battery.
* [Image and APK checks](https://github.com/LibreHU/android_device_alps_ac8257_demo/commit/2ba44b3f0250ac32cd8cdd485b5c0003a10d69a9).
  Keep the R60 template's pre-write checks for all ranges and payloads.
  The verbatim LibreHU certificate checker applies to known bundled
  LibreHU APKs. It compares certificate pins only.
  No candidates among 164 APKs in these images. A differently signed
  control APK must be rejected. User-installed apps are outside this check.
* [Vulkan](https://github.com/LibreHU/android_device_alps_ac8257_demo/commit/7358c17eba8213b0874b2b6f76565329e5fa5798).
  Verify both ELF classes and hashes, the overlay, properties and three
  feature declarations before packaging. The two libraries are part of
  the pinned system image. Recovery verifies the entire image before success.
* [Audio and codec](https://github.com/LibreHU/android_device_alps_ac8257_demo/commit/22387d448ed00944102b33e8937c19c866f4bc3a).
  Both changes are already present. Check the audio HAL restart, its service
  declaration and the single clock_nanosleep rule across both partitions.

## Reproducing the image delta

Use Linux with loop-mount privileges, Python 3.11+, e2fsprogs, zip/unzip,
OpenSSL, and the same LineageOS 17.1 host tools used to compile the
matched vendor. All inputs below must be trusted regular files.
Use a new private output directory outside the checkout. The R60 template
contains unit-specific guards. Never publish generated ZIPs, images,
signing material or the template.

```sh
export AOSP_HOST=/absolute/path/to/out/host/linux-x86
export PATH="$AOSP_HOST/bin:$PATH"
export LD_LIBRARY_PATH="$AOSP_HOST/lib64"
tools=$(realpath tools/yt5760b-r3/r63)
bash "$tools/build.sh" "$R60_SYSTEM" "$R60_VENDOR" "$R62P_SYSTEM" "$R60_TEMPLATE" "$NEW_OUT"
```

The matched R60 system and vendor, R62P system and R60 OrangeFox R2 test
ZIP are private binary inputs. The build checks their hashes and mounts
the inputs read-only. Only the new vendor copy is writable. It must differ
in exactly two files, vendor_sepolicy.cil and precompiled_sepolicy, with
original owners, modes and extended attributes. Recompiling the final
policy must reproduce the precompiled binary. Image checksums may vary
across builds because writable ext4 mounts change filesystem metadata.
Always use the rollback produced alongside the corresponding test package.

With Java 11 on PATH, set SIGNING_KEY to an external absolute key prefix
with .pk8 and .x509.pem companions. Build the host verifier from the
[existing source](../fastverify/foxhash.c). Sign and rehearse only the
trusted output of the previous step. The rehearsal runs the range logic
from those ZIPs on disposable images in /dev/shm with a host verifier.
Allow at least 4.5 GB there. It does not exercise the physical recovery.

```sh
cd "$NEW_OUT"
cc -O2 -o hosthash "$tools/../fastverify/foxhash.c" -lcrypto
bash "$tools/sign.sh"
python3 -I "$tools/exercise.py" "$R60_SYSTEM" "$R60_VENDOR" ./hosthash
```

The installer checks 192 system and 50 vendor ranges before writing.
The original pair changed four ranges on each partition. Both directions
require unmounted system, vendor and userdata and verify the boot, recovery
and vbmeta guards. Rollback accepts complete known old or new ranges.
A torn or otherwise unknown range is rejected. Neither ZIP writes boot,
recovery, vbmeta or userdata. There is no automatic reboot.

The offline R63 run passed the filesystem checks, exact policy comparison,
354 baseline permission checks and the signed archive verification.
Wrong source data and a corrupted vendor payload were rejected. Both a
partial update at a complete range boundary and a full round trip restored
the two original R60 image hashes.
