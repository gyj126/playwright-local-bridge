# Playwright Local Bridge

Control the ordinary tabs of your own Chrome profile from Playwright Python.
This independent Apache-2.0 fork of [Microsoft Playwright Python @UPSTREAM@](https://github.com/microsoft/playwright-python/tree/v@UPSTREAM@)
supports Intel and Apple silicon Macs, Windows x64 and Windows ARM64 with Python 3.10+.

[English guide](https://github.com/gyj126/playwright-local-bridge/blob/main/README.md) ·
[中文指南](https://github.com/gyj126/playwright-local-bridge/blob/main/README.zh-CN.md) ·
[Changelog](https://github.com/gyj126/playwright-local-bridge/blob/main/CHANGELOG.md) ·
[Privacy](https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.md)

## Install

Use a dedicated virtual environment. **Do not install this distribution alongside
`playwright`.** They both provide the `playwright` import and command. If both are
present, create a clean environment and install only the distribution you need.

```sh
uv add playwright-local-bridge
```

With pip, run `python -m pip install playwright-local-bridge`.

## Match the extension to the Python package

Use the [current installation guide](https://github.com/gyj126/playwright-local-bridge#installation)
to check which installation channels are available. The build prepared for public Chrome Web Store distribution
and the matching GitHub ZIP for 1.66.0.2 use ID `lhpekfnkpphfcggdddbmnchhhfongchc`.
This ID alone does not indicate availability in the store.

For manual installation, choose the ZIP and checksum from the
[GitHub release](https://github.com/gyj126/playwright-local-bridge/releases)
matching your installed Python version. Extract it to a permanent folder. Open
`chrome://extensions/` in the selected profile, enable Developer mode and choose
**Load unpacked**. Select the folder containing `manifest.json` and verify the ID.
Choose one installation method per profile.

Still using [1.66.0.1](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1)?
Keep its matching unpacked extension (`bdoodafiliebmbglndmpcbikejndihkh`) to retain your pairing.
Moving to the new ID requires the matching Python build and a new pairing in each profile.

## Connect

Open an ordinary webpage in Chrome. Both Python APIs accept `extension://chrome?bridge=local`.
The original `extension://chrome` continues to select Microsoft's extension.

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("extension://chrome?bridge=local", timeout=120_000)
    try:
        print(len(browser.contexts[0].pages))
    finally:
        browser.close()
```

**Only approve a pairing you initiated, after matching the code in Chrome and your terminal.**
Local programs with the saved credential can read and operate eligible existing and new tabs
in this profile, including signed-in pages. Chrome shows its debugging indicator.
Use the extension menu to disconnect or revoke access. See [Security and privacy](https://github.com/gyj126/playwright-local-bridge/blob/main/SECURITY.md).
