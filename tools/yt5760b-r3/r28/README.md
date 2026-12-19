# R28 Android 10 service registration

R27 logged a ServiceManager denial for thermalservice followed by a SecurityException while ThermalManagerService published its Binder service. Zygote restarted after system_server exited. R27 kept the ACC helper and media codec alive.

The original Android 10 platform policy allowed system_server to register system_server_service. The adapted policy retained find but dropped add from that rule. The compiled R27 policy still covered 154 of the 156 types through other rules. The two missing types were thermal_service and inputflinger_service. Android 10 publishes inputflinger in frameworks/base/services/core/jni/com_android_server_input_InputManagerService.cpp. Only the thermal failure was observed live.

## Reproduction

Use the R27 build environment with a fresh r28 output directory. Set R to its absolute path and export it. Supply the verified R27.system.img from the installed baseline with OrangeFox metadata, plus the private R25m meta.json from the R27 build. Keep partition images, metadata, device logs and signing material outside Git. pack.py pins both source images and the exact R25m rollback targets.

From the mounted Android build tree in a private mount namespace run

```sh
set -eu
bash "$R/compile.sh"
bash "$R/regression.sh" > "$R/checks.log"
bash "$R/image.sh"
```

Exit the namespace to release read-only mounts. Run bash package.sh in r28 under the signing account. Verify the detached manifest signature with the pinned release certificate. This is a vendor-only candidate for R27. The rollback restores R25m system and vendor. Neither package restores app data.

## Live verification pending

Run a fresh read-only OrangeFox preflight with system, vendor and userdata unmounted. Stop if checks differ. Confirm enforcing, thermalservice and inputflinger registration, stable system_server, Home, audio, GPS, Android Auto and same-boot ACC wake. The offline checks do not prove a successful boot.
