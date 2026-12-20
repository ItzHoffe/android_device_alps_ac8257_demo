set -euo pipefail
export JAVA_HOME=$PWD/source/prebuilts/jdk/jdk9/linux-x86
export PATH="$JAVA_HOME/bin:$PATH"
mkdir -p classes
javac --release 8 -d classes R22Audio.java Check.java
java -ea -cp classes Check | tee gain-test.log |tail -1
head -64 gain-test.log >gain.csv
java -cp source/prebuilts/r8/r8-master.jar com.android.tools.r8.D8 --min-api 29 --output media.jar classes/R22Audio*.class
unzip -t media.jar
unzip -p media.jar classes.dex >media.dex
source/out/host/linux-x86/bin/dexdump -d media.dex >audio.dump
grep -q stockGain audio.dump
grep -q /dev/adau1701 audio.dump
