import hashlib
import pathlib
import runpy
import subprocess
import tempfile


OUT = pathlib.Path(__file__).resolve().parent
PROFILE = runpy.run_path(str(OUT / "prepare-system.py"))
FIXES = OUT / "linker-fixes"
FILES = (
    "hw/android.hardware.graphics.mapper@2.0-impl-2.1.so",
    "libdpframework.so",
    "libged.so",
    "libgpu_aux.so",
)


def build_payload():
    donor = PROFILE["AUDIT"] / "donor-arm64"
    payload = {"libqync.so": (FIXES / "libqync.so").read_bytes()}
    for member in FILES:
        original = (donor / member).read_bytes()
        assert original.count(b"libsync.so\0") == 1, member
        patched = original.replace(b"libsync.so\0", b"libqync.so\0")
        path = FIXES / pathlib.PurePosixPath(member).name
        path.write_bytes(patched)
        dynamic = subprocess.check_output(["readelf", "-d", "-V", path], text=True)
        assert "Shared library: [libqync.so]" in dynamic
        assert "File: libqync.so" in dynamic and "Name: LIBSYNC" in dynamic
        payload[member] = patched
    with tempfile.TemporaryDirectory() as work:
        tmp = pathlib.Path(work) / "libsync.so"
        case = PROFILE["ORIGINAL"]
        PROFILE["debugfs"](case, f"dump /system/lib64/libsync.so {tmp}")
        table = subprocess.check_output(["readelf", "-W", "--dyn-syms", tmp], text=True)
        exported = {line.split()[7].split("@", 1)[0] for line in table.splitlines()
                    if len(line.split()) >= 8 and line.split()[0].rstrip(":").isdigit()
                    and line.split()[6] != "UND"}
        assert {"sync_wait", "sync_merge", "sync_file_info", "sync_file_info_free"} <= exported
    return payload


def main():
    payload = build_payload()
    image = PROFILE["CANDIDATE"]
    target = PROFILE["OVERLAY"] + "/lib64/"
    pending = OUT / "sync-pairing.partial"
    checksum = OUT / "paired-system.sha256"
    assert checksum.is_file() and image.is_file() and not pending.exists()
    image.rename(pending)
    with tempfile.TemporaryDirectory(prefix="yt5760b-sync-") as work:
        scratch = pathlib.Path(work)
        context = scratch / "context"
        context.write_bytes(b"u:object_r:same_process_hal_file:s0\0")
        lines = []
        for member, data in payload.items():
            path = target + member
            tmp = scratch / pathlib.PurePosixPath(member).name
            tmp.write_bytes(data)
            if member in FILES:
                lines.append(f"rm {path}")
            lines.extend((
                f"write {tmp} {path}",
                f"set_inode_field {path} mode 0100644",
                f"set_inode_field {path} uid 0",
                f"set_inode_field {path} gid 0",
                f"ea_set -f {context} {path} security.selinux",
            ))
        batch = scratch / "sync.txt"
        batch.write_text("\n".join(lines) + "\n")
        with (OUT / "sync-overlay-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, pending], stdout=log, stderr=subprocess.STDOUT, check=True)
        for member, data in payload.items():
            assert PROFILE["debugfs"](pending, "cat " + target + member) == data
        with (OUT / "paired-system-e2fsck.txt").open("w") as log:
            subprocess.run(["e2fsck", "-fn", pending], stdout=log, stderr=subprocess.STDOUT, check=True)
    pending.rename(image)
    with image.open("rb") as stream:
        image_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    checksum.write_text(f"{image_hash}  {image.name}\n")
    (OUT / "sync-shim-manifest.sha256").write_text(
        "".join(f"{hashlib.sha256(data).hexdigest()}  {target}{name}\n" for name, data in payload.items())
    )
    print("Verified the private ARM64 LIBSYNC shim and its four donor clients in the system image")


if __name__ == "__main__":
    main()
