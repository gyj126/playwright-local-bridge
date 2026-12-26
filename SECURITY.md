# Security and privacy

This independent fork gives a paired local client broad access to a real Chrome profile. Use a separate Chrome profile for automation when possible. Use only trusted builds, verify the ID against the [installation guide](README.md#installation) and read the [privacy policy](PRIVACY.md) or [简体中文隐私政策](PRIVACY.zh-CN.md) before pairing.

## Verify the installation

Install [`playwright-local-bridge` from PyPI](https://pypi.org/project/playwright-local-bridge/) in a dedicated environment. It shares the `playwright` import and executable with the official Python distribution. Installing both can silently overwrite files. If that happens, rebuild a clean environment with a single distribution. Use `python -m playwright.local_bridge doctor` to check Local Bridge.

Use `python -m playwright --version` to identify your Python build. For an unpacked installation, get the ZIP and SHA-256 checksum from the [same release](https://github.com/gyj126/playwright-local-bridge/releases). Stop if the hash or the ID in `chrome://extensions/` differs from the expected value.

| Package | Expected extension ID |
| --- | --- |
| 1.66.0.2 · [Chrome Web Store](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc) or [matching unpacked build](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.2) | `lhpekfnkpphfcggdddbmnchhhfongchc` |
| [1.66.0.1 · original unpacked build](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.1) | `bdoodafiliebmbglndmpcbikejndihkh` |

Install from the store or verify the unpacked ZIP against the matching release. A matching extension ID alone cannot authenticate files from an unknown source. The public key can be copied. Use a separate test profile for the [local connection test](store/reviewer-instructions.md) and verify the source before running any script.

## Grant and revoke access

The first connection displays an eight-digit hexadecimal code in the terminal and the extension. Approve only if you started that exact script and the two codes match. The connection grants control of eligible existing and future tabs in every ordinary window of this profile. That includes reading page contents and performing actions in signed-in sessions. Connecting clients can observe sensitive data. Chrome displays its debugging indicator.

- **Disconnect** in the extension or cancel Chrome debugging to end the current session. A paired client can still reconnect later.
- **Revoke and disconnect** in the extension invalidates the current key and ends the connection. Use this before uninstalling. Remove the computer's copy with `python -m playwright.local_bridge forget --profile Default`. Match the profile folder and any custom `--user-data-dir` you used.
- Treat the endpoint and any Chrome executable path as trusted application configuration. Do not accept endpoint strings or paths from a website, a remote caller or an untrusted file.

When changing IDs, use the previous package and extension to revoke and forget the old credential if retiring that installation. The new ID uses a separate OS credential entry and requires fresh pairing. Never copy credentials between profiles or installations.

## Compatibility connections

The original `extension://chrome` route still targets Microsoft’s extension. Clients that explicitly target this project’s ID may use the retained Playwright MCP relay interface on a loopback host. They can connect with an existing extension token or ask you to select tabs or a group. Selection defines the initial targets and cannot isolate the rest of the profile. Treat a token or a connection URL containing one as a secret. An authorized client can access signed-in data and may request grouping or closure of its tabs when it exits.

The manager can disconnect a client. When a Python pairing is present, **Revoke and disconnect** also rotates the underlying token. To clear extension data if no revoke button is shown, disconnect clients and remove the extension. Remove any token copies held by compatibility clients separately.

## Data handling

The Python library listens only on a random IPv4 loopback port for the session. It checks the extension origin and uses a separate authenticated endpoint for the Playwright driver. The extension transfers a derived pairing key over loopback on explicit approval. Later connections use fresh challenges. The Python client uses macOS Keychain or Windows Credential Manager. Browser pairing data stays with the extension in that profile.

A program that can access the saved credential can connect. Localhost transport does not protect against a compromised computer or a malicious program with sufficient access to that user account. The Python relay uses a local WebSocket without TLS. The project operates no analytics or cloud relay service. Tab lists may load site icons from their original hosts. Chrome session storage temporarily holds group recovery IDs and close-on-disconnect settings. Your scripts, Chrome itself and the sites you visit may make network requests. Keep logs, screenshots, traces and terminal output private.

## Reporting sensitive issues

Use [private vulnerability reporting](https://github.com/gyj126/playwright-local-bridge/security/advisories/new) when available. If that link is unavailable, open an issue requesting a private contact channel without describing the sensitive details. Never share credentials, codes, real profile directories, personal browsing data or unredacted diagnostics in public issues.
