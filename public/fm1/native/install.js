// SPDX-License-Identifier: GPL-3.0-only
// The installer of evanlusky.com/fm1/native/: writes one of Evan's FM-1 firmwares (.fwsc) to an FM-1 over Web MIDI.
// The update protocol and the package reader are fm1ota.js and fm1pkg.js from foma (github.com/konsumer/foma),
// Copyright (C) 2026 Leo Kuroshita (Hügelton Instruments), GPL-3.0-only, unchanged. The messages follow foma's page.
import { productOf, logicalImage } from './fm1pkg.js'
import { Updater } from './fm1ota.js'

const TEXT = {
  start: 'Starting',
  verify: 'Checking the package on the FM-1',
  loader: 'Switching to update mode',
  write: 'Writing. Leave the cable in.',
  reboot: 'Restarting',
  done: 'Done: the FM-1 runs it.',
  stopped: 'Stopped. Replug the USB cable and press Install again: the FM-1 stays in update mode until it is finished.',
  denied: 'MIDI (SysEx) was not allowed. Allow MIDI for this site (the icon in the address bar) and try again.',
  nomidi: 'This browser cannot talk to the FM-1. Use Chrome or Edge on a computer.',
  notfound: 'FM-1 not found. Check the USB cable (a data cable), close other apps and tabs that use MIDI, and try again.',
  model: 'The connected device is not an FM-1.',
  lost: 'The USB connection was lost. Replug it and press Install again (an install goes on where it stopped).',
  noloader: 'The FM-1 in update mode was not found. Replug the USB cable and press Install again.',
  noreturn: 'The FM-1 did not come back. Switch it off and on.',
  mismatch: 'Written, but the FM-1 reports another identity: ',
  badreq: 'The FM-1 asked for something outside the package.'
}
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const all = (sel, root = document) => [...root.querySelectorAll(sel)]
let manifest = null
let busy = false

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
    }
  }
}

async function install(card) {
  const id = card.dataset.fw
  const u = ui(card)
  card.querySelector('.confirm').hidden = true
  u.show()
  setBusy(true)
  try {
    u.status('Getting the package')
    const pkg = await packageOf(id)
    const product = productOf(pkg)
    const image = logicalImage(pkg)
    const total = 74 + Math.ceil(image.length / 512)
    const step = (k, a) => {
      u.log(`${k} ${a ?? ''}`)
      if (TEXT[k]) u.status(TEXT[k], k === 'done' ? 'ok' : '')
      if (k === 'verify') u.bar((100 * a) / total)
      if (k === 'write') u.bar(Math.min(99, (100 * (74 + a)) / total))
      if (k === 'done') u.bar(100)
    }
    const up = new Updater(await midiSysex(), (t) => u.log(t))
    u.status('Looking for the FM-1')
    const ota = await up.find((d) => /^ota-/i.test(d.model))
    if (ota) {
      ota.link.close()
      u.log('the FM-1 is in update mode: finishing the install')
      u.status(TEXT.write)
      if (await up.resume(image, step)) {
        u.bar(100)
        u.status(TEXT.done, 'ok')
      } else u.status(TEXT.stopped, 'bad')
    } else {
      await up.install(image, product, step)
    }
  } catch (e) {
    u.status((TEXT[e.code] || 'Error: ') + (TEXT[e.code] ? e.detail || '' : e.message), 'bad')
    u.log(String((e && e.stack) || e))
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
    if (!dev) throw Object.assign(new Error(TEXT.notfound), { code: 'notfound' })
    dev.link.close()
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
    out.textContent = TEXT[e.code] || 'Error: ' + e.message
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
