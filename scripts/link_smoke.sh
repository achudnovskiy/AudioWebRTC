#!/bin/bash
set -euo pipefail

artifacts="$(cd "$1" && pwd)"
script_dir="$(cd "$(dirname "$0")" && pwd)"
temporary="$(mktemp -d)"
trap 'rm -rf "$temporary"' EXIT

for linkage in Dynamic Static; do
    module="AudioWebRTC$linkage"
    static_flag=0
    if [[ "$linkage" == Static ]]; then
        static_flag=1
    fi

    while read -r sdk slice target; do
        library_dir="$artifacts/$module.xcframework/$slice"
        sdk_root="$(xcrun --sdk "$sdk" --show-sdk-path)"
        executable="$temporary/$module-$slice"
        xcrun --sdk "$sdk" clang -target "$target" -isysroot "$sdk_root" \
            -fobjc-arc -fmodules -fmodules-cache-path="$temporary/modules" \
            -DAUDIO_WEBRTC_STATIC="$static_flag" -F"$library_dir" -framework Foundation \
            -framework "$module" -Wl,-ObjC,-rpath,"$library_dir" "$script_dir/smoke.m" -o "$executable"
        if xcrun nm -u "$executable" | grep -E 'AVCapture|CMIOCapture|SCStream'; then
            echo "Unexpected capture reference in $module for $slice" >&2
            exit 1
        fi
        if [[ "$sdk" == macosx ]]; then
            "$executable"
        fi
        printf '%s %s linked\n' "$module" "$slice"
    done <<'PLATFORMS'
iphoneos ios-arm64 arm64-apple-ios26.0
iphonesimulator ios-arm64-simulator arm64-apple-ios26.0-simulator
macosx macos-arm64 arm64-apple-macos26.0
xros xros-arm64 arm64-apple-xros26.0
xrsimulator xros-arm64-simulator arm64-apple-xros26.0-simulator
PLATFORMS
done
