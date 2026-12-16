Apply once in frameworks/av on the YT5760B target instead of the Jancar 0002 patch.
R3 cameraserver and libcameraservice.so are ARM32. Rebuild the 32-bit module.
Check cameraserver publication with internal/0 absent, present, registered late
and with the manager transaction failing. Do not remove any VINTF declarations.
Do not use on a device with a lazy internal/0 service.