// Playwright Local Bridge. The long-lived profile token never leaves the extension.
import { text } from './language';
import { getOrCreateAuthToken } from './authToken';

const encoder = new TextEncoder();
const saltKey = 'local-bridge-salt';
const hex = (buffer: ArrayBuffer) => Array.from(new Uint8Array(buffer), n => n.toString(16).padStart(2, '0')).join('');
const random = () => hex(crypto.getRandomValues(new Uint8Array(32)).buffer);
const unhex = (text: string) => new Uint8Array(text.match(/../g)!.map(v => parseInt(v, 16)));

async function hmac(key: Uint8Array<ArrayBuffer>): Promise<CryptoKey> {
  return crypto.subtle.importKey('raw', key, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign', 'verify']);
}

async function sign(key: CryptoKey, text: string) {
  return hex(await crypto.subtle.sign('HMAC', key, encoder.encode(text)));
}

async function verify(key: CryptoKey, proof: unknown, text: string) {
  return typeof proof === 'string' && /^[0-9a-f]{64}$/.test(proof)
    && crypto.subtle.verify('HMAC', key, unhex(proof), encoder.encode(text));
}

export async function authenticate(url: string, confirm: (code: string) => Promise<boolean>): Promise<string> {
  if (!/^ws:\/\/127\.0\.0\.1:\d{1,5}\/auth\/[a-f0-9]{48}$/.test(url))
    throw new Error(text('Invalid connection address.', '连接地址无效。'));
  const ws = new WebSocket(url);
  const nonce = random();
  const closed = new Promise<never>((_, reject) => {
    ws.onclose = () => reject(new Error(text('The local client disconnected or timed out.', '本机脚本已断开或连接超时。')));
  });
  function exchange(data: object): Promise<Record<string, unknown>> {
    return new Promise((resolve, reject) => {
      ws.onmessage = event => {
        try {
          resolve(JSON.parse(event.data));
        } catch {
          reject(new Error(text('Could not read the connection request.', '无法识别连接请求。')));
        }
      };
      ws.send(JSON.stringify(data));
    });
  }
  try {
    await Promise.race([closed, new Promise<void>(resolve => ws.onopen = () => resolve())]);
    const status = await chrome.runtime.sendMessage({ type: 'getStatus' });
    if (!status?.success || status.sessions.length > 0) {
      ws.send(JSON.stringify({ busy: true }));
      throw new Error(text('This profile already has an active client. Disconnect it first.', '当前配置已有连接，请先断开。'));
    }
    const hello = await Promise.race([closed, exchange({ nonce })]);
    const relay = hello.relay;
    if (typeof relay !== 'string' || !/^ws:\/\/127\.0\.0\.1:\d{1,5}\/extension\/[a-f0-9]{64}$/.test(relay)
        || new URL(relay).origin !== new URL(url).origin)
      throw new Error(text('Connection addresses do not match.', '连接目标不匹配。'));
    const challenge = url + '|' + nonce + '|' + relay;
    const pairing = hello.pair === true;
    const salt = pairing ? random() : localStorage.getItem(saltKey);
    if (pairing) {
      const digest = await crypto.subtle.digest('SHA-256', encoder.encode('pair|' + challenge));
      if (!await Promise.race([closed, confirm(hex(digest).slice(0, 8).toUpperCase())])) {
        ws.send(JSON.stringify({ cancel: true }));
        throw new Error(text('Pairing cancelled.', '已取消配对。'));
      }
      const current = await chrome.runtime.sendMessage({ type: 'getStatus' });
      if (!current?.success || current.sessions.length > 0) {
        ws.send(JSON.stringify({ busy: true }));
        throw new Error(text('This profile already has an active client. Disconnect it first.', '当前配置已有连接，请先断开。'));
      }
    }
    const token = getOrCreateAuthToken();
    const root = await hmac(encoder.encode(token));
    const secret = await sign(root, 'local-bridge-v1|' + salt);
    const key = await hmac(unhex(secret));
    if (!pairing && (!salt || !await verify(key, hello.proof, 'python|' + challenge))) {
      ws.send(JSON.stringify({ rejected: true }));
      throw new Error(text('Credentials do not match. Pair again.', '凭据不匹配，请重新配对。'));
    }
    // Only the explicit, human-confirmed flow transfers a new derived pairing key.
    const reply = pairing ? { key: secret } : { proof: await sign(key, 'extension|' + challenge) };
    const result = await Promise.race([closed, exchange(reply)]);
    if (result.ok !== true || !await verify(key, result.proof, 'accepted|' + challenge)
        || token !== getOrCreateAuthToken() || (!pairing && salt !== localStorage.getItem(saltKey)))
      throw new Error(text('Pairing is no longer valid.', '配对已失效。'));
    if (pairing)
      localStorage.setItem(saltKey, salt!);
    return relay;
  } finally {
    ws.close();
  }
}
