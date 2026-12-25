#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
key=$(realpath -m "$SIGNING_KEY")
test -f "$key.pk8"
test -f "$key.x509.pem"
test -f "$AOSP_HOST/framework/signapk.jar"
cd fox
for pair in test:test restore:to-R60-rollback;do
 src=${pair%:*}-unsigned.zip
 dest=YT5760B-LineageOS-17.1-R63-${pair#*:}-OrangeFox-R2.zip
 java -Xmx2200m "-Djava.library.path=$AOSP_HOST/lib64" -jar "$AOSP_HOST/framework/signapk.jar" -w "$key.x509.pem" "$key.pk8" "$src" "$dest"
 echo "$dest signed"
done
sha256sum YT*.zip images.txt rollback-images.txt > SHA256SUMS
openssl dgst -sha256 -keyform DER -sign "$key.pk8" -out SHA256SUMS.sig SHA256SUMS
openssl x509 -in "$key.x509.pem" -pubkey -noout >release-public.pem
openssl dgst -sha256 -verify release-public.pem -signature SHA256SUMS.sig SHA256SUMS
cd ..
python3 -I "$here/verifyfox.py" "$key.x509.pem"
