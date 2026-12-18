import functools
import pathlib
import re
import subprocess
import tempfile

OUT = pathlib.Path(__file__).resolve().parent
IMAGE = OUT / "lineage17-arm64-ddk111-egl-acc-protected-mount.img"
VENDOR = OUT.parents[2] / "work/lineage17-stock-vendor-audit.ext4"
SLOTS = {
    "/apex/com.android.runtime": "/system/apex/com.android.runtime.release",
}
CONFIG = "/system/etc/ld.config.28.txt"


def debugfs(image, command):
    return subprocess.check_output(["debugfs", "-R", command, image], stderr=subprocess.DEVNULL)


def audit(image):
    config = debugfs(image, f"cat {CONFIG}").decode().split("[system]")[1].split("[vendor]")[0]
    settings = {}
    for key, op, value in re.findall(r"^\s*(namespace\.[\w.]+)\s*(\+?=)\s*(\S+)", config, re.M):
        settings[key] = settings.get(key, "") + ":" + value if op == "+=" else value

    @functools.lru_cache(maxsize=None)
    def directory(path):
        candidates = [(image, path)]
        if path.startswith("/vendor/"):
            candidates = [(image, path.replace("/vendor", "/odm/yt5760b-gpu", 1)),
                          (VENDOR, path.removeprefix("/vendor"))]
        for root, staged in SLOTS.items():
            if path.startswith(root + "/"):
                candidates = [(image, path.replace(root, staged, 1))]
        found = {}
        for filesystem, location in candidates:
            data = debugfs(filesystem, "ls -p " + location).decode()
            for row in data.splitlines():
                fields = row.split("/")
                if len(fields) >= 7 and fields[5].endswith(".so"):
                    found.setdefault(fields[5], (filesystem, location + "/" + fields[5]))
        return found

    def resolve(namespace, name, lib, seen=()):
        if namespace in seen:
            return None
        if name in ("libc.so", "libm.so", "libdl.so"):
            provider = directory(f"/apex/com.android.runtime/{lib}/bionic").get(name)
            if provider:
                return "runtime", *provider
        for path in settings.get(f"namespace.{namespace}.search.paths", "").split(":"):
            if not path:
                continue
            provider = directory(path.replace("${LIB}", lib)).get(name)
            if provider:
                return namespace, *provider
        for link in settings.get(f"namespace.{namespace}.links", "").split(","):
            allowed = settings.get(f"namespace.{namespace}.link.{link}.shared_libs", "").split(":")
            if name in allowed or settings.get(f"namespace.{namespace}.link.{link}.allow_all_shared_libs") == "true":
                result = resolve(link, name, lib, seen + (namespace,))
                if result:
                    return result
        return None

    with tempfile.TemporaryDirectory() as scratch:
        tmp = pathlib.Path(scratch)

        @functools.lru_cache(maxsize=None)
        def extract(source, path):
            local = tmp / f"elf-{extract.cache_info().misses}"
            debugfs(source, f"dump {path} {local}")
            assert local.is_file(), path
            return local

        @functools.lru_cache(maxsize=None)
        def needed(source, path):
            data = subprocess.check_output(["readelf", "-Wd", extract(source, path)], text=True)
            return re.findall(r"Shared library: \[([^\]]+)\]", data)

        @functools.lru_cache(maxsize=None)
        def symbols(source, path):
            data = subprocess.check_output(["readelf", "-W", "--dyn-syms", extract(source, path)], text=True)
            imports, exports = set(), set()
            for row in data.splitlines():
                match = re.match(r"^\s*\d+: .*?\s(GLOBAL|WEAK)\s+(DEFAULT|PROTECTED)\s+(\S+)\s+(\S+)", row)
                if not match:
                    continue
                binding, visibility, section, name = match.groups()
                if binding == "GLOBAL" and section == "UND":
                    imports.add(name)
                elif binding in ("GLOBAL", "WEAK") and section != "UND" and visibility in ("DEFAULT", "PROTECTED"):
                    exports.add(name.replace("@@", "@"))
                    if "@@" in name:
                        exports.add(name.split("@@", 1)[0])
            return imports, exports

        failures = []
        for lib, elf_header, machine in (("lib", 1, 40), ("lib64", 2, 183)):
            queue = []
            seen = set()
            graph = {}
            for kind in ("EGL", "GLESv1_CM", "GLESv2"):
                filename = f"lib{kind}_mtk.so"
                source, path = directory(f"/vendor/{lib}/egl")[filename]
                assert "/odm/yt5760b-gpu/" in path
                queue.append(("sphal", source, path))
            if lib == "lib" and "libqync.so" in directory("/vendor/lib"):
                private_sync = resolve("sphal", "libs9nc.so", lib)
                assert private_sync and "/odm/yt5760b-gpu/" in private_sync[2]
                queue.append(private_sync)
            while queue:
                namespace, source, path = queue.pop()
                if (namespace, source, path) in seen:
                    continue
                seen.add((namespace, source, path))
                with extract(source, path).open("rb") as stream:
                    header = stream.read(20)
                assert header[:5] == b"\x7fELF" + bytes((elf_header,)) and int.from_bytes(header[18:20], "little") == machine, path
                parents = graph.setdefault((namespace, source, path), set())
                for name in needed(source, path):
                    dependency = resolve(namespace, name, lib)
                    if dependency:
                        if namespace != dependency[0]:
                            print(f"{lib} {namespace} -> {dependency[0]}: {name}")
                        parents.add(dependency)
                        queue.append(dependency)
                    else:
                        failures.append((lib, namespace, path, name))
            for item in seen:
                namespace, source, path = item
                pending = list(graph[item])
                closure = {item}
                exports = set()
                while pending:
                    provider = pending.pop()
                    if provider in closure:
                        continue
                    closure.add(provider)
                    exports.update(symbols(*provider[1:])[1])
                    pending.extend(graph[provider])
                missing = symbols(source, path)[0] - exports
                if missing:
                    failures.append((lib, namespace, path, "symbols " + ", ".join(sorted(missing))))
            print(f"{lib}: checked {len(seen)} libraries from the three staged EGL/GLES entry points")
        for lib, namespace, path, name in sorted(set(failures)):
            print(f"UNRESOLVED {lib} {namespace} {path}: {name}")
        return failures


if __name__ == "__main__":
    import sys
    raise SystemExit(bool(audit(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else IMAGE)))
