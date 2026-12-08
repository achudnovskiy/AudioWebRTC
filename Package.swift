// swift-tools-version: 6.2

import PackageDescription

let package = Package(
    name: "AudioWebRTC",
    platforms: [.iOS(.v26), .macOS(.v26), .visionOS(.v26)],
    products: [
        .library(name: "AudioWebRTC", targets: ["AudioWebRTC"]),
        .library(name: "AudioWebRTCDynamic", targets: ["AudioWebRTCDynamic"])
    ],
    targets: [
        .binaryTarget(
            name: "AudioWebRTC",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.2.1/AudioWebRTC.xcframework.zip",
            checksum: "e862f232213d74673d4f92f5f42590ef1dcd325b0ff5cdec39cad4211fcd4a08"
        ),
        .binaryTarget(
            name: "AudioWebRTCDynamic",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.2.1/AudioWebRTCDynamic.xcframework.zip",
            checksum: "37d707307e829b383eb0f3402ec81e30005b0b75870b9ea0876a5868264ff8eb"
        )
    ]
)
