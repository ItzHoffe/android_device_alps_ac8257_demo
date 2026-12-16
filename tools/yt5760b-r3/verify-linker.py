import functools,pathlib,re,runpy,subprocess,sys,tempfile
base=pathlib.Path("outputs/YT5760B-LineageOS-17.1/current-v7-system-only/offline-audit")
test=pathlib.Path(__file__).resolve().parent
profile=runpy.run_path(str(test/"prepare-system.py"))
image=base.parent/"lineage17-v7-with-boot-trace.img"
archive=pathlib.Path("work/lineage17-stock-vendor-audit.ext4")
donor=base/"donor-arm64"
def dbg(img,arg):
    return subprocess.run(["debugfs","-R",arg,str(img)],capture_output=True,check=True,text=True).stdout
def readelf(*args):
    return subprocess.check_output(["readelf","-W",*map(str,args)],text=True)
@functools.lru_cache(maxsize=None)
def needed(p):
    return re.findall(r"Shared library: \[([^\]]+)\]",readelf("-d",p))
def symbols(path):
    out={}
    for line in readelf("--dyn-syms",path).splitlines():
        cols=line.split()
        if len(cols)>=8 and cols[0].endswith(":") and cols[0][:-1].isdigit():
            _,_,_,_,binding,visibility,index,name,*_=cols
            if binding in ("GLOBAL","WEAK") and visibility in ("DEFAULT","PROTECTED"):
                out[name]=(index,binding)
    return out
lines=["Pinned external blobs and verified LibreHU release artifacts"]
vend={x.name:x for x in donor.rglob("*.so") if x.name not in ("gralloc.default.so","gralloc.mt6761.so")}
vend.update({x.name:x for x in (base/"ddk111-arm64").glob("*.so") if not x.name.startswith("vulkan.")})
vend.update({x.name:x for x in (test/"linker-fixes").glob("*.so")})
system={}
runtime="/system/apex/com.android.runtime.release/lib64/bionic"
framework="/system/lib64"
vndk=("/system/lib64/vndk-sp-28","/system/lib64/vndk-28")
paths_to_search=(runtime,framework,*vndk) if "--framework-first" in sys.argv else (runtime,*vndk,framework)
lines.append("Provider search order: "+", ".join(paths_to_search))
for path in paths_to_search:
    for row in dbg(image,"ls -p "+path).splitlines():
        cols=row.split("/")
        if len(cols)>5 and ".so" in cols[5]:
            system.setdefault(cols[5],path+"/"+cols[5])
for name in profile["GFX_LIBS"]:
    system[name]=framework+"/"+name
config=dbg(image,"cat /system/etc/ld.config.28.txt").split("[vendor]")[0]
routes={}
for match in re.finditer(r"^namespace.sphal.link.(\w+).shared_libs\s*\+?=\s*(.+)$",config,re.M):
    via=match.group(1)
    routes.setdefault(via,set()).update(match.group(2).split(":"))
routes["default"].update(profile["GFX_LIBS"])
available=set(x.rsplit("/",1)[-1] for x in (donor/"available-lib64.txt").read_text().splitlines())
all_needed=set()
for k,x in sorted(vend.items()):
    deps=needed(x)
    all_needed.update(deps)
    lines.append(k+": "+", ".join(deps))
lines.extend(["", "Selected platform providers", *[n+": "+system[n] for n in ("libhidlbase.so","libhidltransport.so","libunwindstack.so","libc.so") if n in system]])
lines.extend(["","DT_NEEDED absent from staged objects and candidate system paths"])
for n in sorted(all_needed-vend.keys()-system.keys()):
    lines.append(f"{n} ({'exists in donor tree' if n in available else 'absent from donor tree'})")
external=all_needed-vend.keys()
inaccessible=external-set().union(*routes.values())
assert not inaccessible, "Libraries blocked by the declared sphal links: "+str(inaccessible)
assert not external-system.keys(), "Platform provider absent"
lines.extend(["", "Every external direct dependency name is admitted by the test sphal configuration."])
with tempfile.TemporaryDirectory() as t:
    temp=pathlib.Path(t)
    for n in sorted(all_needed & system.keys() - vend.keys()):
        dbg(image,f"dump {system[n]} {temp/n}")
    xy=temp/"xyauto-mapper.so"
    dbg(archive,f"dump /lib/hw/android.hardware.graphics.mapper@2.0-impl.so {xy}")
    paths={**{x.name:x for x in temp.glob("*.so")},**vend}
    sym={n:symbols(x) for n,x in paths.items() if x.read_bytes()[:4]==b"\x7fELF"}
    lines.extend(["","Unresolved strong imports (flat ELF scope, before Android namespace and symbol-version checks)"])
    failures=[]
    for n in sorted(vend):
        defs=set()
        seen={n}
        pending=needed(vend[n])
        while pending:
            name=pending.pop()
            if name in seen or name not in sym:
                continue
            seen.add(name)
            for key, (section, _) in sym[name].items():
                if section == "UND":
                    continue
                defs.add(key.replace("@@", "@"))
                if "@@" in key:
                    defs.add(key.split("@@", 1)[0])
            pending.extend(needed(paths[name]))
        undef=[k for k,(i,b) in sym[n].items() if i=="UND" and b=="GLOBAL" and k not in defs]
        if undef: failures.append(f"{n}: "+", ".join(sorted(undef)))
    assert not failures, "; ".join(failures)
    lines.append("All strong symbol names and ELF symbol versions resolved in the staged dependency graph.")
    for k in ("xyauto-mapper.so","android.hardware.graphics.mapper@2.0-impl-2.1.so","gralloc.ac8257.so"):
        lines.extend(["",k+" mapper / gralloc entry points"])
        for n in sym.get(k,{}):
            if re.search(r'HIDL_FETCH|hw_get_module|gralloc_(extra|open)|validateBufferSize|importBuffer',n): lines.append(n)
lines.extend(["","Relevant vendor HAL service declarations"])
import xml.etree.ElementTree as ET
for h in ET.parse(base/"inputs/vendor/etc/vintf/manifest.xml").findall("hal"):
    name=h.findtext("name")
    if name and ("hardware.gpu" in name or "hardware.pq" in name or "graphics.mapper" in name):
        lines.append(name+" "+",".join((v.text or "") for v in h.findall("version"))+" "+",".join((v.text or "") for v in h.findall("fqname")))
lines.extend(["","GPU/PQ service imports"])
for n in ("libged.so","libdpframework.so"):
    for name,(section,_) in symbols(vend[n]).items():
        if section=="UND" and ("getService" in name or "tryGetService" in name):
            desc=subprocess.check_output(["c++filt",name],text=True).strip()
            lines.append(n+": "+desc)
lines.extend(["","Scope: ELF names and symbols only. Buffer handle layout, ION heaps, HIDL service availability and Android linker namespaces require separate validation."])
print(chr(10).join(lines))
