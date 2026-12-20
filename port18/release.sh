#!/bin/bash
# Host only, after validating policy. Arguments: R44 system mount, input target-files, new output path.
set -euo pipefail
umask 077
keys="$HOME/.local/share/yt5760b-signing/lineage-17.1"
test "$#" -eq 3
test ! -e "$3"
test -f "$2"
unzip -p "$1/system/etc/security/otacerts.zip" | cmp - "$keys/releasekey.x509.pem"
for name in releasekey platform media shared networkstack;do
    key=$keys/$name
    test "$(stat -c %a "$key.pk8")" = 600
    test "$(stat -c %u "$key.pk8")" = "$(id -u)"
    openssl pkey -inform der -in "$key.pk8" -pubout </dev/null | cmp - <(openssl x509 -in "$key.x509.pem" -pubkey -noout)
done
python3 - "$2" <<'PY'
import sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    prop=z.read('SYSTEM/build.prop').decode().splitlines()
    for line in ['ro.build.version.sdk=30','ro.product.system.device=yt5760b']:
        if line not in prop:sys.exit('Wrong product or SDK')
    if any(n.endswith(('.apex','.capex')) for n in z.namelist()):
        sys.exit('Unflattened APEX requires a separate key review')
    if 'META/apkcerts.txt' not in z.namelist():sys.exit('Missing APK signing metadata')
PY
sign_target_files_apks -o -d "$keys" "$2" "$3"
python3 - "$3" "$keys/releasekey.x509.pem" <<'PY'
import io,pathlib,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as t,zipfile.ZipFile(io.BytesIO(t.read('SYSTEM/etc/security/otacerts.zip'))) as z:
    if len(z.namelist())!=1 or z.read(z.namelist()[0])!=pathlib.Path(sys.argv[2]).read_bytes():sys.exit('Unexpected OTA certificate')
PY
