// swift-tools-version: 6.2

import PackageDescription

let package = Package(
    name: "AudioWebRTC",
    platforms: [.iOS(.v26), .macOS(.v26), .visionOS(.v26)],
    products: [
        .library(name: "AudioWebRTCStatic", targets: ["AudioWebRTCStatic"]),
        .library(name: "AudioWebRTCDynamic", targets: ["AudioWebRTCDynamic"])
    ],
    targets: [
        .binaryTarget(
            name: "AudioWebRTCStatic",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.1.0/AudioWebRTCStatic.xcframework.zip",
            checksum: "5edd2270ec8511cc1bca8e5966c094f7e9aeeba990a00883d60f9c3bb25e6a73"
        ),
        .binaryTarget(
            name: "AudioWebRTCDynamic",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.1.0/AudioWebRTCDynamic.xcframework.zip",
            checksum: "9cb38d749abbd5452f3d1ab0669bc49fe5cfeecd3d4a90162f2545334cdd2fde"
        )
    ]
)
