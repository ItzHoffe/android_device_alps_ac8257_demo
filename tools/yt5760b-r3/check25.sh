#!/usr/bin/env bash
# Run in the isolated Android tree. Sibling directories system and vendor must be empty.
[ "$(pwd -P)" = /root/yt-r25/tree ] || exit 1
[ "$(readlink /proc/self/ns/mnt)" != "$(readlink /proc/1/ns/mnt)" ] || exit 1
set -euo pipefail
cd ..
for p in system vendor; do mount -t ext4 -o loop,ro,noload,nodev,nosuid,noexec R25.$p.img "$p"; done
sha256sum --quiet -c files.sha256
find system vendor -type f -name '*.apk' -print0 | xargs -0 java -cp .:apksigner.jar Scan > final.txt
python3 - <<'PY'
from sign25 import *
result=inventory('final.txt')
assert result.keys()==before.keys()
before.update(inventory('legacy.txt'))
for p,h in before.items():
    expected=new[mapping[h[0]]] if h[0] in mapping else h[0]
    assert result[p]==[expected] and expected!='UNVERIFIED',p
print(len(result),'signatures verified')
with zipfile.ZipFile('system/system/etc/security/otacerts.zip') as z:
    assert z.namelist()==['releasekey.x509.pem'] and z.read(z.namelist()[0])==(keys/z.namelist()[0]).read_bytes()
PY
p=system/system/etc/selinux
v=vendor/etc/selinux
bin=tree/out/host/linux-x86/bin
"$bin/secilc" -m -M true -G -c 31 -o readback.bin -f /dev/null "$p/plat_sepolicy.cil" "$p/mapping/28.0.cil" "$v/plat_pub_versioned.cil" "$v/vendor_sepolicy.cil"
for f in readback.bin "$v/precompiled_sepolicy"; do "$bin/sepolicy-analyze" "$f" permissive > check-permissive.txt; test ! -s check-permissive.txt; done
sha256sum readback.bin "$v/precompiled_sepolicy"
wc -l files.sha256
find system vendor -name wlan_drv_gen4m.ko -exec sha256sum {} \;
cat fsck.*log|tail -8
sha256sum -c R25.sha256
cmp readback.bin r25.bin
sha256sum -c R24.sha256
