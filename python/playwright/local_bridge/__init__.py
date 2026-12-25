"""Opt-in local Chrome extension support shared by both Python APIs."""
from __future__ import annotations

import asyncio
import math
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl, unquote, urlsplit

from playwright._impl.errors import Error, TimeoutError as PlaywrightTimeoutError

from . import platforms
from .installation import check_conflict
from .relay import ORIGIN, Relay

if TYPE_CHECKING:
    from playwright._impl.browser import Browser
    from playwright._impl.browser_type import BrowserType


@dataclass(frozen=True)
class Target:
    profile: str
    user_data_dir: str | None
    executable_path: str | None


def parse_endpoint(url: str) -> Target | None:
    """Return None for upstream endpoints. Never reinterpret an HTTP or WebSocket URL."""
    if not url.startswith("extension://"):
        return None
    try:
        parsed = urlsplit(url)
        pairs = parse_qsl(parsed.query, keep_blank_values=True, errors="strict")
    except ValueError as exc:
        raise Error("Invalid extension URL.") from exc
    if ("bridge", "local") not in pairs:
        return None
    if parsed.netloc != "chrome" or parsed.fragment or any(c in url for c in "\r\n\t\x00"):
        raise Error("Use extension://chrome[/Profile]?bridge=local without a fragment.")
    fields = dict(pairs)
    if len(pairs) != len(fields) or set(fields) - {"bridge", "userDataDir", "executablePath"}:
        raise Error("Use only bridge, userDataDir and executablePath, once each.")
    if re.search(r"%(?![a-fA-F0-9]{2})", url) or any(not v or "\x00" in v for v in fields.values()):
        raise Error("Invalid encoding or empty parameter in local bridge URL.")
    try:
        profile = unquote(parsed.path.removeprefix("/"), errors="strict") or "Default"
        return Target(platforms.validate_profile(profile), fields.get("userDataDir"), fields.get("executablePath"))
    except ValueError as exc:
        raise Error("Invalid Chrome profile directory. Use Default or Profile 1.") from exc


async def connect(browser_type: BrowserType, target: Target, *, timeout: float, **kwargs: Any) -> Browser:
    """Keep relay traffic independent of a synchronous caller's event loop."""
    if browser_type.name != "chromium":
        raise Error("Local Bridge requires p.chromium.connect_over_cdp().")
    if kwargs.get("headers") or kwargs.get("is_local") is False:
        raise Error("The local bridge manages its own headers and requires a local connection.")
    if not math.isfinite(timeout) or timeout < 0:
        raise Error("timeout must be nonnegative, in milliseconds.")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout / 1000
    relay: Relay | None = None

    async def attach() -> Browser:
        nonlocal relay
        await asyncio.to_thread(check_conflict)
        account = await asyncio.to_thread(platforms.account, target.profile, target.user_data_dir)
        key = await asyncio.to_thread(platforms.load_key, account)
        relay = Relay(account, key)
        auth = await relay.start_async()
        # No long-lived credential or CDP endpoint is exposed in Chrome's command line.
        url = f"{ORIGIN}/connect.html?protocolVersion=3&background=true&tabGroup=false#bridge={auth}"
        await asyncio.to_thread(
            platforms.launch, url, target.profile, background=key is not None,
            executable_path=target.executable_path, user_data_dir=target.user_data_dir,
        )
        await asyncio.wrap_future(relay.connected)
        kwargs.update(headers={"Authorization": relay.bearer}, is_local=True)
        if kwargs.get("no_defaults") is None:
            kwargs["no_defaults"] = True
        remaining = max(1, (deadline - loop.time()) * 1000) if timeout else 0
        # A normal ws:// endpoint follows Playwright's unchanged protocol path.
        browser = await browser_type.connect_over_cdp(
            relay.base + relay.client, timeout=remaining, **kwargs,
        )
        browser.once("disconnected", relay.stop)
        return browser

    try:
        return await asyncio.wait_for(attach(), timeout / 1000 if timeout else None)
    except BaseException as exc:
        if relay is not None:
            relay.stop()
            await asyncio.to_thread(relay.close)
        if isinstance(exc, asyncio.TimeoutError):
            raise PlaywrightTimeoutError(
                f"Local Bridge timed out for {target.profile}. Check the installed extension "
                "and confirm the pairing code on first use."
            ) from None
        if isinstance(exc, (OSError, RuntimeError, ValueError)):
            raise Error(str(exc)) from None
        raise
