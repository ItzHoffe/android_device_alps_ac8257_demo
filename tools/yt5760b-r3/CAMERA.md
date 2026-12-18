Apply once in frameworks/av on the YT5760B target instead of the Jancar 0002 patch.
R3 cameraserver and libcameraservice.so are ARM32. Rebuild the 32-bit module.
Check cameraserver publication with internal/0 absent, present, registered late
and with the manager transaction failing. Do not remove any VINTF declarations.
Do not use on a device with a lazy internal/0 service.

# R3 camera provider R1

Built on the Ryzen PC in an isolated mount namespace on the checked LineageOS 17.1 build volume.
The files in frameworks/av and the original product library were left intact.
The patched ARM32 libcameraservice.so matches the ABI used by R3 cameraserver.
All 41 dependencies and all existing dynamic symbols remain, with one additional weak C++ vector helper.
Five host filter cases passed. The internal/0 entry is skipped only on a successful
service listing with no running internal/0 provider. Other entries are retained and
the late-registration callback still calls addProviderLocked. No camera hardware was tested.

Three 1 MiB system ranges differ. The library remains root:root 0644 system_lib_file.
Test and rollback replay, updater syntax, hashes and ext4 checks passed.
Use only against the exact saved R3 baseline. Do not stack with the ACC test.
Live acceptance requires cameraserver publication, disappearance of the repeated
internal/0 retries, registration of any present providers and normal Home startup.
No on-unit or reverse-camera verification yet.
