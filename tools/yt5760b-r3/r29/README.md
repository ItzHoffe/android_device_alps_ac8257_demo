# R29 Android 10 BPF loader completion

R28 denied the bpfloader write of bpf.progs_loaded=1 and the loader exited with status 1. The netd main thread was waiting in WaitForProperty while system_server waited in NetdService.get. Android 10 system/netd/server/main.cpp waits for this property. system/bpf/bpfloader/BpfLoader.cpp writes it after the load stage. system/sepolicy/private/bpfloader.te grants set_prop for bpf_progs_loaded_prop.

Restore only the missing property_service set permission on that label. Keep the existing loader and netd read permissions. The loader must report completion itself. This build does not force the property, change kernel BPF behavior or disable enforcement.

## Other R28 denials

The saved startup log contained 66 vendor_init property writes, one ccci_mdinit modem logger request, and six vendor_init reads besides the loader denial. The reads involve four test SIM flags and the PPPoE and MBIM flags. The writes span default, radio, Bluetooth, system and config labels. A direct scan of system and vendor etc/init scripts found no exact property triggers or simple property substitutions for the denied write names. This does not exclude consumers in native code or applications. Revisit specific properties against live radio, Bluetooth, networking and audio failures before adding access. Keep the modem logger and broad property groups restricted.

## Offline build

Use the R28 environment with a fresh sibling r29 output directory, R28.system.img verified against the actual installed system hash and the R25m metadata delta meta.json kept outside version control. The R28 vendor image must be available in the sibling r28 directory. Export R as the absolute output directory. In the mounted Android build tree and a private mount namespace run

```sh
set -eu
bash "$R/compile.sh"
bash "$R/regression.sh" > "$R/checks.log"
bash "$R/image.sh"
```

Exit the namespace to release read-only mounts. Run bash package.sh in r29 under the signing account. Verify the detached SHA-256 manifest signature against the pinned release certificate.

## Before accepting

Run a fresh read-only OrangeFox preflight with system, vendor and userdata unmounted. Stop on any mismatch. The test targets vendor only. Rollback restores R25m system and vendor, leaving user files outside the rollback. A successful rehearsal on images cannot confirm live boot. Check enforcing mode, loader completion, netd registration, stable system_server, Home, audio, GNSS, Android Auto and same-boot ACC wake.
