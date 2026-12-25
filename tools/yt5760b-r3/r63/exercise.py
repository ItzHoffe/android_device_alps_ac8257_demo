import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path as P

if len(sys.argv) != 4:
    raise SystemExit("Usage: exercise.py R60-system R60-vendor hosthash")
if not __debug__:
    raise RuntimeError("Assertions required")


def sha(f):
    with open(f, "rb") as s:
        return hashlib.file_digest(s, "sha256").hexdigest()


def run(action, root, fail=False, override=None):
    z = (
        override
        or next(P("fox").glob("YT5760B-*" + action + "-OrangeFox-R2.zip")).resolve()
    )
    script = (
        zipfile.ZipFile(z).read("META-INF/com/google/android/update-binary").decode()
    )
    part = script[script.index('cat > "$scratch/list"') :].split(
        "recovery_hash=$(digest /dev/block/by-name/recovery)"
    )[0]
    assert "/dev/block" not in part and "mount " not in part
    prefix = """set -eu
fail(){ echo "$*" >&2; exit 1; }
say(){ :; }
idle(){ :; }
digest(){ result=$(sha256sum "$1") || return 1; echo "${result%% *}"; }
system=$PWD/system.img
vendor=$PWD/vendor.img
scratch=$PWD
zip=$1
"""
    prefix += 'fast="$2"' + '\ndigest(){ "$fast" "$1"; }\n'
    a = subprocess.run(
        ["sh", "-c", prefix + part, "test", str(z), str(P(sys.argv[3]).resolve())],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    if fail:
        assert a.returncode != 0 and fail in a.stderr, a.stderr
    else:
        assert a.returncode == 0, a.stderr
    print(action, "rejected: " + fail if fail else "rehearsed", flush=True)


rows = [line.split() for line in P("fox/images.txt").read_text().splitlines()]
assert [r[0] for r in rows] == ["system", "vendor"]
with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
    root = P(tmp)
    assert shutil.disk_usage(root).free > 4500000000
    for n, f in [("system", sys.argv[1]), ("vendor", sys.argv[2])]:
        shutil.copyfile(f, root / (n + ".img"))
    with (root / "system.img").open("r+b") as f:
        x = f.read(1)
        f.seek(0)
        f.write(bytes([x[0] ^ 1]))
    run("test", root, "Unexpected system range 0")
    with (root / "system.img").open("r+b") as f:
        f.write(x)

    def original():
        for n, old, new in rows:
            assert sha(root / (n + ".img")) == old

    bad = root / "broken.zip"
    with (
        zipfile.ZipFile(next(P("fox").glob("YT*-test-*.zip"))) as z,
        zipfile.ZipFile(bad, "w") as w,
    ):
        victim = [k for k in z.namelist() if k.startswith("vendor/")][-1]
        for k in z.namelist():
            w.writestr(k, b"broken" if k == victim else z.read(k))
    run("test", root, "Bad payload vendor", bad)
    original()
    print("No image changed on corrupt late payload", flush=True)
    with zipfile.ZipFile(next(P("fox").glob("YT*-test-*.zip"))) as z:
        key = next(k for k in z.namelist() if k.startswith("system/"))
        with (root / "system.img").open("r+b") as f:
            f.seek(int(key.split("/")[1]) * (16 << 20))
            f.write(z.read(key))
    run("rollback", root)
    original()
    print("Partial update at range boundary rolled back", flush=True)
    run("test", root)
    for n, old, new in rows:
        assert sha(root / (n + ".img")) == new
    run("rollback", root)
    for n, old, new in [
        l.split() for l in P("fox/images.txt").read_text().splitlines()
    ]:
        assert sha(root / (n + ".img")) == old
    print("R63 and restored R60 matched both complete image hashes")
