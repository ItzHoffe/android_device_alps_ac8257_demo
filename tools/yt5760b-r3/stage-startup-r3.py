import hashlib
import pathlib
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET


OUT = pathlib.Path(__file__).resolve().parent
IMAGE = OUT / "lineage17-arm64-ddk111-startup-r3.img"
INPUTS = OUT / "egl-r3-vendor-inputs"
INIT = "/odm/yt5760b-init.ac8257.rc"
FSTAB = "/odm/yt5760b-fstab.ac8257"
DATA_FSTAB = "/odm/yt5760b-fstab-data.ac8257"
VOLUMES = "/odm/yt5760b-gpu/etc/audio_policy_volumes.xml"
# Default product strategy volume groups in Android 10 EngineDefaultConfig.h.
STREAMS = {"AUDIO_STREAM_" + name for name in (
    "VOICE_CALL", "BLUETOOTH_SCO", "RING", "ALARM", "ENFORCED_AUDIBLE",
    "ACCESSIBILITY", "NOTIFICATION", "MUSIC", "SYSTEM", "DTMF", "TTS",
    "REROUTING", "PATCH",
)}
CUSTOM = {"AUDIO_STREAM_" + name for name in (
    "ALTERNATE", "AUXIN", "BACKCAR", "BOOT", "GIS", "VIBSPK", "VOICE_ASSISTANT",
)}


def debugfs(command):
    return subprocess.check_output(["debugfs", "-R", command, IMAGE], stderr=subprocess.DEVNULL)


def main():
    init = debugfs(f"cat {INIT}")
    fstab = debugfs(f"cat {FSTAB}")
    mount = f"    mount_all {FSTAB}\n".encode()
    assert init.count(mount) == 1
    data_rows = [line for line in fstab.splitlines() if not line.startswith(b"#")
                 and len(line.split()) >= 2 and line.split()[1] == b"/data"]
    assert len(data_rows) == 1
    row = data_rows[0]
    device, mountpoint, fs, options, flags = row.split()
    assert device.endswith(b"/by-name/userdata") and fs == b"ext4"
    assert b"encryptable=footer" in flags.split(b",")
    assert not any(token in row for token in (b"formattable", b"autoformat", b"resize"))
    # This unit's userdata is plain ext4 without the ext4 encrypt feature. Never
    # enter fs_mgr's legacy footer decrypt/recovery path for this test image.
    safe_flags = b",".join(flag for flag in flags.split(b",") if flag not in (b"", b"encryptable=footer"))
    data = b" ".join((device, mountpoint, fs, options, safe_flags)) + b"\n"
    separate = f"    mount_all {FSTAB} --early\n    mount_all {DATA_FSTAB}\n".encode()
    assert fstab.count(row) == 1
    others = fstab.replace(row + b"\n", b"")
    assert b" /data " not in others

    volume_file = INPUTS / "audio_policy_volumes.xml"
    volumes = volume_file.read_bytes()
    root = ET.fromstring(volumes)
    assert root.tag == "volumes"
    assert {node.get("stream") for node in root.findall("volume")} == STREAMS | CUSTOM
    pattern = rb'(?m)^\s*<volume\s+stream="(AUDIO_STREAM_[A-Z_]+)"(?:(?!</?volume\b)[\s\S])*?(?:/>|</volume>)[ \t]*\r?\n'

    def filter_volume(match):
        return b"" if match[1].decode() in CUSTOM else match[0]

    filtered = re.sub(pattern, filter_volume, volumes)
    output = ET.fromstring(filtered)
    original_rows = [ET.tostring(node).strip() for node in root.findall("volume") if node.get("stream") in STREAMS]
    assert original_rows == [ET.tostring(node).strip() for node in output.findall("volume")]
    assert {node.get("stream") for node in output.findall("volume")} == STREAMS
    references = {node.get("name") for node in ET.parse(INPUTS / "default_volume_tables.xml").getroot().findall("reference")}
    assert all(not node.get("ref") or node.get("ref") in references for node in output.findall("volume"))
    main_xml = ET.parse(INPUTS / "audio_policy_configuration.xml")
    assert [el.get("href") for el in main_xml.iter("{http://www.w3.org/2001/XInclude}include")].count(volume_file.name) == 1

    changes = {INIT: init.replace(mount, separate), FSTAB: others, DATA_FSTAB: data, VOLUMES: filtered}
    protected = ("/system/etc/init/yt5760b-acc.rc", "/system/usr/keylayout/Mtk_Extern_Touchscreen.kl",
                 "/system/product/build.prop", "/system/etc/init/yt5760b-ddk111-egl.rc")
    old = {path: debugfs(f"cat {path}") for path in protected}
    with tempfile.TemporaryDirectory(prefix="yt5760b-startup-r3-") as work:
        scratch = pathlib.Path(work)
        context = scratch / "context"
        context.write_bytes(b"u:object_r:vendor_configs_file:s0\0")
        dir_context = scratch / "dir-context"
        dir_context.write_bytes(b"u:object_r:vendor_file:s0\0")
        directory = str(pathlib.PurePosixPath(VOLUMES).parent)
        commands = []
        if not debugfs(f"stat {directory}"):
            commands.extend((f"mkdir {directory}", f"set_inode_field {directory} mode 0040755",
                             f"ea_set -f {dir_context} {directory} security.selinux"))
        for i, (path, body) in enumerate(changes.items()):
            local = scratch / f"payload{i}"
            local.write_bytes(body)
            if debugfs(f"stat {path}"):
                commands.append(f"rm {path}")
            commands.extend((f"write {local} {path}", f"set_inode_field {path} mode 0100644",
                             f"set_inode_field {path} uid 0", f"set_inode_field {path} gid 0",
                             f"ea_set -f {context} {path} security.selinux"))
        batch = scratch / "stage.txt"
        batch.write_text("\n".join(commands) + "\n")
        with (OUT / "egl-r3-stage.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, IMAGE], stdout=log, stderr=subprocess.STDOUT,
                           check=True)
    for path, body in (changes | old).items():
        assert debugfs(f"cat {path}") == body, path
    with (OUT / "egl-r3-e2fsck.txt").open("w") as log:
        subprocess.run(["e2fsck", "-fn", IMAGE], stdout=log, stderr=subprocess.STDOUT, check=True)
    with IMAGE.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    (OUT / "egl-r3-system.sha256").write_text(f"{digest}  {IMAGE.name}\n")
    print(f"Verified the R3 system image: {digest}", flush=True)


if __name__ == "__main__":
    main()
