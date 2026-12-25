// Keep the unpacked directory redistributable independently of the sources.
import { copyFileSync, readFileSync, writeFileSync } from 'node:fs';

const output = process.env.BRIDGE_EXTENSION_DIST || 'dist';
const read = path => readFileSync(path, 'utf8').trim();
const notices = new Map();
function include(name, text) {
  if (!notices.has(text))
    notices.set(text, []);
  notices.get(text).push(name);
}

for (const name of ['react', 'react-dom', 'scheduler', 'vite', 'rolldown']) {
  const dir = 'node_modules/' + name;
  const { version } = JSON.parse(read(dir + '/package.json'));
  const license = name === 'vite'
    ? read(dir + '/LICENSE.md').split('# Licenses of bundled dependencies')[0].trim()
    : read(dir + '/LICENSE');
  include(name + ' ' + version, license);
}
include('GitHub Octicons', read('octicons-license.txt'));
include('GitHub Primer colors', read('src/ui/colors.css').split('*/')[0].slice(2).trim());

for (const file of ['LICENSE', 'NOTICE'])
  copyFileSync('../' + file, output + '/' + file);
const text = [...notices].map(([license, packages]) => packages.join(', ') + '\n\n' + license);
writeFileSync(output + '/THIRD_PARTY_NOTICES.txt', text.join('\n\n------------\n\n') + '\n');
