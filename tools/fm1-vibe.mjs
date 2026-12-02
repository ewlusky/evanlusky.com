#!/usr/bin/env node
// Swap in a new build of one of Evan's Vibes on /fm1/vibes/.
//
//   node tools/fm1-vibe.mjs <id> <folder> [--slot <slot>]
//
// --slot puts the build in a second card instead of the main one, e.g. a newer build to try beside the
// current one: node tools/fm1-vibe.mjs looptron <folder> --slot looptron-next (the page needs a card with
// data-id="looptron-next"). Without it the slot is the id.
// <folder> holds <id>.wasm and <id>.zip (what `sh tools/build.sh <id>` leaves in the SDK's build/), and a
// firmware.json beside them or in <folder>/source/. A demo.mp3 / <id>-demo.mp3 and demo.mp4 / <id>-demo.mp4 there
// are copied too.
// The files land in public/fm1/vibes/<id>/ and public/fm1/vibes/vibes.json gets the new version, date and sizes,
// which the page reads. Then commit and push as usual.
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const args = process.argv.slice(2);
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
