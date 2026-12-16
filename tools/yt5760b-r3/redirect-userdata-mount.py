import pathlib
import re
import runpy
import subprocess
import tempfile


OUT = pathlib.Path(__file__).resolve().parent
PROTECT = runpy.run_path(str(OUT / "protect-userdata.py"))
SOURCE = PROTECT["IMAGE"]
TARGET = OUT / "lineage17-arm64-ddk111-egl-acc-protected-mount.img"
INIT = "/odm/yt5760b-init.ac8257.rc"
FSTAB = "/odm/yt5760b-fstab.ac8257"


def main():
    assert SOURCE.is_file() and not TARGET.exists()
    vendor_init = (OUT / "live-init.ac8257.rc").read_bytes().replace(bytes((13, 10)), bytes((10,)))
    mount_line = b"    mount_all /vendor/etc/fstab.ac8257\n"
    assert vendor_init.count(mount_line) == 1
    vendor_init = vendor_init.replace(mount_line, f"    mount_all {FSTAB}\n".encode())
    vendor_init, removals = re.subn(
        rb"(?m)^[ \t]*exec /system/bin/tune2fs [^\n]*/by-name/userdata[ \t]*\n", b"", vendor_init
    )
    assert removals == 1
    fstab = (OUT / "fstab.ac8257.no-format").read_bytes()
    row = PROTECT["userdata_entry"](fstab.decode())
    assert not any(flag in row for flag in ("autoformat", "formattable", "resize"))

    def debugfs(command):
        return subprocess.check_output(["debugfs", "-R", command, SOURCE], stderr=subprocess.DEVNULL)

    root = debugfs("cat /init.rc")
    old_import = b"import /vendor/etc/init/hw/init.$" + b"{ro.hardware}.rc\n"
    assert root.count(old_import) == 1
    root = root.replace(old_import, f"import {INIT}\n".encode())
    assert not debugfs(f"stat {INIT}") and not debugfs(f"stat {FSTAB}")

    with tempfile.TemporaryDirectory(prefix="yt5760b-protected-mount-") as work:
        scratch = pathlib.Path(work)
        vendor_context = scratch / "vendor-context"
        vendor_context.write_bytes(b"u:object_r:vendor_configs_file:s0\0")
        root_context = scratch / "root-context"
        debugfs(f"ea_get -f {root_context} /init.rc security.selinux")
        commands = ["rm /init.rc"]
        for i, (path, data, context, mode, group) in enumerate((
            ("/init.rc", root, root_context, "0100750", 2000),
            (INIT, vendor_init, vendor_context, "0100644", 0),
            (FSTAB, fstab, vendor_context, "0100644", 0),
        )):
            payload = scratch / f"payload{i}"
            payload.write_bytes(data)
            commands.extend((
                f"write {payload} {path}", f"set_inode_field {path} mode {mode}",
                f"set_inode_field {path} uid 0", f"set_inode_field {path} gid {group}",
                f"ea_set -f {context} {path} security.selinux",
            ))
        batch = scratch / "stage.txt"
        batch.write_text("\n".join(commands) + "\n")
        with (OUT / "protected-mount-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, SOURCE], stdout=log, stderr=subprocess.STDOUT, check=True)
        for path, data in (("/init.rc", root), (INIT, vendor_init), (FSTAB, fstab)):
            assert debugfs("cat " + path) == data, path
        assert debugfs("cat /system/usr/keylayout/Mtk_Extern_Touchscreen.kl")
        assert debugfs("cat /system/etc/init/yt5760b-acc.rc")
    with (OUT / "protected-mount-e2fsck.txt").open("w") as log:
        subprocess.run(["e2fsck", "-fn", SOURCE], stdout=log, stderr=subprocess.STDOUT, check=True)
    SOURCE.rename(TARGET)
    digest = PROTECT["digest"](TARGET)
    (OUT / "acc-no-format-system.sha256").write_text(f"{digest}  {TARGET.name}\n")
    print(f"Verified the direct protected init mount path: {digest}", flush=True)


if __name__ == "__main__":
    main()
