"""Build the independent Playwright wheels with Python 3.10+ and, for macOS, Apple's lipo."""
from __future__ import annotations

import argparse
import base64
import csv
import filecmp
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
from email.parser import BytesParser
from email.policy import compat32
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("BRIDGE_OUT", ROOT / "dist")).resolve()
LOCK = Path(__file__).with_name("upstream.lock.json")
PLATFORMS = ("macosx_11_0_universal2", "win_amd64", "win_arm64")
UPSTREAM = "1.66.0"
NAME = "playwright-local-bridge"
NORMALIZED_NAME = NAME.replace("-", "_")
VERSION = os.environ.get("BRIDGE_VERSION", f"{UPSTREAM}.2")
if not re.fullmatch(rf"{re.escape(UPSTREAM)}\.[1-9][0-9]*", VERSION):
    raise ValueError(f"BRIDGE_VERSION must be {UPSTREAM}.N with a positive integer N")
# Chrome and PyPI share one four-part version. Chrome limits each integer to 16 bits.
if any(len(part) > 5 or int(part) > 65535 for part in VERSION.split(".")):
    raise ValueError("Each BRIDGE_VERSION component must be in the range 0 to 65535")
PROJECT = "https://github.com/gyj126/playwright-local-bridge"
OLD_INFO = f"playwright-{UPSTREAM}.dist-info/"
INFO = f"{NORMALIZED_NAME}-{VERSION}.dist-info/"
TARGET = "playwright/_impl/browser_type.py"
NODE = "playwright/driver/node"


def wheel_filename(platform: str) -> str:
    return f"{NORMALIZED_NAME}-{VERSION}-py3-none-{platform}.whl"


def version_lines(version: str) -> tuple[bytes, bytes]:
    numbers = tuple(map(int, version.split(".")))
    return (f"__version__ = version = '{version}'".encode(),
            f"__version_tuple__ = version_tuple = {numbers}".encode())


def patch_version(data: bytes) -> bytes:
    for old, new in zip(version_lines(UPSTREAM), version_lines(VERSION)):
        if data.count(old) != 1:
            raise ValueError("Unexpected Playwright _repo_version.py format")
        data = data.replace(old, new)
    return b"# Version modified for Playwright Local Bridge. Commit ID refers to upstream.\n" + data


def verified_source(cache: Path, platform: str) -> bytes:
    filename = f"playwright-{UPSTREAM}-py3-none-{platform}.whl"
    pin = json.loads(LOCK.read_text(encoding="utf-8"))[filename]
    path = cache / filename
    if path.exists():
        data = path.read_bytes()
    else:
        print(f"Downloading {filename}", flush=True)
        if not pin["url"].startswith("https://files.pythonhosted.org/packages/"):
            raise ValueError("Upstream must be a pinned PyPI download")
        with urlopen(pin["url"], timeout=120) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != pin["sha256"]:
        raise ValueError(f"SHA256 mismatch for {filename}. Check the input and upstream lock.")
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return data


def patch_entrypoint(original: bytes) -> bytes:
    # Intentionally support only one exact hunk, with no offsets or fuzzy matching.
    patch = (ROOT / "patches/playwright-python.patch").read_text(encoding="utf-8")
    old_path, new_path, hunk, *body = patch.splitlines(keepends=True)
    match = re.fullmatch(r"@@ -(\d+),(\d+) \+(\d+),(\d+) @@.*\n", hunk)
    if old_path != f"--- a/{TARGET}\n" or new_path != f"+++ b/{TARGET}\n" or not match:
        raise ValueError("Expected the single browser_type.py patch")
    start, removed, after, added = map(int, match.groups())
    if start != after or any(line[0] not in " +-" for line in body):
        raise ValueError("Invalid patch or multiple hunks")
    old = [line[1:] for line in body if line[0] != "+"]
    new = [line[1:] for line in body if line[0] != "-"]
    lines = original.decode().splitlines(keepends=True)
    span = slice(start - 1, start - 1 + removed)
    if len(old) != removed or len(new) != added or lines[span] != old:
        raise ValueError("Playwright source no longer matches the patch")
    lines[span] = new
    return "".join(lines).encode()


def metadata(original: bytes) -> bytes:
    meta = BytesParser().parsebytes(original)
    if meta["Name"] != "playwright" or meta["Version"] != UPSTREAM:
        raise ValueError("Unexpected upstream distribution")
    classifiers = meta.get_all("Classifier", [])
    for field in ("Author", "Author-email", "Project-URL", "Dynamic", "Classifier"):
        del meta[field]
    meta.replace_header("Name", NAME)
    meta.replace_header("Version", VERSION)
    meta.replace_header("Summary", "Playwright Local Bridge, an independent Playwright Python build")
    for classifier in classifiers:
        if not classifier.startswith("Operating System ::"):
            meta["Classifier"] = classifier
    meta["Classifier"] = "Operating System :: MacOS :: MacOS X"
    meta["Classifier"] = "Operating System :: Microsoft :: Windows"
    meta["Project-URL"] = f"Homepage, {PROJECT}"
    meta["Project-URL"] = f"Documentation, {PROJECT}/blob/main/README.md"
    meta["Project-URL"] = f"Source, {PROJECT}"
    meta["Project-URL"] = f"Issues, {PROJECT}/issues"
    meta["Project-URL"] = f"Changelog, {PROJECT}/blob/main/CHANGELOG.md"
    meta["Requires-Dist"] = "websockets>=15,<17"
    meta["Requires-Dist"] = "keyring>=25,<27"
    meta["License-File"] = "NOTICE"
    description = Path(__file__).with_name("description.md").read_text(encoding="utf-8")
    meta.set_payload(description.replace("@UPSTREAM@", UPSTREAM).encode("utf-8"))
    # Keep URLs intact and emit the Markdown body as raw UTF-8.
    return meta.as_bytes(policy=compat32.clone(max_line_length=0))


def universal_node(intel: ZipFile, cache: Path, staging: Path) -> Path:
    # The upstream 1.66.0 universal2 archive actually ships an Intel-only Node.
    # Keep the original signed slices intact, including support for native Apple Silicon.
    intel_node = staging / "node-x86_64"
    intel_node.write_bytes(intel.read(NODE))
    arm_node = staging / "node-arm64"
    with ZipFile(io.BytesIO(verified_source(cache, "macosx_11_0_arm64"))) as arm:
        arm_node.write_bytes(arm.read(NODE))
    node = staging / "node"
    lipo = "/usr/bin/lipo"
    subprocess.run([lipo, "-create", intel_node, arm_node, "-output", node], check=True)
    for arch, original in [("arm64", arm_node), ("x86_64", intel_node)]:
        check = staging / f"check-{arch}"
        subprocess.run([lipo, node, "-thin", arch, "-output", check], check=True)
        if not filecmp.cmp(original, check, shallow=False):
            raise ValueError(f"Node {arch} does not match its upstream binary")
    return node


def write_wheel(source: ZipFile, out: ZipFile, platform: str, node: Path | None) -> None:
    record = io.StringIO(newline="")
    rows = csv.writer(record, lineterminator="\n")

    def write(name: str, data: bytes, executable: bool = False) -> None:
        entry = ZipInfo(name)  # Fixed timestamp, independent of checkout time.
        entry.create_system = 3
        entry.external_attr = (0o100755 if executable else 0o100644) << 16
        out.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=6)
        if name == INFO + "RECORD":
            return
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=")
        rows.writerow((name, "sha256=" + digest.decode(), len(data)))

    for entry in sorted(source.infolist(), key=lambda item: item.filename):
        name = entry.filename
        if entry.is_dir() or name in {OLD_INFO + s for s in ("RECORD", "RECORD.jws", "RECORD.p7s")}:
            continue
        data = node.read_bytes() if name == NODE and node else source.read(entry)
        if name == TARGET:
            data = patch_entrypoint(data)
        elif name == "playwright/_repo_version.py":
            data = patch_version(data)
        elif name == OLD_INFO + "METADATA":
            data = metadata(data)
        elif name == OLD_INFO + "WHEEL":
            data = (
                "Wheel-Version: 1.0\nGenerator: Playwright Local Bridge\nRoot-Is-Purelib: false\n"
                f"Tag: py3-none-{platform}\n\n"
            ).encode()
        executable = bool(entry.external_attr >> 16 & 0o111) or name == NODE
        write(name.replace(OLD_INFO, INFO, 1), data, executable)

    package = ROOT / "python/playwright/local_bridge"
    if not (package / "__init__.py").is_file():
        raise ValueError("Missing local bridge sources")
    for path in sorted(package.glob("*.py")):
        write("playwright/local_bridge/" + path.name, path.read_text(encoding="utf-8").encode())
    write(INFO + "licenses/NOTICE", (ROOT / "NOTICE").read_text(encoding="utf-8").encode())
    rows.writerow((INFO + "RECORD", "", ""))
    write(INFO + "RECORD", record.getvalue().encode())


def build(platform: str, cache: Path) -> None:
    destination = OUT / wheel_filename(platform)
    destination.parent.mkdir(exist_ok=True)
    data = verified_source(cache, platform)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        artifact = Path(staging) / destination.name
        with ZipFile(io.BytesIO(data)) as upstream, ZipFile(artifact, "w") as output:
            node = universal_node(upstream, cache, Path(staging)) if platform.startswith("macosx") else None
            write_wheel(upstream, output, platform, node)
        artifact.replace(destination)
    print(f"Built {destination.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", choices=PLATFORMS, help="Build only this platform. Default: all.")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache", help="Directory for original wheels")
    args = parser.parse_args()
    for target in [args.platform] if args.platform else PLATFORMS:
        build(target, args.cache)
