"""Stage the R23B sleep, media and Vulkan components in a private copy of R22."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

BASE = "01b0a979e5d279f6dde96f927faba07cfd6f18f61622f970f4e980d230537b81"
OUTPUT = Path("r23b.img")
FILES = [
    ("/system/framework/yt5760b-media.jar", "0644", "system_file"),
    ("/system/bin/yt5760b_acc", "0755", "yt5760b_acc_exec"),
    ("/system/framework/yt5760b-quiet.jar", "0644", "system_file"),
]
MEDIA = ["/system/etc/init/yt5760b-media.rc"]


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def debug(command, write=False):
    args = ["debugfs"] + (["-w"] if write else [])
    return subprocess.check_output(args + ["-R", command, str(OUTPUT)], text=True)


def extract(path):
    return subprocess.check_output(["debugfs", "-R", "cat " + path, str(OUTPUT)])


def main(source, vendor, drivers):
    require(__debug__, "Run Python without -O")
    require(vendor.is_file() and drivers.is_file(), "Missing private inputs")
    require(source.stat().st_size == 3072 * 1048576, "Expected raw 3 GiB R22 image")
    with zipfile.ZipFile("yt5760b-quiet.jar") as jar:
        require(not jar.testzip() and b"LR23Quiet;" in jar.read("classes.dex"), "Invalid helper")
    require(Path("yt5760b_acc").read_bytes()[:6] == b"\x7fELF\x02\x01", "Expected ELF64 adapter")
    with source.open("rb") as src:
        digest = hashlib.sha256()
        with OUTPUT.open("xb") as dst:
            zero = bytes(1048576)
            for block in iter(lambda: src.read(len(zero)), b""):
                digest.update(block)
                if block == zero:
                    dst.seek(len(zero), 1)
                else:
                    dst.write(block)
            dst.truncate()
    require(digest.hexdigest() == BASE, "Wrong R22 baseline")
    original = {path: extract(path) for path in MEDIA}
    with tempfile.TemporaryDirectory(dir=".") as scratch:
        label = Path(scratch) / "label"
        for path, mode, context in FILES:
            name = Path(path).name
            if name != "yt5760b-quiet.jar":
                require(context in debug("stat " + path), "Unexpected existing context")
                debug("rm " + path, True)
            require(not debug("stat " + path).strip(), "Unexpected existing file")
            debug(f"write {name} {path}", True)
            debug(f"sif {path} mode 010{mode}", True)
            label.write_bytes(f"u:object_r:{context}:s0\0".encode())
            debug(f"ea_set -f {label} {path} security.selinux", True)
            stat = debug("stat " + path)
            require("User:     0   Group:     0" in stat and "Mode:  " + mode in stat
                    and context + ":s0" in stat, "Metadata mismatch for " + path)
            require(extract(path) == Path(name).read_bytes(), "Readback mismatch for " + path)
    for path in MEDIA:
        require(original[path] and original[path] == extract(path), "R22 media file changed")
    subprocess.run([sys.executable, str(Path(__file__).with_name("vulkan.py")),
                    str(OUTPUT), str(vendor), str(drivers)], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: python3 stage.py R22.img vendor.ext4 librehu_gpu_ddk111_twrp.zip")
    main(*map(Path, sys.argv[1:]))
