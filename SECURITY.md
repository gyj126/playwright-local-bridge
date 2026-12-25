# Security and privacy

This independent fork gives a paired local client broad access to a real Chrome profile. Use a separate Chrome profile for automation when possible. Install only builds you trust, use the unpacked extension from this project and check its ID against the README.

## Verify the installation

Install [`playwright-local-bridge` from PyPI](https://pypi.org/project/playwright-local-bridge/) in a dedicated environment. It shares the `playwright` import and executable with the official Python distribution. Installing both can silently overwrite files. If that happens, rebuild a clean environment with a single distribution. Use `python -m playwright.local_bridge doctor` to check Local Bridge.

Get the [extension ZIP](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip) and [its SHA-256 checksum](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/SHA256SUMS.txt) from the same GitHub release. If the hash differs, stop and check the release before loading the files in Chrome.

## Grant and revoke access

The first connection displays an eight-digit hexadecimal code in the terminal and the extension. Approve only if you started that exact script and the two codes match. The connection grants control of eligible existing and future tabs in every ordinary window of this profile. That includes reading page contents and performing actions in signed-in sessions. Connecting clients can observe sensitive data. Chrome displays its debugging indicator.

- **Disconnect** in the extension or cancel Chrome debugging to end the current session. A paired client can still reconnect later.
- **Revoke and disconnect** in the extension invalidates the current key and ends the connection. Use this before uninstalling. Remove the computer's copy with `python -m playwright.local_bridge forget --profile Default`. Match the profile folder and any custom `--user-data-dir` you used.
- Treat the endpoint and any Chrome executable path as trusted application configuration. Do not accept endpoint strings or paths from a website, a remote caller or an untrusted file.

## Data handling

The Python library listens only on a random IPv4 loopback port for the session. It checks the extension origin and uses a separate authenticated endpoint for the Playwright driver. The pairing key is transferred over loopback on explicit approval. Later connections use fresh challenges. The original extension token stays in the extension. The Python client uses macOS Keychain or Windows Credential Manager. Browser pairing data stays with the extension in that profile.

A program that can access the saved credential can connect. Localhost transport does not protect against a compromised computer or a malicious program with sufficient access to that user account. This project operates locally and does not add an analytics or cloud relay service. Your scripts, Chrome itself and the sites you visit may make network requests. Keep logs, screenshots, traces and terminal output private.

## Reporting sensitive issues

Use [private vulnerability reporting](https://github.com/gyj126/playwright-local-bridge/security/advisories/new) when available. If that link is unavailable, open an issue requesting a private contact channel without describing the sensitive details. Never share credentials, codes, real profile directories, personal browsing data or unredacted diagnostics in public issues.
