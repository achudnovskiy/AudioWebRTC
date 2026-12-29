"""Record the selected Apple tools and check them before using cached slices."""

import json
from pathlib import Path
import subprocess


def version(*args):
    return subprocess.check_output(args, text=True).strip()


def current():
    sdks = ("iphoneos", "iphonesimulator", "macosx", "xros", "xrsimulator")
    return {
        "xcode": version("xcodebuild", "-version"),
        "clang": version("xcrun", "clang", "--version").splitlines()[0],
        "swift": version("xcrun", "swift", "--version").splitlines()[0],
        "sdks": {
            sdk: {
                "version": version("xcrun", "--sdk", sdk, "--show-sdk-version"),
                "build": version("xcrun", "--sdk", sdk, "--show-sdk-build-version"),
            } for sdk in sdks
        },
    }


def record(directory: Path, tools):
    path = directory / "toolchain.json"
    path.write_text(json.dumps(tools, indent=2, sort_keys=True) + "\n")
    return path


def verify(directory: Path, expected):
    path = directory / "toolchain.json"
    if not path.is_file() or json.loads(path.read_text()) != expected:
        raise RuntimeError(f"Missing or incompatible toolchain in {directory.name}. Build fresh slices.")
