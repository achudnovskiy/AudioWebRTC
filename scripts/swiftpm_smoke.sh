#!/bin/bash
set -euo pipefail

artifacts="$(cd "$1" && pwd)"
script_dir="$(cd "$(dirname "$0")" && pwd)"
temporary="$(mktemp -d)"
trap 'rm -rf "$temporary"' EXIT

package="$temporary/AudioWebRTC"
mkdir "$package"
ln -s "$artifacts" "$package/Artifacts"
python3 "$script_dir/package_manifest.py" "$package" "$artifacts"

for module in AudioWebRTCDynamic AudioWebRTC; do
    consumer="$temporary/Consumer-$module"
    mkdir -p "$consumer/Sources/Smoke"
    cat > "$consumer/Package.swift" <<MANIFEST
// swift-tools-version: 6.2

import PackageDescription

let package = Package(
    name: "AudioWebRTCSmoke",
    platforms: [.macOS(.v26)],
    dependencies: [.package(path: "../AudioWebRTC")],
    targets: [
        .executableTarget(name: "Smoke", dependencies: [
            .product(name: "$module", package: "AudioWebRTC"),
        ]),
    ]
)
MANIFEST
    cat > "$consumer/Sources/Smoke/main.swift" <<SOURCE
import $module

let factory = LKRTCPeerConnectionFactory()
let configuration = LKRTCConfiguration()
configuration.sdpSemantics = .unifiedPlan
let constraints = LKRTCMediaConstraints(mandatoryConstraints: nil, optionalConstraints: nil)
let peer = factory.peerConnection(with: configuration, constraints: constraints, delegate: nil)!
precondition(peer.dataChannel(forLabel: "events", configuration: LKRTCDataChannelConfiguration()) != nil)
peer.close()
SOURCE
    if [[ "$module" == AudioWebRTC ]]; then
        swift build --package-path "$consumer" --product Smoke -Xlinker -ObjC
    else
        swift build --package-path "$consumer" --product Smoke
    fi
    binary_dir="$(swift build --package-path "$consumer" --show-bin-path)"
    DYLD_FRAMEWORK_PATH="$artifacts/$module.xcframework/macos-arm64" "$binary_dir/Smoke"
done

# Archive the static SwiftPM consumer to check what Xcode ships in an iOS app.
cp -R "$script_dir/fixtures/iOSArchiveSmoke.xcodeproj" "$temporary/"
cp "$temporary/Consumer-AudioWebRTC/Sources/Smoke/main.swift" "$temporary/main.swift"
archive="$temporary/AudioWebRTC.xcarchive"
log="$temporary/archive.log"
if ! xcodebuild archive -project "$temporary/iOSArchiveSmoke.xcodeproj" -scheme iOSArchiveSmoke \
    -destination 'generic/platform=iOS' -archivePath "$archive" \
    -derivedDataPath "$temporary/DerivedData" >"$log" 2>&1; then
    tail -80 "$log" >&2
    exit 1
fi

app="$archive/Products/Applications/iOSArchiveSmoke.app"
binary="$app/iOSArchiveSmoke"
dsym="$archive/dSYMs/iOSArchiveSmoke.app.dSYM"
manifest="$app/AudioWebRTC_AudioWebRTCResources.bundle/PrivacyInfo.xcprivacy"
cmp "$package/Sources/AudioWebRTCResources/PrivacyInfo.xcprivacy" "$manifest"

if [[ -e "$app/Frameworks/AudioWebRTC.framework" ]] ||
    xcrun otool -L "$binary" | grep -E 'AudioWebRTC\.framework/|libAudioWebRTC\.'; then
    echo "The static iOS archive contains a WebRTC framework or dynamic link." >&2
    exit 1
fi

app_uuid="$(xcrun dwarfdump --uuid "$binary" | awk '{print $2}')"
dsym_uuid="$(xcrun dwarfdump --uuid "$dsym" | awk '{print $2}')"
if [[ -z "$app_uuid" || "$app_uuid" != "$dsym_uuid" ]]; then
    echo "The dSYM UUID does not match the iOS app UUID." >&2
    exit 1
fi
xcrun dwarfdump --name '-[LKRTCPeerConnectionFactory init]' "$dsym" | grep -F 'DW_AT_low_pc'
echo "The iOS static archive has the SDK privacy manifest and WebRTC debug symbols."
