import hashlib
import pathlib
import runpy
import subprocess
import sys
import tempfile


OUT = pathlib.Path(__file__).resolve().parent
PROFILE = runpy.run_path(str(OUT / "prepare-system.py"))
IMAGE = PROFILE["CANDIDATE"]
MODULES = ("bt_drv", "fmradio_drv", "gps_drv", "wlan_drv_gen4m", "wmt_chrdev_wifi", "wmt_drv")
TARGET = PROFILE["OVERLAY"] + "/lib/modules"


def main():
    replace = "--replace-stripped" in sys.argv
    pending = OUT / "system-pairing.partial"
    checksum = OUT / "paired-system.sha256"
    assert not pending.exists() and checksum.exists() == replace
    assert (OUT / "kernel-module-abi.txt").is_file()
    paths = {name: OUT / "modules" / (name + ".ko") for name in MODULES}
    contents = {name: p.read_bytes() for name, p in paths.items()}
    assert all(data.startswith(b"\x7fELF\x02\x01") for data in contents.values())
    IMAGE.rename(pending)
    with tempfile.TemporaryDirectory(prefix="yt5760b-modules-") as work:
        scratch = pathlib.Path(work)
        context = scratch / "context"
        context.write_bytes(b"u:object_r:vendor_file:s0\0")
        # debugfs command paths must not contain spaces.
        commands = [] if replace else [f"mkdir {TARGET}", f"ea_set -f {context} {TARGET} security.selinux"]
        for name, data in contents.items():
            tmp = scratch / (name + ".ko")
            tmp.write_bytes(data)
            member = TARGET + "/" + tmp.name
            if replace:
                commands.append(f"rm {member}")
            commands.extend((
                f"write {tmp} {member}",
                f"set_inode_field {member} mode 0100644",
                f"set_inode_field {member} uid 0",
                f"set_inode_field {member} gid 0",
                f"ea_set -f {context} {member} security.selinux",
            ))
        batch = scratch / "stage.txt"
        batch.write_text("\n".join(commands) + "\n")
        with (OUT / "module-overlay-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, pending], stdout=log, stderr=subprocess.STDOUT, check=True)
        for name, data in contents.items():
            member = TARGET + "/" + name + ".ko"
            assert PROFILE["debugfs"](pending, "cat " + member) == data
            assert b"u:object_r:vendor_file:s0" in PROFILE["debugfs"](pending, "stat " + member)
        with (OUT / "paired-system-e2fsck.txt").open("w") as log:
            subprocess.run(["e2fsck", "-fn", pending], stdout=log, stderr=subprocess.STDOUT, check=True)

    pending.rename(IMAGE)
    with IMAGE.open("rb") as stream:
        image_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    checksum.write_text(f"{image_hash}  {IMAGE.name}\n")
    manifest = "stripped-module-overlay.sha256" if replace else "module-overlay-manifest.sha256"
    (OUT / manifest).write_text(
        "".join(f"{hashlib.sha256(data).hexdigest()}  {TARGET}/{name}.ko\n" for name, data in contents.items())
    )
    print("Verified paired graphics and six ARM64 vendor modules in the read-only overlay")
    print("Paired system SHA-256:", image_hash)


if __name__ == "__main__":
    main()
