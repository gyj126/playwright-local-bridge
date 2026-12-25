# Build and test

The base is [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) and [Playwright extension 0.7.0](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension). Work in a dedicated virtual environment. The commands below start from the repository root. For end-user installation see [README](README.md).

## Build

Use Python 3.12 or later for development and Node 24 for the extension. Build the full set on macOS with Xcode Command Line Tools (lipo). Building only the Windows wheels requires Python’s standard library. The builder downloads the upstream wheels pinned by URL and SHA-256 in [the lock file](scripts/upstream.lock.json) and verifies them before applying a single exact-context patch. The generated packages include the client module under `playwright.local_bridge`, updated metadata, attribution and a new RECORD. The upstream driver protocol stays unchanged. The macOS wheel combines the two official Node executables with lipo and preserves each architecture slice.

```sh
python scripts/build_wheels.py
cd extension
npm ci --ignore-scripts
npm run check
npm run build
cd ..
python scripts/package_release.py
```

Artifacts are in `dist/`. Use a fresh checkout for a clean release. The package script checks all wheel records, compares the embedded Python module against source and verifies that the extension public key produces the expected ID. The unpacked extension lives at `extension/dist`. For a single platform use `python scripts/build_wheels.py --platform win_amd64`, `win_arm64` or `macosx_11_0_universal2`.

## Tests

Install the wheel for the current platform in a clean virtual environment. The following example uses the Mac build.

```sh
python -m pip install "dist/playwright-1.66.0+localbridge.1-py3-none-macosx_11_0_universal2.whl" pytest
python -m pip check
python -m pytest -q tests
node --test tests/profile-tabs.test.mjs
```

The default Python suite tests the installed distribution, driver startup, URL dispatch, profile isolation, credential backend selection, loopback checks and cleanup. The tab test uses a simulated Chrome event source. Neither requires normal browsing data or a credential store write.

For headed browser tests on a Mac with a graphical desktop, build the extension first. The tests launch Chrome for Testing with temporary user data directories and in-memory keys. Do not point these tests at your daily profile.

```sh
python -m playwright install --no-shell chromium
PLAYWRIGHT_BRIDGE_E2E=1 python -m pytest -q tests/test_chrome.py
```

## Updating upstream

1. Review changes to the Python client, driver and matching extension. Update the pinned filenames, hashes, upstream version, version metadata and release suffix. Use fresh upstream artifacts.
2. Refresh [the Python patch](patches/playwright-python.patch) against the exact new client source. Update the local extension source and regenerate the binary-capable extension diff against upstream `packages/extension`, excluding generated output and dependencies. Preserve this project's public extension key for pairing continuity.
3. Run the tests on the target platforms. Review the permission and pairing changes, update the notices, changelog, examples, installation links and workflow release checks. Verify SHA-256 values for the uploaded assets.

Keep build artifacts, virtual environments, personal profiles and credentials out of commits. Include regression tests for behavior changes. Use [private reporting](SECURITY.md) for sensitive issues.
