"""Run the packaging CLI on small synthetic assets, without building the live extension."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(
    not (ROOT / "scripts/package_release.py").exists(), reason="Needs a source checkout",
)
PUBLIC_KEY = "dashboard-public.pem"
PLATFORMS = "python/playwright/local_bridge/platforms.py"
MARKER = "scripts/store-item-id.txt"


def run(repo, script, *args, error=""):
    env = dict(os.environ, BRIDGE_OUT="out", BRIDGE_EXTENSION_DIST="compiled", BRIDGE_VERSION="1.66.0.2")
    result = subprocess.run([sys.executable, "-B", f"scripts/{script}.py", *args], cwd=repo,
                            env=env, capture_output=True, timeout=20, text=True)
    if error:
        assert result.returncode != 0 and error in result.stderr, result.stderr
    else:
        assert result.returncode == 0, result.stderr


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "scripts").mkdir()
    for script in ("package_release", "build_wheels", "configure_store"):
        shutil.copy(ROOT / "scripts" / f"{script}.py", tmp_path / "scripts")
    (tmp_path / PLATFORMS).parent.mkdir(parents=True)
    shutil.copy(ROOT / PLATFORMS, tmp_path / PLATFORMS)
    (tmp_path / "extension").mkdir()
    manifest = ROOT / "extension/manifest.json"
    shutil.copy(manifest, tmp_path / "extension")
    key = json.loads(manifest.read_bytes())["key"]
    (tmp_path / PUBLIC_KEY).write_text(f"-----BEGIN PUBLIC KEY-----\n{key}\n-----END PUBLIC KEY-----\n")
    compiled = tmp_path / "compiled"
    shutil.copytree(ROOT / "extension/_locales", compiled / "_locales")
    shutil.copytree(ROOT / "extension/icons", compiled / "icons")
    shutil.copy(manifest, compiled)
    for file in ("lib/background.mjs", "lib/ui/connect.js", "lib/ui/manage.js", "connect.html", "manage.html",
                 "LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.txt"):
        (compiled / file).parent.mkdir(exist_ok=True, parents=True)
        (compiled / file).write_bytes(b"fixture")
    return tmp_path


def archive(path):
    with ZipFile(path) as bundle:
        files = {name: bundle.read(name) for name in bundle.namelist()}
    return json.loads(files.pop("manifest.json")), files


def test_unbound_checkout_has_a_draft_but_cannot_release(repo):
    run(repo, "configure_store", "--check", error="Cannot publish before binding")
    run(repo, "package_release", "--store-draft")
    out = repo / "out"
    [draft] = out.iterdir()
    assert draft.name == "playwright-local-bridge-store-draft.zip"
    metadata, files = archive(draft)
    assert metadata["version"] == "1.66.0.1" and "key" not in metadata
    run(repo, "package_release", "--extension-only")
    assert not (out / "playwright-local-bridge-store.zip").exists()
    preview, preview_files = archive(out / "playwright-local-bridge-store-preview.zip")
    assert preview == {**metadata, "version": "1.66.0.2"} and preview_files == files


def test_bound_archives_only_differ_by_manifest_key(repo):
    item = re.search(r'^EXTENSION_ID = "([a-p]{32})"$', (repo / PLATFORMS).read_text(), re.M).group(1)
    (repo / PLATFORMS).write_text(f'EXTENSION_ID = "{"a" * 32}"\n')
    run(repo, "configure_store", "--item-id", item, "--public-key", PUBLIC_KEY)
    assert (repo / MARKER).read_text().strip() == item
    run(repo, "configure_store", "--check")
    run(repo, "package_release", "--store-draft", error="Already bound")
    run(repo, "package_release", "--extension-only")
    out = repo / "out"
    unpacked = out / "playwright-local-bridge-extension.zip"
    metadata, files = archive(unpacked)
    assert metadata.pop("key") == json.loads((repo / "extension/manifest.json").read_bytes())["key"]
    assert metadata["version"] == "1.66.0.2"
    assert set(metadata["permissions"]) == {"debugger", "tabs", "tabGroups", "storage"}
    assert {"_locales/en/messages.json", "_locales/zh_CN/messages.json"} <= files.keys()
    assert archive(out / "playwright-local-bridge-store.zip") == (metadata, files)
    checksum = hashlib.sha256(unpacked.read_bytes()).hexdigest()
    assert (out / "SHA256SUMS.txt").read_text() == f"{checksum}  {unpacked.name}\n"
    (repo / MARKER).write_text("a" * 32)
    run(repo, "configure_store", "--check", error="differs from the verified store item")


def test_refuse_mismatched_id_and_extra_permissions(repo):
    run(repo, "configure_store", "--item-id", "a" * 32, "--public-key", PUBLIC_KEY, error="do not match")
    assert not (repo / MARKER).exists()
    (repo / PUBLIC_KEY).write_text("-----BEGIN PRIVATE KEY-----")
    run(repo, "configure_store", "--item-id", "a" * 32, "--public-key", PUBLIC_KEY, error="Never supply")
    manifest = repo / "extension/manifest.json"
    data = json.loads(manifest.read_bytes())
    data["permissions"].append("cookies")
    manifest.write_text(json.dumps(data))
    run(repo, "package_release", "--extension-only", error="Compiled manifest out of date")
    shutil.copy(manifest, repo / "compiled")
    run(repo, "package_release", "--extension-only", error="Unexpected extension manifest or permissions")
