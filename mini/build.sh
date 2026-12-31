#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Called in the external build workspace. Never modifies an installed app.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
runtime="$PWD/../bloodborne-ios/runtime"
kind=$1
team=$2
job_count=$3
case "$kind" in
  simulator) sdk=iphonesimulator; destination='generic/platform=iOS Simulator' ;;
  unsigned|device) sdk=iphoneos; destination='generic/platform=iOS' ;;
  *) exit 2 ;;
esac
sign=(CODE_SIGNING_ALLOWED=NO)
if [[ "$kind" == device ]]; then
    [[ "$team" =~ ^[A-Z0-9]{10}$ ]] || { echo 'Set BB_TEAM to your own Apple Team ID.' >&2; exit 2; }
    sign=(-allowProvisioningUpdates)
else
    team=local
fi
project="$PWD/build-$kind"
if [[ "$kind" == simulator ]]; then
    settings=(-DTEAM="$team" -DBB_CORE=ios-next)
else
    settings=(-DTEAM="$team" -DBB_CORE=ios-next -DBB_ENTITLEMENTS=increased)
fi
cmake -S . -B "$project" -G Xcode -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT="$sdk" \
    -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=26.0 \
    "${settings[@]}"
xcodebuild -quiet -project "$project/BBMini.xcodeproj" -scheme BBMini -jobs "$job_count" \
    -configuration Release -destination "$destination" -derivedDataPath "$project/Data" \
    CONFIGURATION_BUILD_DIR="$project/Release" "${sign[@]}" build

app="$project/Release/BBMini.app"
test -x "$app/BBMini" && test -s "$app/patches/Bloodborne.xml" && test -s "$app/Moon.png" || exit 1
if [[ "$kind" == simulator ]]; then
    codesign -f -s - --timestamp=none "$app"
else
    lib="$runtime/out/ios-504/librecomp.dylib"
    python3 - "$runtime/out" <<'PY'
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1])
local = root/'ios-504'
meta = json.loads((local/'build-report.json').read_bytes())
with (local/'librecomp.dylib').open('rb') as f:
    valid = hashlib.file_digest(f,'sha256').hexdigest()==meta['sha256']
if not valid or meta['api']!=4 or meta['platform']!='IOS' or meta['variant']!='exact-504-wide':
    raise SystemExit('Invalid local module')
manifest = json.loads((root/'ios/Game.json').read_bytes())
hashes = json.loads((root/'ios/CheckFiles.json').read_bytes())
if meta['source']['core']!=manifest['hashes'] or hashes.keys()!=manifest['sizes'].keys():
    raise SystemExit('Mismatched inputs')
PY
    mkdir -p "$app/Frameworks"
    cp -f "$lib" "$app/Frameworks/librecomp.dylib"
    cp -f "$runtime/out/ios/Game.json" "$runtime/out/ios/CheckFiles.json" "$app/"
    if [[ "$kind" == device ]]; then
        identity=$(python3 - "$app/embedded.mobileprovision" <<'PY'
import hashlib,plistlib,subprocess,sys
certs=plistlib.loads(subprocess.check_output(['security','cms','-D','-i',sys.argv[1]]))['DeveloperCertificates']
ids=subprocess.check_output(['security','find-identity','-v','-p','codesigning'],text=True)
print(next(k for c in certs if (k:=hashlib.sha1(c).hexdigest().upper()) in ids))
PY
)
        codesign -f --timestamp=none --sign "$identity" "$app/Frameworks/librecomp.dylib"
        codesign -f --timestamp=none --sign "$identity" --preserve-metadata=identifier,entitlements,requirements "$app"
        codesign --verify --strict --deep "$app"
    fi
fi
xcrun vtool -show-build "$app/BBMini"
echo "Local $kind build ready."
