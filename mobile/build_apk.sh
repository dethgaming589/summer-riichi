#!/bin/sh
# Builds SummerRiichi.apk. Needs: node/npm, a JDK, and Android's aapt, zipalign,
# apksigner and dx (on Ubuntu: aapt zipalign apksigner dalvik-exchange libandroid-23-java).
#   KEYSTORE=/path/to/your.keystore KEYPASS=its-password ./build_apk.sh
set -e
cd "$(dirname "$0")"
: "${ANDROID_JAR:=/usr/lib/android-sdk/platforms/android-23/android.jar}"
: "${KEYSTORE:?Set KEYSTORE to your signing key file}"
: "${KEYPASS:?Set KEYPASS to the password of your signing key}"
grep -q "versionName=\"$(sed -n 's/^VERSION = "\([^"]*\)".*/\1/p' ../main.py)\"" AndroidManifest.xml || { echo "VERSION in main.py and AndroidManifest.xml differ"; exit 1; }
rm -rf out; mkdir -p out/cls
./web.sh out/assets/web
aapt package -f -M AndroidManifest.xml -S res -A out/assets -I "$ANDROID_JAR" -0 arsc -F out/base.apk
# android-23 does not know this class yet; it only has to compile, phones bring the real one
mkdir -p out/later/android/webkit out/latercls
echo "package android.webkit; public class RenderProcessGoneDetail {}" > out/later/android/webkit/RenderProcessGoneDetail.java
javac --release 8 -Xlint:-options -cp "$ANDROID_JAR" -d out/latercls out/later/android/webkit/RenderProcessGoneDetail.java
javac --release 8 -Xlint:-options -cp "$ANDROID_JAR:out/latercls" -d out/cls src/com/dethdatgamer/summerriichi/*.java
dalvik-exchange --dex --min-sdk-version=24 --output=out/classes.dex out/cls
(cd out && aapt add base.apk classes.dex > /dev/null)
zipalign -f 4 out/base.apk out/aligned.apk
apksigner sign --ks "$KEYSTORE" --ks-pass "pass:$KEYPASS" --out ../SummerRiichi.apk out/aligned.apk
rm -rf out
echo "Built SummerRiichi.apk"
