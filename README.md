# AudioWebRTC

Native WebRTC for two-way audio and data channels on Apple platforms, with video disabled.

AudioWebRTC is in development. The first Swift package release will provide static and dynamic XCFrameworks for iOS, macOS, and visionOS. The repository will publish the build recipe, checksums, and upstream notices with each release.

| Product | Linkage |
| --- | --- |
| `AudioWebRTCStatic` | Static |
| `AudioWebRTCDynamic` | Dynamic |

Use one linkage per app. The target platforms are iPhone and iPad devices and Apple silicon simulators, Apple silicon Macs, and visionOS devices and simulators.

AudioWebRTC builds on [WebRTC](https://webrtc.googlesource.com/src/) and the [webrtc-sdk Apple build recipe](https://github.com/webrtc-sdk/webrtc-build).
