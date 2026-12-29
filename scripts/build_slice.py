#!/usr/bin/env python3
"""Build both AudioWebRTC linkage variants for one arm64 platform slice."""

import argparse
import importlib.util
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile

import toolchain


BUILD_REPOSITORY = "https://github.com/webrtc-sdk/webrtc-build.git"
BUILD_REVISION = "0d1a5f8344c05bf0cf92efd313edcf3f4caf398c"
WEBRTC_REVISION = "7c1a802ab4e0d74f28ee997678346b3e753ef42a"

SLICES = {
    "iOS-arm64-device": ("ios_framework_bundle", "framework_objc_static"),
    "iOS-arm64-simulator": ("ios_framework_bundle", "framework_objc_static"),
    "macOS-arm64": ("mac_framework_bundle", "mac_framework_objc_static"),
    "xrOS-arm64-device": ("ios_framework_bundle", "framework_objc_static"),
    "xrOS-arm64-simulator": ("ios_framework_bundle", "framework_objc_static"),
}

UPSTREAM_MODULE = "LiveKitWebRTC"
STATIC_MODULE = "AudioWebRTC"
DYNAMIC_MODULE = "AudioWebRTCDynamic"


def run(*arguments, cwd=None):
    subprocess.run(arguments, cwd=cwd, check=True)


def output(*arguments):
    return subprocess.check_output(arguments, text=True)


def load_recipe(work, patch_dir):
    recipe = work / "webrtc-build"
    recipe.mkdir(parents=True, exist_ok=True)
    run("git", "init", "-q", cwd=recipe)
    run("git", "fetch", "-q", "--depth=1", BUILD_REPOSITORY, BUILD_REVISION, cwd=recipe)
    run("git", "checkout", "-q", "--detach", BUILD_REVISION, cwd=recipe)
    upstream_patches = recipe / "scripts/patches"
    for patch in sorted(patch_dir.glob("*.patch")):
        shutil.copyfile(patch, upstream_patches / patch.name)

    upstream_patch = upstream_patches / "apple_prefix.patch"
    public_patch = upstream_patches / "audio_framework_prefix.patch"
    public_patch.write_text(
        upstream_patch.read_text()
        .replace("io.livekit.LiveKitWebRTC", "com.simplematters.AudioWebRTCDynamic")
        .replace(UPSTREAM_MODULE, DYNAMIC_MODULE)
    )

    spec = importlib.util.spec_from_file_location("webrtc_build", recipe / "scripts/build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build


def build_frameworks(build, work, slice_name):
    bundle_target, archive_target = SLICES[slice_name]
    target = build.TARGETS["apple_prefixed"]
    build.TARGETS["apple_prefixed"] = target._replace(
        prefix="Audio",
        patches=[
            "audio_framework_prefix.patch",
            "remove-camera-capture.patch",
            "audio-media-only.patch",
            "ios-default-audio-session.patch",
            "static-framework.patch",
        ],
        extra_gn_args=[
            *target.extra_gn_args,
            'ios_deployment_target="26.0"',
            'mac_deployment_target="26.0"',
            "enable_libaom=false",
            "rtc_include_dav1d_in_internal_decoder_factory=false",
            "rtc_libvpx_build_vp9=false",
        ],
    )
    # The upstream packaging code derives its framework name from the prefix.
    # Only its compilation and source-sync logic is needed here.
    compiled = None

    def compile_slice(ctx, name, target):
        nonlocal compiled
        build.apply_patches(ctx, target.patches, tuple(target.patches))
        platform = dict(build.APPLE_PLATFORMS)[slice_name]
        directory = Path(ctx.out_dir(name)) / slice_name
        args = [*build.apple_common_gn_args(ctx.debug), *platform, *target.extra_gn_args]
        build.gn_gen(ctx, str(directory), args)
        build.ninja(ctx, str(directory), [bundle_target, archive_target])
        compiled = (directory, Path(ctx.src_dir))

    build.BUILDERS["apple"] = compile_slice
    sys.argv = [
        "build.py", "build", "apple_prefixed", "--apple-slices", slice_name,
        "--commit", WEBRTC_REVISION, "--work-dir", str(work), "--no-history",
        "--keep-out",
    ]
    # The upstream driver lists its package directory when the builder returns.
    (work / "_package").mkdir(exist_ok=True)
    build.main()
    if compiled is None:
        raise RuntimeError("WebRTC build did not produce a slice")
    return compiled


def framework_root(framework):
    versioned = framework / "Versions/A"
    return versioned if versioned.is_dir() else framework


def linked_libraries(binary):
    links = []
    for line in output("otool", "-L", binary).splitlines()[1:]:
        path = line.strip().split(" (", 1)[0]
        name = Path(path).name
        if path.startswith("/System/Library/Frameworks/"):
            framework = next(part for part in Path(path).parts if part.endswith(".framework"))
            links.append(f'  link framework "{Path(framework).stem}"')
        elif path.startswith("/usr/lib/") and name.startswith("lib") and name.endswith(".dylib"):
            library = name[3:-6]
            if library != "System.B":
                links.append(f'  link "{library}"')
    return "\n".join(sorted(set(links)))


def make_static_framework(dynamic, archive, output_dir):
    framework = output_dir / f"{STATIC_MODULE}.framework"
    shutil.copytree(dynamic, framework, symlinks=True)
    root = framework_root(framework)
    (root / DYNAMIC_MODULE).unlink()
    shutil.copyfile(archive, root / STATIC_MODULE)
    if root != framework:
        executable_link = framework / DYNAMIC_MODULE
        executable_link.unlink(missing_ok=True)
        (framework / STATIC_MODULE).symlink_to(f"Versions/Current/{STATIC_MODULE}")

    for signatures in (framework / "_CodeSignature", root / "_CodeSignature"):
        if signatures.is_symlink():
            signatures.unlink()
        elif signatures.is_dir():
            shutil.rmtree(signatures)

    headers = root / "Headers"
    (headers / f"{DYNAMIC_MODULE}.h").rename(headers / f"{STATIC_MODULE}.h")
    for header in headers.glob("*.h"):
        header.write_text(header.read_text().replace(DYNAMIC_MODULE, STATIC_MODULE))
    module_map = root / "Modules/module.modulemap"
    links = linked_libraries(framework_root(dynamic) / DYNAMIC_MODULE)
    module_map.write_text(
        f'framework module {STATIC_MODULE} {{\n'
        f'  umbrella header "{STATIC_MODULE}.h"\n'
        f'{links}\n'
        '  export *\n'
        '  module * { export * }\n'
        '}\n'
    )

    plist_path = (root / "Resources/Info.plist") if root != framework else (root / "Info.plist")
    plist = plistlib.loads(plist_path.read_bytes())
    plist["CFBundleExecutable"] = STATIC_MODULE
    plist["CFBundleName"] = STATIC_MODULE
    plist["CFBundleIdentifier"] = f"com.simplematters.{STATIC_MODULE}"
    plist_path.write_bytes(plistlib.dumps(plist))
    return framework


def validate_framework(framework, module, static):
    root = framework_root(framework)
    binary = root / module
    if static:
        output("xcrun", "ar", "-t", binary)
    else:
        header = output("xcrun", "otool", "-hv", binary)
        if not re.search(r"\bDYLIB\b", header):
            raise RuntimeError(f"{binary} is not a dynamic library")

    imports = output("xcrun", "nm", "-u", binary)
    if re.search(r"AVCapture|CMIOCapture|SCStream", imports):
        raise RuntimeError(f"Unexpected capture references in {binary}")
    exports = output("xcrun", "nm", "-gU", binary)
    for symbol in ("PeerConnectionFactory", "AudioTrack", "DataChannel"):
        if f"_OBJC_CLASS_$_LKRTC{symbol}" not in exports:
            raise RuntimeError(f"Missing {symbol} in {binary}")
    manifest = (root / "Resources/PrivacyInfo.xcprivacy") if root != framework else (root / "PrivacyInfo.xcprivacy")
    plistlib.loads(manifest.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slice", choices=SLICES)
    parser.add_argument("build_directory", type=Path)
    parser.add_argument("artifact_directory", type=Path)
    args = parser.parse_args()

    work = args.build_directory.resolve()
    artifacts = args.artifact_directory.resolve()
    artifacts.mkdir(parents=True, exist_ok=True)
    tools = toolchain.current()
    recipe = load_recipe(work, Path(__file__).resolve().parents[1] / "patches")
    directory, source = build_frameworks(recipe, work, args.slice)
    staged = artifacts / args.slice
    staged.mkdir()
    dynamic = directory / f"{DYNAMIC_MODULE}.framework"
    (archive,) = directory.rglob(f"lib{STATIC_MODULE}.a")
    static = make_static_framework(dynamic, archive, staged)

    bundle_target, archive_target = SLICES[args.slice]
    run(
        sys.executable, source / "tools_webrtc/libs/generate_licenses.py",
        "--target", f"//sdk:{bundle_target}", "--target", f"//sdk:{archive_target}",
        staged, directory, cwd=source,
    )
    for name in ("LICENSE", "NOTICE", "PATENTS"):
        shutil.copyfile(source / name, staged / f"WebRTC-{name}")
    with tarfile.open(artifacts / f"{args.slice}.tar", "w") as bundle:
        for path in (toolchain.record(staged, tools), dynamic, static, directory / f"{DYNAMIC_MODULE}.dSYM", *staged.glob("*LICENSE*"),
                     staged / "WebRTC-NOTICE", staged / "WebRTC-PATENTS"):
            bundle.add(path, arcname=f"{args.slice}/{path.name}")
    validate_framework(dynamic, DYNAMIC_MODULE, static=False)
    validate_framework(static, STATIC_MODULE, static=True)


if __name__ == "__main__":
    main()
