# Changelog

## 1.66.0.2 · Unreleased store candidate

We submitted Chrome Web Store item `lhpekfnkpphfcggdddbmnchhhfongchc` for review with automatic publication on approval. The current public release remains 1.66.0.1. Its Python package and unpacked extension with ID `bdoodafiliebmbglndmpcbikejndihkh` stay usable together.

- Bind the Python launcher, relay origin and unpacked build to the new ID. Keep old credentials separate. Users switching from the previous ID pair again once per profile. Both Python APIs keep the same connection string.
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
