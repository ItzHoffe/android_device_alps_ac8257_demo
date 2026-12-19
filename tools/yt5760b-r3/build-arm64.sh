#!/bin/bash
set -eu
: "${BIONIC_LIBC:?Point to bionic/libc}"
if [[ -n ${R32B:-} ]]; then
    image=$R32B
    expected=53041f63290e94d478171031369309c19ec3a9c59f30bd27aef1f1521ff5109f
else
    image=${R3:?Set R32B or R3 to a verified system image}
    expected=3706ff815db1df052181ce966dcee3ce6c6df1ec094cb45f48cf6263092981af
fi
echo "$expected  $image" | sha256sum -c -
debugfs -R 'dump /system/apex/com.android.runtime.release/lib64/bionic/libc.so libc.so' "$image"
echo "1391230673eab96170c2a853416652039ae38ef9a25f25f5f5ae047bd96b0aba  libc.so" | sha256sum -c -
debugfs -R 'dump /system/lib64/liblog.so liblog.so' "$image"
if [[ -n ${R32B:-} ]]; then
    echo "45f5f8bd848c2115d05d2749e74b5b24cf45cac0f8d1774686939856b68a380b  liblog.so" | sha256sum -c -
fi
: "${ANDROID_LOG_INCLUDE:?Set to the liblog include directory containing android/log.h}"
b=$BIONIC_LIBC
cc=(clang-16 --target=aarch64-linux-android29 -nostdlib -fPIE -Oz -fstack-protector-strong -isystem "$b/include" -isystem "$b/kernel/uapi/asm-arm64" -isystem "$b/kernel/uapi" -isystem "$b/kernel/android/uapi" -isystem "$b/kernel/android/scsi" -I"$b")
"${cc[@]}" -c "$b/arch-common/bionic/crtbegin.c" -o crt.o
"${cc[@]}" -c "$b/arch-common/bionic/crtend.S" -o end.o
"${cc[@]}" -isystem "$ANDROID_LOG_INCLUDE" -Wall -Wextra -Werror -c xyauto-acc.c -o adapter.o
linker=-fuse-ld=lld-16
if [[ -n ${LLD:-} ]]; then linker="--ld-path=$LLD"; fi
"${cc[@]}" "$linker" -pie -Wl,-s,-z,now,-z,relro,--no-undefined,--build-id=sha1 crt.o adapter.o liblog.so libc.so end.o -o yt5760b_acc
readelf -d yt5760b_acc | grep NEEDED
