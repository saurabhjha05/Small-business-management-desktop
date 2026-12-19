#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [[ -z "$SDK" ]]; then echo "Set ANDROID_SDK_ROOT"; exit 1; fi
BT="$SDK/build-tools/35.0.0"
JAR="$SDK/platforms/android-35/android.jar"
SRC=android/app/src/main
OUT="$PWD/android/build-preview"
mkdir -p "$OUT/classes" "$OUT/dex"
sed 's/package="in.saurabh.counter"/package="in.saurabh.counter.stationerypreview"/' "$SRC/AndroidManifest.xml" > "$OUT/AndroidManifest.xml"
"$BT/aapt2" compile --dir "$SRC/res" -o "$OUT/resources.zip"
"$BT/aapt2" link -I "$JAR" --manifest "$OUT/AndroidManifest.xml" -o "$OUT/unsigned.apk" "$OUT/resources.zip"
find "$SRC/java" -name '*.java' > "$OUT/sources.txt"
javac -encoding UTF-8 -source 8 -target 8 -classpath "$JAR" -d "$OUT/classes" @"$OUT/sources.txt"
jar cf "$OUT/classes.jar" -C "$OUT/classes" .
"$BT/d8" --min-api 26 --lib "$JAR" --output "$OUT/dex" "$OUT/classes.jar"
(cd "$OUT/dex" && zip -q "$OUT/unsigned.apk" classes*.dex)
"$BT/zipalign" -f -p 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
if [[ ! -e "$OUT/preview.keystore" ]]; then
  keytool -genkeypair -keystore "$OUT/preview.keystore" -storepass android -keypass android -alias preview -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Saurabh Stationery Preview"
fi
"$BT/apksigner" sign --ks "$OUT/preview.keystore" --ks-pass pass:android --key-pass pass:android --out "$OUT/Saurabh-Stationery-0.4-preview.apk" "$OUT/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT/Saurabh-Stationery-0.4-preview.apk"
"$BT/aapt" dump badging "$OUT/Saurabh-Stationery-0.4-preview.apk" | head -15
