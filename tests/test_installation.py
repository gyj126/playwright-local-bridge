"""Check the installed distribution and simulate conflicts with temporary metadata."""
import os
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version

import pytest

from playwright.local_bridge import platforms
from playwright.sync_api import Error, sync_playwright


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", *args], capture_output=True, text=True, timeout=20,
    )


def add_metadata(tmp_path, monkeypatch, name, release):
    info = tmp_path / f"{name.replace('-', '_')}-{release}.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(
        f"Metadata-Version: 2.4\nName: {name}\nVersion: {release}\n", encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setenv("PYTHONPATH", str(tmp_path), prepend=os.pathsep)


def test_console_and_doctor_match_installed_package():
    release = version("playwright-local-bridge")
    with pytest.raises(PackageNotFoundError):
        version("playwright")
    command = run_cli("playwright", "--version")
    assert command.returncode == 0, command.stderr
    assert command.stdout.strip() == f"Version {release}"
    check = run_cli("playwright.local_bridge", "doctor")
    assert check.returncode == 0, check.stderr
    assert f"playwright-local-bridge {release}" in check.stdout


def test_doctor_detects_shadowed_package(tmp_path, monkeypatch):
    add_metadata(tmp_path, monkeypatch, "playwright-local-bridge", "0.0.0.1")
    check = run_cli("playwright.local_bridge", "doctor")
    assert check.returncode == 1
    assert "does not match" in check.stderr


def test_mixed_packages_block_local_connection_before_reading_keys(tmp_path, monkeypatch):
    add_metadata(tmp_path, monkeypatch, "playwright", "1.66.0")
    check = run_cli("playwright.local_bridge", "doctor")
    assert check.returncode == 1
    assert "Conflicting installations" in check.stderr
    assert "fresh virtual environment" in check.stderr
    monkeypatch.setattr(platforms, "load_key", lambda _: pytest.fail("read credential store"))
    with sync_playwright() as p:
        with pytest.raises(Error, match="Conflicting installations"):
            p.chromium.connect_over_cdp("extension://chrome?bridge=local", timeout=5000)
