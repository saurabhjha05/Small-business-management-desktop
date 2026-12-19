#!/usr/bin/env bash
# Build the official Saurabh Stationery APK with the existing production signing key.
set -euo pipefail
cd "$(dirname "$0")/.."
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
: "${SDK:?Set ANDROID_SDK_ROOT}"
: "${MEENA_KEYSTORE:?Set MEENA_KEYSTORE to the original private release keystore}"
: "${MEENA_KEY_ALIAS:?Set MEENA_KEY_ALIAS}"
: "${MEENA_STORE_PASSWORD:?Set MEENA_STORE_PASSWORD securely}"
: "${MEENA_KEY_PASSWORD:?Set MEENA_KEY_PASSWORD securely}"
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
"$BT/apksigner" sign --ks "$MEENA_KEYSTORE" --ks-key-alias "$MEENA_KEY_ALIAS" --ks-pass env:MEENA_STORE_PASSWORD --key-pass env:MEENA_KEY_PASSWORD --out "$OUT/Saurabh-Stationery-0.4.apk" "$OUT/aligned.apk"
"$BT/apksigner" verify --verbose --print-certs "$OUT/Saurabh-Stationery-0.4.apk"
"$BT/aapt" dump badging "$OUT/Saurabh-Stationery-0.4.apk" | sed -n '1,15p'
