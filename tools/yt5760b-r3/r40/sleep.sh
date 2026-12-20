set -euo pipefail
export PATH="$PWD/tree/out/host/linux-x86/bin:$PATH"
mkdir -p gpsclasses quietclasses
cpbase=tree/out/soong/.intermediates
cp="$cpbase/frameworks/base/framework/android_common/combined/framework.jar:$cpbase/libcore/core-libart/android_common/combined/core-libart.jar"
javac --release 8 -cp "$cp" -d gpsclasses src/AccGps.java
javac --release 8 -d quietclasses src/sleep/{R23Quiet,Test}.java
java -ea -cp quietclasses Test
d8=(java -cp tree/prebuilts/r8/r8-master.jar com.android.tools.r8.D8 --min-api 29)
"${d8[@]}" --output gps.jar gpsclasses/AccGps*.class
"${d8[@]}" --output quiet.jar quietclasses/R23Quiet.class
unzip -t gps.jar
unzip -t quiet.jar
export BIONIC_LIBC=$PWD/tree/bionic/libc ANDROID_LOG_INCLUDE=$PWD/tree/system/core/liblog/include LLD=/usr/bin/ld.lld-18
cp sys/system/apex/com.android.runtime.release/lib64/bionic/libc.so .
cp sys/system/lib64/liblog.so .
echo '1391230673eab96170c2a853416652039ae38ef9a25f25f5f5ae047bd96b0aba  libc.so' | sha256sum -c -
echo '45f5f8bd848c2115d05d2749e74b5b24cf45cac0f8d1774686939856b68a380b  liblog.so' | sha256sum -c -
cp src/{xyauto-acc.c,xyauto-acc-frame.h,standby.h} .
sed -n '/^b=\$BIONIC_LIBC/,$p' src/build-arm64.sh >compile.sh
bash -eu compile.sh
readelf -h yt5760b_acc | grep AArch64
