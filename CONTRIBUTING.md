# Build and test

The base is [Playwright Python 1.66.0](https://github.com/microsoft/playwright-python/tree/v1.66.0) and [Playwright extension 0.7.0](https://github.com/microsoft/playwright/tree/v1.66.0/packages/extension). Work in a dedicated virtual environment. The commands below start from the repository root. For end-user installation see [README](README.md).

## Build

The example below builds **1.66.0.2**, the first [Chrome Web Store release](https://chromewebstore.google.com/detail/playwright-local-bridge/lhpekfnkpphfcggdddbmnchhhfongchc). To reproduce it, use a clean checkout of [v1.66.0.2](https://github.com/gyj126/playwright-local-bridge/tree/v1.66.0.2) and an empty build directory. Keep installed packages and any folder Chrome currently uses separate from this checkout. For the original unpacked build, see the [1.66.0.1 instructions](https://github.com/gyj126/playwright-local-bridge/blob/v1.66.0.1/CONTRIBUTING.md).

Use Python 3.12 or later for development and Node 24 for the extension. Build the full set on macOS with Xcode Command Line Tools (lipo). Building only the Windows wheels requires Python’s standard library. The builder downloads the upstream wheels pinned by URL and SHA-256 in [the lock file](scripts/upstream.lock.json) and verifies them before applying a single exact-context patch. The generated packages include the client module under `playwright.local_bridge`, updated metadata, attribution and a new RECORD. The upstream driver protocol stays unchanged. The macOS wheel combines the two official Node executables with lipo and preserves each architecture slice.

```sh
export BRIDGE_VERSION=1.66.0.2
python scripts/configure_store.py --check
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

The check must print the existing Chrome Web Store ID `lhpekfnkpphfcggdddbmnchhhfongchc`. It verifies the dashboard ID against the manifest public key and the Python client. Preserve all three values. The old unpacked ID `bdoodafiliebmbglndmpcbikejndihkh` belongs to the previous distribution. Never upload to a new store item or copy credentials across IDs.

The packager verifies all wheel records, checks the embedded Python module against source and validates both extension archives. For just the extension, run the npm steps and then `python scripts/package_release.py --extension-only` from the repository root. To build one wheel, run `python scripts/build_wheels.py --platform win_amd64`, choosing `win_arm64` or `macosx_11_0_universal2` as appropriate.

| Output under `dist/` | Destination |
| --- | --- |
| Three wheels | PyPI |
| `playwright-local-bridge-extension.zip` with the public key and `SHA256SUMS.txt` | GitHub Release, for unpacked installation |
| `playwright-local-bridge-store.zip` with the same version and runtime files, omitting the manifest key | Actions artifact `chrome-web-store`, for manual upload to the existing item |

The development directory is `extension/dist`. Set `BRIDGE_EXTENSION_DIST` and `BRIDGE_OUT` to **absolute paths** before building if you need isolated extension and package outputs. Adjust paths in subsequent verification and installation commands accordingly. Only packaged manifests receive the release version.

## Tests

Install the wheel for the current platform in a clean virtual environment without the official `playwright` distribution. The following example uses the Mac build.

```sh
python -m pip install "dist/playwright_local_bridge-${BRIDGE_VERSION}-py3-none-macosx_11_0_universal2.whl" pytest
python -m pip check
python -m playwright.local_bridge doctor
python -m pytest -q tests
node --test tests/profile-tabs.test.mjs
```

The default Python suite tests the installed distribution, driver startup, URL dispatch, profile isolation, credential backend selection, loopback checks, cleanup, identity binding and the contents of both extension archives. The tab test uses a simulated Chrome event source. Neither requires normal browsing data or a credential store write.

For headed browser tests on a Mac with a graphical desktop, build the extension first. The tests launch Chrome for Testing with temporary user data directories and in-memory keys. Do not point these tests at your daily profile.

```sh
python -m playwright install --no-shell chromium
PLAYWRIGHT_BRIDGE_E2E=1 python -m pytest -q tests/test_chrome.py
```

The browser suite covers the Python pairing flow and the upstream tab picker with temporary local relay clients. See the [review guide](store/reviewer-instructions.md) for a manual test with the submitted item. Verify that the [privacy policy](PRIVACY.md), [permission statements](store/permissions.md) and store listing accurately reflect the build.

## Publish a release

The first three version fields match the pinned upstream client. Use a positive fourth field for the revision, restarting at 1 when upstream changes. Each field must fit Chrome's range (0–65535). A release tag sets `BRIDGE_VERSION` for both builds. Untagged CI uses the default in [build_wheels.py](scripts/build_wheels.py).

### First public store release

On 2026-12-26 the Chrome Web Store published 1.66.0.2 automatically after approval. The matching [v1.66.0.2 release](https://github.com/gyj126/playwright-local-bridge/releases/tag/v1.66.0.2) uses [commit 17f4cca](https://github.com/gyj126/playwright-local-bridge/commit/17f4cca846ceac74768382b2b76d3aee30971e8c). The [store record](store/README.md) includes the submitted ZIP digest. Keep this tag unchanged.

### Later updates

1. Choose a new version greater than the last published version. Check existing tags, PyPI and the store dashboard for conflicts. Update the changelog, both installation guides and the [review instructions](store/reviewer-instructions.md). For protocol changes, plan compatibility during the separate store review period.
2. Merge the changes into `main` and wait for [verification](.github/workflows/ci.yml). Confirm the store ID and public privacy links. Tag the exact verified commit once. For example, if 1.66.0.3 is still available and you are keeping upstream 1.66.0, run the following from that commit.

   ```sh
   git tag v1.66.0.3
   git push origin v1.66.0.3
   ```

3. Wait for the [release workflow](.github/workflows/release.yml). It checks the tag, main ancestry and store binding, tests wheels on four architectures, publishes via PyPI Trusted Publishing and creates the two-file GitHub Release. It verifies public digests and installs from PyPI using pip and uv.
4. Download the `chrome-web-store` artifact from that release run within 60 days. Extract the outer archive and record the commit SHA and SHA-256 of `playwright-local-bridge-store.zip`. Follow the [manual submission checklist](store/README.md) to upload that inner ZIP to the existing store item. Actions does not submit it to Google.
5. After approval, verify the version in the store, installation, pairing and upgrades in clean test profiles. Update the guides and changelog with the release status.

The existing PyPI trusted publisher uses repository `gyj126/playwright-local-bridge`, workflow `release.yml` and environment `pypi`. Keep that environment restricted to tags matching `v*.*.*.*` and publishing permissions separate from build and test jobs.

For a transient runner, network or publisher failure, use **Re-run failed jobs** within 14 days to reuse the verified artifacts. On retry the upload jobs compare existing digests and supply only missing files. If published bytes differ, stop and use a new revision. Never force-push a published tag or replace a release file.

## Updating upstream

1. Review changes to the Python client, driver and matching extension. Update the pinned filenames, hashes, upstream version, version metadata and release suffix. Use fresh upstream artifacts.
2. Refresh [the Python patch](patches/playwright-python.patch) against the exact new client source. Update the local extension source and regenerate the binary-capable extension diff against upstream `packages/extension`, excluding generated output and dependencies. Preserve this project's public extension key for pairing continuity.
3. Run the tests on the target platforms. Review the permission and pairing changes, update the notices, changelog, examples, installation links and workflow release checks. Verify SHA-256 values for the uploaded assets.

Keep build artifacts, virtual environments, personal profiles and credentials out of commits. Include regression tests for behavior changes. Use [private reporting](SECURITY.md) for sensitive issues.
