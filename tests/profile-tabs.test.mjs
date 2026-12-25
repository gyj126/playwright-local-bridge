// Run with Node >=22.18: node --test tests/profile-tabs.test.mjs
// No browser, network access or installed packages needed.
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import test from 'node:test';
import { setImmediate as tick } from 'node:timers/promises';

registerHooks({
  resolve(name, context, next) {
    const result = next(name.startsWith('./') && !name.endsWith('.ts') ? name + '.ts' : name, context);
    if (result.url.endsWith('.ts'))
      result.format = 'module-typescript';
    return result;
  }
});
const { TabRegistry } = await import('../extension/src/tabRegistry.ts');
const { ChromeListeners } = await import('../extension/src/chromeListeners.ts');
const { TabPicker } = await import('../extension/src/tabPicker.ts');
const { ConnectionBroker } = await import('../extension/src/connectionBroker.ts');
const { Channel } = await import('../extension/src/channel.ts');
const { TabGroupManager } = await import('../extension/src/tabGroupManager.ts');

class Event {
  listeners = new Set();
  fire(...args) { for (const listener of this.listeners) listener(...args); }
  addListener(callback) { this.listeners.add(callback); }
  removeListener(callback) { this.listeners.delete(callback); }
}

test('ordinary tabs, exclusive connection, detach and cold start', async t => {
  const connectTab = { id: 1, url: 'chrome-extension://test/connect.html' };
  let tabs = [
    connectTab,
    { id: 2, windowId: 1, url: 'https://example.org', groupId: 5 },
    { id: 3, url: 'chrome://settings' },
    { id: 4, url: 'https://chromewebstore.google.com/' },
    { id: 5, url: 'https://example.org', incognito: true },
    { id: 6, windowId: 2, url: 'http://example.com', groupId: 6 },
  ];
  const attached = [], detached = [], removed = [], channels = [];
  const noop = async () => {};
  globalThis.chrome = {
    action: { setTitle: noop, setBadgeText: noop, setBadgeBackgroundColor: noop },
    runtime: { getPlatformInfo: noop },
    storage: { session: { get: async () => ({}), remove: noop } },
    tabGroups: { onRemoved: new Event() },
    tabs: {
      onCreated: new Event(), onUpdated: new Event(), onReplaced: new Event(), onRemoved: new Event(),
      query: async () => tabs.slice(), ungroup: noop,
      get: async id => tabs.find(tab => tab.id === id),
      remove: async id => {
        removed.push(id);
        tabs = tabs.filter(tab => tab.id !== id);
        chrome.tabs.onRemoved.fire(id);
      },
      create: async attrs => {
        assert.equal(attrs.active, false);
        const tab = { ...attrs, id: 10 };
        tabs.push(tab);
        chrome.tabs.onCreated.fire(tab); // Deliberately precede create() resolving.
        return tab;
      },
      update: async (id, options) => {
        const tab = tabs.find(tab => tab.id === id);
        Object.assign(tab, options, { status: 'complete' });
        chrome.tabs.onUpdated.fire(id, options, tab);
        return tab;
      }
    },
    debugger: {
      onDetach: new Event(), onEvent: new Event(), getTargets: async () => [],
      attach: async ({ tabId }) => { attached.push(tabId); await tick(); },
      detach: async ({ tabId }) => { detached.push(tabId); },
      sendCommand: async ({ tabId }) => ({ targetInfo: { targetId: 'target-' + tabId } })
    }
  };
  t.mock.method(Channel, 'open', async () => {
    const channel = {
      messages: [], closed: false,
      send(m) { if (!this.closed) this.messages.push(m); },
      close() { this.closed = true; this.onClose?.(); }
    };
    channels.push(channel);
    return channel;
  });
  t.after(() => {
    for (const channel of channels) if (!channel.closed) channel.close();
    delete globalThis.chrome;
  });

  const listeners = new ChromeListeners();
  const registry = new TabRegistry(listeners);
  const groups = new TabGroupManager(registry, listeners);
  const picker = new TabPicker(registry, groups);
  const broker = new ConnectionBroker(registry, groups, picker, listeners);
  await Promise.all([registry.ready, groups.ready]);
  async function connect(id) {
    await broker.request(id, 'local');
    await broker.connect(id, { protocolVersion: 3, allTabs: true, clientName: 'test', background: true, closeTabsOnDisconnect: true }, {});
    const channel = channels.at(-1);
    channel.onMessage({ id: 1, method: 'Target.setAutoAttach' });
    await tick();
    await tick();
    return channel;
  }

  const client = await connect(1);
  assert.deepEqual(removed, [1]);
  assert.deepEqual(attached, [2, 6]);
  assert.deepEqual(broker.status()[0].tabIds, [2, 6]);
  await assert.rejects(connect(99), /active client/);
  chrome.tabs.onCreated.fire({ id: 7, url: 'chrome://newtab/' });
  chrome.tabs.onUpdated.fire(7, { url: 'https://example.org/' }, { id: 7, url: 'https://example.org/' });
  chrome.tabs.onCreated.fire({ id: 8, url: 'http://test.example.org' });
  chrome.tabs.onCreated.fire({ id: 9, url: 'chrome-extension://test', openerTabId: 7 });
  client.onMessage({ id: 2, method: 'Target.createTarget', params: { url: 'about:blank' } });
  await tick();
  await tick();
  assert.deepEqual(attached, [2, 6, 7, 8, 10]);
  assert.equal(client.messages.filter(m => m.method === 'Target.attachedToTarget' && m.params.targetInfo.tabId === 10).length, 1);
  assert.equal(client.messages.find(m => m.id === 2).result.targetId, 'target-10');
  chrome.tabs.onUpdated.fire(8, { url: 'file:///test' }, { id: 8, url: 'file:///test' });
  assert.deepEqual(detached, [8]);
  chrome.debugger.onDetach.fire({ tabId: 2 }, 'canceled_by_user');
  assert.equal(client.closed, true);
  assert.equal(broker.status().length, 0);
  chrome.tabs.onCreated.fire({ id: 11, url: 'https://example.com' });
  assert.deepEqual(removed, [1]);
  assert.deepEqual(attached, [2, 6, 7, 8, 10]);

  tabs = [{ ...connectTab, id: 13 }];
  const cold = await connect(13);
  assert.deepEqual(removed, [1]);
  assert.equal(tabs[0].url, 'about:blank');
  cold.close();
  tabs = [{ ...connectTab, id: 14 }, { id: 15, url: 'chrome://newtab/' }];
  const empty = await connect(14);
  assert.deepEqual(removed, [1, 14]);
  assert.deepEqual(attached, [2, 6, 7, 8, 10, 13]);
  empty.close();
});
