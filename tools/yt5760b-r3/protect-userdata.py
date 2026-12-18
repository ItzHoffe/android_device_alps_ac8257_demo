import os
import pathlib
import re
import runpy
import shutil
import subprocess
import sys
import tempfile


OUT = pathlib.Path(__file__).resolve().parent
digest = runpy.run_path(str(OUT / "add-bezel-layout.py"))["digest"]
SOURCE = OUT / "lineage17-arm64-ddk111-egl-acc.img"
IMAGE = OUT / "lineage17-arm64-ddk111-egl-acc-no-format.img"
PARTIAL = IMAGE.with_suffix(".partial")
LIVE = OUT / "live-fstab.ac8257"
DIRECTORY = "/odm/yt5760b-gpu/etc"
FSTAB = DIRECTORY + "/fstab.ac8257"


def userdata_entry(data):
    rows = [line for line in data.splitlines(keepends=True)
            if line.split()[:1] == ["/dev/block/platform/bootdevice/by-name/userdata"]]
    assert len(rows) == 1 and rows[0].split()[1:3] == ["/data", "ext4"]
    return rows[0]


def prepare_ext4():
    def debugfs(command):
        return subprocess.check_output(["debugfs", "-R", command, PARTIAL], stderr=subprocess.DEVNULL)

    original = LIVE.read_text()
    before = userdata_entry(original)
    removed = {"autoformat", "formattable", "resize"}
    columns = before.split()
    found = set()
    for index in (3, 4):
        options = columns[index].split(",")
        found.update(removed.intersection(options))
        columns[index] = ",".join(option for option in options if option not in removed)
    assert found == removed
    expected = original.replace(before, " ".join(columns) + "\n")
    assert not debugfs("stat " + FSTAB)

    with tempfile.TemporaryDirectory(prefix="yt5760b-fstab-") as directory:
        scratch = pathlib.Path(directory)
        payload = scratch / "fstab.ac8257"
        payload.write_text(expected)
        context = scratch / "context"
        context.write_bytes(b"u:object_r:vendor_configs_file:s0\0")
        batch = scratch / "stage.txt"
        batch.write_text("\n".join((
            f"mkdir {DIRECTORY}",
            f"set_inode_field {DIRECTORY} mode 0040755",
            f"ea_set -f {context} {DIRECTORY} security.selinux",
            f"write {payload} {FSTAB}",
            f"set_inode_field {FSTAB} mode 0100644",
            f"set_inode_field {FSTAB} uid 0",
            f"set_inode_field {FSTAB} gid 0",
            f"ea_set -f {context} {FSTAB} security.selinux",
        )) + "\n")
        with (OUT / "no-format-image-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, PARTIAL], stdout=log, stderr=subprocess.STDOUT, check=True)
        assert debugfs("cat " + FSTAB) == expected.encode()
        assert re.search(rb"Mode:\s+0644", debugfs("stat " + FSTAB))
        assert b"mount overlay overlay /vendor ro lowerdir=/odm/yt5760b-gpu:/vendor" in debugfs(
            "cat /system/etc/init/yt5760b-ddk111-egl.rc"
        )
    with (OUT / "no-format-system-e2fsck.txt").open("w") as log:
        subprocess.run(["e2fsck", "-fn", PARTIAL], stdout=log, stderr=subprocess.STDOUT, check=True)
    (OUT / "fstab.ac8257.no-format").write_text(expected)


def main():
    if sys.argv[1:] == ["--edit-ext4"]:
        prepare_ext4()
        return
    assert not IMAGE.exists() and not PARTIAL.exists()
    assert digest(SOURCE) == (OUT / "acc-system.sha256").read_text().split()[0]
    shutil.copyfile(SOURCE, PARTIAL)
    if os.name == "nt":
        script = pathlib.Path(__file__).resolve().relative_to(pathlib.Path.cwd())
        subprocess.run(["wsl", "-e", "python3", script.as_posix(), "--edit-ext4"], check=True)
    else:
        prepare_ext4()
    updated = digest(PARTIAL)
    PARTIAL.rename(IMAGE)
    (OUT / "acc-no-format-system.sha256").write_text(f"{updated}  {IMAGE.name}\n")
    print(f"Verified the test system with userdata formatting and resizing disabled: {updated}", flush=True)


if __name__ == "__main__":
    main()
