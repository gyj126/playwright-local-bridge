"""Package matching unpacked and Chrome Web Store ZIPs and verify the release wheels."""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_wheels import INFO, NAME, NODE, OUT, PLATFORMS, ROOT, VERSION, version_lines, wheel_filename
from configure_store import MANIFEST, STORE_ITEM, verify_identity

COMPILED = Path(os.environ.get("BRIDGE_EXTENSION_DIST", ROOT / "extension/dist")).resolve()
DRAFT_VERSION = "1.66.0.1"
PYTHON = ROOT / "python/playwright/local_bridge"
MAX_WHEEL_SIZE = 100_000_000  # Stay within the default 100 MB PyPI file limit.


def extension_assets(root, manifest):
    if manifest != json.loads(MANIFEST.read_bytes()):
        raise ValueError("Compiled manifest out of date. Rebuild the extension before packaging")
    verify_identity(manifest)
    if (manifest["manifest_version"] != 3 or manifest["name"] != "Playwright Local Bridge"
            or sorted(manifest["permissions"]) != ["debugger", "storage", "tabGroups", "tabs"]
            or any(manifest.get(k) for k in ("host_permissions", "optional_host_permissions", "optional_permissions",
                                             "content_scripts", "externally_connectable"))
            or manifest["incognito"] != "not_allowed"):
        raise ValueError("Unexpected extension manifest or permissions")
    if manifest["default_locale"] != "en" or manifest["description"] != "__MSG_extensionDescription__":
        raise ValueError("Expected a localized description with English fallback")
    paths = {"LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.txt", "connect.html", "manage.html",
             "lib/ui/connect.js", "lib/ui/manage.js", manifest["background"]["service_worker"],
             manifest["icons"]["128"], *manifest["icons"].values(), *manifest["action"]["default_icon"].values()}
    for locale in ("en", "zh_CN"):
        name = f"_locales/{locale}/messages.json"
        messages = json.loads((root / name).read_bytes())
        description = messages["extensionDescription"]["message"]
        if not description.strip() or len(description) > 132:
            raise ValueError(f"Invalid {locale} description")
        paths.add(name)
    for item in (root / "lib").rglob("*"):
        if item.suffix in (".png", ".css", ".js", ".mjs"):
            paths.add(item.relative_to(root).as_posix())
    assets = {}
    for name in sorted(paths):
        path = root / name
        if Path(name).is_absolute() or ".." in Path(name).parts or not path.resolve().is_relative_to(root):
            raise ValueError(f"Invalid asset path: {name}")
        assets[name] = path.read_bytes()
    return assets


def write_zip(destination, assets, manifest):
    contents = {**assets, "manifest.json": (json.dumps(manifest, indent=2) + "\n").encode()}
    with ZipFile(destination, "w") as bundle:
        for name in sorted(contents):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, contents[name], compress_type=ZIP_DEFLATED)
    with ZipFile(destination) as built:
        if built.namelist() != sorted(contents) or any(built.read(k) != v for k, v in contents.items()):
            raise ValueError(f"Invalid extension archive: {destination.name}")
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    checksum = f"{digest}  {destination.name}\n"
    print(checksum, end="")
    return checksum


def extension(*, draft=False):
    manifest = json.loads((COMPILED / "manifest.json").read_bytes())
    assets = extension_assets(COMPILED, manifest)
    # The store assigns the key when creating an item. Only the unpacked ZIP
    # needs that key in the manifest to reproduce the store's extension ID.
    store = dict(manifest)
    del store["key"]
    if draft:
        if STORE_ITEM.exists():
            raise ValueError("Already bound. Update the existing store item instead of creating another")
        store["version"] = DRAFT_VERSION
        write_zip(OUT / f"{NAME}-store-draft.zip", assets, store)
        return
    if VERSION == DRAFT_VERSION:
        raise ValueError("Use --store-draft for the initial dashboard upload")
    store["version"] = manifest["version"] = VERSION
    store_name = "store" if STORE_ITEM.exists() else "store-preview"
    write_zip(OUT / f"{NAME}-{store_name}.zip", assets, store)
    checksum = write_zip(OUT / f"{NAME}-extension.zip", assets, manifest)
    # Only the unpacked ZIP and its checksum are GitHub Release attachments.
    (OUT / "SHA256SUMS.txt").write_bytes(checksum.encode())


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
    mode.add_argument("--extension-only", action="store_true", help="Package the two ZIPs without checking wheels")
    mode.add_argument("--store-draft", action="store_true", help="Create only the initial dashboard ZIP before binding")
    mode.add_argument("--check-wheels-only", action="store_true", help="Validate the three built wheels without a ZIP")
    args = parser.parse_args()
    if not (args.extension_only or args.store_draft):
        for platform in PLATFORMS:
            check_wheel(OUT / wheel_filename(platform), platform)
    if not args.check_wheels_only:
        OUT.mkdir(parents=True, exist_ok=True)
        extension(draft=args.store_draft)
