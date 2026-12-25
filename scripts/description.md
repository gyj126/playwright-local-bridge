# Playwright Local Bridge

Control the ordinary tabs of your own Chrome profile from Playwright Python.
This independent Apache-2.0 fork of [Microsoft Playwright Python @UPSTREAM@](https://github.com/microsoft/playwright-python/tree/v@UPSTREAM@)
supports Intel and Apple silicon Macs, Windows x64 and Windows ARM64 with Python 3.10+.

[English guide](https://github.com/gyj126/playwright-local-bridge/blob/main/README.md) ·
[中文指南](https://github.com/gyj126/playwright-local-bridge/blob/main/README.zh-CN.md) ·
[Changelog](https://github.com/gyj126/playwright-local-bridge/blob/main/CHANGELOG.md)

## Install

Use a dedicated virtual environment. **Do not install this distribution alongside
`playwright`.** They both provide the `playwright` import and command. If both are
present, create a clean environment and install only the distribution you need.

```sh
uv add playwright-local-bridge
```

With pip, run `python -m pip install playwright-local-bridge`.
[Download the Chrome extension](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip)
and extract it to a permanent folder. Open `chrome://extensions/` in the selected profile,
enable Developer mode and choose **Load unpacked**. Select the folder containing `manifest.json`.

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
