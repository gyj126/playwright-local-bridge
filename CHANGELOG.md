# Changelog

## v0.1.0

First public release of Playwright Local Bridge. The custom Python distribution is `playwright==1.66.0+localbridge.1`. The Chrome extension is based on Microsoft's extension 0.7.0.

- Added the opt-in `extension://chrome?bridge=local` route to the shared Python sync and async connection code. Preserved the upstream driver protocol.
- Added profile-specific pairing, local credential storage and manual disconnect and revocation controls in English and Chinese.
- Included existing and newly opened eligible tabs. Preserved the original tab grouping implementation with grouping off by default.
- Added a macOS universal2 wheel with native Intel and Apple Silicon Node executables and separate Windows x64 and ARM64 wheels, a loadable Chrome ZIP and SHA-256 checksums.

Users of the earlier standalone helper can keep the same Chrome extension ID and pairing. Reload the extension from its existing folder if updating it. Install the new wheel in the intended environment, switch to the URI shown above and remove the helper import. The standalone helper is no longer required.
