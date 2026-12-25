# English · en

## Name

Playwright Local Bridge

## Short description

Connect local Playwright Python scripts to existing Chrome tabs with one-time pairing and user-controlled access.

## Detailed description

```text
Run a Playwright test in a Chrome profile you already have open. Check a page after a manual sign-in, test a workflow across multiple windows or use your own script to inspect a local development site.

Playwright Local Bridge connects your local Python program to all eligible tabs in that profile. This includes signed-in pages, tabs in other regular windows and new tabs opened during the session. Programs with the saved credential can reconnect without asking again. Use a dedicated test profile and only run scripts you trust.

Getting started

1. Install this extension in the Chrome profile you want to automate. Open an ordinary test page.
2. In a new Python environment, run one of these commands.

   uv add playwright-local-bridge
   python -m pip install playwright-local-bridge

3. In your Playwright Python script, connect using the following line inside your sync_playwright() context.

   browser = p.chromium.connect_over_cdp("extension://chrome?bridge=local", timeout=120_000)

4. Start the script. Check that the eight-character code in Chrome matches the code in your terminal. Click “Pair and allow” only if you initiated the request and the codes match.

Control your connection

• Click the extension icon to see connected tabs, disconnect the current script or revoke its pairing.
• The Python connection keeps automatic grouping off by default and preserves existing groups.
• Chrome shows its own debugging indicator. A connection tab may appear briefly. Incognito and restricted pages are excluded.

Compatible clients

The extension also supports the local Playwright MCP relay interface for tools designed to target this extension ID. These tools can use a tab or group picker, a valid extension token for repeat access and optional tab grouping. Choosing tabs sets initial targets and does not isolate other browser data. Check the client’s group and tab closure settings. Microsoft clients bound to the official extension ID continue to use that extension.

What the script can access

The extension uses Chrome's debugger to pass commands and results to an authorized program over a local connection. Scripts can read URLs, titles, page content and debugging data, capture screenshots, run page code and act in signed-in sites. The picker and connection manager may load website icons from their hosts. The project operates no cloud relay or analytics service. Your own scripts can save or send data elsewhere.

Requirements

Desktop Chrome and Python 3.10 or newer on macOS (Intel or Apple silicon) or Windows (x64 or ARM64). Use the companion playwright-local-bridge package with store support. It provides the playwright import and CLI. Keep it in a separate environment from the official playwright distribution. Both sync and async APIs are supported.

This free, open-source extension is independently maintained by gyj126. It is not affiliated with or endorsed by Microsoft or Google.
```
