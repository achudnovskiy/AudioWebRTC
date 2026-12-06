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

for linkage in Dynamic Static; do
    consumer="$temporary/$linkage"
    module="AudioWebRTC$linkage"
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
    if [[ "$linkage" == Static ]]; then
        swift build --package-path "$consumer" --product Smoke -Xlinker -ObjC
    else
        swift build --package-path "$consumer" --product Smoke
    fi
    binary_dir="$(swift build --package-path "$consumer" --show-bin-path)"
    DYLD_FRAMEWORK_PATH="$artifacts/$module.xcframework/macos-arm64" "$binary_dir/Smoke"
done
