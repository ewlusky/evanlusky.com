// (for now) how often a Vibe's page goes down in WebKit, and when: the same visit, AGAIN times
import * as pw from 'playwright';
import { execSync } from 'node:child_process';
const fw = process.env.FW, N = +(process.env.AGAIN || 8), dev = process.env.DEV || 'iphone';
const D = dev === 'desktop' ? { viewport: { width: 1440, height: 900 } } : { ...pw.devices[dev === 'ipad' ? 'iPad Pro 11' : 'iPhone 13'], deviceScaleFactor: 1 };
const rss = () => { try { return execSync("ps -eo rss,nlwp,comm | grep -i webproc | sort -n | tail -1").toString().trim(); } catch { return ''; } };
const browser = await pw.webkit.launch(); console.log('webkit', browser.version(), fw, dev);
let down = 0;
for (let i = 0; i < N; i++) {
  const ctx = await browser.newContext(D), page = await ctx.newPage(), o = { visit: i }, t0 = Date.now(); let crashed = 0, step = 'open';
  page.on('crash', () => { crashed = Date.now(); o.crashedIn = step; });
  page.on('pageerror', (e) => { (o.errors = o.errors || []).push(String(e.message).slice(0, 160)); });
  await page.route(/matomo|cloudflareinsights/, (r) => r.abort());
  await page.addInitScript(() => { const t = window.__t = { put: 0 }, pi = CanvasRenderingContext2D.prototype.putImageData; CanvasRenderingContext2D.prototype.putImageData = function (...a) { t.put++; return pi.apply(this, a); }; });
  try {
    await page.goto(`https://play.thefirmwarehub.com/?fw=${fw}&stage=0`, { waitUntil: 'load', timeout: 60000 });
    await page.waitForFunction(() => window.__t.put > 3, null, { timeout: 40000 }); o.picture = Date.now() - t0;
    await page.waitForTimeout(3000); o.before = rss();
    step = 'PLAY'; const b = page.locator('[aria-label="PLAY"]').first(); if (dev === 'desktop') await b.click({ timeout: 5000 }); else await b.tap({ timeout: 5000 });
    const p0 = Date.now(); step = 'playing';
    for (let k = 0; k < 14 && !crashed; k++) { await page.waitForTimeout(700); o.put = await page.evaluate(() => window.__t.put); }
    o.after = rss(); if (crashed) o.sec = (crashed - p0) / 1000;
    step = 'STOP';
  } catch (e) { o.failed = String(e.message || e).slice(0, 140); }
  if (crashed) down++;
  console.log(JSON.stringify(o)); await ctx.close().catch(() => {});
}
console.log(`${fw} ${dev}: ${down} of ${N} visits went down`);
await browser.close().catch(() => {});
