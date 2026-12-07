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
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.2.0/AudioWebRTC.xcframework.zip",
            checksum: "f3823f1fa3a461f821443252394c561503759f5de32096ce421e38a32dbc0752"
        ),
        .binaryTarget(
            name: "AudioWebRTCDynamic",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.2.0/AudioWebRTCDynamic.xcframework.zip",
            checksum: "020a1b4e2143b330acae8c54c3025014750d75f95281236e1b4f23a26a15117d"
        )
    ]
)
