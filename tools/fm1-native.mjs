#!/usr/bin/env node
// Put a new build of one of Evan's FM-1 firmwares (a native .fwsc package) on /fm1/native/.
//
//   node tools/fm1-native.mjs <id> <package.fwsc> <version> [--name "PIKOVIBE FM-1"]
//
// The package is copied to public/fm1/native/<id>-fm1-<version>.fwsc and public/fm1/native/native.json gets its
// version, size, SHA-256 and identity (read from the package itself). The page's installer checks a download against
// both before it writes anything to an FM-1. An older package of the same id is left where it is; delete it by hand
// when nothing links to it any more. Then commit and push as usual.
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const args = process.argv.slice(2);
const ni = args.indexOf('--name');
const givenName = ni >= 0 ? args.splice(ni, 2)[1] : null;
const [id, file, version] = args;
if (!id || !file || !version || !/^[a-z0-9-]+$/.test(id) || !/^[0-9][0-9a-z.-]*$/.test(version)) {
  console.error('usage: node tools/fm1-native.mjs <id> <package.fwsc> <version> [--name "NAME"]   (id: pikovibe, fmloop, looptron, fingerpaint, afterglow; a test build says so in its version: 0.3-dev)');
  process.exit(1);
}
const root = resolve(new URL('..', import.meta.url).pathname);
const dir = join(root, 'public', 'fm1', 'native');
const manifestPath = join(dir, 'native.json');
if (!existsSync(file)) {
  console.error(`no such file: ${file}`);
  process.exit(1);
}
const pkg = readFileSync(file);

// the package identity ("FM-1_951"): one marker byte after each of the first 20 blocks of 0x30 (as fm1pkg.js reads it)
let identity = '';
for (let i = 0; i < 20; i++) {
  const m = pkg[i * 0x30 + 0x2f];
  if (m !== 0x7d) identity += String.fromCharCode((m - i - 1) & 0xff);
}
if (!/^FM-1_\d{3,14}$/.test(identity)) {   // Dinghy's: FM-1_951; an fm1-base release: FM-1_953000900
  console.error(`this does not look like an FM-1 package (identity "${identity}")`);
  process.exit(1);
}

const name = `${id}-fm1-${version}.fwsc`;
copyFileSync(file, join(dir, name));
const manifest = existsSync(manifestPath) ? JSON.parse(readFileSync(manifestPath, 'utf8')) : { firmwares: {} };
const old = manifest.firmwares[id] || {};
manifest.firmwares[id] = {
  name: givenName || old.name || `${id.toUpperCase()} FM-1`,
  version,
  file: name,
  bytes: pkg.length,
  sha256: createHash('sha256').update(pkg).digest('hex'),
  identity,
  updated: new Date().toISOString().slice(0, 10),
};
writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
console.log(`${name}: ${pkg.length} B, ${identity}, sha256 ${manifest.firmwares[id].sha256}`);
