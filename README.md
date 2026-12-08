# AudioWebRTC

Native WebRTC for two-way audio and data channels on Apple platforms, with video disabled.

AudioWebRTC targets iOS, macOS, and visionOS. The [GitHub releases](https://github.com/achudnovskiy/AudioWebRTC/releases) host the XCFrameworks and SwiftPM checksums. Each XCFramework contains the upstream notices.

| Product | Linkage |
| --- | --- |
| `AudioWebRTC` | Static |
| `AudioWebRTCDynamic` | Dynamic |

Add this repository as a package dependency in Xcode or SwiftPM. Select and import one product per app. The target platforms are iPhone and iPad devices and Apple silicon simulators, Apple silicon Macs, and visionOS devices and simulators.

For the static `AudioWebRTC` product, add `-ObjC` to the final app target’s **Other Linker Flags** in Xcode. For a SwiftPM executable, build with `swift build -Xlinker -ObjC`. This loads the Objective-C categories that WebRTC uses.

For releases that package `libAudioWebRTC.a` in the XCFramework, SwiftPM adds the SDK privacy manifest to your app in a resource bundle.

Version `0.1.0` uses `AudioWebRTCStatic` for the static product and import. When you update to a release with the new name, change both to `AudioWebRTC`.

AudioWebRTC builds on [WebRTC](https://webrtc.googlesource.com/src/) and the [webrtc-sdk Apple build recipe](https://github.com/webrtc-sdk/webrtc-build).

## AI assistance

OpenAI Codex assisted with the WebRTC patches, build scripts, validation tools, and documentation. The repository publishes the build recipe and validation workflow so contributors can reproduce and inspect the results.
