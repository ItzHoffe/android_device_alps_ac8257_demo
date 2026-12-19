# R31 enforcing test for YT5760B

This is an offline candidate for the exact R30 system and vendor pair. It has not been installed or tested on the head unit. Keep the R25m rollback and an independent userdata backup available. The rollback restores system and vendor, including the older permissive configuration. It does not undo Android runtime changes to userdata.

## R30 findings

- The DSP helper exited with status 1 every five seconds. The Android runtime reported that `-Xusejit:true` and `-Xint` could not be specified together. AndroidRuntime appends the device JIT setting. Remove the conflicting flags from the media service and keep its existing user, SELinux domain and mute logic. Both Java helpers can read the Android runtime boot configuration. They cannot change it or allocate executable anonymous memory.
- The OMX process failed to create worker threads. The kernel denied `mediacodec` its own process fork permission. Restore the Android 10 OMX server attributes and that permission. The binary policy comparison must show no unrelated grants. Projection still needs testing with the Pixel.
- R30 showed active GPS requests from both the LibreHU launcher and `org.librehu.headunit`. The latter excluded the entire session from ACC standby. Accept that exact additional package. Keep the active provider check, location mode, system server PID check, parent authorization and wake restoration. Unrelated clients still veto pausing. The client mix at the precise failed suspend is unconfirmed. This does not prove that GPS was the only blocker or that a reboot is resolved.

## Offline build

Use the private R25 staging workspace with the Android 10 tree mounted and the matching R26 through R30 inputs. Set R to the absolute R31 staging directory. Copy this directory's build scripts, policy, GpsCheck.java and the parent AccGps.java there. Supply the verified R30.system.img and the private R25m metadata file. The packaging step depends on the local OrangeFox device guards, signing key and reference images, which are excluded from Git.

```sh
set -eu
bash "$R/compile.sh"
bash "$R/regression.sh" >"$R/checks.log"
bash "$R/image.sh"
cd "$R"
bash package.sh
```

The installer changes system and vendor only. Before any future install, check the signed checksum manifest independently and run the read-only preflight in OrangeFox with data, system and vendor unmounted. Stop on any mismatch. Do not substitute a different baseline or skip the partition checks.

## On-unit acceptance still required

Confirm enforcing mode, stable media and codec processes, audible local playback and Android volume and mute. Check wireless projection for decoded video. With the vehicle parked, confirm GPS before ACC OFF, disappearance of both GPS locks, actual suspend, same-boot wake after 158 seconds, then renewed GPS fixes, sound, touch and ADB.
