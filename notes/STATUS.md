# Where evanlusky.com stands

Read this first. Rewrite it before you stop: it is the state, not a diary. Keep it under one screen.

## Now
- 2026-12-22: the site is live and in daily use for the FM-1 pages. This way of working (rules in CLAUDE.md, notes,
  job cards, `check.py` on every pull request) was added the same day. Before that nothing tested the site.
- `test/test_packages.py`: every firmware package and Vibe is the one its list names.
- `test/test_links.py`: every link, picture, sound, script and font that a page, script or style names is there. DeepSeek
  V4.1 Flash wrote it from `jobs/links.md`. Tried on this site too: each of its 142 links broken one at a time, all found.

- The Vibes page carries FMLOOP 2.10.2, PIKOVIBE 2.7.3 and FINGERPAINT 1.9.3, each with its video of under a minute. All
  three are released on GitHub (22 December: pikovibe v2.7.3, megamloop fmloop-v2.10.2, fingerpaint v1.9.3).
- A newer build to try gets a second card (`node tools/fm1-vibe.mjs ID FOLDER --slot ID-test`, and the card by hand);
  `node tools/fm1-vibe.mjs --remove ID-test` takes it away again. There is none now.
- `tools/browsers/vibes.mjs` with `.github/workflows/browsers.yml` (Actions, browsers, Run workflow) opens the live
  Playground and these pages in Safari's and Firefox's engines, presses PLAY and STOP, listens, and plays every video.
  On 22 December everything was right in Firefox, and in Safari's engine (on Linux: as a Mac, an iPhone and an iPad) too,
  but for FINGERPAINT's page, which that engine closed in 2 of its first 6 visits. A run made to count it (12 visits each
  as a Mac and as an iPhone) closed none, FMLOOP's and PIKOVIBE's neither: taken for chance. No Mac of GitHub's came free
  for our pages that day (one job got one: two other Vibes ran there); nobody has tried a real iPhone.
- The FM-1 page carries FMLOOP 2.6, FINGERPAINT 1.7.1 and PIKOVIBE 4.4. PIKOVIBE's is the file of the release of
  22 December. FINGERPAINT 1.7.1 (1.7 with seven repairs: kept loops of unequal length come back, PLAY stops a painted
  field) is fingerpaint's package 51327e8f, put here on the evening of 22 December after its own
  silent run on a real FM-1; its GitHub release waits for the owner's yes (it would be v1.9.4 with the VIBE's 1.9.3
  files), and until then fingerpaint's newest release (v1.9.3) still carries 1.7, which stays here among the older
  downloads. Once it is out, the card's "not on GitHub yet" becomes the link. FMLOOP 2.6 (four more drum kits on top of 2.5.2's repairs:
  STOP is silence whatever is locked) is megamloop's package ca2ced81, put here on the evening of 22 December after
  its silent run; 2.5.2 (69cae358, same evening) stays among the older downloads. Its GitHub release waits for the
  owner's yes (it would be fmloop-v2.10.3 with the VIBE's 2.10.2 files), and until then megamloop's newest release
  (fmloop-v2.10.2) still carries 2.5.1. All three ran silent on
  a real FM-1 on 22 December and passed; nobody has listened to them there.
- PIKOVIBE's FM-1 firmware has repairs in its sources that no package carries yet (its README's section "Since ...").
  Its package here stays the tested one until a new version has its own number and a silent run on a real FM-1.

- The iPad pages carry ATELIER 0.3.6 and AFTERGLOW for iPad 0.3.2 (22 December: nineteen scales).
  They come from ewlusky/afterglow, `ipad/`, main; nobody has tried these two versions on a real iPad.

## Next
1. `test/test_pages.py`: every page (`index.html`, `arcade.html` and each `*.html` in `public/`) says its language, has a
   viewport and a title that no other page has, and uses no `id` twice. A page without a description is not a fault: the
   test passes, and those pages are listed here.

## Waiting on the owner
- Nothing for the site.

## Not verified
- Links to other sites are not tested. Whether a page works in a browser is tested only when somebody starts the browser
  check.
