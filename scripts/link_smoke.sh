#!/bin/bash
set -euo pipefail

artifacts="$(cd "$1" && pwd)"
script_dir="$(cd "$(dirname "$0")" && pwd)"
temporary="$(mktemp -d)"
trap 'rm -rf "$temporary"' EXIT

for module in AudioWebRTCDynamic AudioWebRTC; do
    static_flag=0
    if [[ "$module" == AudioWebRTC ]]; then
        static_flag=1
    fi

    while read -r sdk slice target; do
        library_dir="$artifacts/$module.xcframework/$slice"
        includes=("-F$library_dir")
        link=("-F$library_dir" -framework "$module")
        if [[ "$static_flag" == 1 ]]; then
            includes=("-I$library_dir/Headers")
            link=("$library_dir/libAudioWebRTC.a")
        fi
        sdk_root="$(xcrun --sdk "$sdk" --show-sdk-path)"
        executable="$temporary/$module-$slice"
        xcrun --sdk "$sdk" clang -target "$target" -isysroot "$sdk_root" \
            -g -fobjc-arc -fmodules -fmodules-cache-path="$temporary/modules" \
            -DAUDIO_WEBRTC_STATIC="$static_flag" "${includes[@]}" \
            -c "$script_dir/smoke.m" -o "$executable.o"
        xcrun --sdk "$sdk" clang -target "$target" -isysroot "$sdk_root" \
            -framework Foundation "${link[@]}" \
            -Wl,-ObjC,-rpath,"$library_dir" "$executable.o" -o "$executable"
        if [[ "$static_flag" == 1 ]]; then
            debug_log="$temporary/$slice.debug.log"
            if ! xcrun dsymutil --dump-debug-map "$executable" >/dev/null 2>"$debug_log"; then
                cat "$debug_log" >&2
                exit 1
            fi
            if grep -F 'skipping debug map object with duplicate name and timestamp' "$debug_log" >&2; then
                exit 1
            fi
        fi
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
