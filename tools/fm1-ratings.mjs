#!/usr/bin/env node
// Record the ratings Evan copies from /fm1/ in the shared record, issue 9 of this repository.
//
//   node tools/fm1-ratings.mjs <pasted.txt> [<current issue text>] > body.md
//
// On /fm1/ the ratings live in the browser they were made in. "Copy ratings" there gives text like
//
//   FM-1 ratings from evanlusky.com/fm1, copied 2026-12-04T23:40:00.000Z
//   5: CHOPPAH (choppah), LOAF BREAKER (loafbreaker)
//   3: h1 (h1)
//   0 remove: SATIE-1 (satie1)
//   Not rated: 29
//
// This turns that text into the issue's new text and prints it; nothing is sent anywhere. The copy is a full list as
// of its time, so it replaces what the issue held: a firmware that is on the page and missing from the copy has no
// rating any more. Give the issue's current text as the second file to keep the entries of firmwares that are no
// longer on the page. Every entry carries the copy's time, so a rating made on the page after the copy still shows
// there over this one. Then:
//
//   gh api repos/ewlusky/evanlusky.com/issues/9 --jq .body > old.md
//   node tools/fm1-ratings.mjs pasted.txt old.md > body.md
//   gh api -X PATCH repos/ewlusky/evanlusky.com/issues/9 -F body=@body.md
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

const [pasteFile, oldFile] = process.argv.slice(2);
if (!pasteFile || !existsSync(pasteFile) || (oldFile && !existsSync(oldFile))) {
  console.error('usage: node tools/fm1-ratings.mjs <pasted.txt> [<current issue text>] > body.md');
  process.exit(1);
}
const root = resolve(new URL('..', import.meta.url).pathname);
const page = readFileSync(join(root, 'public', 'fm1', 'index.html'), 'utf8');

function plain(html) {
  return html.replace(/<[^>]*>/g, '').replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n))
    .replace(/&middot;/g, '\u00b7').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&amp;/g, '&').trim();
}
// Every firmware the page lets him rate: the tiles of the Hub list and the rows with their maker's own installer.
const known = {};
for (const li of page.match(/<li class="item"[^\n]*<\/li>/g) || []) {
  const id = (/class="tile" data-id="([a-z0-9]+)"/.exec(li) || [])[1];
  const name = (/<span class="name">(.*?)<\/span>/.exec(li) || [])[1];
  if (!id || !name) continue;
  known[id] = {
    name: plain(name), kind: (/data-kind="([a-z]+)"/.exec(li) || [])[1] || '',
    source: (/<p class="more">by <a href="([^"]+)"/.exec(li) || [])[1] || '',
  };
}
for (const li of page.match(/<li class="row" data-rate="[^\n]*<\/li>/g) || []) {
  const id = /data-rate="([a-z0-9]+)"/.exec(li)[1];
  known[id] = {
    name: plain((/<h3>(.*?)<\/h3>/.exec(li) || [])[1] || id), kind: (/data-kind="([a-z]+)"/.exec(li) || [])[1] || '',
    source: (/<p class="meta">by <a href="([^"]+)"/.exec(li) || [])[1] || '',
  };
}
if (Object.keys(known).length < 2) {
  console.error('could not read the firmware list from public/fm1/index.html');
  process.exit(1);
}

const paste = readFileSync(pasteFile, 'utf8');
const when = (/copied (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z)/.exec(paste) || [])[1];
if (!when || Number.isNaN(Date.parse(when))) {
  console.error('the text has no "copied <time>" line; it must be the text that Copy ratings gives');
  process.exit(1);
}
const ratings = {}, problems = [];
for (const line of paste.split(/\r?\n/)) {
  const m = /^\s*([0-5])\b[^:]*:(.*)$/.exec(line);
  if (!m) continue;
  for (const [, id] of m[2].matchAll(/\(([a-z0-9]+)\)/g)) {
    if (!known[id]) problems.push(`"${id}" is not a firmware on the page`);
    else if (id in ratings && ratings[id].rating !== +m[1]) problems.push(`"${id}" has two different ratings`);
    else ratings[id] = { rating: +m[1], ...known[id], at: when };
  }
}
const said = /^\s*Not rated:\s*(\d+)\s*$/m.exec(paste);
const total = Object.keys(known).length, got = Object.keys(ratings).length;
if (said && +said[1] + got !== total) {
  problems.push(`the text counts ${said[1]} not rated and lists ${got} rated, but the page has ${total} firmwares: part of the text may be missing`);
}
if (problems.length) {
  console.error('not recorded:\n  ' + problems.join('\n  '));
  process.exit(1);
}

// Entries for firmwares that have left the page (removed after a 0) stay as they were.
let kept = 0;
if (oldFile) {
  const m = /```json\s*([\s\S]*?)```/.exec(readFileSync(oldFile, 'utf8'));
  let old = {};
  try { old = (m && JSON.parse(m[1]).ratings) || {}; } catch { old = {}; }
  for (const [id, v] of Object.entries(old)) {
    if (!known[id] && /^[a-z0-9]{1,40}$/.test(id) && v && Number.isInteger(v.rating) && v.rating >= 0 && v.rating <= 5) {
      ratings[id] = v;
      kept++;
    }
  }
}

const ordered = Object.fromEntries(Object.entries(ratings)
  .sort(([a, x], [b, y]) => (y.rating - x.rating) || (a < b ? -1 : 1)));
const doc = { schema: 1, updated: when, ratings: ordered };
process.stdout.write(
  "Evan's ratings of the FM-1 firmwares listed on https://evanlusky.com/fm1/. He rates them on that page, where they " +
  'stay in his browser, and copies them out as text; `tools/fm1-ratings.mjs` in this repository turns a copy into the ' +
  'block below. The page reads this issue and shows what it holds on every device.\n\n' +
  '5 is a favourite, 1 is the least liked, 0 means "take it off the page". A firmware that is not listed has no rating yet.\n\n' +
  '```json\n' + JSON.stringify(doc, null, 2) + '\n```\n');
const by = [5, 4, 3, 2, 1, 0].map((n) => `${n}: ${Object.values(ratings).filter((v) => v.rating === n).length}`).join(', ');
console.error(`${got} of ${total} rated as of ${when} (${by})` + (kept ? `, ${kept} kept from firmwares no longer on the page` : ''));
