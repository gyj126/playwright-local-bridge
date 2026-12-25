"""Zip only the unpacked extension assets and verify release metadata and hashes."""
import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_wheels import INFO, PLATFORMS, ROOT, VERSION

OUT = ROOT / "dist"
BUNDLE = OUT / "playwright-local-bridge-extension.zip"
PYTHON = ROOT / "python/playwright/local_bridge"


def sha(data):
    return hashlib.sha256(data).digest()


def extension():
    root = ROOT / "extension/dist"
    manifest = json.loads((root / "manifest.json").read_bytes())
    key = sha(base64.b64decode(manifest["key"])).hex()[:32]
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
            bundle.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(BUNDLE) as built:
        if built.testzip() or not required.issubset(built.namelist()):
            raise ValueError("Incomplete extension archive")


def check_wheel(path):
    with ZipFile(path) as wheel:
        rows = csv.reader(io.StringIO(wheel.read(INFO + "RECORD").decode()))
        entries = set()
        for name, digest, size in rows:
            if name in entries:
                raise ValueError(f"Duplicate record: {name}")
            entries.add(name)
            if name == INFO + "RECORD":
                continue
            data = wheel.read(name)
            actual = base64.urlsafe_b64encode(sha(data)).decode().rstrip("=")
            if digest != "sha256=" + actual or int(size) != len(data):
                raise ValueError(name)
        if len(entries) != len(wheel.namelist()) or entries != set(wheel.namelist()):
            raise ValueError("RECORD does not match wheel contents")
        for source in PYTHON.glob("*.py"):
            if wheel.read(f"playwright/local_bridge/{source.name}") != source.read_text(encoding="utf-8").encode():
                raise ValueError(f"Outdated wheel: {source.name}")
        if wheel.read(INFO + "licenses/NOTICE") != (ROOT / "NOTICE").read_text(encoding="utf-8").encode():
            raise ValueError("Outdated NOTICE")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extension-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    extension()
    if not args.extension_only:
        files = [BUNDLE]
        for platform in PLATFORMS:
            wheel = OUT / f"playwright-{VERSION}-py3-none-{platform}.whl"
            check_wheel(wheel)
            files.append(wheel)
        hashes = "".join(f"{sha(p.read_bytes()).hex()}  {p.name}\n" for p in files)
        (OUT / "SHA256SUMS.txt").write_bytes(hashes.encode())
        print(hashes, end="")
