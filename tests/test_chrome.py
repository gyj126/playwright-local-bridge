"""Opt-in integration tests using only fresh Chrome for Testing profiles and loopback."""
import asyncio
import json
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlencode

import pytest
from playwright.async_api import async_playwright
from playwright.local_bridge import platforms
from playwright.local_bridge.relay import ORIGIN
from playwright.sync_api import Error, sync_playwright
from websockets.asyncio.server import serve

pytestmark = pytest.mark.skipif(
    os.getenv("PLAYWRIGHT_BRIDGE_E2E") != "1",
    reason="Set PLAYWRIGHT_BRIDGE_E2E=1 after installing Playwright Chromium",
)
EXTENSION = Path(os.getenv(
    "BRIDGE_EXTENSION_DIST", Path(__file__).resolve().parents[1] / "extension" / "dist"
)).resolve()
EXTENSION_ARGS = [f"--disable-extensions-except={EXTENSION}", f"--load-extension={EXTENSION}"]
ALLOW = re.compile(r"Pair and allow|授权并配对", re.I)
REVOKE = re.compile(r"Revoke and disconnect|撤销授权并断开", re.I)


def local_url(executable, root, profile=""):
    query = urlencode({"bridge": "local", "userDataDir": str(root), "executablePath": executable})
    path = "/" + quote(profile, safe="") if profile else ""
    return f"extension://chrome{path}?{query}"


@pytest.fixture
def vault(monkeypatch):
    keys = {}
    monkeypatch.setattr(platforms, "load_key", keys.get)
    monkeypatch.setattr(platforms, "save_key", keys.__setitem__)
    return keys


class Site(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(f"<title>{self.path[1:]}</title><button onclick='this.textContent=42'>test</button>".encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def url():
    with ThreadingHTTPServer(("127.0.0.1", 0), Site) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{server.server_port}"
        server.shutdown()
        thread.join()


def state(manager):
    return manager.evaluate("""async () => ({
        groups: (await chrome.tabGroups.query({})).map(g => [g.id, g.title, g.color, g.collapsed]),
        tabs: (await chrome.tabs.query({})).map(t => [t.id, t.windowId, t.index, t.groupId, t.active, t.url])
    })""")


@pytest.mark.parametrize("version", [2, 3])
@pytest.mark.parametrize("grouped", [False, True], ids=["default", "group"])
def test_legacy_picker(tmp_path, url, vault, version, grouped):
    """The upstream picker grants only the selected tab to an explicitly allowed local client."""
    async def initial_urls(socket):
        urls = []
        if version == 3:
            await socket.send(json.dumps({"id": 1, "method": "Target.setAutoAttach", "params": {
                "autoAttach": True, "waitForDebuggerOnStart": False, "flatten": True,
            }}))
        async for frame in socket:
            message = json.loads(frame)
            if version == 2:
                if message.get("method") == "chrome.tabs.onCreated":
                    urls.append(message["params"][0]["url"])
                if message.get("method") == "extension.initialized":
                    return urls
            else:
                if message.get("method") == "Target.attachedToTarget":
                    urls.append(message["params"]["targetInfo"]["url"])
                if message.get("id") == 1:
                    assert "error" not in message
                    return urls
        pytest.fail("Picker connection closed before initialization")

    async def exercise():
        connected = asyncio.get_running_loop().create_future()

        async def accept(socket):
            connected.set_result(socket)
            await socket.wait_closed()

        async with async_playwright() as p, serve(accept, "127.0.0.1", 0, origins=[ORIGIN]) as server:
            ctx = await p.chromium.launch_persistent_context(
                tmp_path.resolve(), channel="chromium", headless=False, args=EXTENSION_ARGS,
            )
            ctx.set_default_timeout(8000)
            try:
                manager = ctx.pages[0]
                await manager.goto(ORIGIN + "/manage.html")
                await manager.locator("h1").wait_for()
                selected, other = await ctx.new_page(), await ctx.new_page()
                await selected.goto(url + "/picked")
                await other.goto(url + "/unselected")
                params = {
                    "protocolVersion": version,
                    "mcpRelayUrl": f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/picker",
                    "client": json.dumps({"name": "Picker test"}),
                }
                if grouped:
                    params.update(tabGroup="true", tabGroupTitle="Picker", tabGroupColor="cyan")
                picker = await ctx.new_page()
                address = ORIGIN + "/connect.html?" + urlencode(params)
                await picker.goto(address + "&token=invalid-test-token")
                await picker.get_by_text("Invalid token provided.", exact=True).wait_for()
                assert "token=" not in picker.url and not connected.done()
                await picker.goto(address)
                await picker.get_by_text("picked", exact=True).click()
                await picker.get_by_text("1 tab selected.", exact=True).wait_for()
                assert not connected.done()
                async with picker.expect_event("close"):
                    await picker.get_by_role("button", name="Allow", exact=True).click()
                socket = await asyncio.wait_for(connected, 8)
                assert await asyncio.wait_for(initial_urls(socket), 8) == [selected.url]
                if grouped:
                    await manager.wait_for_function("""async () =>
                        (await chrome.tabGroups.query({title:'Picker', color:'cyan'})).length === 1""")
                groups = await manager.evaluate("chrome.tabGroups.query({})")
                tabs = await manager.evaluate("chrome.tabs.query({})")
                group_ids = {tab["url"]: tab["groupId"] for tab in tabs}
                assert len(groups) == int(grouped)
                assert group_ids[selected.url] == (groups[0]["id"] if grouped else -1)
                assert group_ids[other.url] == -1
                await socket.close()
                await manager.wait_for_function("""async () =>
                    !(await chrome.runtime.sendMessage({type:'getStatus'})).sessions.length""")
                assert await selected.title() == "picked"
                assert await other.title() == "unselected"
                assert not vault
            finally:
                await ctx.close()

    asyncio.run(exercise())


def test_pair_reconnect_and_revoke(tmp_path, monkeypatch, url, vault):
    with sync_playwright() as driver, ThreadPoolExecutor(max_workers=1) as tasks:
        tmp_path = tmp_path.resolve()
        exe = driver.chromium.executable_path
        endpoint = local_url(exe, tmp_path)

        def open_browser():
            ctx = driver.chromium.launch_persistent_context(
                str(tmp_path), channel="chromium", headless=False,
                args=EXTENSION_ARGS,
            )
            ctx.set_default_timeout(8000)
            manager = ctx.pages[0]
            manager.goto(ORIGIN + "/manage.html")
            manager.locator("h1").wait_for()
            return ctx, manager

        def run(action=None):
            with sync_playwright() as p:
                browser = p.chromium.connect_over_cdp(endpoint, timeout=12_000)
                try:
                    ctx = browser.contexts[0]
                    titles = sorted(tab.title() for tab in ctx.pages)
                    if action:
                        action(ctx)
                    return titles
                finally:
                    browser.close()

        ctx, manager = open_browser()
        manager.evaluate("""async base => {
            const a = await chrome.tabs.create({url: base+'/A', active: false});
            const b = await chrome.tabs.create({url: base+'/B', active: false});
            const groupId = await chrome.tabs.group({tabIds: [a.id, b.id]});
            await chrome.tabGroups.update(groupId, {title:'preserve',color:'cyan'});
            await chrome.windows.create({url: base+'/C', focused: false});
        }""", url)
        manager.wait_for_function("""async () => (await chrome.tabs.query({status:'complete'})).length === 4""")
        first = tasks.submit(run)
        for _ in range(160):
            if first.done():
                first.result()
            matches = [page for page in ctx.pages if page.url.startswith(ORIGIN + "/connect.html")]
            if matches:
                break
            manager.wait_for_timeout(50)
        assert matches, [page.url.partition("?")[0] for page in ctx.pages]
        consent = matches[0]
        consent.get_by_role("button", name=ALLOW).click()
        assert first.result(15) == ["A", "B", "C"]
        assert len(vault) == 1
        manager.wait_for_function("async () => (await chrome.tabs.query({})).length === 4")
        # Count transient activations and group creation as well as final state.
        manager.evaluate("""() => {
            window.activities = [];
            chrome.tabGroups.onCreated.addListener(() => activities.push('new group'));
            chrome.tabs.onActivated.addListener(() => activities.push('changed selection'));
        }""")
        before = state(manager)
        assert len(before["groups"]) == 1
        for _ in range(20):
            assert tasks.submit(run).result(15) == ["A", "B", "C"]
            assert state(manager) == before

        assert manager.evaluate("activities") == []
        # Simulate an abrupt interpreter exit. Only pass the in-memory test key via stdin.
        child = """
import os, sys, json
from playwright.sync_api import sync_playwright
from playwright.local_bridge import platforms
endpoint, secret = json.load(sys.stdin)
platforms.load_key = lambda account: secret
platforms.save_key = lambda *args: sys.exit(1)
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp(endpoint, timeout=12_000)
    assert len(b.contexts[0].pages) == 3
    os._exit(0)
"""
        subprocess.run([sys.executable, "-c", child], input=json.dumps([endpoint, next(iter(vault.values()))]),
                       check=True, timeout=25, text=True)
        manager.wait_for_function("""async () =>
            !(await chrome.runtime.sendMessage({type:'getStatus'})).sessions.length""")
        assert state(manager) == before
        assert tasks.submit(run).result(15) == ["A", "B", "C"]
        ready = threading.Event()

        def exercise(pages):
            a = next(t for t in pages.pages if t.url.endswith("/A"))
            a.get_by_role("button").click(timeout=5000)
            assert a.locator("button").text_content() == "42"
            script = pages.new_page()
            script.goto(url + "/script")
            assert script.title() == "script"
            script.close()
            with pages.expect_page(timeout=8000) as later:
                ready.set()
            later.value.wait_for_url(url + "/manual")
            assert later.value.title() == "manual"

        result = tasks.submit(run, exercise)
        if not ready.wait(10):
            result.result()
            pytest.fail("Did not reach the manual tab step")
        manager.evaluate("url => chrome.tabs.create({url, active:false})", url + "/manual")
        result.result(15)
        ctx.close()

        # Only this clean test profile needs launch flags to load the unpacked build.
        cold = []
        real_popen = subprocess.Popen

        def with_extension(args, **kwargs):
            if isinstance(args, list) and args[0] == exe and "--open-in-background" in args:
                args = [exe, *EXTENSION_ARGS,
                        "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
                        "--password-store=basic", "--use-mock-keychain", *args[1:]]
                proc = real_popen(args, **kwargs)
                cold.append(proc)
                return proc
            return real_popen(args, **kwargs)

        with monkeypatch.context() as m:
            m.setattr(subprocess, "Popen", with_extension)
            try:
                titles = tasks.submit(run).result(18)
                assert cold and cold[0].poll() is None
                assert len(titles) >= 1
            finally:
                for proc in cold:
                    if proc.poll() is None:
                        proc.terminate()
                    proc.wait(timeout=10)

        ctx, manager = open_browser()
        manager.evaluate("url => chrome.tabs.create({url,active:false})", url + "/restart")
        manager.wait_for_function("async () => (await chrome.tabs.query({title:'restart'})).length === 1")
        assert "restart" in tasks.submit(run).result(15)
        active = threading.Event()

        def hold(current):
            with current.expect_event("close", timeout=8000):
                active.set()

        held = tasks.submit(run, hold)
        assert active.wait(5)
        previous = vault.copy()
        with pytest.raises(Error, match="(?i)active"):
            driver.chromium.connect_over_cdp(endpoint, timeout=12_000)
        assert vault == previous
        manager.get_by_role("button", name=REVOKE).click()
        held.result(10)
        with pytest.raises(Error, match="(?i)pair"):
            tasks.submit(run).result(15)
        ctx.close()


def test_async_cancellation_and_profile_isolation(tmp_path, url, vault):
    async def exercise():
        async with async_playwright() as p:
            sessions = []
            for index, profile in enumerate(("Default", "Profile 1")):
                root = (tmp_path / f"isolated root {index}").resolve()
                endpoint = local_url(p.chromium.executable_path, root, profile)
                ctx = await p.chromium.launch_persistent_context(
                    root, channel="chromium", headless=False,
                    args=[*EXTENSION_ARGS, f"--profile-directory={profile}"],
                )
                ctx.set_default_timeout(8000)
                page = ctx.pages[0]
                await page.goto(f"{url}/site-{index}")

                async def request():
                    # The client must yield to the event loop while waiting for consent.
                    async with ctx.expect_page() as popup:
                        task = asyncio.create_task(p.chromium.connect_over_cdp(endpoint, timeout=12_000))
                    consent = await popup.value
                    await consent.wait_for_url(re.compile("^" + re.escape(ORIGIN + "/connect.html")))
                    await consent.get_by_role("button", name=ALLOW).wait_for()
                    return task, consent

                if index == 0:
                    task, consent = await request()
                    task.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await task
                    assert not vault

                    task, consent = await request()
                    await consent.get_by_role("button", name=re.compile("Cancel|取消", re.I)).click()
                    with pytest.raises(Error):
                        await task
                    assert not vault

                task, consent = await request()
                await consent.get_by_role("button", name=ALLOW).click()
                browser = await task
                assert [await t.title() for t in browser.contexts[0].pages] == [f"site-{index}"]
                sessions.append((browser, ctx))

            assert len(vault) == len(set(vault.values())) == 2
            for index, (browser, ctx) in enumerate(sessions):
                assert [await t.title() for t in browser.contexts[0].pages] == [f"site-{index}"]
                await browser.close()
                await ctx.close()

    asyncio.run(exercise())


def test_standard_launch_and_cdp_endpoints(tmp_path, url, vault):
    """Use an ephemeral debug port only on this test's disposable Chrome instance."""
    with sync_playwright() as p:
        launched = p.chromium.launch(channel="chromium")
        page = launched.new_page()
        page.goto(url + "/launch")
        assert page.title() == "launch"
        launched.close()

        root = tmp_path.resolve()
        ctx = p.chromium.launch_persistent_context(
            root, channel="chromium", args=["--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0"],
        )
        ctx.pages[0].goto(url + "/native")
        port, ws_path = (root / "DevToolsActivePort").read_text().splitlines()
        for endpoint in (f"http://127.0.0.1:{port}", f"ws://127.0.0.1:{port}{ws_path}"):
            browser = p.chromium.connect_over_cdp(endpoint, timeout=8000)
            assert browser.contexts[0].pages[0].title() == "native"
            browser.close()
        ctx.close()

        # The stock extension URL must stay on Playwright's own installation check.
        official = "extension://chrome?" + urlencode({"userDataDir": str(root)})
        with pytest.raises(Error, match="Playwright Extension not found"):
            p.chromium.connect_over_cdp(official, timeout=5000)
        assert not vault
