#!/usr/bin/env bash
# Build an aligned unsigned APK for private, local release signing.
set -euo pipefail
cd "$(dirname "$0")/.."
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
: "${SDK:?Set ANDROID_SDK_ROOT}"
BT="$SDK/build-tools/35.0.0"
JAR="$SDK/platforms/android-35/android.jar"
SRC=android/app/src/main
OUT="$PWD/android/build-release"
mkdir -p "$OUT/classes" "$OUT/dex"
"$BT/aapt2" compile --dir "$SRC/res" -o "$OUT/resources.zip"
"$BT/aapt2" link -I "$JAR" --manifest "$SRC/AndroidManifest.xml" -o "$OUT/unsigned.apk" "$OUT/resources.zip"
find "$SRC/java" -name '*.java' > "$OUT/sources.txt"
javac -encoding UTF-8 -source 8 -target 8 -classpath "$JAR" -d "$OUT/classes" @"$OUT/sources.txt"
jar cf "$OUT/classes.jar" -C "$OUT/classes" .
"$BT/d8" --min-api 26 --lib "$JAR" --output "$OUT/dex" "$OUT/classes.jar"
(cd "$OUT/dex" && zip -q "$OUT/unsigned.apk" classes*.dex)
"$BT/zipalign" -f -p 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
mkdir -p android/signing-kit-output
cp "$OUT/aligned.apk" android/signing-kit-output/Saurabh-Stationery-0.4-unsigned.apk
cp android/signing-kit/Sign-Saurabh-Stationery.cmd android/signing-kit/README.txt android/signing-kit-output/
"$BT/aapt" dump badging "$OUT/aligned.apk" | sed -n '1,15p'
"$BT/aapt" dump badging "$OUT/aligned.apk" | grep -F "package: name='in.saurabh.counter'"
