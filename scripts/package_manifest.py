#!/usr/bin/env python3
"""Write a Swift package manifest for two verified AudioWebRTC artifacts."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess


PRODUCTS = ("AudioWebRTC", "AudioWebRTCDynamic")
RELEASES = "https://github.com/achudnovskiy/AudioWebRTC/releases/download"


def binary_target(name, artifacts, version):
    if version is None:
        if not (artifacts / f"{name}.xcframework").is_dir():
            raise ValueError(f"Missing local XCFramework for {name}")
        return f'        .binaryTarget(name: "{name}", path: "Artifacts/{name}.xcframework")'

    zip_path = artifacts / f"{name}.xcframework.zip"
    actual = subprocess.check_output(["swift", "package", "compute-checksum", zip_path], text=True).strip()
    expected = (artifacts / f"{name}.sha256").read_text().strip()
    if actual != expected:
        raise ValueError(f"Checksum mismatch for {zip_path}")
    return (
        f'        .binaryTarget(\n'
        f'            name: "{name}",\n'
        f'            url: "{RELEASES}/{version}/{zip_path.name}",\n'
        f'            checksum: "{actual}"\n'
        f'        )'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_directory", type=Path)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("--release")
    options = parser.parse_args()
    if options.release and not re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", options.release):
        parser.error("--release must be a SwiftPM semantic version")

    package = options.package_directory
    if options.release is None and (package / "Artifacts").resolve() != options.artifacts.resolve():
        parser.error("local frameworks must be available in the package's Artifacts directory")
    resources = Path("Sources/AudioWebRTCResources")
    source = Path(__file__).resolve().parents[1] / resources
    destination = package / resources
    if source != destination.resolve():
        shutil.copytree(source, destination, dirs_exist_ok=True)

    targets = ",\n".join(binary_target(name, options.artifacts, options.release) for name in PRODUCTS)
    manifest = f'''// swift-tools-version: 6.2

import PackageDescription

let package = Package(
    name: "AudioWebRTC",
    platforms: [.iOS(.v26), .macOS(.v26), .visionOS(.v26)],
    products: [
        .library(name: "AudioWebRTC", targets: ["AudioWebRTC", "AudioWebRTCResources"]),
        .library(name: "AudioWebRTCDynamic", targets: ["AudioWebRTCDynamic"])
    ],
    targets: [
{targets},
        .target(name: "AudioWebRTCResources", resources: [.copy("PrivacyInfo.xcprivacy")])
    ]
)
'''
    (package / "Package.swift").write_text(manifest)


if __name__ == "__main__":
    main()
