// swift-tools-version: 6.2

import PackageDescription

let package = Package(
    name: "AudioWebRTC",
    platforms: [.iOS(.v26), .macOS(.v26), .visionOS(.v26)],
    products: [
        .library(name: "AudioWebRTC", targets: ["AudioWebRTC", "AudioWebRTCResources"]),
        .library(name: "AudioWebRTCDynamic", targets: ["AudioWebRTCDynamic"])
    ],
    targets: [
        .binaryTarget(
            name: "AudioWebRTC",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.2.2/AudioWebRTC.xcframework.zip",
            checksum: "60e6a35f22bebcd40729e2c9aa656c5b5899072b8afd2251b872d6addc37988c"
        ),
        .binaryTarget(
            name: "AudioWebRTCDynamic",
            url: "https://github.com/achudnovskiy/AudioWebRTC/releases/download/0.2.2/AudioWebRTCDynamic.xcframework.zip",
            checksum: "5527de0ab26ef28fa23dc68da8248b7e0e16c75fdc3d1549e94df5bd1423691a"
        ),
        .target(name: "AudioWebRTCResources", resources: [.copy("PrivacyInfo.xcprivacy")])
    ]
)
