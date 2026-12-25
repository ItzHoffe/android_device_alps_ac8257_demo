import hashlib as H
import subprocess as sp
import sys
from pathlib import Path as P

if not __debug__:
    raise RuntimeError("Assertions required")


def sha(f):
    with open(f, "rb") as s:
        return H.file_digest(s, "sha256").hexdigest()


sysroot = P("sysref/system")
vendor = P("venref")
gpu = P("sysref/odm/yt5760b-gpu")
pins = {
    sysroot
    / "bin/init": "a694b1ad456c6943a74a4e775656c3293d6f8bbd47705b29991bb74eef052028",
    sysroot
    / "bin/yt5760b_acc": "3a26b3bb7aaf78cdcc366dfb941f5db17a9608e215435a1e409e38753e2ed779",
    sysroot
    / "framework/yt5760b-quiet.jar": "a9b79bed1b2dc489956cb35045ebe1c1b506e68ac7433bc3ff600384edcb5ece",
    gpu
    / "lib/hw/vulkan.librehu.so": "e7daef950de2d470511425011a13e7ba23d1d609133c3ecf00325a5b5caaa220",
    gpu
    / "lib64/hw/vulkan.librehu.so": "231d50447284ca0617cb3367d956664d363697433fb03b74713bbe7169a2123a",
}
for f, k in pins.items():
    assert f.is_file() and sha(f) == k, (f, sha(f))
    print(f, k)


def require_gpu(paths):
    for idx, p in enumerate(paths):
        assert p.is_file() and not p.is_symlink() and sha(p) == pins[p]
        assert p.read_bytes()[:5] == b"\x7fELF" + bytes([idx + 1])
    assert len(paths) == 2


require_gpu(list(pins)[3:])
try:
    require_gpu(list(pins)[3:4])
except AssertionError:
    print("Missing Vulkan ABI rejected in negative test")
else:
    raise AssertionError
assert "ro.hardware.vulkan=librehu" in (sysroot / "build.prop").read_text().splitlines()
assert (
    "lowerdir=/odm/yt5760b-gpu:/vendor"
    in (sysroot / "etc/init/yt5760b-ddk111-egl.rc").read_text()
)
for f in ("version", "level", "compute"):
    assert (
        sysroot / ("etc/permissions/android.hardware.vulkan." + f + ".xml")
    ).stat().st_size > 0
rc = [
    l.strip()
    for f in (sysroot / "etc/init").glob("audioserver*.rc")
    for l in f.read_text().splitlines()
]
assert rc.count("onrestart restart vendor.audio-hal-4-0") == 1, rc
assert any(
    l.startswith("service vendor.audio-hal-4-0 ")
    for f in (vendor / "etc/init").glob("*audio*.rc")
    for l in f.read_text().splitlines()
)
codec = [
    l.strip()
    for d in (sysroot, vendor)
    for l in (d / "etc/seccomp_policy/mediacodec.policy").read_text().splitlines()
    if l.strip().startswith("clock_nanosleep:")
]
assert codec == ["clock_nanosleep: 1"], codec
print(
    "Audio HAL service, one restart rule and one effective codec clock_nanosleep rule present"
)
apps = [
    p
    for d in (P("sysref"), vendor)
    for p in d.rglob("*")
    if p.name.lower().endswith(".apk") and p.is_file()
]
official = {
    "LibreHUService.apk",
    "LibreHULauncher.apk",
    "LibreHUOTA.apk",
    "LibreHUViPER.apk",
    "LibreHUDialer.apk",
    "LibreHUFM.apk",
    "LibreHUWidgets.apk",
    "LibreHUBtnRemap.apk",
    "LibreHUEasySource.apk",
    "LibreHUDisc.apk",
    "LibreHUAndroidAuto.apk",
    "LibreHUCarPlay.apk",
    "LibreHUHelper.apk",
}
hits = [p for p in apps if p.name in official or p.name.lower().startswith("librehu")]
tool = [sys.executable, "-I", P(__file__).with_name("check_certs.py")]
if hits:
    sp.run(tool + hits, check=True)
bad = sp.run(
    tool + [sysroot / "app/Bluetooth/Bluetooth.apk"],
    check=False,
    capture_output=True,
    text=True,
)
assert bad.returncode == 1 and "unexpected certificate" in bad.stderr, bad.stderr
print(
    len(apps),
    "embedded APKs inspected;",
    len(hits),
    "LibreHU candidates. Off-key APK rejected.",
)
