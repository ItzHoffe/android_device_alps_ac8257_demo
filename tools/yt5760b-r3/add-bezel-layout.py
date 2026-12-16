import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile


OUT = pathlib.Path(__file__).resolve().parent
ORIGINAL = OUT / "lineage17-arm64-ddk111-egl.img"
UPDATED = OUT / "lineage17-arm64-ddk111-egl-bezel.img"
PARTIAL = OUT / "lineage17-arm64-ddk111-egl-bezel.partial"
GENERIC = "/system/usr/keylayout/Generic.kl"
TARGET = "/system/usr/keylayout/Mtk_Extern_Touchscreen.kl"
KEYS = {583: "POWER", 586: "VOLUME_UP", 587: "VOLUME_DOWN"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare_ext4(image):
    def debugfs(command):
        return subprocess.check_output(["debugfs", "-R", command, image], stderr=subprocess.DEVNULL)

    generic = debugfs("cat " + GENERIC)
    assert re.search(rb"^key\s+158\s+BACK\b", generic, re.M)
    assert re.search(rb"^key\s+172\s+HOME\b", generic, re.M)
    assert not debugfs("stat " + TARGET)
    for key in KEYS:
        assert not re.search(rb"^key\s+" + str(key).encode() + rb"\s", generic, re.M)

    # Keep Generic.kl's existing mappings for this input device.
    mapping = "\n# XYAuto Goodix bezel buttons\n"
    mapping += "".join(f"key {key} {action}\n" for key, action in KEYS.items())
    layout = generic.rstrip(b"\n") + b"\n" + mapping.encode("ascii")
    with tempfile.TemporaryDirectory(prefix="yt5760b-bezel-") as directory:
        scratch = pathlib.Path(directory)
        payload = scratch / "layout.kl"
        context = scratch / "context"
        payload.write_bytes(layout)
        debugfs(f"ea_get -f {context} {GENERIC} security.selinux")
        assert context.read_bytes().startswith(b"u:object_r:")
        commands = (
            f"write {payload} {TARGET}",
            f"set_inode_field {TARGET} mode 0100644",
            f"set_inode_field {TARGET} uid 0",
            f"set_inode_field {TARGET} gid 0",
            f"ea_set -f {context} {TARGET} security.selinux",
        )
        batch = scratch / "stage.txt"
        batch.write_text("\n".join(commands) + "\n")
        with (OUT / "bezel-image-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, image], stdout=log, stderr=subprocess.STDOUT, check=True)
        assert debugfs("cat " + TARGET) == layout
        assert debugfs("cat " + GENERIC) == generic
        actual = scratch / "actual-context"
        debugfs(f"ea_get -f {actual} {TARGET} security.selinux")
        assert context.read_bytes() == actual.read_bytes()
        inode = debugfs("stat " + TARGET)
        assert re.search(rb"Mode:\s+0644", inode)
        assert re.search(rb"User:\s+0\s+Group:\s+0", inode)

    with (OUT / "bezel-system-e2fsck.txt").open("w") as log:
        subprocess.run(["e2fsck", "-fn", image], stdout=log, stderr=subprocess.STDOUT, check=True)
    (OUT / pathlib.Path(TARGET).name).write_bytes(layout)


def main():
    if sys.argv[1:] == ["--edit-ext4"]:
        prepare_ext4(PARTIAL)
        return
    assert not UPDATED.exists() and not PARTIAL.exists()
    assert ORIGINAL.stat().st_size == 3221225472
    assert digest(ORIGINAL) == (OUT / "paired-system.sha256").read_text().split()[0]
    shutil.copyfile(ORIGINAL, PARTIAL)
    if os.name == "nt":
        script = pathlib.Path(__file__).resolve().relative_to(pathlib.Path.cwd())
        subprocess.run(["wsl", "-e", "python3", script.as_posix(), "--edit-ext4"], check=True)
    else:
        prepare_ext4(PARTIAL)
    assert PARTIAL.stat().st_size == ORIGINAL.stat().st_size
    updated_hash = digest(PARTIAL)
    PARTIAL.rename(UPDATED)
    (OUT / "bezel-system.sha256").write_text(f"{updated_hash}  {UPDATED.name}\n")
    print(f"Verified the device key layout and ext4 image {updated_hash}", flush=True)


if __name__ == "__main__":
    main()
