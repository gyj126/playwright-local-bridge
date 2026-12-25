/**
 * Copyright (c) Microsoft Corporation.
 * Modified for Playwright Local Bridge: local profile pairing and management.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import { text } from './language';
import React, { useState, useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import { Button, PageHeader, TabItem } from './tabItem';
import { revokeLocalPairing } from './authToken';

import type { PageMessage, SessionStatus } from '../types';

type Connection = {
  id: number;
  clientName: string;
  tabs: chrome.tabs.Tab[];
};

const ManageApp: React.FC = () => {
  const [paired, setPaired] = useState(!!localStorage.getItem('local-bridge-salt'));
  const [connections, setConnections] = useState<Connection[]>([]);

  const loadStatus = async () => {
    setPaired(!!localStorage.getItem('local-bridge-salt'));
    const response = await chrome.runtime.sendMessage<PageMessage>({ type: 'getStatus' });
    const sessions = response.sessions as SessionStatus[];
    const loaded = await Promise.all(sessions.map(async ({ id, clientName, tabIds }) => {
      const tabs = await Promise.all(tabIds.map(tabId => chrome.tabs.get(tabId).catch(() => undefined)));
      return { id, clientName, tabs: tabs.filter(tab => !!tab) };
    }));
    setConnections(loaded);
  };

  useEffect(() => {
    void loadStatus();
    // New and closing tabs include the short-lived connection page.
    const reload = () => void loadStatus();
    const events = [chrome.tabs.onCreated, chrome.tabs.onUpdated, chrome.tabs.onRemoved];
    window.addEventListener('focus', reload);
    window.addEventListener('storage', reload);
    for (const event of events)
      event.addListener(reload);
    return () => {
      window.removeEventListener('focus', reload);
      window.removeEventListener('storage', reload);
      for (const event of events)
        event.removeListener(reload);
    };
  }, []);

  // Disconnecting does not close user tabs. Refresh only while a client is listed.
  useEffect(() => {
    if (!connections.length)
      return;
    const timer = setInterval(() => {
      if (!document.hidden)
        void loadStatus();
    }, 2000);
    return () => clearInterval(timer);
  }, [connections.length]);

  const openTab = async (tab: chrome.tabs.Tab) => {
    await chrome.tabs.update(tab.id!, { active: true });
    await chrome.windows.update(tab.windowId, { focused: true });
  };

  const disconnect = async (sessionId: number) => {
    await chrome.runtime.sendMessage<PageMessage>({ type: 'disconnect', sessionId });
    await loadStatus();
  };

  return (
    <div className='page'>
      <PageHeader>
        <a className='page-header-link' href={text('https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.md', 'https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.zh-CN.md')} target='_blank' rel='noreferrer'>{text('Privacy policy', '隐私政策')}</a>
      </PageHeader>
      <div className='card'>
        <div className='card-header'>
          <h2 className='card-title'>{paired ? text('Local client paired', '本机已配对') : text('No local pairing', '尚未配对')}</h2>
          {paired && <Button variant='default' onClick={async () => {
            revokeLocalPairing();
            const current = await chrome.runtime.sendMessage<PageMessage>({ type: 'getStatus' });
            await Promise.all(current.sessions.map((item: SessionStatus) => disconnect(item.id)));
            await loadStatus();
          }}>{text('Revoke and disconnect', '撤销授权并断开')}</Button>}
        </div>
        <div className='card-body'>
          {paired ? text('A paired local client can control all ordinary tabs in this profile. Revoking access requires a new pairing.', '本机脚本可自动连接此配置的所有普通网页。撤销后需重新配对。')
            : text('Run your script with bridge=local and compare the code here with the one in your terminal.', '请在脚本的连接地址里加上 bridge=local，运行后核对终端与配对页的配对码。')}
        </div>
      </div>
      <h2 className='section-title'>{text('Connections', '当前连接')}</h2>
      {connections.map(connection => (
        <div className='card connection' key={connection.id}>
          <div className='card-header'>
            <div>
              <h2 className='card-title'>{connection.clientName}</h2>
              <div className='muted'>{connection.tabs.length} {text(connection.tabs.length === 1 ? 'tab' : 'tabs', '个标签')}</div>
            </div>
            <Button variant='default' onClick={() => disconnect(connection.id)}>{text('Disconnect', '断开')}</Button>
          </div>
          {connection.tabs.length > 0 && (
            <div className='list'>
              {connection.tabs.map(tab => <TabItem key={tab.id} tab={tab} onClick={() => openTab(tab)} />)}
            </div>
          )}
        </div>
      ))}
      {!connections.length && (
        <div className='card'>
          <div className='status-banner empty'>
            {text('No client is connected.', '当前没有脚本连接。')}
          </div>
        </div>
      )}

    </div>
  );
};

// Initialize the React app
document.title = text('Manage Playwright Local Bridge', '管理 Playwright Local Bridge');
const container = document.getElementById('root');
if (container) {
  const root = createRoot(container);
  root.render(<ManageApp />);
}
