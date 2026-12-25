# Changelog

## 1.66.0.1

First PyPI release of Playwright Local Bridge, based on Microsoft Playwright Python 1.66.0 and the Playwright extension 0.7.0. The first three version components track upstream Playwright. The fourth identifies a Local Bridge revision.

- Install with `uv add playwright-local-bridge` or `python -m pip install playwright-local-bridge`. The distribution keeps the `playwright` import and CLI. Use `python -m playwright.local_bridge doctor` to check for conflicting installations.
- Download the [unpacked Chrome extension](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/playwright-local-bridge-extension.zip) and [its checksum](https://github.com/gyj126/playwright-local-bridge/releases/latest/download/SHA256SUMS.txt) from GitHub Releases. Python wheels are distributed through PyPI for macOS Intel and Apple Silicon, Windows x64 and Windows ARM64.
- Connect with `extension://chrome?bridge=local` in either Python API. Pair once per profile and manage access from the extension. The bridge handles eligible existing and newly opened tabs. Automatic tab grouping is off by default.
- Release tags trigger builds, cross-platform tests and publishing through GitHub Actions.

If you previously installed the official distribution or used a direct wheel URL, follow the [migration instructions](README.md#switching-packages) before installing. Both distributions provide the same Python module and must be kept in separate environments.
