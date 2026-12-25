"""Loopback integration tests. No Chrome, system credentials, or external traffic."""

import hashlib
import hmac
import json
from contextlib import contextmanager
from functools import partial
from unittest.mock import Mock

import pytest
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from playwright.local_bridge import platforms
from playwright.local_bridge.relay import ORIGIN, Relay

KEY = "ab" * 32
dial = partial(connect, proxy=None, open_timeout=2, close_timeout=0.5)


@pytest.fixture
def save(monkeypatch):
    stub = Mock()
    monkeypatch.setattr(platforms, "save_key", stub)
    return stub


@contextmanager
def session(key=None):
    relay = Relay("test-account", key)
    url = relay.start()
    try:
        yield relay, url
    finally:
        relay.close()
        assert not relay._thread.is_alive()


def rejected(url, **kwargs):
    with pytest.raises(InvalidStatus) as error:
        dial(url, **kwargs)
    assert error.value.response.status_code == 403


@pytest.mark.parametrize("paired", [False, True])
def test_local_session(paired, save, capsys):
    with session(KEY if paired else None) as (relay, url):
        rejected(url, origin="https://example.org")
        rejected(url)
        with dial(url, origin=ORIGIN) as auth:
            nonce = "12" * 32
            auth.send(json.dumps({"nonce": nonce}))
            hello = json.loads(auth.recv(timeout=2))
            extension = hello["relay"]
            challenge = f"{url}|{nonce}|{extension}"

            def proof(role):
                message = f"{role}|{challenge}".encode()
                return hmac.new(bytes.fromhex(KEY), message, hashlib.sha256).hexdigest()

            rejected(extension, origin=ORIGIN)
            if paired:
                assert hello["proof"] == proof("python")
                auth.send(json.dumps({"proof": proof("extension")}))
            else:
                assert hello["pair"] is True
                auth.send(json.dumps({"key": KEY}))
            assert json.loads(auth.recv(timeout=2)) == {"ok": True, "proof": proof("accepted")}
        output = capsys.readouterr().out
        assert KEY not in output
        if paired:
            save.assert_not_called()
            assert not output
        else:
            save.assert_called_once_with("test-account", KEY)
            assert hashlib.sha256(f"pair|{challenge}".encode()).hexdigest()[:8].upper() in output

        client = relay.base + relay.client
        credentials = {"Authorization": relay.bearer}
        rejected(client, additional_headers=credentials)
        with dial(extension, origin=ORIGIN) as chrome:
            relay.connected.result(timeout=2)
            rejected(extension, origin=ORIGIN)
            rejected(client, additional_headers={"Authorization": "Bearer invalid"})
            rejected(client, origin=ORIGIN, additional_headers=credentials)
            with dial(client, additional_headers=credentials) as driver:
                driver.send('{"id":1,"method":"Browser.getVersion"}')
                assert json.loads(chrome.recv(timeout=2))["id"] == 1
                chrome.send('{"id":1,"result":{}}')
                assert json.loads(driver.recv(timeout=2)) == {"id": 1, "result": {}}
            with pytest.raises(ConnectionClosed):
                chrome.recv(timeout=2)


@pytest.mark.parametrize("key,reply", [(None, {"cancel": True}), (KEY, {"proof": "00" * 32})])
def test_cancelled_or_revoked(key, reply, save):
    with session(key) as (relay, url), dial(url, origin=ORIGIN) as auth:
        auth.send(json.dumps({"nonce": "01" * 32}))
        auth.recv(timeout=2)
        auth.send(json.dumps(reply))
        with pytest.raises(PermissionError):
            relay.connected.result(timeout=2)
        save.assert_not_called()
        with pytest.raises(ConnectionClosed):
            auth.recv(timeout=2)
