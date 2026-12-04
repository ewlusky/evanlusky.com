// SPDX-License-Identifier: GPL-3.0-only
// The installer of evanlusky.com/fm1/native/: writes one of Evan's FM-1 firmwares (.fwsc) to an FM-1 over Web MIDI.
// The update protocol and the package reader are fm1ota.js and fm1pkg.js from foma (github.com/konsumer/foma),
// Copyright (C) 2026 Leo Kuroshita (Hügelton Instruments), GPL-3.0-only. fm1pkg.js is unchanged; fm1ota.js was brought
// up to the same code as The FM-1 Firmware Hub's page carries it (its header says what changed).
import { productOf, logicalImage } from './fm1pkg.js'
import { Updater, CHOSEN } from './fm1ota.js?v=3' // (the number goes up with the file: a browser must not pair a kept copy with a new page)

const INSTALLER = 'installer 3 (2026-12-04)'

const TEXT = {
  start: 'Starting',
  verify: 'Checking the package on the FM-1',
  loader: 'Switching to update mode',
  write: 'Writing. Leave the cable in.',
  reboot: 'Restarting',
  wait: 'Waiting for the FM-1 to show up again. Some computers take about three minutes: leave the cable in',
  done: 'Done: the FM-1 runs it.',
  stopped: 'Stopped. Replug the USB cable and press Install again: the FM-1 stays in update mode until it is finished.',
  denied: 'MIDI (SysEx) was not allowed. Allow MIDI for this site (the icon in the address bar) and try again.',
  nomidi: 'This browser has no Web MIDI, so it cannot talk to the FM-1. Use Chrome or Edge on a computer, or a Web MIDI browser app on a phone.',
  notfound: 'FM-1 not found. Check the USB cable (a data cable), close other apps and tabs that use MIDI, and try again.',
  model: 'The connected device is not an FM-1.',
  lost: 'The USB connection was lost. Replug it and press Install again (an install goes on where it stopped).',
  noloader: 'The FM-1 went to update mode, but this browser does not see it there. Nothing is lost: replug the USB cable and press Install again, it goes on from here.',
  noloaderback: 'The FM-1 did not go to update mode: it restarted as ',
  foreign: 'The FM-1 is in the update mode of another firmware. Finish that update with its own installer. It reports ',
  noreturn: 'The FM-1 did not come back. Switch it off and on.',
  mismatch: 'Written, but the FM-1 reports another identity: ',
  badreq: 'The FM-1 asked for something outside the package.'
}
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const all = (sel, root = document) => [...root.querySelectorAll(sel)]
let manifest = null
let busy = false

// the MIDI ports this visitor said are their FM-1 (a port name the installer does not know), kept in this browser
const PORTS_KEY = 'fm1native.ports'
try {
  for (const n of JSON.parse(localStorage.getItem(PORTS_KEY) || '[]')) if (typeof n === 'string') CHOSEN.add(n)
} catch {
  /* no storage: the choice lasts for this visit */
}

addEventListener('beforeunload', (e) => {
  if (busy) e.preventDefault()
})

function setBusy(b) {
  busy = b
  all('button[data-act]').forEach((el) => {
    el.disabled = b
  })
}

async function midiSysex() {
  if (!navigator.requestMIDIAccess) throw Object.assign(new Error(TEXT.nomidi), { code: 'nomidi' })
  try {
    return await navigator.requestMIDIAccess({ sysex: true })
  } catch {
    throw Object.assign(new Error(TEXT.denied), { code: 'denied' })
  }
}

async function sha256(bytes) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))
  return [...d].map((b) => b.toString(16).padStart(2, '0')).join('')
}

// the package of a card, checked against the manifest: the right bytes, the right identity
async function packageOf(id) {
  const fw = manifest && manifest.firmwares && manifest.firmwares[id]
  if (!fw) throw new Error('this build is not on the page yet')
  const r = await fetch(fw.file, { cache: 'no-store' })
  if (!r.ok) throw new Error(`${fw.file}: HTTP ${r.status}`)
  const pkg = new Uint8Array(await r.arrayBuffer())
  if ((await sha256(pkg)) !== fw.sha256) throw new Error('the download is not the build this page lists (checksum). Reload the page and try again.')
  if (productOf(pkg) !== fw.identity) throw new Error(`the package says ${productOf(pkg)}, the page expects ${fw.identity}`)
  return pkg
}

function ui(card) {
  const box = card.querySelector('.progress')
  const bar = card.querySelector('progress')
  const st = card.querySelector('.status')
  const lg = card.querySelector('.log')
  return {
    show() {
      box.hidden = false
      lg.textContent = ''
      bar.value = 0
    },
    status(t, cls = '') {
      st.textContent = t
      st.className = 'status ' + cls
    },
    log(t) {
      lg.textContent += t + '\n'
    },
    bar(v) {
      bar.value = v
    },
    // the MIDI ports the installer skipped because of their names: one button each, "this is my FM-1", then again
    pick(names, again) {
      all('.pick', box).forEach((x) => x.remove())
      if (!names.length) return
      const div = document.createElement('div')
      div.className = 'pick'
      div.append(Object.assign(document.createElement('span'), { textContent: 'Is one of these your FM-1? ' }))
      for (const n of names) {
        const b = Object.assign(document.createElement('button'), { type: 'button', className: 'go', textContent: n, title: 'Ask this MIDI port if it is an FM-1 (nothing is written)' })
        b.onclick = () => {
          if (busy) return
          CHOSEN.add(n)
          try {
            localStorage.setItem(PORTS_KEY, JSON.stringify([...CHOSEN]))
          } catch {
            /* no storage */
          }
          div.remove()
          again()
        }
        div.append(b)
      }
      st.after(div)
    }
  }
}

async function install(card) {
  const id = card.dataset.fw
  const u = ui(card)
  card.querySelector('.confirm').hidden = true
  u.show()
  u.pick([])
  setBusy(true)
  let up = null
  try {
    u.status('Getting the package')
    const pkg = await packageOf(id)
    const product = productOf(pkg)
    const image = logicalImage(pkg)
    const total = 74 + Math.ceil(image.length / 512)
    let waited = 0
    const step = (k, a) => {
      // the FM-1 is out of sight after a restart: say so once it takes longer than usual, with the time running
      if (k === 'wait') {
        if (a < waited) waited = 0
        if (a >= 15) u.status(`${TEXT.wait} (${Math.floor(a / 60)}:${String(a % 60).padStart(2, '0')}).`)
        if (a - waited >= 30) u.log(`wait ${(waited = a)} s`)
        return
      }
      u.log(`${k} ${a ?? ''}`)
      if (TEXT[k]) u.status(TEXT[k], k === 'done' ? 'ok' : '')
      if (k === 'verify') u.bar((100 * a) / total)
      if (k === 'write') u.bar(Math.min(99, (100 * (74 + a)) / total))
      if (k === 'done') u.bar(100)
    }
    up = new Updater(await midiSysex(), (t) => u.log(t))
    u.log(INSTALLER + ', MIDI ports' + up.seen())
    u.status('Looking for the FM-1')
    const ota = await up.find((d) => /^ota-/i.test(d.model))
    if (ota) {
      await ota.link.close()
      u.log(`the FM-1 is in update mode (${ota.id.text}, port ${ota.name}): finishing the install`)
      u.status(TEXT.write)
      if (await up.resume(image, step)) {
        u.bar(100)
        u.status(TEXT.done, 'ok')
      } else u.status(TEXT.stopped, 'bad')
    } else {
      await up.install(image, product, step)
    }
  } catch (e) {
    const code = e.code === 'noloader' && e.detail ? 'noloaderback' : e.code
    let text = (TEXT[code] || 'Error: ') + (TEXT[code] ? e.detail || '' : e.message)
    if (code === 'noloaderback') text += '. Hold OCT− while switching it on, then press Install again.'
    u.status(text, 'bad')
    u.log(String((e && e.stack) || e))
    // not found, or lost on the way to update mode: say which MIDI ports there are, and offer the ones with other names
    if (up && (e.code === 'notfound' || e.code === 'noloader')) {
      let names = []
      try {
        const now = new Updater(await midiSysex())
        u.log('MIDI ports now' + now.seen())
        names = now.others()
      } catch {
        /* MIDI is gone: nothing to offer */
      }
      setBusy(false)
      u.pick(names, () => install(card))
      return
    }
  }
  setBusy(false)
}

// what runs on the connected FM-1 now: nothing is written
async function check(out) {
  setBusy(true)
  out.className = 'status'
  try {
    out.textContent = 'Looking for the FM-1'
    const up = new Updater(await midiSysex())
    const dev = await up.find()
    if (!dev) throw Object.assign(new Error(TEXT.notfound + up.seen()), { code: 'notfound' })
    await dev.link.close()
    const t = dev.id.text
    const mine = manifest && Object.values(manifest.firmwares || {}).find((f) => f.identity === t)
    out.textContent = /^ota-/i.test(dev.id.model)
      ? `${t}: in update mode, an install is not finished. Press Install to finish it.`
      : t === 'FM-1_000'
        ? `${t}: the USB rescue. Install a firmware.`
        : mine
          ? `${t}: ${mine.name} ${mine.version} is on this FM-1.`
          : `${t}: another firmware is on this FM-1.`
    out.className = 'status ok'
  } catch (e) {
    out.textContent = e.code === 'notfound' ? e.message : TEXT[e.code] || 'Error: ' + e.message
    out.className = 'status bad'
  }
  setBusy(false)
}

function fill(m) {
  manifest = m
  let last = ''
  for (const [id, fw] of Object.entries(m.firmwares || {})) {
    if (!/^[a-z0-9._-]+$/.test(id)) continue
    const card = document.querySelector(`.fw[data-fw="${id}"]`)
    if (!card) continue
    const set = (k, t) => all(`[data-v="${k}"]`, card).forEach((el) => (el.textContent = t))
    set('version', fw.version)
    set('size', Math.round(fw.bytes / 1024) + ' KB')
    set('identity', fw.identity)
    const abs = new URL(fw.file, location.href).href
    all('a[data-link="file"]', card).forEach((a) => {
      a.href = fw.file
      a.setAttribute('download', fw.file.split('/').pop())
    })
    all('a[data-link="try"]', card).forEach((a) => {
      a.href = 'https://joakimeriksson.github.io/fm1-emu/?package=' + encodeURIComponent(abs) + '&name=' + encodeURIComponent(fw.name)
    })
    card.classList.add('ready')
    if (fw.updated > last) last = fw.updated
  }
  const d = /^(\d{4})-(\d{2})-(\d{2})$/.exec(last)
  if (d) all('[data-v="updated"]').forEach((el) => (el.textContent = `${+d[3]} ${MONTHS[+d[2] - 1]} ${d[1]}`))
}

document.addEventListener('click', (ev) => {
  const b = ev.target.closest('button[data-act]')
  if (!b || busy) return
  const card = b.closest('.fw')
  if (b.dataset.act === 'ask') {
    card.querySelector('.confirm').hidden = false
    card.querySelector('.confirm button[data-act="install"]').focus()
  } else if (b.dataset.act === 'cancel') card.querySelector('.confirm').hidden = true
  else if (b.dataset.act === 'install') install(card)
  else if (b.dataset.act === 'check') check(document.getElementById('checkinfo'))
})

if (!navigator.requestMIDIAccess) document.getElementById('nomidi').hidden = false
fetch('native.json', { cache: 'no-cache' })
  .then((r) => (r.ok ? r.json() : null))
  .then((m) => m && fill(m))
  .catch(() => {})
