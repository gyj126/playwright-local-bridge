# Playwright Local Bridge

English · [简体中文](README.zh-CN.md) · [Privacy](PRIVACY.md) · [PyPI](https://pypi.org/project/playwright-local-bridge/) · [Download Chrome extension](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip)

[![PyPI version](https://img.shields.io/pypi/v/playwright-local-bridge)](https://pypi.org/project/playwright-local-bridge/)
[![Monthly downloads](https://img.shields.io/pypi/dm/playwright-local-bridge)](https://pypi.org/project/playwright-local-bridge/)
[![CI](https://github.com/gyj126/playwright-local-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/gyj126/playwright-local-bridge/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![macOS Intel and Apple Silicon](https://img.shields.io/badge/macOS-Intel%20%7C%20Apple%20Silicon-282C34)
![Windows x64 and ARM64](https://img.shields.io/badge/Windows-x64%20%7C%20ARM64-0078D4)

Connect Playwright Python to the tabs already open in your Chrome profile. Install the Python package and Chrome extension once. In an existing Playwright script, change just the endpoint.

```diff
- browser = p.chromium.connect_over_cdp("extension://chrome", timeout=120_000)
+ browser = p.chromium.connect_over_cdp("extension://chrome?bridge=local", timeout=120_000)
```

> **Access scope** · Pairing lets local programs with the pairing key read and control **all eligible tabs** in this profile, including signed-in sites and tabs opened during a session. Use a dedicated profile if you want to keep personal tabs separate.

| | [Official extension](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension) | Local Bridge |
|---|---|---|
| Endpoint | `extension://chrome` | `extension://chrome?bridge=local` |
| First connection | Choose tabs or configure a token | Compare a code and approve once per profile |
| Later connections | Choose tabs again or use the token | Reuse the saved pairing |
| Tab groups | Automatic by default | Existing groups stay in place, automatic grouping is off |
| Connection behavior | Foreground by default | Background when Chrome is already running and paired |

## Installation

Use Python 3.10+ and desktop Google Chrome on macOS (Intel or Apple Silicon) or Windows (x64 or ARM64). This independently maintained fork of Microsoft Playwright uses the [PyPI distribution `playwright-local-bridge`](https://pypi.org/project/playwright-local-bridge/). Your scripts still import `playwright`.

**Current release · 1.66.0.1.** Keep your existing Python package, unpacked extension and pairing. We submitted 1.66.0.2 to the Chrome Web Store for review. Chrome will publish it automatically on approval. If it appears before the matching Python package reaches PyPI, wait for both before switching. The store extension uses a different ID and requires a new pairing.

| Python version | Chrome extension | Expected ID |
|---|---|---|
| [1.66.0.1](https://pypi.org/project/playwright-local-bridge/1.66.0.1/) · released | [Unpacked ZIP from v1.66.0.1](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1) | `bdoodafiliebmbglndmpcbikejndihkh` |
| 1.66.0.2 · source candidate | [Store candidate and matching unpacked build](CONTRIBUTING.md#build) | `lhpekfnkpphfcggdddbmnchhhfongchc` |

### 1. Install the Python package

**Use a separate environment.** Local Bridge and the official `playwright` distribution write to the same Python package and CLI. Never install both together. If you already depend on `playwright`, see [Switching packages](#switching-packages) first.

**uv project**

```sh
uv add playwright-local-bridge
```

**pip in an activated virtual environment**

```sh
python -m pip install playwright-local-bridge
```

Both commands choose the wheel for your Python interpreter. This connection uses your installed Chrome. You can skip `playwright install`.

Check the environment with `python -m playwright.local_bridge doctor` and the version with `python -m playwright --version`. In a uv project, prefix Python commands with `uv run`. The first three numbers identify the upstream version and the last is the Local Bridge revision. For example, `1.66.0.1` is the first build based on Playwright 1.66.0.

### 2. Load the Chrome extension

1. For Python package 1.66.0.1, [download its extension ZIP](https://github.com/gyj126/playwright-local-bridge/releases/download/v1.66.0.1/playwright-local-bridge-extension.zip) and compare its SHA-256 with [SHA256SUMS.txt](https://github.com/gyj126/playwright-local-bridge/releases/download/v1.66.0.1/SHA256SUMS.txt). Extract the ZIP to a folder you will keep.
2. In the Chrome profile you want to connect, open `chrome://extensions/`, turn on **Developer mode**, click **Load unpacked** and select the folder containing `manifest.json`.
3. Check that **Playwright Local Bridge** appears with the ID listed for your Python version. Microsoft’s official extension can stay installed.

The ZIP is ready to load. You do not need to run any commands in the extension folder or install a background service.

### 3. Pair and run

Open an ordinary web page in the target profile. Run either example below in a terminal. On first use, compare the eight hexadecimal digits displayed in Chrome with the code in the terminal. Click **Pair and allow** only if you started the script and both codes match. Later connections use the saved pairing automatically. You do not need to copy a token.

Both examples use the `Default` profile, print tab titles locally and disconnect. Change the [profile](#profiles-and-paths) before running if necessary. Keep terminal output private if titles contain sensitive information.

### Sync

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp(
        "extension://chrome?bridge=local", timeout=120_000
    )
    try:
        for page in browser.contexts[0].pages:
            print(page.title())
    finally:
        browser.close()
```

### Async

```python
import asyncio
from playwright.async_api import async_playwright


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(
            "extension://chrome?bridge=local", timeout=120_000
        )
        try:
            for page in browser.contexts[0].pages:
                print(await page.title())
        finally:
            await browser.close()


asyncio.run(main())
```

[Sync script](examples/sync_demo.py) · [Async script](examples/async_demo.py) · [Multiple profiles](examples/multiple_profiles.py)

## Profiles and paths

Find **Profile Path** at `chrome://version/`. Use the final directory name, which may differ from the nickname in Chrome. Load the extension and pair separately in each profile. Only one Local Bridge session can control a given profile at a time.

| Target | Endpoint |
|---|---|
| Default | `extension://chrome?bridge=local` |
| Profile 1 | `extension://chrome/Profile%201?bridge=local` |
| Official extension | `extension://chrome` |
| Existing CDP server | Keep the original HTTP or WebSocket address |

The plain `extension://chrome` address continues to select Microsoft’s extension. Local Bridge retains the Playwright MCP relay interface for compatible tools that explicitly target its ID. Those tools can use the tab or group picker, a valid extension token and optional grouping. The Python endpoint above pairs the profile and keeps automatic grouping off.

The local endpoint manages its own authentication headers. Omit custom `headers` and `is_local=False` when using `bridge=local`.

For a custom setup, URL-encode the optional `userDataDir` (parent of the profile folder) and `executablePath` (Chrome executable). Supply only trusted paths. Keep these settings consistent across runs.

```python
from urllib.parse import urlencode

def endpoint(data_root, chrome_binary):
    query = urlencode({
        "bridge": "local",
        "userDataDir": data_root,
        "executablePath": chrome_binary,
    })
    return f"extension://chrome/Profile%201?{query}"
```

## Session controls and privacy

- Click the extension icon to see connected tabs, disconnect the script or revoke the pairing. `browser.close()` disconnects this bridge and leaves Chrome tabs open. Calling `page.close()` closes the actual tab.
- A temporary local relay listens on a random `127.0.0.1` port during a session. Python stores its pairing key in macOS Keychain or Windows Credential Manager. Any program that can read that credential can use the pairing. See [Security](SECURITY.md) and the [privacy policy](PRIVACY.md), including site icon requests from the picker and connection manager.
- Chrome may briefly open a connection tab. For background connections use [Chrome 158.0.8127.2 or newer](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension#working-in-the-background). If Chrome is closed it starts a normal window. Chrome's [debugger warning bar](https://developer.chrome.com/docs/extensions/reference/api/debugger#permissions) stays visible while debugging. Clicking **Cancel** ends the session.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Unknown `bridge` parameter or official tab picker | Run `python -m playwright.local_bridge doctor` with the same interpreter that runs your script. Include `?bridge=local` in the URL. |
| Missing `playwright.local_bridge` module or conflicting packages | Check the interpreter selected in your IDE or terminal. If both distributions were installed, follow [Switching packages](#switching-packages). |
| Timeout | Check the profile directory, extension ID and enabled status. Allow enough time for first pairing. |
| Empty list or missing tabs | Open an HTTP or HTTPS page. The bridge also accepts `about:blank`. It skips incognito, internal Chrome pages, extension pages, local files and the Chrome Web Store. Restricted frames and another debugger may prevent attachment. |
| Already connected | Disconnect the existing client from the extension before retrying. |
| Pairing key rejected | Reset the pairing as described below, then run your script again. |

## Switching packages

Both distributions provide the `playwright` directory. Removing one can delete files needed by the other. A successful `pip check` does not rule out a file conflict.

- To **switch from upstream or a direct wheel URL**, remove `playwright` from the project dependencies and its old URL from `[tool.uv.sources]` if present. Keep other dependencies, add `playwright-local-bridge`, update the lockfile and install in a fresh virtual environment. Keep your Python imports unchanged.
- If **another library requires official Playwright**, give Local Bridge a separate project and virtual environment. Dependency resolvers treat the two distributions as distinct.
- If **both distributions are already installed**, create a clean environment with just the desired distribution and run your script there. Use `python -m playwright.local_bridge doctor` to check a Local Bridge environment.

## Upgrading

**Staying on the original extension?** Pin the dependency to `playwright-local-bridge==1.66.0.1` and keep the [matching release ZIP](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1). You do not need to reload it.

**Changing extension IDs?** Wait for the matching release or use a separate test profile for the [source candidate](store/reviewer-instructions.md). The two IDs use separate browser storage and OS credential entries. To retire the old setup, [revoke and remove its credential](#reset-or-uninstall) with the old package before switching. Install the new pair together, verify the ID and approve once per profile. Your connection string stays the same.

For a uv project, adjust any exact version pin before upgrading the lockfile and syncing the environment.

```sh
uv lock --upgrade-package playwright-local-bridge
uv sync
```

With pip, run `python -m pip install --upgrade playwright-local-bridge`. For updates within the same extension ID, disconnect active sessions and extract the [matching release ZIP](https://github.com/gyj126/playwright-local-bridge/releases) into the original folder. Click **Reload** in `chrome://extensions/` and verify the ID. Once store installation is available, choose either the store or the unpacked build for each profile. Chrome updates store installs automatically.

## Reset or uninstall

Click **Revoke and disconnect** in the extension, then remove the local key for that profile. Replace `Default` with the selected directory name. If you set `userDataDir`, add `--user-data-dir` followed by the same path. The command alone clears only the system's copy.

```sh
python -m playwright.local_bridge forget --profile Default
```

Run the script again to pair. To roll back, remove the unpacked extension and restore your original project dependency and endpoint. Use a separate, clean environment to install upstream Playwright 1.66.0.

```sh
python -m pip install "playwright==1.66.0"
```

## Source and license

This is an independently maintained fork of [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) and the [Playwright extension](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension). Microsoft publishes the upstream projects. Find the Python package on [PyPI](https://pypi.org/project/playwright-local-bridge/) and the extension ZIP with its checksum on [GitHub Releases](https://github.com/gyj126/playwright-local-bridge/releases/latest). See [build and test instructions](CONTRIBUTING.md), [patches](patches/), [release notes](CHANGELOG.md), [Apache-2.0 license](LICENSE) and [attribution](NOTICE).
