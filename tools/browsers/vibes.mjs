// The three Vibes as a visitor's browser opens them: in the live Playground and on this site's own pages, in Safari's
// engine (WebKit), Firefox's or Chrome's. It presses PLAY, listens at the page's own output, presses STOP, and takes a
// picture. Nothing is sent anywhere; the Playground's visitor count is left alone.
//
//   BROWSER=webkit|firefox|chromium  OUT=folder  [ONLY=text]  [SITE=address]  node tools/browsers/vibes.mjs
//
// It needs Playwright (npm i --no-save playwright) and the engine asked for (npx playwright install webkit); on GitHub
// .github/workflows/browsers.yml does it all.
// One line of JSON a case; exit code 1 when a page has an error, stays silent after PLAY or goes on after STOP.
// SPDX-License-Identifier: MIT - Copyright (c) 2026 Evan (ewlusky).
import * as pw from 'playwright';
import { readFileSync, mkdirSync, existsSync } from 'node:fs';
const kind = process.env.BROWSER || 'chromium', OUT = process.env.OUT || '/tmp/browsers', ONLY = process.env.ONLY || '', SITE = process.env.SITE || 'https://evanlusky.com';
const HERE = new URL('../../public/fm1/vibes/', import.meta.url);
mkdirSync(OUT, { recursive: true });
const DEV = { desktop: { viewport: { width: 1440, height: 900 } }, iphone: pw.devices['iPhone 13'], sideways: pw.devices['iPhone 13 landscape'], ipad: pw.devices['iPad Pro 11'] };
const phones = kind !== 'firefox';                       // (Firefox has no phone emulation in Playwright)
const VIBES = { 'pikovibe-vibe': 'pikovibe', 'fmloop-vibe': 'fmloop', 'fingerpaint-vibe': 'fingerpaint' };

// every case: name, address, device, the test build put in place of the listed one or not, where PLAY is
const cases = [];
for (const [fw, id] of Object.entries(VIBES)) for (const test of [false, true]) for (const d of phones ? ['desktop', 'iphone', 'ipad'] : ['desktop']) {
  const stage = fw === 'pikovibe-vibe' && d !== 'iphone';
  cases.push({ name: `${id}${test ? '-test' : ''}-${d}`, fw, id, d, test, stage, url: `https://play.thefirmwarehub.com/?fw=${fw}${d === 'iphone' && fw === 'pikovibe-vibe' ? '&stage=0' : ''}` });
}
// two Vibes of other makers beside them: what this machine does to anybody's sound
for (const fw of ['echofield-vibe', 'obervave']) cases.push({ name: `other-${fw}-desktop`, fw, d: 'desktop', url: `https://play.thefirmwarehub.com/?fw=${fw}&stage=0`, other: true });
for (const p of ['vibes', 'native']) for (const d of phones ? ['desktop', 'iphone', 'sideways', 'ipad'] : ['desktop']) cases.push({ name: `site-${p}-${d}`, site: true, d, url: `${SITE}/fm1/${p}/` });

const browser = await pw[kind].launch(kind === 'chromium' ? { args: ['--autoplay-policy=document-user-activation-required'] } : kind === 'firefox' ? { firefoxUserPrefs: { 'media.autoplay.default': 1 } } : {});
console.log(`${kind} ${browser.version()}`);
let bad = 0;
for (const c of cases.filter((c) => c.name.includes(ONLY))) {
  const ctx = await browser.newContext({ ...DEV[c.d], ...(c.d === 'desktop' ? {} : { deviceScaleFactor: 1 }) });
  const page = await ctx.newPage(), errs = [], logs = [];
  page.on('pageerror', (e) => errs.push(String(e.message || e).slice(0, 200)));
  page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text().slice(0, 160)); });
  await page.route(/matomo|cloudflareinsights|stats\.php/, (r) => r.abort());
  const o = { case: c.name };
  try {
    if (c.site) await site(page, c, o); else await play(page, c, o);
  } catch (e) { o.failed = String(e.message || e).slice(0, 300); }
  await page.screenshot({ path: `${OUT}/${c.name}.jpg`, type: 'jpeg', quality: 60 }).catch(() => {});
  if (errs.length) o.errors = errs;
  if (logs.length) o.console = logs.slice(0, 5);
  const wrong = !!(o.failed || errs.length || (c.site ? o.wider > 0 || o.stuck : !c.other && (o.level < -45 || o.after > -60)));
  if (wrong) { bad++; o.WRONG = true; }
  console.log(JSON.stringify(o));
  await ctx.close();
}
await browser.close();
process.exit(bad ? 1 : 0);

async function play(page, c, o) {
  if (c.test) {
    const f = new URL(`${c.id}-test/${c.id}.wasm`, HERE); if (!existsSync(f)) throw new Error('no ' + f.pathname);
    await page.route(new RegExp(`/firmware/${c.fw}\\.wasm`), (r) => { o.served = (o.served || 0) + 1; r.fulfill({ status: 200, contentType: 'application/wasm', body: readFileSync(f) }); });
  }
  await page.addInitScript(() => {
    const t = window.__t = { an: null, put: 0 }, oc = AudioNode.prototype.connect, pi = CanvasRenderingContext2D.prototype.putImageData;
    AudioNode.prototype.connect = function (dst, ...rest) {
      const r = oc.call(this, dst, ...rest);
      if (dst instanceof AudioDestinationNode && !t.an) { const an = this.context.createAnalyser(); an.fftSize = 32768; oc.call(this, an); t.an = an; t.ctx = this.context; }
      return r;
    };
    CanvasRenderingContext2D.prototype.putImageData = function (...a) { if (a[0].width >= 480) t.put++; return pi.apply(this, a); };
  });
  const lev = () => page.evaluate(() => {
    const t = window.__t; if (!t.an) return { db: -200, state: 'none' };
    const b = new Float32Array(t.an.fftSize); t.an.getFloatTimeDomainData(b); let e = 0, p = 0; for (const v of b) { e += v * v; p = Math.max(p, Math.abs(v)); }
    const n = window.__vibe && window.__vibe.node, ring = n && n.ringStats ? n.ringStats() : null;
    return { db: +(10 * Math.log10(e / b.length + 1e-20)).toFixed(1), peak: +p.toFixed(2), state: t.ctx.state, hz: t.ctx.sampleRate, at: t.ctx.currentTime, put: t.put, ring, now: performance.now() };
  });
  const t0 = Date.now();
  await page.goto(c.url, { waitUntil: 'load', timeout: 60000 });
  await page.waitForFunction(() => window.__t.put > 3, null, { timeout: 40000 });
  o.pictureAfterMs = Date.now() - t0;
  await page.waitForTimeout(3000);
  o.isolated = await page.evaluate(() => self.crossOriginIsolated && typeof SharedArrayBuffer !== 'undefined');
  const touch = c.d !== 'desktop';
  const press = async (l) => {
    if (c.stage) {
      // (PIKOVIBE's PLAY on its 960 x 540 stage: the listed version has it elsewhere than the test build)
      const b = await page.locator('#stagebox canvas').first().boundingBox(), x = b.x + (c.test ? 545 : 603) * b.width / 960, y = b.y + 456 * b.height / 540;
      if (l === 'STOP') { await page.keyboard.press('Space').catch(() => {}); return; }
      if (touch) await page.touchscreen.tap(x, y); else { await page.mouse.move(x, y); await page.mouse.down(); await page.waitForTimeout(60); await page.mouse.up(); }
      return;
    }
    const b = page.locator(`[aria-label="${l}"]`).first();
    if (touch) await b.tap({ timeout: 5000 }); else await b.click({ timeout: 5000 });
  };
  await press('PLAY');
  await page.waitForTimeout(4000);
  const a = await lev(), levels = []; let peak = 0;
  for (let i = 0; i < 12; i++) { await page.waitForTimeout(700); const l = await lev(); levels.push(l.db); peak = Math.max(peak, l.peak); }
  const b = await lev(), s = (b.now - a.now) / 1000;
  o.level = Math.max(...levels); o.quietest = Math.min(...levels); o.peak = peak; o.hz = b.hz; o.state = b.state;
  o.clock = +((b.at - a.at) / s).toFixed(3);              // (1: the sound's clock runs as fast as the time)
  o.pictures = +((b.put - a.put) / s).toFixed(1);
  if (b.ring) { o.ring = b.ring; o.shortBlocks = b.ring.short - a.ring.short; }
  await page.screenshot({ path: `${OUT}/${c.name}-playing.jpg`, type: 'jpeg', quality: 60 });
  await press('STOP');
  await page.waitForTimeout(5000);
  o.after = (await lev()).db;
}

async function site(page, c, o) {
  const failed = [];
  page.on('requestfailed', (r) => { if (!/matomo|cloudflareinsights/.test(r.url())) failed.push(r.url().slice(-80) + ' ' + (r.failure() || {}).errorText); });
  page.on('response', (r) => { if (r.status() >= 400) failed.push(r.status() + ' ' + r.url().slice(-80)); });
  await page.goto(c.url, { waitUntil: 'load', timeout: 60000 });
  const h = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < h; y += 700) { await page.evaluate((v) => window.scrollTo(0, v), y); await page.waitForTimeout(60); }
  o.wider = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  if (failed.length) o.requests = failed.slice(0, 6);
  // every video of the page: it opens, it has a picture, and it plays when it is asked to (without sound here)
  o.videos = await page.evaluate(async () => {
    const out = [];
    for (const v of document.querySelectorAll('video')) {
      v.scrollIntoView({ block: 'center' }); v.muted = true; let err = '';
      try { await Promise.race([v.play(), new Promise((_, n) => setTimeout(() => n(new Error('play() did not answer in 12 s')), 12000))]); } catch (e) { err = String(e.message || e).slice(0, 100); }
      for (let i = 0; i < 40 && !err && !(v.currentTime > 0.5); i++) await new Promise((r) => setTimeout(r, 250));   // (it loads first)
      out.push({ src: (v.currentSrc || v.src).split('/').slice(-2).join('/'), w: v.videoWidth, s: Math.round(v.duration), at: +v.currentTime.toFixed(1), err: err || (v.error && v.error.code) || undefined });
      v.pause();
    }
    return out;
  });
  o.stuck = o.videos.some((v) => !(v.at > 0.2) || !v.w);
  await page.evaluate(() => { const t = document.querySelector('#tests'); if (t) t.scrollIntoView(); });
  await page.waitForTimeout(300);
}
