# Build and test

The base is [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) and [Playwright extension 0.7.0](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension). Work in a dedicated virtual environment. The commands below start from the repository root. For end-user installation see [README](README.md).

## Build

Use Python 3.12 or later for development and Node 24 for the extension. Build the full set on macOS with Xcode Command Line Tools (lipo). Building only the Windows wheels requires Python’s standard library. The builder downloads the upstream wheels pinned by URL and SHA-256 in [the lock file](scripts/upstream.lock.json) and verifies them before applying a single exact-context patch. The generated packages include the client module under `playwright.local_bridge`, updated metadata, attribution and a new RECORD. The upstream driver protocol stays unchanged. The macOS wheel combines the two official Node executables with lipo and preserves each architecture slice.

```sh
export BRIDGE_VERSION=1.66.0.1
python scripts/build_wheels.py
cd extension
npm ci --ignore-scripts
npm run check
npm run build
cd ..
python scripts/package_release.py
python -m pip install twine
python -m twine check --strict dist/*.whl
```

Artifacts are in `dist/`. Use a fresh checkout for a clean release. The package script checks all wheel records, compares the embedded Python module against source and verifies that the extension public key produces the expected ID. The unpacked extension lives at `extension/dist`. For a single platform use `python scripts/build_wheels.py --platform win_amd64`, `win_arm64` or `macosx_11_0_universal2`.

## Tests

Install the wheel for the current platform in a clean virtual environment without the official `playwright` distribution. The following example uses the Mac build.

```sh
python -m pip install "dist/playwright_local_bridge-${BRIDGE_VERSION}-py3-none-macosx_11_0_universal2.whl" pytest
python -m pip check
python -m playwright.local_bridge doctor
python -m pytest -q tests
node --test tests/profile-tabs.test.mjs
```

The default Python suite tests the installed distribution, driver startup, URL dispatch, profile isolation, credential backend selection, loopback checks and cleanup. The tab test uses a simulated Chrome event source. Neither requires normal browsing data or a credential store write.

For headed browser tests on a Mac with a graphical desktop, build the extension first. The tests launch Chrome for Testing with temporary user data directories and in-memory keys. Do not point these tests at your daily profile.

```sh
python -m playwright install --no-shell chromium
PLAYWRIGHT_BRIDGE_E2E=1 python -m pytest -q tests/test_chrome.py
```

## Publish a release

The first three fields of a version match the pinned upstream client. Use a positive fourth field for the revision, starting at 1 when upstream changes. Each field must fit Chrome's version range (0–65535). The release tag supplies `BRIDGE_VERSION` to both builds. Untagged CI uses revision 1 to test the current base. Only the packaged extension manifest is stamped with the release version.

Changes on main and pull requests run [verification](.github/workflows/ci.yml). To publish, update the changelog, merge into main and push one new tag at a time. For example, after 1.66.0.1 use the following commands from the reviewed commit.

```sh
git tag v1.66.0.2
git push origin v1.66.0.2
```

The [release workflow](.github/workflows/release.yml) checks the tag and ancestry, builds the artifacts once, tests the same wheels on four architectures and publishes the wheels to PyPI. GitHub Releases hosts only the unpacked extension ZIP and its checksum. The last job compares all public files to the tested builds, then exercises pip and uv in fresh environments.

The first release needs a [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) in the project owner's PyPI account. Choose `playwright-local-bridge`, owner `gyj126`, repository `playwright-local-bridge`, workflow `release.yml` and environment `pypi`. Limit this GitHub environment to tags matching `v*.*.*.*`. The upload job uses short-lived credentials. Keep publishing permissions out of the build and test jobs.

For a transient runner, network or publisher failure, use **Re-run failed jobs** within 14 days to reuse the verified artifacts. On retry the upload jobs compare existing digests and supply only missing files. If published bytes differ, stop and use a new revision. Never force-push a published tag or replace a release file.

## Updating upstream

1. Review changes to the Python client, driver and matching extension. Update the pinned filenames, hashes, upstream version, version metadata and release suffix. Use fresh upstream artifacts.
2. Refresh [the Python patch](patches/playwright-python.patch) against the exact new client source. Update the local extension source and regenerate the binary-capable extension diff against upstream `packages/extension`, excluding generated output and dependencies. Preserve this project's public extension key for pairing continuity.
3. Run the tests on the target platforms. Review the permission and pairing changes, update the notices, changelog, examples, installation links and workflow release checks. Verify SHA-256 values for the uploaded assets.

Keep build artifacts, virtual environments, personal profiles and credentials out of commits. Include regression tests for behavior changes. Use [private reporting](SECURITY.md) for sensitive issues.
