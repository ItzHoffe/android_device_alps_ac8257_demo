import hashlib
import pathlib
import shutil
import subprocess
import tempfile
import zipfile


OUT = pathlib.Path(__file__).resolve().parent
BASE = OUT.parent / "current-v7-system-only"
AUDIT = BASE / "offline-audit"
ORIGINAL = BASE / "lineage17-v7-with-boot-trace.img"
CANDIDATE = OUT / "lineage17-arm64-ddk111-egl.img"
SOURCE_HASH = "b4841e484d81138473620bad1511119a09e8827ca13c698790114b222b6840e5"
RELEASE_HASH = "41a1d48d4d457c18901316abfb442b7042cdb0dbca499788534c5643bf61894c"
OVERLAY = "/odm/yt5760b-gpu"
GFX_LIBS = ("libhidlbase.so", "libhidltransport.so", "libhwbinder.so", "libunwindstack.so")
LINK = "namespace.sphal.link.default.shared_libs"
INIT = "/system/etc/init/yt5760b-ddk111-egl.rc"
LINK_CONFIG = "/system/etc/ld.config.28.txt"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def debugfs(image, command):
    return subprocess.check_output(["debugfs", "-R", command, image], stderr=subprocess.DEVNULL)


def payload():
    release = AUDIT / "librehu_gpu_ddk111_twrp.zip"
    assert digest(release) == RELEASE_HASH
    files = {}
    with zipfile.ZipFile(release) as archive:
        for name in archive.namelist():
            path = name.removeprefix("files/payload/vendor/")
            if path.startswith("librehu/ddk111/lib"):
                destination = path.removeprefix("librehu/ddk111/")
                if destination.endswith(".so"):
                    files[destination] = archive.read(name)
            elif path.startswith("firmware/rgx_ddk111.fw.") or path in ("lib/libgex.so", "lib64/libgex.so"):
                files[path] = archive.read(name)
    donor = AUDIT / "donor-arm64"
    manifest = (donor / "verified-donor.txt").read_text().splitlines()[1:]
    for row in manifest:
        sha, url_path = row.split()
        name = url_path.removeprefix("proprietary/vendor/lib64/")
        if name in ("hw/gralloc.mt6761.so", "hw/gralloc.default.so"):
            continue
        data = (donor / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == sha
        files["lib64/" + name] = data
    assert "lib64/hw/android.hardware.graphics.mapper@2.0-impl-2.1.so" in files
    assert "lib64/egl/libEGL_mtk.so" in files and "lib/egl/libEGL_mtk.so" in files
    assert "firmware/rgx_ddk111.fw.22.68.54.30" in files
    assert not any("vulkan" in name.lower() or "permissions" in name for name in files)
    for name, body in files.items():
        if name.startswith("lib64/"):
            assert body[:6] == b"\x7fELF\x02\x01" and body[18:20] == b"\xb7\x00", name
        elif name.startswith("lib/"):
            assert body[:6] == b"\x7fELF\x01\x01" and body[18:20] == b"\x28\x00", name
    return files


def main():
    assert not CANDIDATE.exists()
    assert digest(ORIGINAL) == SOURCE_HASH
    files = payload()
    cfg = debugfs(ORIGINAL, "cat " + LINK_CONFIG).decode()
    assert cfg.count("namespace.sphal.links = rs,default,vndk") == 1
    allow = LINK + " += " + ":".join(GFX_LIBS)
    assert allow not in cfg
    lines = cfg.splitlines()
    index = max(i for i, line in enumerate(lines) if line.startswith(LINK))
    lines.insert(index + 1, allow)
    patched = ("\n".join(lines) + "\n").encode()
    init = (
        "on early-init\n"
        f"    mount overlay overlay /vendor ro lowerdir={OVERLAY}:/vendor\n"
        '    write /dev/kmsg "<5>YT5760B-L17: DDK 1.11 EGL overlay mount attempted"\n'
    ).encode()

    with tempfile.TemporaryDirectory(prefix="yt5760b-egl-") as name:
        tmp = pathlib.Path(name)
        edit = OUT / "system.partial"
        if edit.exists():
            assert digest(edit) == SOURCE_HASH, "Existing partial image differs from the verified source"
        else:
            subprocess.run(["cp", "--sparse=always", "--reflink=auto", ORIGINAL, edit], check=True)
        commands = []
        inputs = {}
        contexts = {}

        def annotate(path, mode, label):
            context = contexts.setdefault(label, tmp / label)
            context.write_bytes(("u:object_r:" + label + ":s0\0").encode())
            commands.extend((
                f"set_inode_field {path} mode {mode}",
                f"set_inode_field {path} uid 0",
                f"set_inode_field {path} gid 0",
                f"ea_set -f {context} {path} security.selinux",
            ))

        def stage(path, body, label):
            local = tmp / f"payload-{len(inputs)}"
            local.write_bytes(body)
            inputs[path] = body
            commands.append(f"write {local} {path}")
            annotate(path, "0100644", label)

        directories = {pathlib.PurePosixPath(OVERLAY)}
        for name in files:
            path = pathlib.PurePosixPath(OVERLAY, name).parent
            while str(path).startswith(OVERLAY):
                directories.add(path)
                path = path.parent
        for path in sorted(directories, key=lambda x: (len(x.parts), str(x))):
            commands.append(f"mkdir {path}")
            annotate(path, "0040755", "vendor_file")

        for name, body in sorted(files.items()):
            label = "vendor_file" if name.startswith("firmware/") else "same_process_hal_file"
            stage(OVERLAY + "/" + name, body, label)

        commands.append("rm " + LINK_CONFIG)
        original_context = tmp / "linker-context"
        debugfs(ORIGINAL, f"ea_get -f {original_context} {LINK_CONFIG} security.selinux")
        context = original_context.read_bytes().rstrip(b"\0").decode()
        user, role, label, level = context.split(":")
        assert (user, role, level) == ("u", "object_r", "s0")
        stage(LINK_CONFIG, patched, label)
        stage(INIT, init, "system_file")
        batch = tmp / "edit.txt"
        batch.write_text("\n".join(commands) + "\n")
        with (OUT / "system-edit.log").open("w") as log:
            subprocess.run(["debugfs", "-w", "-f", batch, edit], stdout=log, stderr=subprocess.STDOUT, check=True)

        for path, data in inputs.items():
            assert debugfs(edit, "cat " + path) == data, path
            inode = debugfs(edit, "stat " + path)
            assert b"Mode:  0644" in inode and b"security.selinux" in inode, path
        for path in ("/init.rc", "/init.zygote64_32.rc", "/system/bin/surfaceflinger", "/system/bin/bootanimation"):
            assert debugfs(edit, "cat " + path) == debugfs(ORIGINAL, "cat " + path), path
        assert edit.stat().st_size == ORIGINAL.stat().st_size == 3221225472
        with (OUT / "system-e2fsck.txt").open("w") as log:
            subprocess.run(["e2fsck", "-fn", edit], stdout=log, stderr=subprocess.STDOUT, check=True)
        (OUT / "yt5760b-ddk111-egl.rc").write_bytes(init)
        (OUT / "ld.config.28.txt").write_bytes(patched)
        (OUT / "graphics-manifest.sha256").write_text(
            "".join(f"{hashlib.sha256(body).hexdigest()}  {OVERLAY}/{name}\n" for name, body in sorted(files.items()))
        )
        edit.rename(CANDIDATE)
        (OUT / (CANDIDATE.name + ".sha256")).write_text(f"{digest(CANDIDATE)}  {CANDIDATE.name}\n")
        print(f"Verified {len(files)} graphics payload files and the 3 GiB ext4 system image", flush=True)


if __name__ == "__main__":
    main()
