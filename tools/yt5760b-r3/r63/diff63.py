import re
from pathlib import Path as P

if not __debug__:
    raise RuntimeError("Assertions required")


def parse(x):
    out = set()
    for line in x:
        if line.startswith("(allowx "):
            assert " proc_ged (ioctl file " in line, line
            s = line.split()[1]
            vals = line
            for a, b in re.findall(r"\(range (0x\w+) (0x\w+)\)", line):
                vals = vals.replace(
                    "(range " + a + " " + b + ")",
                    " ".join(hex(i) for i in range(int(a, 16), int(b, 16) + 1)),
                )
            for val in re.findall(r"0x[0-9a-f]+", vals):
                out.add(("GED", s, val))
        elif line.startswith("(allow "):
            s, d, c, *ops = re.findall("[a-z0-9_]+", line)[1:]
            for o in ops:
                out.add(("allow", s, d, c, o))
        else:
            raise ValueError(line)
    return out


a, b = [set(P(n + ".dump").read_text().splitlines()) for n in ("base", "policy")]
removed = parse(a - b)
added = parse(b - a)
assert removed <= added
want = parse(
    [
        l.replace("_28_0", "")
        for l in P(__file__).with_name("r63.cil").read_text().splitlines()
        if l.startswith("(")
    ]
)
assert added - removed == want and len(want) == 50
print(
    "Full compiled policy diff equals r63.cil. No removed access or unrelated rule/label changes."
)
print("41 ordinary permissions for 3 vendor HAL services, 9 new GED ioctl pairs")
for k in sorted(want):
    if k[0] == "GED":
        print(" ".join(k))
