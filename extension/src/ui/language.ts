// Keep consent and revocation understandable for English and Chinese users.
const chinese = chrome.i18n.getUILanguage().toLowerCase().startsWith('zh');
document.documentElement.lang = chinese ? 'zh-CN' : 'en';
export const text = (english: string, zh: string): string => chinese ? zh : english;
