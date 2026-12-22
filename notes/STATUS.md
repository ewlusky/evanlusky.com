# Where evanlusky.com stands

Read this first. Rewrite it before you stop: it is the state, not a diary. Keep it under one screen.

## Now
- 2026-12-22: the site is live and in daily use for the FM-1 pages. This way of working (rules in CLAUDE.md, notes,
  job cards, `check.py` on every pull request) was added the same day. Before that nothing tested the site.
- `test/test_packages.py`: every firmware package and Vibe is the one its list names.
- `test/test_links.py`: every link, picture, sound, script and font that a page, script or style names is there. DeepSeek
  V4.1 Flash wrote it from `jobs/links.md`. Tried on this site too: each of its 142 links broken one at a time, all found.

- The Vibes page carries FMLOOP 2.9.4, PIKOVIBE 2.6.2 and FINGERPAINT 1.8.4 (22 December: its demo's drums came all at once
  in every version before; its 60-second video is made again with the repaired demo). Their GitHub releases follow.
- The same page has a section "Test builds": FMLOOP 2.10.2, FINGERPAINT 1.9.3 and PIKOVIBE 2.7.3 (slots `fmloop-test`,
  `fingerpaint-test`, `pikovibe-test`), each with a video of under a minute (`demo.mp4`, `poster.jpg`). When one is released
  it takes the main card's place, its video too (`node tools/fm1-vibe.mjs ID FOLDER` without `--slot`), and its test card,
  its folder and its line in `vibes.json` go (`node tools/fm1-vibe.mjs --remove ID-test`).
- `tools/browsers/vibes.mjs` with `.github/workflows/browsers.yml` (Actions, browsers, Run workflow) opens the live
  Playground and these pages in Safari's and Firefox's engines, presses PLAY and STOP, listens, and plays every video.
  On 22 December everything was right in Firefox, and in Safari's engine (on Linux: as a Mac, an iPhone and an iPad) too,
  but for FINGERPAINT's page, which that engine closed in 2 of its first 6 visits. A run made to count it (12 visits each
  as a Mac and as an iPhone) closed none, FMLOOP's and PIKOVIBE's neither: taken for chance. On a real Mac the run waits
  for a free machine; nobody has tried a real iPhone.
- The FM-1 page carries FMLOOP 2.5.1, FINGERPAINT 1.7 and PIKOVIBE 4.4. All three ran silent on a real FM-1 on 22 December
  and passed; nobody has listened to them there. Their GitHub releases follow, and then FINGERPAINT's card gets its link to
  the release back (it had one to a tag that was never made).
- The three FM-1 firmwares have repairs in their sources that no package carries yet (each README's section "Since ...").
  The packages here stay the tested ones until a new version has its own number and a silent run on a real FM-1.

## Next
1. `test/test_pages.py`: every page (`index.html`, `arcade.html` and each `*.html` in `public/`) says its language, has a
   viewport and a title that no other page has, and uses no `id` twice. A page without a description is not a fault: the
   test passes, and those pages are listed here.

## Waiting on the owner
- His word for the three GitHub releases that belong to those Vibes. The site does not wait for them.
- Which of the three test builds go out: nobody has listened to them yet. Both sets of releases lie ready on his PC.

## Not verified
- Links to other sites are not tested. Whether a page works in a browser is tested only when somebody starts the browser
  check.
