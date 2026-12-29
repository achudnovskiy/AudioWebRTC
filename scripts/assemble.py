#!/usr/bin/env python3
"""Assemble the full platform matrix into checksummed SwiftPM artifacts."""

import argparse
import filecmp
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

import toolchain
from build_slice import framework_root
from static_archive import make_member_names_unique


SLICES = ("iOS-arm64-device", "iOS-arm64-simulator", "macOS-arm64",
          "xrOS-arm64-device", "xrOS-arm64-simulator")

LIBRARIES = {
    ("ios", "", "arm64"),
    ("ios", "simulator", "arm64"),
    ("macos", "", "arm64"),
    ("xros", "", "arm64"),
    ("xros", "simulator", "arm64"),
}


def run(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)


def static_library_inputs(framework, staging, module):
    root = framework_root(framework)
    manifest = root / ("Resources/PrivacyInfo.xcprivacy" if root != framework else "PrivacyInfo.xcprivacy")
    package_manifest = Path(__file__).resolve().parents[1] / "Sources/AudioWebRTCResources/PrivacyInfo.xcprivacy"
    if not filecmp.cmp(manifest, package_manifest, shallow=False):
        raise RuntimeError(f"{manifest} differs from the SwiftPM privacy manifest")

    headers = staging / "Headers"
    # Keep the public <AudioWebRTC/...> includes in the non-framework layout.
    shutil.copytree(root / "Headers", headers / module)
    module_map = (root / "Modules/module.modulemap").read_text()
    framework_declaration = f"framework module {module} {{"
    umbrella = f'umbrella header "{module}.h"'
    if framework_declaration not in module_map or umbrella not in module_map:
        raise RuntimeError(f"Unexpected module map in {framework}")
    (headers / "module.modulemap").write_text(
        module_map.replace(framework_declaration, f"module {module} {{", 1)
        .replace(umbrella, f'umbrella header "{module}/{module}.h"', 1)
    )

    archive = staging / f"lib{module}.a"
    (root / module).rename(archive)
    make_member_names_unique(archive)
    return ["-library", archive, "-headers", headers]


def assemble(slices, output, module, dynamic):
    framework = output / f"{module}.xcframework"
    command = ["xcodebuild", "-create-xcframework"]
    notices = framework / "Notices"
    for name in SLICES:
        path = slices / name
        slice_framework = path / f"{module}.framework"
        if dynamic:
            dsym = path / f"{module}.dSYM"
            renamed_dsym = path / f"{module}.framework.dSYM"
            dsym.rename(renamed_dsym)
            command += ["-framework", slice_framework, "-debug-symbols", renamed_dsym]
        else:
            command += static_library_inputs(slice_framework, path, module)
    run(*command, "-output", framework)

    info = plistlib.loads((framework / "Info.plist").read_bytes())
    libraries = {
        (record["SupportedPlatform"], record.get("SupportedPlatformVariant", ""), arch)
        for record in info["AvailableLibraries"]
        for arch in record["SupportedArchitectures"]
    }
    if libraries != LIBRARIES:
        raise RuntimeError(f"{module} contains unexpected platform slices: {libraries}")

    for name in SLICES:
        directory = notices / name
        directory.mkdir(parents=True)
        for path in (slices / name).iterdir():
            if path.name in {"LICENSE.md", "WebRTC-LICENSE", "WebRTC-NOTICE", "WebRTC-PATENTS"}:
                shutil.copyfile(path, directory / path.name)

    zip_path = output / f"{module}.xcframework.zip"
    run("zip", "-q", "-r", "--symlinks", zip_path, framework.name, cwd=output)
    checksum = subprocess.check_output(["swift", "package", "compute-checksum", zip_path], text=True)
    (output / f"{module}.sha256").write_text(checksum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as directory:
        slices = Path(directory)
        for name in SLICES:
            (archive,) = args.archives.rglob(f"{name}.tar")
            shutil.unpack_archive(archive, slices, filter="data")
        tools = toolchain.current()
        for name in SLICES:
            toolchain.verify(slices / name, tools)
        toolchain.record(output, tools)
        assemble(slices, output, "AudioWebRTCDynamic", dynamic=True)
        assemble(slices, output, "AudioWebRTC", dynamic=False)


if __name__ == "__main__":
    main()
