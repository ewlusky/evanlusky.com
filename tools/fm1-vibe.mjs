#!/usr/bin/env node
// Swap in a new build of one of Evan's Vibes on /fm1/vibes/.
//
//   node tools/fm1-vibe.mjs <id> <folder> [--slot <slot>]
//   node tools/fm1-vibe.mjs --remove <slot>
//
// --slot puts the build in a second card instead of the main one, e.g. a newer build to try beside the
// current one: node tools/fm1-vibe.mjs looptron <folder> --slot looptron-next (the page needs a card with
// data-id="looptron-next"). Without it the slot is the id. --remove takes such a second card away again (its folder,
// its line in vibes.json and its card on the page), e.g. once its build has become the main one.
// <folder> holds <id>.wasm and <id>.zip (what `sh tools/build.sh <id>` leaves in the SDK's build/), and a
// firmware.json beside them or in <folder>/source/. A demo.mp3 / <id>-demo.mp3, demo.mp4 / <id>-demo.mp4 and
// poster.jpg there are copied too.
// The files land in public/fm1/vibes/<id>/ and public/fm1/vibes/vibes.json gets the new version, date and sizes,
// which the page reads. Then commit and push as usual.
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const args = process.argv.slice(2);
if (args[0] === '--remove') { remove(args[1]); process.exit(0); }
const si = args.indexOf('--slot');
const slot = si >= 0 ? args.splice(si, 2)[1] : args[0];
const [id, folder] = args;
if (!id || !folder || !/^[a-z0-9._-]+$/.test(id) || !/^[a-z0-9._-]+$/.test(slot || '')) {
  console.error('usage: node tools/fm1-vibe.mjs <id> <folder>   (id: pikovibe, looptron …)');
  process.exit(1);
}
const src = resolve(folder);
const root = resolve(new URL('..', import.meta.url).pathname);
const out = join(root, 'public', 'fm1', 'vibes', slot);
const manifestPath = join(root, 'public', 'fm1', 'vibes', 'vibes.json');

const need = (name) => {
  const p = join(src, name);
  if (!existsSync(p)) { console.error('missing ' + p); process.exit(1); }
  return p;
};
const wasm = need(id + '.wasm');
const zip = need(id + '.zip');
const fwPath = [join(src, 'firmware.json'), join(src, 'source', 'firmware.json'), join(src, id, 'firmware.json'), join(src, 'source', id, 'firmware.json')].find(existsSync);
if (!fwPath) { console.error('no firmware.json in ' + src + ' or ' + join(src, 'source')); process.exit(1); }
const fw = JSON.parse(readFileSync(fwPath, 'utf8'));

// a .wasm starts with \0asm: a quick guard against copying the wrong file
const head = readFileSync(wasm).subarray(0, 4);
if (head.toString('latin1') !== '\0asm') { console.error(wasm + ' is not a WebAssembly file'); process.exit(1); }

mkdirSync(out, { recursive: true });
copyFileSync(wasm, join(out, id + '.wasm'));
copyFileSync(zip, join(out, id + '.zip'));
const demo = [join(src, 'demo.mp3'), join(src, id + '-demo.mp3')].find(existsSync);
if (demo) copyFileSync(demo, join(out, 'demo.mp3'));
const video = [join(src, 'demo.mp4'), join(src, id + '-demo.mp4')].find(existsSync);
if (video) copyFileSync(video, join(out, 'demo.mp4'));
if (existsSync(join(src, 'poster.jpg'))) copyFileSync(join(src, 'poster.jpg'), join(out, 'poster.jpg'));

let manifest = { vibes: {} };
try { manifest = JSON.parse(readFileSync(manifestPath, 'utf8')); } catch { /* first one */ }
manifest.vibes = manifest.vibes || {};
manifest.vibes[slot] = {
  name: fw.name || id.toUpperCase(),
  version: String(fw.version || '?'),
  updated: new Date().toISOString().slice(0, 10),
  wasmBytes: statSync(join(out, id + '.wasm')).size,
  zipBytes: statSync(join(out, id + '.zip')).size,
};
writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
console.log(`${manifest.vibes[slot].name} ${manifest.vibes[slot].version} → public/fm1/vibes/${slot}/` + (demo ? ' (with demo.mp3)' : '') + (video ? ' (with demo.mp4: give the card a <video>)' : ''));

// the page also carries the numbers as plain text (seen before its script runs, or without it): keep them in step
const pagePath = join(root, 'public', 'fm1', 'vibes', 'index.html');
const kb = (n) => Math.round(n / 1024) + ' KB';
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const v = manifest.vibes[slot];
const last = Object.values(manifest.vibes).map((x) => x.updated || '').sort().pop();
const [y, mo, d] = last.split('-').map(Number);
let page = readFileSync(pagePath, 'utf8');
const put = (key, text) => {
  const re = new RegExp('(data-v="' + key.replace(/[.]/g, '\\.') + '">)[^<]*(<)', 'g');
  if (!re.test(page)) console.warn('note: no data-v="' + key + '" on the page – add a card for ' + slot + ' by hand');
  page = page.replace(re, '$1' + text + '$2');
};
put(slot + '.version', v.version);
put(slot + '.wasm', kb(v.wasmBytes));
put(slot + '.zip', kb(v.zipBytes));
put('updated', d + ' ' + MONTHS[mo - 1] + ' ' + y);
writeFileSync(pagePath, page);

function remove(slot) {
  const vibes = resolve(new URL('../public/fm1/vibes', import.meta.url).pathname), list = join(vibes, 'vibes.json'), page = join(vibes, 'index.html');
  const m = JSON.parse(readFileSync(list, 'utf8'));
  // only a second card: a main one has the firmware's own id, and nothing here takes that away
  if (!/^[a-z0-9._]+-(test|next)$/.test(slot || '') || !m.vibes[slot]) { console.error('usage: node tools/fm1-vibe.mjs --remove <slot>   (a second card: ' + Object.keys(m.vibes).filter((x) => /-(test|next)$/.test(x)).join(', ') + ')'); process.exit(1); }
  const html = readFileSync(page, 'utf8'), at = html.indexOf('data-id="' + slot + '"'), from = html.lastIndexOf('<li class="vibe"', at), to = html.indexOf('</li>\n', at);
  if (at >= 0 && (from < 0 || to < 0)) { console.error('its card on the page is not as expected: nothing was removed'); process.exit(1); }
  if (at >= 0) writeFileSync(page, html.slice(0, from) + html.slice(to + 6));
  delete m.vibes[slot];
  writeFileSync(list, JSON.stringify(m, null, 2) + '\n');
  rmSync(join(vibes, slot), { recursive: true, force: true });
  console.log(slot + ' removed' + (at >= 0 ? '' : ' (it had no card on the page)') + '; look for other links to it: python3 check.py');
}
