"""Zip only the unpacked extension assets and verify release metadata and hashes."""
import argparse
import base64
import csv
import hashlib
import io
import json
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_wheels import INFO, NAME, NODE, PLATFORMS, ROOT, VERSION, version_lines, wheel_filename

OUT = ROOT / "dist"
BUNDLE = OUT / "playwright-local-bridge-extension.zip"
PYTHON = ROOT / "python/playwright/local_bridge"
MAX_WHEEL_SIZE = 100_000_000  # Stay within the default 100 MB PyPI file limit.


def sha(data):
    return hashlib.sha256(data).digest()


def extension():
    root = ROOT / "extension/dist"
    manifest = json.loads((root / "manifest.json").read_bytes())
    # Stamp the release version only in the ZIP. Keep the checked-in manifest,
    # unpacked development build and extension identity unchanged.
    manifest["version"] = VERSION
    key = sha(base64.b64decode(manifest["key"], validate=True)).hex()[:32]
    extension_id = "".join(chr(ord("a") + int(i, 16)) for i in key)
    if f'EXTENSION_ID = "{extension_id}"' not in (PYTHON / "platforms.py").read_text(encoding="utf-8"):
        raise ValueError("Extension ID mismatch")
    required = {"LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.txt", "manifest.json", "connect.html",
                "manage.html", manifest["background"]["service_worker"], *manifest["icons"].values()}
    paths = set(required)
    for item in (root / "lib").rglob("*"):
        if item.suffix in (".png", ".css", ".js", ".mjs"):
            paths.add(item.relative_to(root).as_posix())
    with ZipFile(BUNDLE, "w") as bundle:
        for name in sorted(paths):
            path = root / name
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError(name)
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            data = (json.dumps(manifest, indent=2) + "\n").encode() if name == "manifest.json" else path.read_bytes()
            bundle.writestr(info, data, compress_type=ZIP_DEFLATED)
    with ZipFile(BUNDLE) as built:
        if built.testzip() or set(built.namelist()) != paths or json.loads(built.read("manifest.json")) != manifest:
            raise ValueError("Incomplete extension archive")
    # The Python wheels are distributed through PyPI, outside the GitHub release.
    checksum = f"{sha(BUNDLE.read_bytes()).hex()}  {BUNDLE.name}\n"
    (OUT / "SHA256SUMS.txt").write_bytes(checksum.encode())
    print(checksum, end="")


def check_metadata(wheel, platform):
    parser = BytesParser()
    meta = parser.parsebytes(wheel.read(INFO + "METADATA"))
    expected = {"Name": NAME, "Version": VERSION, "Requires-Python": ">=3.10",
                "License-Expression": "Apache-2.0", "Description-Content-Type": "text/markdown"}
    for field, value in expected.items():
        if meta.get_all(field) != [value]:
            raise ValueError(f"Invalid wheel field: {field}")
    if set(meta.get_all("License-File", [])) != {"LICENSE", "NOTICE"}:
        raise ValueError("Expected LICENSE and NOTICE")
    for name in ("LICENSE", "NOTICE"):
        data = wheel.read(INFO + "licenses/" + name).decode()
        if data.splitlines() != (ROOT / name).read_text(encoding="utf-8").splitlines():
            raise ValueError(f"Outdated {name}")
    for name in ("LICENSE", "NOTICE", "ThirdPartyNotices.txt"):
        if not wheel.read("playwright/driver/package/" + name).strip():
            raise ValueError(f"Missing driver {name}")
    tags = parser.parsebytes(wheel.read(INFO + "WHEEL")).get_all("Tag")
    if tags != [f"py3-none-{platform}"]:
        raise ValueError("Unexpected wheel platform")
    version = wheel.read("playwright/_repo_version.py").splitlines()
    if not all(line in version for line in version_lines(VERSION)):
        raise ValueError("Playwright CLI version mismatch")
    if b"playwright = playwright.__main__:main" not in wheel.read(INFO + "entry_points.txt").splitlines():
        raise ValueError("Missing Playwright CLI")
    node = wheel.getinfo(NODE if platform.startswith("macosx") else NODE + ".exe")
    if not node.file_size or (platform.startswith("macosx") and not (node.external_attr >> 16 & 0o111)):
        raise ValueError("Missing or non-executable Node driver")


def check_wheel(path, platform):
    if path.name != wheel_filename(platform) or path.stat().st_size > MAX_WHEEL_SIZE:
        raise ValueError(f"Invalid wheel filename or size: {path.name}")
    with ZipFile(path) as wheel:
        check_metadata(wheel, platform)
        rows = csv.reader(io.StringIO(wheel.read(INFO + "RECORD").decode()))
        entries = set()
        for name, digest, size in rows:
            if not name.startswith(("playwright/", INFO)) or ".." in name.split("/") or "\\" in name:
                raise ValueError(f"Unexpected wheel entry: {name}")
            if name in entries:
                raise ValueError(f"Duplicate record: {name}")
            entries.add(name)
            if name == INFO + "RECORD":
                if digest or size:
                    raise ValueError("RECORD must list itself with empty digest and size")
                continue
            checksum = hashlib.sha256()
            with wheel.open(name) as stream:
                while block := stream.read(1024 * 1024):
                    checksum.update(block)
            actual = base64.urlsafe_b64encode(checksum.digest()).decode().rstrip("=")
            if digest != "sha256=" + actual or size != str(wheel.getinfo(name).file_size):
                raise ValueError(f"RECORD checksum or size mismatch: {name}")
        if len(entries) != len(wheel.namelist()) or entries != set(wheel.namelist()):
            raise ValueError("RECORD does not match wheel contents")
        for source in PYTHON.glob("*.py"):
            if wheel.read(f"playwright/local_bridge/{source.name}") != source.read_text(encoding="utf-8").encode():
                raise ValueError(f"Outdated wheel: {source.name}")
    print(f"Verified {path.name} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--extension-only", action="store_true", help="Package just the extension ZIP and SHA256SUMS.txt")
    mode.add_argument("--check-wheels-only", action="store_true", help="Validate the three built wheels without a ZIP")
    args = parser.parse_args()
    if not args.extension_only:
        for platform in PLATFORMS:
            check_wheel(OUT / wheel_filename(platform), platform)
    if not args.check_wheels_only:
        OUT.mkdir(exist_ok=True)
        extension()
