"""Generate matched, unsigned OrangeFox R2 packages from raw ext4 images on the build host."""

import hashlib
import pathlib
import re
import subprocess
import sys
import zipfile

P = pathlib.Path
M = 16 << 20
meta = "META-INF/com/google/android/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def generate(template, old_system, old_vendor, system, vendor):
    originals = {"system": P(old_system), "vendor": P(old_vendor)}
    out = P("fox")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    template = P(template)
    require(
        sha(template.read_bytes())
        == "647cf4072a53d5377bbe02dd1635649b6e1b089fa256ed3432d8f35458d081f4",
        "template",
    )
    with zipfile.ZipFile(template) as z:
        script = z.read(meta + "update-binary").decode()
        helper = z.read("foxhash")
    require(
        script.count("85d748e987e04d592f3c0b17782f9a91c9380a02c2f7131ae072faff144dd29f")
        == 2,
        "R59 boot guard",
    )
    table = re.findall(
        r"^(system|vendor) (\d+) ([0-9a-f]{64}) ([0-9a-f]{64})$", script, re.MULTILINE
    )
    require(len(table) == 242, "source range count")
    candidates = {"system": system, "vendor": vendor}
    rows = []
    full = {}
    with (
        zipfile.ZipFile(out / "restore-unsigned.zip", "x", 8, compresslevel=3) as rev,
        zipfile.ZipFile(out / "test-unsigned.zip", "x", 8, compresslevel=3) as test,
    ):
        for part, count in [("system", 192), ("vendor", 50)]:
            old = originals[part]
            new = P(candidates[part])
            require(
                old.stat().st_size == new.stat().st_size == count * M, part + " size"
            )
            x, y = hashlib.sha256(), hashlib.sha256()
            with old.open("rb") as a, new.open("rb") as b:
                for i in range(count):
                    u = a.read(M)
                    v = b.read(M)
                    if i == 0:
                        require(v[1080:1082] == b"\x53\xef", "raw ext4 required")
                    h, k = sha(u), sha(v)
                    p, n, _, want = table[len(rows)]
                    require((p, int(n)) == (part, i) and want == h, "R60 preimage")
                    x.update(u)
                    y.update(v)
                    rows.append((part, i, h, k))
                    if h != k:
                        rev.writestr(f"{part}/{i}", u)
                        test.writestr(f"{part}/{i}", v)
            full[part] = (x.hexdigest(), y.hexdigest())
            require(x.hexdigest() in script, "R60 partition digest")
        require(
            full["system"][1]
            == "c06d6ed8a856f7a869f8d3c3aeeb241ff38b0203d66dfee16622aa91deadc979",
            "pinned R62P with both Vulkan ABIs",
        )
        require(full["system"][0] != full["system"][1], "unchanged system")
        for z, reverse in [(test, False), (rev, True)]:
            lines = "".join(
                f"{p} {i} {k} {h}\n" if reverse else f"{p} {i} {h} {k}\n"
                for p, i, h, k in rows
            )
            s = (
                script[: script.index("system 0 ")]
                + lines
                + script[script.index("\nLIST\n") + 1 :]
            )
            require(full["vendor"][0] != full["vendor"][1], "missing policy")
            guard = '[ "$dev" = "$vendor" ] || [ "$dev" = "$system" ] || fail "Unexpected destination"'
            require(
                s.count('[ "$dev" = "$system" ] || fail "System only"') == 1,
                "input guard",
            )
            s = s.replace('[ "$dev" = "$system" ] || fail "System only"', guard)
            require(s.count(guard) == 1, "dual guard")
            title = (
                "R63 to R60 rollback"
                if reverse
                else "R60 to R63 test (SELinux Permissive)"
            )
            s = s.replace(
                "Checking both partitions before any write",
                title + " - verifying system and vendor before any write",
            )
            s = s.replace(
                "Verifying complete images",
                "Verifying full images including Vulkan and SELinux",
            )
            require(
                "idle\n " + guard in s
                and s.index("Verified all input and payload ranges") < s.index(guard),
                "order",
            )
            if reverse:
                s = s.replace(
                    '[ "$actual" = "$source" ]  || fail',
                    '[ "$actual" = "$source" ] || [ "$actual" = "$target" ] || fail',
                )
                require(
                    '= "$target" ] || fail "Unexpected $part' in s, "rollback guard"
                )
            else:
                for h, k in full.values():
                    s = s.replace(h, k)
            require(
                "Vendor only" not in s
                and s.count('of="$dev"') == 1
                and "Requires OrangeFox R2" in s,
                "write scope",
            )
            subprocess.run(["sh", "-n"], input=s, text=True, check=True)
            z.writestr("foxhash", helper)
            z.writestr(meta + "update-binary", s)
            z.writestr(meta + "updater-script", "# Checked by update-binary\n")
    for f in out.glob("*.zip"):
        with zipfile.ZipFile(f) as z:
            direction = f.name.startswith("test")
            for p, i, h, k in rows:
                name = f"{p}/{i}"
                if h != k:
                    require(sha(z.read(name)) == (k if direction else h), name)
                else:
                    require(name not in z.namelist(), name)
            print(f.name, "verified", len(rows), "ranges", flush=True)
    (out / "images.txt").write_text(
        "".join(f"{p} {h} {k}\n" for p, (h, k) in full.items())
    )


if __name__ == "__main__":
    generate(*sys.argv[1:])
