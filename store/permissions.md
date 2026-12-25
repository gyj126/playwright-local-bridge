# Chrome Web Store privacy submission

These statements cover the store build with the Python pairing and Playwright relay compatibility interfaces. Recheck the final archive and live dashboard before certifying the submission. The quoted text is for reviewers.

## Single purpose

> Let developers test and automate Chrome pages from a local Playwright client. The Python package pairs with an entire profile after the user verifies a code. Compatible local relay clients targeting this extension ID can use a tab or group picker or an existing extension token. Users can inspect and disconnect clients from the extension icon and revoke a Python pairing there.

## Permission justifications

### `debugger`

> Playwright requires bidirectional Chrome DevTools Protocol commands and events for automated testing. The extension uses chrome.debugger to connect authorized tabs and forward commands, results and events to the local client. This enables page inspection, screenshots, page script evaluation, navigation and simulated input, including on signed-in sites. The extension retains Chrome's native warning and restrictions. Users can disconnect a session from the extension.

### `tabs`

> The extension reads tab URLs and titles across regular windows to identify eligible pages, follow navigation and newly opened tabs, display connected pages and support explicit tab selection by compatible clients. The picker and manager also use Chrome's favicon URLs to show site icons. The extension locates its own connection and management pages. Temporary access to a single active tab would not support profile-wide tests across existing and newly opened tabs.

### `tabGroups`

> Compatible Playwright relay clients allow users to select an existing group for a test. The extension lists available groups by title, color and membership. When a client requests grouping, it can create or adopt a group, track tabs moved into and out of it, and mark a disconnected group for later recovery. The standard Python connection keeps automatic grouping off.

### `storage`

> A Chrome extension service worker can restart during a test. The extension uses chrome.storage.session to record managed group IDs and per-group close-on-disconnect flags. A restarted worker uses that temporary record to mark abandoned test groups or close their tabs according to the client's settings, then removes the record. The feature does not sync this data across devices. The extension keeps its persistent pairing material separately in its own local web storage.

The package requests no host permissions, native messaging or optional permissions.

## Executable instructions and the local connection

Disclose the local program's ability to send executable page instructions in the remote-code explanation. If the dashboard asks whether code originating outside the package can execute, answer **Yes** and explain the debugger path. The absence of hosted JavaScript libraries does not exclude executable instructions.

> All extension UI, authentication and routing code is bundled. The extension accepts Chrome DevTools Protocol requests from an authorized program on this computer. A compatible version 2 client sends a limited set of tab or debugger operations which the extension translates to CDP. Version 3 uses CDP directly. A client can supply JavaScript for execution in a connected page through chrome.debugger, for example a Playwright page.evaluate call. The extension does not evaluate client code in its service worker or UI, fetch executable modules from a CDN or use a developer-operated control server. Python uses a loopback WebSocket on 127.0.0.1. Compatible MCP relay URLs must use the loopback host 127.0.0.1 or [::1]. Website icons displayed in the tab list may load from external hosts.

The [Manifest V3 policy](https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements) limits its debugger exception to the documented API use. Include the review guide so the reviewer can see each operation and the scope of the user's consent.

## User data and Limited Use

[Public policy in English](https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.md) · [简体中文](https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.zh-CN.md)

> The bridge processes tab metadata, groups, debugger activity, website content and credentials for local testing. Debugger data goes to the authorized local program. A script can inspect network traffic, take screenshots and act on signed-in sites. The project runs no analytics or cloud relay. Loading a site icon may send an image request to its host. Group recovery data lasts for the browser session. The extension stores local pairing material and the Python client keeps its credential in the OS vault. Users can disconnect, revoke a pairing and remove stored credentials. The maintainer does not sell data or use it for advertising, unrelated features or credit decisions.

Use the dashboard's current data categories. Local processing and disclosure to the authorized program both count. Never select “no user data” solely because the relay is local.

| Category to disclose | Relevant data |
| --- | --- |
| Web history | Tab URLs, titles, favicon URLs, navigation updates and group information. No history database is queried. |
| Website content | DOM, text, form values, screenshots, console data, site storage and network traffic accessible through debugging. |
| User activity | Page interactions, navigation and input events available in a test session. |
| Authentication information | Locally stored extension token, pairing material, authentication messages and potentially signed-in site data. |
| Personal information, communications, location, health and financial data | Page contents, screenshots, form fields or network responses can include any of these. Disclose the sensitive data types handled through these channels. External favicon requests can expose network information including an IP address. The product has no separate address book, geolocation, health or payment integration. |

## Publisher checks before submission

- Read the [data handling FAQ](https://developer.chrome.com/docs/webstore/program-policies/user-data-faq) and [Limited Use rules](https://developer.chrome.com/docs/webstore/program-policies/limited-use). Compare the actual permissions, first pairing disclosure, compatibility prompt, store listing, data categories and published policy before accepting certifications.
- Describe the transport accurately. Local `ws://127.0.0.1` traffic has no TLS. Authentication checks do not encrypt traffic. The browser's pairing material is in extension local storage and the companion credential is in the OS vault. Do not certify an encryption claim that the submitted build cannot support. Resolve any outstanding secure-handling question with Chrome Web Store developer support before submission.
- Use the [review instructions](reviewer-instructions.md) for reproducible tests. No account, personal data, token, pairing secret or live terminal output is needed in the submission.
