import hashlib
import pathlib
import subprocess
import tempfile

from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader


OUT = pathlib.Path(__file__).resolve().parent
loader = SourceFileLoader("egl_audit", str(OUT / "audit-egl-boot-path.py"))
audit = module_from_spec(spec_from_loader(loader.name, loader))
loader.exec_module(audit)
SOURCE = audit.IMAGE
TARGET = OUT / "lineage17-arm64-ddk111-egl-acc-r2.img"
STOCK = OUT.parent / "current-v7-system-only/xyauto-system-readback.img"
OVERLAY = "/odm/yt5760b-gpu/lib/"
PRODUCT_PROP = "/system/product/build.prop"
GFX_RC = "/system/etc/init/yt5760b-ddk111-egl.rc"
SOURCE_HASH = "b6a88c1cbe65a3d37fb50edc974357da3785e5cc4c8958428295984763cfacde"
STOCK_SYNC = "a192467282a0c8a7e265c3c60aefb430e80e3b5b2dc910c4ab0985831948c475"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def replace_soname(body, old, new):
    assert len(old) == len(new) and body.count(old + b"\0") == 1, old
    return body.replace(old + b"\0", new + b"\0")


def main():
    assert not TARGET.exists() and digest(SOURCE) == SOURCE_HASH
    prop = audit.debugfs(SOURCE, f"cat {PRODUCT_PROP}")
    assert b"ro.hardware.egl" not in prop and b"ro.zygote=zygote64_32" in prop
    rc = audit.debugfs(SOURCE, f"cat {GFX_RC}")
    assert b"on early-init\n" in rc and b"mount overlay overlay /vendor ro " in rc
    payload = {
        PRODUCT_PROP: (prop.rstrip(b"\n") + b"\nro.hardware.egl=mtk\n", "0100600", "system_file"),
        GFX_RC: (rc.rstrip(b"\n") + b'\n    write /dev/kmsg "<5>YT5760B-L17: EGL suffix=${ro.hardware.egl} platform=${ro.board.platform}"\n', "0100644", "system_file"),
    }

    def stage(name, data):
        assert data[:6] == b"\x7fELF\x01\x01" and data[18:20] == b"\x28\x00", name
        payload[OVERLAY + name] = (data, "0100644", "same_process_hal_file")

    for member in ("libdpframework.so", "libged.so"):
        data = audit.debugfs(audit.VENDOR, "cat /lib/" + member)
        if member == "libged.so":
            assert hashlib.sha256(data).hexdigest() == "bc8a1c582670256c5888020f77f94bfa30d3c81531e340f009bd4ff083212ec2"
        stage(member, replace_soname(data, b"libsync.so", b"libqync.so"))
    stage("libqync.so", (OUT / "linker-fixes/libqync-arm32.so").read_bytes())
    legacy = audit.debugfs(STOCK, "cat /system/lib/libsync.so")
    assert hashlib.sha256(legacy).hexdigest() == STOCK_SYNC
    stage("libs9nc.so", replace_soname(legacy, b"libsync.so", b"libs9nc.so"))
    unwind = audit.debugfs(SOURCE, "cat /system/lib/vndk-sp-28/libunwindstack.so")
    stage("libvnwindstack.so", replace_soname(unwind, b"libunwindstack.so", b"libvnwindstack.so"))
    ladder = audit.debugfs(audit.VENDOR, "cat /lib/libladder.so")
    stage("libladder.so", replace_soname(ladder, b"libunwindstack.so", b"libvnwindstack.so"))

    protected = (
        "/init.rc",
        "/odm/yt5760b-init.ac8257.rc",
        "/odm/yt5760b-fstab.ac8257",
        "/system/usr/keylayout/Mtk_Extern_Touchscreen.kl",
        "/system/etc/init/yt5760b-acc.rc",
        "/system/bin/yt5760b_acc",
    )
    original = {entry: audit.debugfs(SOURCE, f"cat {entry}") for entry in protected}
    assert all(original.values())
    assert all(flag not in next(row for row in original[protected[2]].splitlines() if b" /data " in row)
               for flag in (b"autoformat", b"formattable", b"resize"))

    with tempfile.TemporaryDirectory(prefix="yt5760b-egl-r2-") as work:
        scratch = pathlib.Path(work)
        undo = OUT / "egl-r2-edit.e2undo"
        assert not undo.exists()
        commands = []
        for i, (path, (data, mode, label)) in enumerate(payload.items()):
            local = scratch / f"payload{i}"
            local.write_bytes(data)
            context = scratch / label
            context.write_bytes(f"u:object_r:{label}:s0\0".encode())
            if path in (PRODUCT_PROP, GFX_RC):
                commands.append(f"rm {path}")
            commands.extend((
                f"write {local} {path}",
                f"set_inode_field {path} mode {mode}",
                f"set_inode_field {path} uid 0",
                f"set_inode_field {path} gid 0",
                f"ea_set -f {context} {path} security.selinux",
            ))
        batch = scratch / "edit.txt"
        batch.write_text("\n".join(commands) + "\n")
        try:
            with (OUT / "egl-r2-edit.txt").open("w") as log:
                subprocess.run(["debugfs", "-w", "-z", undo, "-f", batch, SOURCE],
                               stdout=log, stderr=subprocess.STDOUT, check=True)
            for path, (data, mode, label) in payload.items():
                assert audit.debugfs(SOURCE, f"cat {path}") == data, path
                assert f'Mode:  {mode[-4:]}'.encode() in audit.debugfs(SOURCE, f"stat {path}"), path
                assert label.encode() in audit.debugfs(SOURCE, f"ea_list {path}"), path
            for path, data in original.items():
                assert audit.debugfs(SOURCE, f"cat {path}") == data, path
            with (OUT / "egl-r2-e2fsck.txt").open("w") as log:
                subprocess.run(["e2fsck", "-fn", SOURCE], stdout=log, stderr=subprocess.STDOUT, check=True)
        except Exception:
            if undo.is_file():
                subprocess.run(["e2undo", undo, SOURCE], check=True)
                assert digest(SOURCE) == SOURCE_HASH
            raise
        SOURCE.rename(TARGET)
        image_hash = digest(TARGET)
        (OUT / "egl-r2-system.sha256").write_text(f"{image_hash}  {TARGET.name}\n")
        (OUT / "egl-r2-files.sha256").write_text(
            "".join(f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path, (data, _, _) in payload.items())
        )
        print(f"Verified R2 filesystem and staged files: {image_hash}", flush=True)


if __name__ == "__main__":
    main()
