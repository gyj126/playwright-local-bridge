# Playwright Local Bridge privacy policy

[简体中文](PRIVACY.zh-CN.md) · [Project](https://github.com/gyj126/playwright-local-bridge) · [Contact](https://github.com/gyj126/playwright-local-bridge/issues)

Updated 25 December 2026 · Maintained independently by [gyj126](https://github.com/gyj126)

This policy covers the Chrome extension and the local connection feature of the companion Python package. Their single purpose is to let you test and automate pages in a Chrome profile from a local Playwright client.

**Pairing with the Python client grants control of all eligible tabs in every regular window of that profile, including signed-in pages and tabs opened during a connection.** Any local program with the saved credential can reconnect without another prompt. Use a dedicated profile, run only scripts you trust and approve pairing only when the eight characters in Chrome match those in the terminal of a script you started.

The extension also retains the local Playwright MCP relay interface for clients that explicitly target this extension ID. In this mode you can choose tabs or one group and click **Allow**. A client with a valid extension token can connect without that prompt. **Choosing tabs sets the initial targets. It does not isolate the rest of your browser.** Debugging may expose other signed-in data. Only approve local programs you trust.

## Data we handle

| Data | How the bridge uses it |
| --- | --- |
| Tab and window IDs, URLs, titles, favicon URLs and tab events | Chrome provides tab information so the extension can identify its own connection page, determine which tabs are eligible, follow tabs opened or navigated during a session and show pages in the picker and connection manager. |
| Tab groups | The extension reads group IDs, titles, colors and membership to let you choose a group. For clients that request grouping, it can create, change or resume test groups, react to tabs moved in or out, and mark disconnected groups. The Python bridge leaves grouping off by default. |
| Website content, browsing activity and debugging data | Through Chrome's debugger, the extension passes commands, events and results between Chrome and your authorized local program. Depending on the pages and commands, this can include page text, form values, screenshots, input and navigation events, console output, site storage and network requests and responses. Scripts can run code in pages, interact with signed-in sites and open or close tabs. |
| Pairing and connection data | An extension token, pairing salt, derived credential, local client name and options, connection addresses and authentication challenges let the bridge approve the first connection and verify later ones. The Python package uses your selected profile and data directory to identify the correct stored credential. |

Page and debugging data can contain names, personal messages, location, authentication or session information, health records or financial information. The bridge does not filter these out. Chrome's debugger limits apply. The extension is disabled in incognito windows. Automatic attachment by the Python client excludes Chrome internal pages, extension pages, local files and the Chrome Web Store.

## Where data goes

In Python pairing mode the extension connects to a session-specific port on `127.0.0.1` on your computer. On first approval it shares a derived credential with the local Python client. Later connections verify possession of the credential. The local WebSocket uses `ws://` and does not provide TLS encryption. Keep your device and local account secure.

For compatible local relay clients the extension checks for a loopback host (`127.0.0.1` or `[::1]`). A compatible client may include a token in its connection URL. The extension removes the token parameter from its page address, but other copies such as command lines or logs may still contain it. Keep these private. The local relay or client may independently send data elsewhere.

When you view a tab list, the picker and connection manager can load website icons from the addresses supplied by Chrome. This can send a normal image request, including your IP address and request headers, to a website or third-party icon host.

The project operates no cloud relay, analytics service or server that receives your browsing or pairing data. The maintainer cannot view your sessions through the bridge. We do not sell user data, use it for advertising, build user profiles or use it to determine creditworthiness. Our use of information obtained through Chrome APIs follows the [Chrome Web Store User Data Policy, including Limited Use](https://developer.chrome.com/docs/webstore/program-policies/limited-use).

Your scripts can save or send data elsewhere. Chrome and the websites you visit can also make network requests. Opening a documentation, policy or support link connects to GitHub under [GitHub's privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). Review any script and the services it calls before granting access.

## Retention and deletion

- **Session data.** The extension and relay use in-memory session state. They do not maintain their own archive of visited pages, screenshots or debugging traffic. Disconnecting releases the session. Chrome history, your terminal output, files, logs and traces your scripts create are separate. Delete these at their source.
- **Group recovery.** Chrome session storage temporarily holds client group IDs and a flag indicating whether the client requested tab closure on disconnect. This lets a restarted extension worker mark leftover groups or close their tabs according to that setting. The extension updates or removes those records as it processes them. Chrome clears session storage on browser restart. The Python bridge always leaves existing tabs open on disconnect.
- **Pairing.** The extension keeps pairing material in its own local storage in that Chrome profile. The Python package keeps the derived credential in macOS Keychain or Windows Credential Manager. These persist across restarts until revoked, replaced or removed. An old OS copy can remain after revocation or extension removal.
- **Disconnect.** Click the extension icon and choose **Disconnect** to end this session and keep pairing. Disconnecting does not undo website actions.
- **Revoke.** For a paired profile, choose **Revoke and disconnect** to invalidate the current pairing, replace the extension token and end active sessions. If you only use the compatibility interface and this button is absent, disconnect all clients and remove the extension to clear its local data in Chrome. Remove saved token copies from other clients separately.
- **Remove the computer's copy.** In the matching Python environment run the command below. Replace `Default` with the Chrome profile folder name. If you supplied `userDataDir`, append `--user-data-dir` and that same directory. Removing only the OS copy leaves other copies valid until you revoke in Chrome.

```sh
python -m playwright.local_bridge forget --profile Default
```

## Contact and updates

For privacy questions, contact the maintainer through [project issues](https://github.com/gyj126/playwright-local-bridge/issues). Issues are public. Request a private contact channel without posting personal information, codes, credentials, page titles, URLs or screenshots. Follow [security reporting instructions](SECURITY.md) for vulnerabilities. Policy updates will appear on this page with the revision date.
