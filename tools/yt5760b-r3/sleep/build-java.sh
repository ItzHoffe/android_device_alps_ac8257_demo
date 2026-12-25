#!/usr/bin/env bash
set -euo pipefail
: "${R8_JAR:?Set R8_JAR to the Android SDK r8.jar}"
src=$(cd "$(dirname "$0")" && pwd)
mkdir -p classes
javac --release 8 -d classes "$src"/{R22Audio,Check,Curve,R23Quiet,R46Session,R48Drain,SessionTest,RxTest,Test}.java
java -ea -cp classes Check
java -ea -cp classes Curve
java -ea -cp classes Test
java -ea -cp classes SessionTest
java -ea -cp classes RxTest
d8=(java -cp "$R8_JAR" com.android.tools.r8.D8 --min-api 29)
"${d8[@]}" --output yt5760b-quiet.jar classes/R23Quiet.class classes/R46Session.class classes/R48Drain.class
"${d8[@]}" --output yt5760b-media.jar classes/R22Audio.class classes/R22Audio\$*.class
