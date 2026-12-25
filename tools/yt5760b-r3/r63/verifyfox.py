import struct
import subprocess as sp
import sys
import zipfile
from pathlib import Path as P

if not __debug__:
    raise RuntimeError("Assertions required")
archives = list(P("fox").glob("YT*.zip"))
assert len(archives) == 2
for a in archives:
    ref = a.parent / (
        "restore-unsigned.zip" if "rollback" in a.name else "test-unsigned.zip"
    )
    with a.open("rb") as f:
        n = f.seek(-6, 2) + 6
        start, magic, comment = struct.unpack("<HHH", f.read())
        assert magic == 65535 and 6 < start <= comment
        f.seek(-start, 2)
        P("signature.der").write_bytes(f.read(start - 6))
        f.seek(0)
        with sp.Popen(
            [
                "openssl",
                "cms",
                "-verify",
                "-binary",
                "-inform",
                "DER",
                "-in",
                "signature.der",
                "-content",
                "/dev/stdin",
                "-noverify",
                "-nointern",
                "-certfile",
                sys.argv[1],
                "-out",
                "/dev/null",
            ],
            stdin=sp.PIPE,
        ) as p:
            todo = n - comment - 2
            while todo:
                data = f.read(min(1048576, todo))
                assert data
                p.stdin.write(data)
                todo -= len(data)
            p.stdin.close()
            assert p.wait() == 0
    with zipfile.ZipFile(ref) as old, zipfile.ZipFile(a) as new:
        assert len(set(new.namelist())) == len(new.namelist())
        for name in old.namelist():
            assert old.read(name) == new.read(name), name
        for x in set(new.namelist()) - set(old.namelist()):
            assert x.startswith("META-INF/")
            new.read(x)
        print(a, "signature and all entries passed", flush=True)
