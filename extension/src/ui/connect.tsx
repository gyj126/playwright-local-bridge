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
import React, { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Button, ListItem, PageHeader, TabItem } from './tabItem';
import { getOrCreateAuthToken } from './authToken';
import * as icons from './icons';
import { authenticate } from './localPairing';

import type { CandidateGroup, Candidates, PageMessage, Selection, SessionOptions } from '../types';

type Status =
  | { type: 'connecting' | 'connected' | 'error', message: string }
  | { type: 'error', versionMismatch: { extensionVersion: string } };

// Version 2 clients send chrome.* commands. Version 3 clients send CDP.
const SUPPORTED_PROTOCOL_VERSIONS = [2, 3];
const params = new URLSearchParams(window.location.search);
const options = sessionOptions();
const authUrl = new URLSearchParams(location.hash.slice(1)).get('bridge');
if (authUrl)
  history.replaceState(null, '', location.pathname);

function sessionOptions(): SessionOptions {
  let clientName = 'unknown';
  try {
    clientName = JSON.parse(params.get('client') || '{}').name || clientName;
  } catch {
  }
  const tabGroup = params.get('tabGroup') !== 'true' ? undefined : {
    title: params.get('tabGroupTitle') ?? undefined,
    color: params.get('tabGroupColor') ?? undefined,
  };
  return {
    protocolVersion: requestedProtocolVersion(),
    clientName,
    tabGroup,
    background: params.get('background') === 'true',
    closeTabsOnDisconnect: params.get('closeTabsOnDisconnect') === 'true',
  };
}

function relayUrlError(relayUrl: string | null): string | undefined {
  if (!relayUrl)
    return 'Missing mcpRelayUrl parameter in URL.';
  try {
    const host = new URL(relayUrl).hostname;
    if (host !== '127.0.0.1' && host !== '[::1]')
      return `Playwright extension only allows loopback connections (127.0.0.1 or [::1]). Received host: ${host}`;
  } catch (e) {
    return `Invalid mcpRelayUrl parameter in URL: ${relayUrl}. ${e}`;
  }
}

function requestedProtocolVersion(): number {
  const version = parseInt(params.get('protocolVersion') ?? '', 10);
  return isNaN(version) ? 1 : version;
}

function protocolVersionError(): Status | undefined {
  if (options.protocolVersion > Math.max(...SUPPORTED_PROTOCOL_VERSIONS))
    return { type: 'error', versionMismatch: { extensionVersion: chrome.runtime.getManifest().version } };
  if (options.protocolVersion < Math.min(...SUPPORTED_PROTOCOL_VERSIONS))
    return { type: 'error', message: 'The client uses an unsupported protocol version. Update Playwright MCP or CLI to the latest version.' };
}

const ConnectApp: React.FC = () => {
  const [approval, setApproval] = useState<{ code: string, answer: (allow: boolean) => void }>();
  const [status, setStatus] = useState<Status | null>(null);
  const [candidates, setCandidates] = useState<Candidates | null>(null);
  const [selection, setSelection] = useState<Selection>({});

  const connect = useCallback(async (selection: Selection) => {
    setCandidates(null);
    const response = await chrome.runtime.sendMessage<PageMessage>({ type: 'connect', options, selection }).catch(e => ({ error: String(e) }));
    if (response?.success)
      setStatus({ type: 'connected', message: `"${options.clientName}" connected.` });
    else
      setStatus({ type: 'error', message: response?.error || `"${options.clientName}" failed to connect.` });
  }, []);

  useEffect(() => {
    const start = async () => {
      if (authUrl) {
        try {
          const endpoint = await authenticate(authUrl, code => new Promise(resolve => {
            setApproval({ code, answer: allow => { setApproval(undefined); resolve(allow); } });
          }));
          const pending = await chrome.runtime.sendMessage<PageMessage>({ type: 'connectionRequested', mcpRelayUrl: endpoint });
          if (!pending?.success)
            throw new Error(text('Connection expired.', '连接已失效。'));
          const localOptions: SessionOptions = {
            protocolVersion: 3, clientName: text('Python · Local', 'Python · 本机'), background: true,
            closeTabsOnDisconnect: false, allTabs: true, tabGroup: options.tabGroup,
          };
          const result = await chrome.runtime.sendMessage<PageMessage>({ type: 'connect', options: localOptions, selection: {} });
          if (!result?.success)
            throw new Error(result?.error || text('Connection failed.', '连接失败。'));
        } catch (error) {
          setApproval(undefined);
          setStatus({ type: 'error', message: error instanceof Error ? error.message : text('Connection failed.', '连接失败。') });
          // If the script has exited, do not leave an orphaned background tab.
          setTimeout(async () => {
            const tab = await chrome.tabs.getCurrent();
            if (tab?.id)
              await chrome.tabs.remove(tab.id).catch(() => {});
          }, 1500);
        }
        return;
      }
      const relayUrl = params.get('mcpRelayUrl');
      const urlError = relayUrlError(relayUrl);
      if (urlError) {
        setStatus({ type: 'error', message: urlError });
        return;
      }
      const versionError = protocolVersionError();
      if (versionError) {
        setStatus(versionError);
        return;
      }
      setStatus({ type: 'connecting', message: `"${options.clientName}" is trying to connect to the Playwright Extension.` });
      await chrome.runtime.sendMessage<PageMessage>({ type: 'connectionRequested', mcpRelayUrl: relayUrl! });

      const token = params.get('token');
      if (!token) {
        setCandidates(await chrome.runtime.sendMessage<PageMessage>({ type: 'getCandidates' }));
        return;
      }
      // This page can become the blank tab of the client; keep the token out of its history.
      const url = new URL(window.location.href);
      url.searchParams.delete('token');
      window.history.replaceState(null, '', url);
      if (token !== getOrCreateAuthToken()) {
        setStatus({ type: 'error', message: 'Invalid token provided.' });
        return;
      }
      let selection: Selection = {};
      const title = options.tabGroup?.title;
      if (params.get('resumeSession') === 'true' && title) {
        const { groups }: Candidates = await chrome.runtime.sendMessage<PageMessage>({ type: 'getCandidates' });
        const matches = groups.filter(group => group.color === 'grey' && group.title === title);
        if (matches.length === 1)
          selection = { groupId: matches[0].id };
      }
      await connect(selection);
    };
    void start();
    // The service worker holds the pending request and stops after 30s without messages.
    const keepalive = setInterval(() => void chrome.runtime.sendMessage<PageMessage>({ type: 'keepalive' }).catch(() => {}), 20_000);
    return () => clearInterval(keepalive);
  }, [connect]);

  const toggleGroup = (groupId: number) => setSelection(selection.groupId === groupId ? {} : { groupId });
  const toggleTab = (tabId: number) => {
    const tabIds = selection.tabIds ?? [];
    setSelection({ tabIds: tabIds.includes(tabId) ? tabIds.filter(id => id !== tabId) : [...tabIds, tabId] });
  };

  return (
    <div className='page'>
      <PageHeader>
        <a className='page-header-link' href='manage.html' target='_blank' rel='noreferrer'>{text('Manage connections', '管理连接')}</a>
        <a className='page-header-link' href={text('https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.md', 'https://github.com/gyj126/playwright-local-bridge/blob/main/PRIVACY.zh-CN.md')} target='_blank' rel='noreferrer'>{text('Privacy policy', '隐私政策')}</a>
      </PageHeader>
      <div className='card'>
        {approval && <>
          <div className='card-header'><h2 className='card-title'>{text('Allow a local Python client to reconnect to this Chrome profile?', '允许本机 Python 脚本自动连接此 Chrome 配置吗？')}</h2></div>
          <div className='card-body'>
            <div>{text('Only approve if you just started the script and the code below matches the one in your terminal.', '请核对终端显示的配对码。只有你刚刚启动脚本，且两边的配对码一致时，才应授权。')}</div>
            <strong style={{ fontSize: 28, lineHeight: '40px', letterSpacing: 5, fontFamily: 'monospace' }}>{approval.code}</strong>
            <div className='warning-banner'>{icons.alert()}<div>
              {text('Programs with this pairing key can read and control existing and new web pages across all windows of this profile, including signed-in sites. The local program can receive URLs, titles, page contents, screenshots and debugging data. It can reconnect without asking again.', '授权后，持有本机配对凭据的程序可在连接期间读取和操作此配置所有窗口中已打开及新开的普通网页，包括已登录的网站。程序可获取网址、标题、网页内容、截图和调试数据。后续连接无需再次确认。')}
            </div></div>
            <div className='muted'>{text('Connections preserve tab groups and focus by default. Use the extension icon to disconnect or revoke access.', '默认保留标签分组和当前焦点。点击扩展图标可随时断开或撤销授权。')}</div>
          </div>
          <div className='card-footer'>
            <Button variant='default' onClick={() => approval.answer(false)}>{text('Cancel', '取消')}</Button>
            <Button variant='primary' onClick={() => approval.answer(true)}>{text('Pair and allow', '授权并配对')}</Button>
          </div>
        </>}
        {status && <StatusBanner status={status} />}

        {status?.type === 'connecting' && (
          <div className='card-body'>
            <div className='warning-banner'>
              {icons.alert()}
              <div>
                Allowing this connection exposes the entire browser to the client,
                including any signed-in sessions, cookies, and content in other tabs and windows.
                Clients with a valid token can reconnect without this dialog. Only approve a trusted local client.
                The picker and <a href='manage.html' target='_blank' rel='noreferrer'>{text('Manage connections', '管理连接')}</a> page may load site icons.
              </div>
            </div>

            {candidates && <>
              <div className='muted'>
                Select one tab group or some tabs for the client.
                {options.tabGroup && <> You can drag more tabs into the tab group of the client later.</>}
              </div>
              {candidates.groups.length > 0 && (
                <div>
                  <h2 className='list-title'>Tab groups</h2>
                  <div className='list'>
                    {candidates.groups.map(group => (
                      <GroupItem
                        key={group.id}
                        group={group}
                        checked={selection.groupId === group.id}
                        onClick={() => toggleGroup(group.id)}
                      />
                    ))}
                  </div>
                </div>
              )}
              {candidates.tabs.length > 0 && (
                <div>
                  <h2 className='list-title'>Tabs</h2>
                  <div className='list'>
                    {candidates.tabs.map(tab => (
                      <TabItem
                        key={tab.id}
                        tab={tab}
                        checked={!!selection.tabIds?.includes(tab.id!)}
                        onClick={() => toggleTab(tab.id!)}
                      />
                    ))}
                  </div>
                </div>
              )}
            </>}
          </div>
        )}

        {candidates && (
          <div className='card-footer'>
            <div className='muted'>{selectionSummary(selection)}</div>
            <Button variant='primary' onClick={() => connect(selection)}>Allow</Button>
          </div>
        )}
      </div>
    </div>
  );
};

function selectionSummary(selection: Selection): string {
  if (selection.groupId !== undefined)
    return '1 tab group selected.';
  const count = selection.tabIds?.length ?? 0;
  if (count)
    return count === 1 ? '1 tab selected.' : `${count} tabs selected.`;
  return 'Nothing selected. The client gets a new blank tab.';
}

// The colors that Chrome uses for tab groups.
const GROUP_COLORS: Record<string, string> = {
  grey: '#5f6368',
  blue: '#1a73e8',
  red: '#d93025',
  yellow: '#f9ab00',
  green: '#188038',
  pink: '#d01884',
  purple: '#a142f4',
  cyan: '#007b83',
  orange: '#fa903e',
};

const GroupItem: React.FC<{ group: CandidateGroup, checked: boolean, onClick: () => void }> = ({ group, checked, onClick }) => {
  return (
    <ListItem
      icon={<span className='tab-favicon group-dot' style={{ backgroundColor: GROUP_COLORS[group.color] }} />}
      title={group.title || 'Unnamed group'}
      subtitle={`Tab group, ${group.tabs.length === 1 ? '1 tab' : `${group.tabs.length} tabs`}`}
      checked={checked}
      onClick={onClick}
    />
  );
};

const VersionMismatchError: React.FC<{ extensionVersion: string }> = ({ extensionVersion }) => {
  const readmeUrl = 'https://github.com/gyj126/playwright-local-bridge#installation';
  return (
    <div>
      Playwright client trying to connect requires newer extension version (current version: {extensionVersion}).{' '}
      See the <a href={readmeUrl} target='_blank' rel='noopener noreferrer'>Playwright Local Bridge installation instructions</a> to update.
    </div>
  );
};

const StatusBanner: React.FC<{ status: Status }> = ({ status }) => {
  return (
    <div className={`status-banner ${status.type}`}>
      {status.type === 'connected' && icons.check()}
      {status.type === 'error' && icons.cross()}
      {'versionMismatch' in status ? (
        <VersionMismatchError extensionVersion={status.versionMismatch.extensionVersion} />
      ) : (
        <div>{status.message}</div>
      )}
    </div>
  );
};

document.title = text('Connect to Playwright Local Bridge', '连接 Playwright Local Bridge');
const container = document.getElementById('root');
if (container)
  createRoot(container).render(<ConnectApp />);
