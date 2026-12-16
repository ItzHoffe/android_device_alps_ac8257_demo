import hashlib
import os
import pathlib
import re
import runpy
import shutil
import subprocess
import sys
import tempfile


OUT = pathlib.Path(__file__).resolve().parent
BEZEL = runpy.run_path(str(OUT / "add-bezel-layout.py"))
SOURCE = BEZEL["UPDATED"]
TARGET = OUT / "lineage17-arm64-ddk111-egl-acc.img"
PARTIAL = TARGET.with_suffix(".partial")
POLICY_ROOT = "/system/etc/selinux/"
POLICY = POLICY_ROOT + "plat_sepolicy.cil"
FILE_CONTEXTS = POLICY_ROOT + "plat_file_contexts"
POLICY_HASH = POLICY_ROOT + "plat_sepolicy_and_mapping.sha256"
EXECUTABLE = "/system/bin/yt5760b_acc"
INIT = "/system/etc/init/yt5760b-acc.rc"
INPUTS = OUT.parent / "current-v7-system-only/offline-audit/inputs"


def prepare_ext4(image):
    def debugfs(command):
        return subprocess.check_output(["debugfs", "-R", command, image], stderr=subprocess.DEVNULL)

    layout = debugfs("cat " + BEZEL["TARGET"])
    assert layout == (OUT / pathlib.Path(BEZEL["TARGET"]).name).read_bytes()
    platform = debugfs("cat " + POLICY)
    assert platform == (INPUTS / "system/etc/selinux/plat_sepolicy.cil").read_bytes()
    assert not debugfs("stat " + EXECUTABLE)
    assert not debugfs("stat " + INIT)
    assert b"yt5760b_acc" not in platform
    policy = platform.rstrip() + b"\n" + (OUT / "yt5760b-acc.cil").read_bytes()
    file_contexts = debugfs("cat " + FILE_CONTEXTS).rstrip() + (
        b"\n/system/bin/yt5760b_acc -- u:object_r:yt5760b_acc_exec:s0\n"
    )
    mapping = debugfs("cat " + POLICY_ROOT + "mapping/28.0.cil")
    assert mapping == (INPUTS / "system/etc/selinux/mapping/28.0.cil").read_bytes()
    new_policy_hash = hashlib.sha256(policy + mapping).hexdigest().encode() + b"\n"
    program = (OUT / "yt5760b_acc").read_bytes()
    assert program[:6] == b"\x7fELF\x02\x01" and program[18:20] == b"\xb7\x00"

    with tempfile.TemporaryDirectory(prefix="yt5760b-acc-image-") as work:
        scratch = pathlib.Path(work)
        patch_policy = scratch / "plat_sepolicy.cil"
        patch_policy.write_bytes(policy)
        subprocess.run(["dpkg-deb", "-x", OUT / "secilc-host.deb", scratch], check=True)
        compiler = str(scratch / "usr/bin/secilc")
        vendor = INPUTS / "vendor/etc/selinux"
        with (OUT / "acc-policy-validation.txt").open("w") as log:
            subprocess.run(
                [compiler, "-m", "-M", "true", "-G", "-N", "-c", "30",
                 "-o", str(scratch / "compiled"), "-f", "/dev/null", str(patch_policy),
                 str(INPUTS / "system/etc/selinux/mapping/28.0.cil"),
                 str(vendor / "plat_pub_versioned.cil"), str(vendor / "vendor_sepolicy.cil")],
                stdout=log, stderr=subprocess.STDOUT, check=True,
            )
            log.write("Compiled the patched Android platform policy with the XYAuto vendor policy.\n")

        payloads = (
            (POLICY, policy, "0100644", POLICY, True),
            (FILE_CONTEXTS, file_contexts, "0100644", FILE_CONTEXTS, True),
            (POLICY_HASH, new_policy_hash, "0100644", POLICY_HASH, True),
            (INIT, (OUT / "yt5760b-acc.rc").read_bytes(), "0100644",
             "/system/etc/init/yt5760b-ddk111-egl.rc", False),
            (EXECUTABLE, program, "0100755", None, False),
        )
        commands = []
        expected_contexts = {}
        for i, (path, data, mode, relative_context, replace) in enumerate(payloads):
            payload = scratch / f"payload{i}"
            context = scratch / f"context{i}"
            payload.write_bytes(data)
            if relative_context:
                debugfs(f"ea_get -f {context} {relative_context} security.selinux")
            else:
                context.write_bytes(b"u:object_r:yt5760b_acc_exec:s0\0")
            expected_contexts[path] = context.read_bytes()
            if replace:
                commands.append(f"rm {path}")
            commands.extend((
                f"write {payload} {path}",
                f"set_inode_field {path} mode {mode}",
                f"set_inode_field {path} uid 0",
                f"set_inode_field {path} gid 0",
                f"ea_set -f {context} {path} security.selinux",
            ))

        batch = scratch / "stage.txt"
        batch.write_text("\n".join(commands) + "\n")
        with (OUT / "acc-image-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, image], stdout=log, stderr=subprocess.STDOUT, check=True)
        for path, data, mode, _, _ in payloads:
            assert debugfs("cat " + path) == data, path
            actual = scratch / "actual-context"
            debugfs(f"ea_get -f {actual} {path} security.selinux")
            assert actual.read_bytes() == expected_contexts[path], path
            inode = debugfs("stat " + path)
            assert re.search(rb"Mode:\s+" + mode[-4:].encode(), inode), path
            assert re.search(rb"User:\s+0\s+Group:\s+0", inode), path
        assert debugfs("cat " + BEZEL["TARGET"]) == layout

    with (OUT / "acc-system-e2fsck.txt").open("w") as log:
        subprocess.run(["e2fsck", "-fn", image], stdout=log, stderr=subprocess.STDOUT, check=True)


def main():
    if sys.argv[1:] == ["--edit-ext4"]:
        prepare_ext4(PARTIAL)
        return
    assert not TARGET.exists() and not PARTIAL.exists()
    assert SOURCE.stat().st_size == 3221225472
    assert BEZEL["digest"](SOURCE) == (OUT / "bezel-system.sha256").read_text().split()[0]
    shutil.copyfile(SOURCE, PARTIAL)
    if os.name == "nt":
        script = pathlib.Path(__file__).resolve().relative_to(pathlib.Path.cwd())
        subprocess.run(["wsl", "-e", "python3", script.as_posix(), "--edit-ext4"], check=True)
    else:
        prepare_ext4(PARTIAL)
    assert PARTIAL.stat().st_size == SOURCE.stat().st_size
    updated_hash = BEZEL["digest"](PARTIAL)
    PARTIAL.rename(TARGET)
    (OUT / "acc-system.sha256").write_text(f"{updated_hash}  {TARGET.name}\n")
    print(f"Verified the ACC adapter, bezel layout and ext4 image {updated_hash}", flush=True)


if __name__ == "__main__":
    main()
