# Changelog

## 1.66.0.2 · 2026-12-26

First [Chrome Web Store release](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc). Use the [1.66.0.2 Python package](https://pypi.org/project/playwright-local-bridge/1.66.0.2/) with either the store extension or the [unpacked ZIP for v1.66.0.2](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.2). Both use ID `lhpekfnkpphfcggdddbmnchhhfongchc`. Chrome updates the store installation automatically. The 1.66.0.1 Python package and its original unpacked extension (`bdoodafiliebmbglndmpcbikejndihkh`) still work together with their existing pairing.

- Bind the Python launcher, relay origin and unpacked build to the new ID. Keep old credentials separate. Users switching from the previous ID pair again once per profile. Both Python APIs keep the same connection string, `extension://chrome?bridge=local`.
- Preserve local pairing, the compatibility relay, token checks, manual tab selection and optional grouping. The standard Python connection still leaves automatic grouping off. The permissions remain `debugger`, `tabs`, `tabGroups` and `storage`.
- Add English and Simplified Chinese [store materials](store/README.md), [privacy disclosures](PRIVACY.md) and an updated pairing notice.
- Validate the store identity in CI. Generate the unpacked GitHub ZIP and a separate store upload ZIP. The publisher handles store submission manually.

## 1.66.0.1

First PyPI release of Playwright Local Bridge, based on Microsoft Playwright Python 1.66.0 and the Playwright extension 0.7.0. The first three version components track upstream Playwright. The fourth identifies a Local Bridge revision.

- Install with `uv add playwright-local-bridge` or `python -m pip install playwright-local-bridge`. The distribution keeps the `playwright` import and CLI. Use `python -m playwright.local_bridge doctor` to check for conflicting installations.
- Download the [unpacked Chrome extension](https://github.com/gyj126/playwright-local-bridge/releases/download/v1.66.0.1/playwright-local-bridge-extension.zip) and [its checksum](https://github.com/gyj126/playwright-local-bridge/releases/download/v1.66.0.1/SHA256SUMS.txt) from GitHub Releases. Python wheels are distributed through PyPI for macOS Intel and Apple Silicon, Windows x64 and Windows ARM64.
- Connect with `extension://chrome?bridge=local` in either Python API. Pair once per profile and manage access from the extension. The bridge handles eligible existing and newly opened tabs. Automatic tab grouping is off by default.
- Release tags trigger builds, cross-platform tests and publishing through GitHub Actions.

If you previously installed the official distribution or used a direct wheel URL, follow the [migration instructions](README.md#switching-packages) before installing. Both distributions provide the same Python module and must be kept in separate environments.
