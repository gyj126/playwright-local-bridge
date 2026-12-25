# Playwright Local Bridge

English · [简体中文](README.zh-CN.md) · [Downloads](https://github.com/gyj126/playwright-local-bridge/releases/tag/v0.1.0)

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![macOS Intel and Apple Silicon](https://img.shields.io/badge/macOS-Intel%20%7C%20Apple%20Silicon-282C34)
![Windows x64 and ARM64](https://img.shields.io/badge/Windows-x64%20%7C%20ARM64-0078D4)

Connect Playwright Python to the tabs already open in your Chrome profile. Install the extension and the custom wheel once, then change only the endpoint in your existing script.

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

## Install v0.1.0

This independent distribution replaces the `playwright` package **in the selected Python environment**. Use a project virtual environment with Python 3.10+ (3.12 recommended). Have desktop Google Chrome installed. See the [release checksums](https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/SHA256SUMS.txt) for all four downloads.

### 1. Load the Chrome extension

1. [Download the extension ZIP](https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-local-bridge-extension.zip) and extract it to a folder you will keep.
2. In the Chrome profile you want to connect, open `chrome://extensions/`, turn on **Developer mode**, click **Load unpacked** and select the folder containing `manifest.json`.
3. Check that **Playwright Local Bridge** appears with ID `bdoodafiliebmbglndmpcbikejndihkh`. The official extension can stay installed.

### 2. Install one wheel

Choose the architecture of your Python interpreter. pip downloads the dependencies. This connection uses your installed Chrome and needs no separate bridge package, persistent service or `playwright install` step.

**macOS · Intel or Apple Silicon**

```sh
python -m pip install "https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-1.66.0%2Blocalbridge.1-py3-none-macosx_11_0_universal2.whl"
```

**Windows · x64**

```powershell
python -m pip install "https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-1.66.0%2Blocalbridge.1-py3-none-win_amd64.whl"
```

**Windows · ARM64**

```powershell
python -m pip install "https://github.com/gyj126/playwright-local-bridge/releases/download/v0.1.0/playwright-1.66.0%2Blocalbridge.1-py3-none-win_arm64.whl"
```

Run `python -m pip show playwright` to check for version `1.66.0+localbridge.1`. Pin the wheel URL in your project's dependency file to keep a subsequent install from replacing it.

### 3. Pair and run

Open an ordinary web page in the target profile. Run either example below in a terminal. On first use, compare the eight hexadecimal digits displayed in Chrome with the code in the terminal. Click **Pair and allow** only if you started the script and both codes match. No token needs to be copied.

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
- A temporary local relay listens on a random `127.0.0.1` port during a session. Python stores its pairing key in macOS Keychain or Windows Credential Manager. Any program that can read that credential can use the pairing. See [Security](SECURITY.md).
- Chrome may briefly open a connection tab. For background connections use [Chrome 158.0.8127.2 or newer](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension#working-in-the-background). If Chrome is closed it starts a normal window. Chrome's [debugger warning bar](https://developer.chrome.com/docs/extensions/reference/api/debugger#permissions) stays visible while debugging. Clicking **Cancel** ends the session.

## Troubleshooting

| Symptom | Next step |
|---|---|
| Unknown `bridge` parameter or official tab picker | Verify the installed wheel version in the same interpreter that runs your script. Include `?bridge=local` in the URL. |
| Timeout | Check the profile directory, extension ID and enabled status. Allow enough time for first pairing. |
| Empty list or missing tabs | Open an HTTP or HTTPS page. The bridge also accepts `about:blank`. It skips incognito, internal Chrome pages, extension pages, local files and the Chrome Web Store. Restricted frames and another debugger may prevent attachment. |
| Already connected | Disconnect the existing client from the extension before retrying. |
| Pairing key rejected | Reset the pairing as described below, then run your script again. |

### Reset or uninstall

Click **Revoke and disconnect** in the extension, then remove the local key for that profile. Replace `Default` with the selected directory name. If you set `userDataDir`, add `--user-data-dir` followed by the same path. The command alone clears only the system's copy.

```sh
python -m playwright.local_bridge forget --profile Default
```

Run the script again to pair. To roll back, remove the unpacked extension, restore your previous dependency pin and switch back to your original endpoint. The following command restores upstream Playwright 1.66.0.

```sh
python -m pip install --force-reinstall --index-url https://pypi.org/simple "playwright==1.66.0"
```

## Source and license

This is an independently maintained fork of [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) and the [Playwright extension](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension). Microsoft publishes the upstream projects. This repository distributes the modified wheels and extension through GitHub Releases. See [build and test instructions](CONTRIBUTING.md), [patches](patches/), [release notes](CHANGELOG.md), [Apache-2.0 license](LICENSE) and [attribution](NOTICE).
