"""Exercise the installed wheel with no real profile or credential storage."""
import asyncio
import re
from importlib.metadata import version
from urllib.parse import urlencode

import pytest

from playwright._repo_version import version as module_version
from playwright.async_api import async_playwright
from playwright.local_bridge import Target, parse_endpoint, platforms
from playwright.sync_api import Error, TimeoutError, sync_playwright

ENDPOINT = "extension://chrome?bridge=local"


def test_both_api_entrypoints_and_driver():
    assert version("playwright-local-bridge") == module_version
    assert re.fullmatch(r"\d+\.\d+\.\d+\.[1-9]\d*", module_version)
    with sync_playwright() as p:
        assert p.chromium.name == "chromium"
        assert p.firefox.name == "firefox"
        assert p.webkit.name == "webkit"
        with pytest.raises(Error, match="requires p.chromium"):
            p.firefox.connect_over_cdp(ENDPOINT)

    async def check():
        async with async_playwright() as p:
            with pytest.raises(Error, match="headers"):
                await p.chromium.connect_over_cdp(ENDPOINT, headers={"X-Example": "unused"})

    asyncio.run(check())


@pytest.mark.parametrize("url", [
    "extension://chrome", "extension://chrome/Profile 1?userDataDir=/tmp/sample",
    "extension://msedge", "http://127.0.0.1:9222/?bridge=local",
    "ws://127.0.0.1:9000/bridge?bridge=local", "remote-debugging://chrome",
])
def test_unrelated_urls(url):
    assert parse_endpoint(url) is None


def test_profiles_and_paths(tmp_path):
    assert parse_endpoint(ENDPOINT) == Target("Default", None, None)
    query = urlencode({"userDataDir": str(tmp_path / "a & b+"), "bridge": "local",
                       "executablePath": str(tmp_path / "Chrome 1")})
    assert parse_endpoint("extension://chrome/Profile%201?" + query) == Target(
        "Profile 1", str(tmp_path / "a & b+"), str(tmp_path / "Chrome 1")
    )


@pytest.mark.parametrize("url", [
    ENDPOINT + "&userDataDir=", ENDPOINT + "&bridge=local", ENDPOINT + "&option=1",
    ENDPOINT + "#fragment", ENDPOINT + "&executablePath=%00", ENDPOINT + "&userDataDir=%FF",
    "extension://msedge?bridge=local", "extension://chrome/..%2FProfile?bridge=local",
    "extension://chrome/%2e%2e?bridge=local", "extension://chrome/%?bridge=local",
])
def test_invalid_options(url):
    with pytest.raises(Error):
        parse_endpoint(url)


def test_timeout_closes_listener(tmp_path, monkeypatch):
    import socket
    from urllib.parse import urlsplit

    addresses = []
    monkeypatch.setattr(platforms, "load_key", lambda _: None)
    monkeypatch.setattr(platforms, "launch", lambda url, *a, **k: addresses.append(
        urlsplit(url.partition("#bridge=")[2]).port))
    with sync_playwright() as p, pytest.raises(TimeoutError):
        p.chromium.connect_over_cdp(ENDPOINT + "&" + urlencode({"userDataDir": str(tmp_path)}), timeout=500)
    assert len(addresses) == 1
    with socket.socket() as probe:
        probe.settimeout(2)
        assert probe.connect_ex(("127.0.0.1", addresses[0])) != 0
