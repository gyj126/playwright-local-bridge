# Playwright Local Bridge review guide

This guide tests the [**1.66.0.2 store release**](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc) with its matching Python build. The submitted extension ID is `lhpekfnkpphfcggdddbmnchhhfongchc`. The earlier PyPI 1.66.0.1 package targets a different unpacked installation.

No account with the publisher, paid service, remote control server or sign-in to a test website is needed. The Python build downloads verified upstream wheels and installs package dependencies. The example serves one fixed test page on your own computer.

## 1. Prepare a clean test profile

Use desktop Chrome on macOS (Apple silicon or Intel) or Windows (x64 or ARM64). In a new Chrome test profile with no personal tabs, install the extension from the store. Check its ID and version in `chrome://extensions/`. In `chrome://version/`, note the final folder of **Profile Path**, for example `Profile 1`. Do not share this path.

The first connection authorizes **all eligible ordinary tabs across regular windows** in that profile. Only approve a code that matches your own terminal. Use a test computer with access to macOS Keychain or Windows Credential Manager.

## 2. Install the matching Python client

For a quick test, run `python -m pip install "playwright-local-bridge==1.66.0.2"` in a clean virtual environment and continue at [Both platforms](#both-platforms). Stop if the client reports a different ID.

To reproduce the submitted build from source instead, start in a new working directory with Git and Python 3.12. Check that `git rev-parse HEAD` prints the exact commit below.

```sh
git clone --no-checkout https://github.com/gyj126/playwright-local-bridge.git
cd playwright-local-bridge
git checkout --detach 17f4cca846ceac74768382b2b76d3aee30971e8c
git rev-parse HEAD
```

### macOS

Install Xcode Command Line Tools if `/usr/bin/lipo` is unavailable. Use a fresh shell in the repository root.

```sh
python3.12 -m venv .review
source .review/bin/activate
export BRIDGE_VERSION=1.66.0.2
python scripts/configure_store.py --check
python scripts/build_wheels.py --platform macosx_11_0_universal2
python -m pip install ./dist/playwright_local_bridge-1.66.0.2-py3-none-macosx_11_0_universal2.whl
```

### Windows PowerShell

The architecture below follows the selected Python interpreter. Use an x64 or ARM64 interpreter.

```powershell
py -3.12 -m venv .review
$env:Path = "$PWD\.review\Scripts;$env:Path"
$env:BRIDGE_VERSION = "1.66.0.2"
$platform = python -c "import sysconfig; print(sysconfig.get_platform().replace('-', '_'))"
python scripts/configure_store.py --check
python scripts/build_wheels.py --platform $platform
python -m pip install ".\dist\playwright_local_bridge-1.66.0.2-py3-none-$platform.whl"
```

### Both platforms

```sh
python -m pip check
python -m playwright.local_bridge doctor
python -c "from playwright.local_bridge.platforms import EXTENSION_ID; print(EXTENSION_ID)"
```

The package provides its own `playwright` import and command. No separate Playwright package, browser download, access token or background service is required.

## 3. Test a page locally

Save this example as `review.py` in the working directory. Use the test profile folder from step 1 when prompted. If Chrome uses a custom user data directory, enter the absolute parent directory of that folder at the second prompt. With Chrome's normal installation, leave the second prompt empty.

```python
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import quote, urlencode

from playwright.sync_api import sync_playwright


class TestPage(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"<title>Bridge test</title><h1>Local review page</h1>")


profile = input("Test profile folder (e.g. Profile 1): ").strip()
if not profile:
    raise SystemExit("Specify a dedicated test profile.")
root = input("Custom Chrome data directory, if any: ").strip()
query = {"bridge": "local"}
if root:
    query["userDataDir"] = root
endpoint = f"extension://chrome/{quote(profile, safe='')}?{urlencode(query)}"

with ThreadingHTTPServer(("127.0.0.1", 0), TestPage) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        input(f"Open {url} in the test profile, then press Enter. ")
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(endpoint, timeout=120_000)
            try:
                page = next(t for t in browser.contexts[0].pages if t.url == url)
                print(page.title())
                print(page.locator("h1").inner_text())
                input("Inspect the extension, then press Enter to finish. ")
            finally:
                if browser.is_connected():
                    browser.close()
    finally:
        server.shutdown()
```

Run `python review.py`. Each run serves a new URL. Use that run's URL and the same profile every time. The example prints only the test page's title and heading.

## 4. Expected behavior

1. **Cancel.** On the first run choose **Cancel**. The connection should fail, with no active session or pairing. This error is expected.
2. **Pair.** Run again and compare the eight hexadecimal characters in the extension and terminal before clicking **Pair and allow**. Chrome displays a debugging indicator. The terminal prints `Bridge test` and `Local review page`.
3. **Inspect.** Click the extension icon. The manager lists connected ordinary pages. Open the same local URL in a second tab and check that it appears too. The extension should leave existing tab groups unchanged. It skips Chrome internal pages, extension pages and the Chrome Web Store.
4. **Disconnect.** Choose **Disconnect**. The test tabs remain open and the manager shows no active session. Press Enter in the terminal.
5. **Reconnect.** Run again. This time the connection should succeed without a new pairing prompt. The debugger indicator remains visible during debugging.
6. **Revoke.** While connected choose **Revoke and disconnect**. After ending that run, try again. The saved OS credential should fail to reconnect. This is expected. Remove it with the command below before attempting new pairing.

## 5. Check the compatibility interface

The Python exercise above uses a profile-wide version 3 session and does not request grouping. The same extension also retains the upstream Playwright MCP relay interface for local clients specifically targeting this store ID. The official client's `extension://chrome` path continues to point to Microsoft's extension.

- A compatible client can request a local relay on `127.0.0.1` or `[::1]`. The extension supports the version 2 adapter and version 3 CDP. Run this check only after ending the profile-wide connection.
- In the test profile, with a compatible client that requests grouping and supplies no token, check the chooser. Select one of the ordinary test tabs and press **Allow**. The list can display site icons from their original hosts. Open the extension manager to see the session. Moving another tab into the managed group adds it to that session. Choosing tabs does not establish a security boundary around other signed-in data.
- Disconnect from the extension. Managed groups can remain grey after disconnection. A temporary group ID and the client's close-on-disconnect preference allow the service worker to clean up after an interruption. Some clients explicitly request tab closure on client exit.
- A matching extension token allows a compatibility client to connect without the chooser. This is a separate path from Python pairing. The review example uses no token. No token is included in the submission.

The corresponding source is in [the connection page](../extension/src/ui/connect.tsx), [session broker](../extension/src/connectionBroker.ts), [group manager](../extension/src/tabGroupManager.ts) and [protocol adapter](../extension/src/protocolV2.ts).

### Optional source test for the picker

To exercise the compatibility picker without configuring a separate MCP client, use the same pinned source checkout and the active review environment. This supplemental test builds the unpacked extension and uses a disposable Chrome for Testing profile and a temporary loopback endpoint. It needs Node 24, npm, a graphical desktop and a browser download. Run the following from the repository root.

```sh
cd extension
npm ci --ignore-scripts
npm run build
cd ..
python -m pip install pytest
python -m playwright install --no-shell chromium
```

On macOS run the following command.

```sh
PLAYWRIGHT_BRIDGE_E2E=1 python -m pytest -q tests/test_chrome.py::test_legacy_picker
```

On Windows use PowerShell.

```powershell
$env:PLAYWRIGHT_BRIDGE_E2E = "1"
python -m pytest -q tests/test_chrome.py::test_legacy_picker
```

## 6. Clean up

Use the test folder name in place of `Profile 1`. For a custom user data directory append `--user-data-dir` followed by the same quoted directory. Use the same Python environment.

```sh
python -m playwright.local_bridge forget --profile "Profile 1"
```

If you pair again, revoke and clear the new credential when finished. Remove the test extension and close the test tabs. Check [permissions and data flow](permissions.md) and the [privacy policy](../PRIVACY.md) for details.
