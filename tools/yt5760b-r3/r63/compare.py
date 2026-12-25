import hashlib
import os
import stat
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")


def sha(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inv(root):
    result = {}
    for p in Path(root).rglob("*"):
        s = p.lstat()
        meta = (
            s.st_uid,
            s.st_gid,
            s.st_mode,
            tuple(
                sorted(
                    (k, os.getxattr(p, k, follow_symlinks=False))
                    for k in os.listxattr(p, follow_symlinks=False)
                )
            ),
        )
        data = (
            sha(p)
            if stat.S_ISREG(s.st_mode)
            else os.readlink(p)
            if stat.S_ISLNK(s.st_mode)
            else None
        )
        result[str(p.relative_to(root))] = (meta, data)
    return result


x = inv("venref")
y = inv("stage")
assert x.keys() == y.keys()
diff = {k for k in x if x[k] != y[k]}
print(len(x), "entries compared", sorted(diff))
assert diff == {"etc/selinux/vendor_sepolicy.cil", "etc/selinux/precompiled_sepolicy"}
for k in sorted(diff):
    assert x[k][0] == y[k][0] and y[k][1] == sha(
        "vendor.cil" if k.endswith("cil") else "policy.bin"
    )
    print(k, y[k][1], "metadata preserved")
