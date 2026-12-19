# R32 enforcing test for YT5760B

R32 targets the R31 system and vendor images. It has not been installed. The R25m rollback restores the older system and vendor, including the older permissive configuration. Neither ZIP targets boot, vbmeta, recovery or userdata. The rollback cannot reverse normal Android changes to userdata.

## R31 evidence

Wireless projection reached the decoder. Three media.codec crashes in the captured interval passed through the minijail SIGSYS handler and ARM clock_nanosleep in the gralloc path. The system policy lists nanosleep, which is a different syscall. The Android 10 codec service merges its vendor policy. Add only clock_nanosleep there (ARM syscall 265).

During the failed ACC test, both GPS locks remained active and Bluetooth controller interrupts recurred roughly every two seconds. With Location and Bluetooth temporarily off, R31 eventually recorded one successful deep suspend and resumed with the same boot ID. The receiver released its own lock. Both switches were restored. This combined test cannot attribute the reset to a single driver. GPS had no confirmed satellite fix.

## Candidate behavior

- Remove the ACC helper's dependency on pidof with hidepid=2. Check identity and liveness of the location service Binder before pausing and restoring navigation. Keep location mode, active request, allowlisted client and parent permit checks. The new SELinux file lock permission addresses an observed ART boot image denial. It grants no system file write access.
- The ACC worker requests a temporary change from connectable to non-connectable only after Android reports sleep and the ACC parent grants its permit. It checks adapter, connection, inquiry and profile state first. Bluetooth stays enabled. While quiet, incoming classic Bluetooth connections may be unavailable. The worker requests connectable mode on lease release, including a normal ON, kernel resume or UART loss. This is a best-effort restore, not a guarantee after process death. It leaves discoverable mode alone.
- The GPS and Bluetooth operations have separate error paths. A failed GPS pause cannot trigger an unpaired start. A rejected Bluetooth change does not prevent GPS restoration. This experiment does not mask interrupts or force suspend.

## Reproduction and tests

Use the R31 staging layout and Android Q host tools with R pointing to the R32 directory. Include the parent AccGps.java, R31 reference images (link R31.system.img into R), the local device-specific recovery guard templates and R25m metadata. Keys and private images are outside Git.

```sh
set -eu
python3 "$R/test_lease.py"
bash "$R/compile.sh"
bash "$R/regression.sh" >"$R/checks.log"
bash "$R/image.sh"
cd "$R"
bash package.sh
```

Check the signed manifest and run OrangeFox preflight before installation. If recovery changes ext4 metadata, stop and compare to the verified inputs before any write. Do not ignore a mismatched range. Keep a separate backup of userdata.

Future hardware checks include projection with the Pixel, no new codec aborts, real GNSS fixes, both GPS locks released on OFF, Bluetooth interrupt rate, a successful suspend and same-boot wake after 158 seconds. Verify CarBT becomes connectable again, as well as sound, touch and GPS. Check both disconnected and connected Bluetooth cases.
