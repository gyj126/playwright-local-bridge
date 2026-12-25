"""One local session. Chrome and Playwright both dial in, neither exposes a debug port."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import re
import secrets
import threading
from concurrent.futures import Future
from http import HTTPStatus

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

from . import platforms

ORIGIN = f"chrome-extension://{platforms.EXTENSION_ID}"


def _proof(key: str, text: str) -> str:
    return hmac.digest(bytes.fromhex(key), text.encode(), "sha256").hex()


# Websocket debug logs can contain pairing frames, CDP payloads and authorization headers.
_private_log = logging.Logger("playwright_bridge.transport", level=logging.CRITICAL + 1)


class Relay:
    """The sync Playwright client owns its event loop. Run the two sockets on our own."""
    def __init__(self, account: str, key: str | None):
        self.account = account
        self.key = key
        self.started: Future[str] = Future()
        self.connected: Future[None] = Future()
        self.auth = "/auth/" + secrets.token_hex(24)
        self.ext = "/extension/" + secrets.token_hex(32)
        self.client = "/playwright/" + secrets.token_hex(24)
        self.bearer = "Bearer " + secrets.token_hex(32)
        self._sockets: dict[str, ServerConnection] = {}
        self._verified = False
        self._stopping = threading.Event()
        self._thread = threading.Thread(target=self._run, name="Local Playwright relay", daemon=True)

    def start(self) -> str:
        self._thread.start()
        return self.started.result(timeout=5)

    async def start_async(self) -> str:
        self._thread.start()
        return await asyncio.wrap_future(self.started)

    def stop(self, *_args) -> None:
        self._stopping.set()
        try:
            self._loop.call_soon_threadsafe(self._end.set)
        except (AttributeError, RuntimeError):
            pass  # The thread has already finished, or failed to open the socket.

    def close(self) -> None:
        self.stop()
        if self._thread.ident is not None:
            self._thread.join(timeout=2)

    def _run(self):
        try:
            asyncio.run(self._serve())
        except Exception as error:
            for future in (self.started, self.connected):
                if not future.done():
                    future.set_exception(error)

    async def _serve(self):
        self._loop = asyncio.get_running_loop()
        self._end = asyncio.Event()
        # Chrome needs no external network access. Each endpoint accepts a single peer.
        async with serve(self._route, "127.0.0.1", 0, process_request=self._permit,
                         compression=None, max_size=256 * 1024 * 1024,
                         open_timeout=5, close_timeout=0.5, server_header=None, logger=_private_log) as server:
            self.addr = "127.0.0.1:" + str(server.sockets[0].getsockname()[1])
            self.base = "ws://" + self.addr
            if self._stopping.is_set() or self.started.done():
                return
            self.started.set_result(self.base + self.auth)
            await self._end.wait()

    def _permit(self, ws, request):
        headers = request.headers
        path = request.path
        allowed = False
        if headers.get_all("Host") == [self.addr] and path not in self._sockets:
            if path in (self.auth, self.ext):
                allowed = headers.get_all("Origin") == [ORIGIN] and (path == self.auth or self._verified)
            elif path == self.client and self.ext in self._sockets:
                allowed = not headers.get_all("Origin") and headers.get_all("Authorization") == [self.bearer]
        if not allowed:
            return ws.respond(HTTPStatus.FORBIDDEN, "Forbidden\n")

    async def _authenticate(self, ws):
        async def read():
            data = await ws.recv()
            if not isinstance(data, str) or len(data) > 1024:
                raise ValueError
            obj = json.loads(data)
            if not isinstance(obj, dict):
                raise ValueError
            if obj.get("busy"):
                raise RuntimeError("This profile already has an active client. Disconnect it in the extension first.")
            return obj

        nonce = (await read()).get("nonce")
        if not isinstance(nonce, str) or not re.fullmatch("[a-f0-9]{64}", nonce):
            raise ValueError
        relay = self.base + self.ext
        challenge = f"{self.base}{self.auth}|{nonce}|{relay}"
        if self.key is None:
            code = hashlib.sha256(("pair|" + challenge).encode()).hexdigest()[:8].upper()
            print(f"Chrome pairing code: {code}. Approve only if both codes match.", flush=True)
            await ws.send(json.dumps({"relay": relay, "pair": True}))
            data = await read()
            if data.get("cancel"):
                raise PermissionError("User cancelled pairing.")
            key = data.get("key")
            if not isinstance(key, str) or not re.fullmatch("[a-f0-9]{64}", key):
                raise ValueError
            platforms.save_key(self.account, key)
            self.key = key
        else:
            await ws.send(json.dumps({"relay": relay, "proof": _proof(self.key, "python|" + challenge)}))
            reply = (await read()).get("proof", "")
            if not isinstance(reply, str) or not hmac.compare_digest(reply, _proof(self.key, "extension|" + challenge)):
                raise PermissionError("Invalid pairing. Check the selected profile, then use python -m playwright.local_bridge forget with the same --profile and --user-data-dir and reconnect.")
        self._verified = True
        await ws.send(json.dumps({"ok": True, "proof": _proof(self.key, "accepted|" + challenge)}))

    async def _route(self, ws: ServerConnection):
        path = ws.request.path
        if path in self._sockets:
            await ws.close(1008, "Already connected")
            return
        self._sockets[path] = ws
        try:
            if path == self.auth:
                await self._authenticate(ws)
                return
            if path == self.ext:
                if self.connected.done():
                    return
                self.connected.set_result(None)
            # The extension only sends events after the first Playwright CDP request.
            async for message in ws:
                peer = self._sockets[self.client if path == self.ext else self.ext]
                await peer.send(message)
        except (RuntimeError, PermissionError) as error:
            if not self.connected.done():
                self.connected.set_exception(error)
        except (ValueError, KeyError, TypeError, ConnectionClosed):
            pass
        finally:
            if path != self.auth or not self._verified:
                if not self.connected.done():
                    self.connected.set_exception(ConnectionError("Extension disconnected. Check the pairing status and retry."))
                self._end.set()
