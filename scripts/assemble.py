#!/usr/bin/env python3
"""Assemble the full platform matrix into checksummed SwiftPM artifacts."""

import argparse
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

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


def assemble(slices, output, module, dynamic):
    framework = output / f"{module}.xcframework"
    command = ["xcodebuild", "-create-xcframework"]
    notices = framework / "Notices"
    for name in SLICES:
        path = slices / name
        slice_framework = path / f"{module}.framework"
        command += ["-framework", slice_framework]
        if dynamic:
            dsym = path / f"{module}.dSYM"
            renamed_dsym = path / f"{module}.framework.dSYM"
            dsym.rename(renamed_dsym)
            command += ["-debug-symbols", renamed_dsym]
        else:
            make_member_names_unique((slice_framework / module).resolve(strict=True))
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
        assemble(slices, output, "AudioWebRTCDynamic", dynamic=True)
        assemble(slices, output, "AudioWebRTC", dynamic=False)


if __name__ == "__main__":
    main()
