#!/usr/bin/env bash
# Run from the Android 10 build root. Never modifies the input or device.
set -euo pipefail
umask 077
roles=(releasekey platform media shared networkstack)
aosp=build/target/product/security
test -f "$aosp/platform.x509.pem"
tmp=$(mktemp -d /dev/shm/yt-sign.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
generate() {
    local role
    for role in "${roles[@]}"; do
        openssl genrsa -out "$tmp/key.pem" 2048 2>/dev/null
        openssl req -new -x509 -sha256 -days 10000 -key "$tmp/key.pem" \
            -subj "/O=YT5760B/CN=LineageOS $role" -out "$keys/$role.x509.pem"
        openssl pkcs8 -topk8 -in "$tmp/key.pem" -outform DER -out "$keys/$role.pk8" "$@"
        rm "$tmp/key.pem"
    done
}
check() {
    local role cert
    for cert in "$aosp"/*.x509.pem lineage/scripts/lineage-priv-template/*.x509.pem; do
        [[ -f $cert ]] || continue
        openssl x509 -in "$cert" -pubkey -noout | sha256sum
    done > "$tmp/public"
    for role in "${roles[@]}"; do
        openssl x509 -checkend 0 -in "$keys/$role.x509.pem" -noout >/dev/null
        openssl x509 -in "$keys/$role.x509.pem" -pubkey -noout > "$tmp/pub"
        openssl pkey -inform DER -in "$keys/$role.pk8" -pubout | cmp - "$tmp/pub"
        sha256sum < "$tmp/pub" >> "$tmp/ids"
    done
    [[ $(sort -u "$tmp/ids" | wc -l) == 5 ]] || { echo 'Duplicate role keys' >&2; exit 1; }
    if grep -Fxf "$tmp/public" "$tmp/ids" >/dev/null; then echo 'Public test key rejected' >&2; exit 1; fi
}
case ${1:-} in
  smoke)
    keys=$tmp
    generate -nocrypt
    check
    apk=out/target/product/yt5760b/system/framework/framework-res.apk
    echo "8c7ea0532494762824f0853820a8d2c94d8946500e65d8abcbda3354d21f8f4a  $apk" | sha256sum -c -
    host=out/host/linux-x86
    test ! -e "$2"
    prebuilts/jdk/jdk8/linux-x86/bin/java -Djava.library.path="$host/lib64" -jar "$host/framework/signapk.jar" \
        "$keys/platform.x509.pem" "$keys/platform.pk8" "$apk" "$tmp/probe.apk"
    openssl x509 -in "$keys/platform.x509.pem" -noout -fingerprint -sha256
    cp -n "$tmp/probe.apk" "$2"
    ;;
  init|sign)
    keys=$(realpath -m "$2")
    [[ "$keys/" != "$PWD/"* && "$keys" != /tmp/* && "$keys" != /dev/shm/* ]] || exit 1
    if [[ $1 == init ]]; then
        mkdir -m 700 "$keys"
        generate -v1 PBE-SHA1-3DES
        check
        exit
    fi
    [[ -d $keys && ! -e $4 && -f $3 ]]
    check
    unzip -p "$3" META/misc_info.txt | grep -Fx 'default_system_dev_certificate=build/target/product/security/testkey'
    if unzip -Z1 "$3" | grep -E '\.apex$' >/dev/null; then
        echo 'Packaged APEX requires separate payload keys' >&2; exit 1
    fi
    out/host/linux-x86/bin/sign_target_files_apks -o -d "$keys" "$3" "$4"
    unzip -tq "$4"
    ;;
  *) echo 'Usage: smoke OUTPUT.apk | init NEW_KEY_DIR | sign KEY_DIR INPUT-target_files.zip OUTPUT.zip' >&2; exit 2 ;;
esac

