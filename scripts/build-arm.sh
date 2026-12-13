#!/bin/bash
set -euo pipefail
arm="$1"
dir="$LAB_STATE/dd-$arm"
logs="$GITHUB_WORKSPACE/results"
mkdir -p "$logs" "$dir"
params=()
case "$arm" in
  a) params=(SWIFT_COMPILATION_MODE=wholemodule COMPILATION_CACHE_ENABLE_CACHING=YES "COMPILATION_CACHE_CAS_PATH=$LAB_STATE/cas-a"); mkdir -p "$LAB_STATE/cas-a" ;;
  b) params=(SWIFT_COMPILATION_MODE=incremental COMPILATION_CACHE_ENABLE_CACHING=NO) ;;
  *) exit 2 ;;
esac
now() { python3 -c 'import time; print(time.monotonic_ns())'; }
start="$(now)"
xcodebuild -showBuildTimingSummary -project Hermes.xcodeproj -scheme Hermes \
  -configuration Release -destination 'generic/platform=iOS' -derivedDataPath "$dir" \
  -clonedSourcePackagesDirPath "$LAB_STATE/packages" -disableAutomaticPackageResolution \
  SWIFT_OPTIMIZATION_LEVEL=-O COMPILATION_CACHE_ENABLE_DIAGNOSTIC_REMARKS=YES \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY= \
  DEVELOPMENT_TEAM= PROVISIONING_PROFILE_SPECIFIER= PROVISIONING_PROFILE= \
  COMPILER_INDEX_STORE_ENABLE=NO "${params[@]}" build >"$logs/$arm-xcode.log" 2>&1 || {
    tail -n 100 "$logs/$arm-xcode.log"; exit 1;
  }
finish="$(now)"
app="$dir/Build/Products/Release-iphoneos/Hermes.app"
mkdir -p "$logs/stage-$arm/Payload"
ditto "$app" "$logs/stage-$arm/Payload/Hermes.app"
(cd "$logs/stage-$arm" && zip -qr -y "$logs/$arm-unsigned.ipa" Payload)
unzip -tq "$logs/$arm-unsigned.ipa"
python3 - "$logs" "$arm" "$start" "$finish" <<'PY'
import json, os, pathlib, plistlib, re, sys, time, zipfile
folder, arm, start, end = sys.argv[1:]
folder, start, end = pathlib.Path(folder), int(start), int(end)
with zipfile.ZipFile(folder / f'{arm}-unsigned.ipa') as z:
    app = 'Payload/Hermes.app/'
    plist = plistlib.loads(z.read(app + 'Info.plist'))
    assert plist['CFBundleShortVersionString'] == os.environ['MARKETING_VERSION'], plist
    assert plist['CFBundleVersion'] == os.environ['BUILD_NUMBER'], plist
    assert plist['CFBundleIdentifier'] == 'com.whale7.hermesnext'
    assert 'iPhoneOS' in plist['CFBundleSupportedPlatforms']
    assert app + plist['CFBundleExecutable'] in z.namelist()
    for component in ['HermesNotificationService', 'HermesNotificationContent', 'HermesWidgets']:
        path = app + 'PlugIns/' + component + '.appex/'
        bundle = plistlib.loads(z.read(path + 'Info.plist'))
        assert bundle['CFBundleVersion'] == plist['CFBundleVersion']
        assert bundle['CFBundleShortVersionString'] == plist['CFBundleShortVersionString']
        assert bundle['CFBundleIdentifier'] == 'com.whale7.hermesnext.' + component.removeprefix('Hermes')
        assert path + bundle['CFBundleExecutable'] in z.namelist()
logs = (folder / f'{arm}-xcode.log').read_text(errors='replace')
mode_lines = [line for line in logs.splitlines() if re.match(r'^\s*SWIFT_COMPILATION_MODE = ', line)]
expected = 'wholemodule' if arm == 'a' else 'incremental'
assert any(line.strip().endswith(' = ' + expected) for line in mode_lines), mode_lines
result = {'arm': arm, 'mode': expected, 'xcode_seconds': round((end-start) / 1e9, 1),
          'package_and_check_seconds': round((time.monotonic_ns()-end) / 1e9, 1),
          'replay_hits': len(re.findall(r'note:\s*replay cache hit', logs, re.I)),
          'replay_misses': [line.strip() for line in logs.splitlines() if re.search(r'note:\s*replay cache miss', line, re.I)],
          'app_version': plist['CFBundleShortVersionString'], 'build': plist['CFBundleVersion']}
(folder / f'{arm}-metrics.json').write_text(json.dumps(result, indent=2) + '\n')
with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
    f.write(f"| {arm.upper()} | {expected} | {result['xcode_seconds']} s | {result['package_and_check_seconds']} s | Passed |\n")
print(json.dumps(result, indent=2))
PY
# Benchmark outputs are never released or uploaded as IPA.

