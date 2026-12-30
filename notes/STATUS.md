# Where evanlusky.com stands

Read this first. Rewrite it before you stop: it is the state, not a diary. Keep it under one screen.

## Now
- 2026-12-22: the site is live and in daily use for the FM-1 pages. This way of working (rules in CLAUDE.md, notes,
  job cards, `check.py` on every pull request) was added the same day. Before that nothing tested the site.
- `test/test_packages.py`: every firmware package and Vibe is the one its list names.
- `test/test_links.py`: every link, picture, sound, script and font that a page, script or style names is there. DeepSeek
  V4.1 Flash wrote it from `jobs/links.md`. Tried on this site too: each of its 142 links broken one at a time, all found.

- The Vibes page carries FMLOOP 2.10.5, PIKOVIBE 2.7.3 and FINGERPAINT 1.9.5, each with its video of under a minute.
  They are the files of their newest releases on GitHub: megamloop fmloop-v2.10.5 and fingerpaint v1.9.5 (27 December,
  published by the owner; both open on the big picture, with the sound unchanged) and pikovibe v2.7.4 (23 December).
  FMLOOP 2.10.4's repair (a part that improvises plays only steps the player played) is in it.
  FMLOOP's FM-1 edition has that repair since 2.6.1 (the FM-1 page, below).
- Above the three cards stands a line that asks for votes for FMLOOP in the Hub's VIBE Box Challenge. The vote closes on
  10 January 2027, 23:59 CET: take the line off after that.
- A newer build to try gets a second card (`node tools/fm1-vibe.mjs ID FOLDER --slot ID-test`, and the card by hand);
  `node tools/fm1-vibe.mjs --remove ID-test` takes it away again. There is none now.
- `tools/browsers/vibes.mjs` with `.github/workflows/browsers.yml` (Actions, browsers, Run workflow) opens the live
  Playground and these pages in Safari's and Firefox's engines, presses PLAY and STOP, listens, and plays every video.
  On 22 December everything was right in Firefox, and in Safari's engine (on Linux: as a Mac, an iPhone and an iPad) too,
  but for FINGERPAINT's page, which that engine closed in 2 of its first 6 visits. A run made to count it (12 visits each
  as a Mac and as an iPhone) closed none, FMLOOP's and PIKOVIBE's neither: taken for chance. No Mac of GitHub's came free
  for our pages that day (one job got one: two other Vibes ran there); nobody has tried a real iPhone.
- The FM-1 page carries FMLOOP 2.6.1, FINGERPAINT 1.7.1 and PIKOVIBE 4.5 (PIKOVIBE's: the next point).
  FINGERPAINT 1.7.1 (1.7 with seven repairs: kept loops of unequal length come back, PLAY stops a painted
  field) is fingerpaint's package 51327e8f, put here on the evening of 22 December after its own
  silent run on a real FM-1, and released on GitHub that night on the owner's yes (fingerpaint v1.9.4, with the VIBE's
  1.9.3 files unchanged). The card links to that release, and 1.7 stays here among the older downloads.
  FMLOOP 2.6.1 (2.6 with one repair: a part that improvises plays only steps the player played) is megamloop's package
  e477bef6, put here on the evening of 29 December after its run on a real FM-1 with the sound at zero: 19 of 19
  checks, no block late, as light as 2.6. It was released on GitHub the same evening on the owner's word (megamloop fmloop-v2.10.6, with the VIBE's 2.10.5
  files unchanged; the release's file is the one here, by its hash).
  2.6 (ca2ced81, four more drum kits; megamloop fmloop-v2.10.3) and 2.5.2 (69cae358) stay among the older downloads.
  That run's last part overloaded the FM-1 on purpose and was heard through its speaker: a block of sound that comes
  late is played at full level whatever MASTER says. The card names that limit, and no test that can overload runs on
  an FM-1 again. Nobody has played FMLOOP 2.6.1 or FINGERPAINT 1.7.1 by hand on an FM-1.
- PIKOVIBE FM-1 4.5 (with the repairs that waited in its sources) has the card and is on GitHub since 23 December,
  on the owner's yes (pikovibe v2.7.4, with the VIBE's 2.7.3 files unchanged; the release's files are the ones here,
  by their hashes): the card links to it, and 4.4 stays among the older downloads. Its package and its .rfm1 are the
  build of ewlusky/pikovibe's main fa33e54 (GitHub's own build). That
  build ran silent on a real FM-1 on 23 December, the third run of 4.5 that day: 49 of 49 checks; under a clock from
  a computer REC made its loop at 120, after changes to 126 and 174 and after the clock's STOP; no block late, the
  longest at 56 % of its time. The kit page and its kits
  (`index.json`, four .pvu) in `public/fm1/native/pikovibe/` are ewlusky/pikovibe's `fm1/tools/yours.html` and
  `fm1/kits/` files byte for byte: change them there (`fm1/tools/kitlib.py check FOLDER`). Two runs came before it that
  day: an early build (129 of 130 checks), then a build with the block's code in RAM beside one
  without (157 of 159 and 103 of 103; no block late, the longest at 59 % of its time against 73 %). The card names the
  two checks that did not pass; one was the fault this build mends (under a MIDI clock REC only armed the tape). Not
  in any run: the kit page in a browser (the kits and the scenes went to the FM-1 from a command line), and a clock
  from a sequencer or a DAW. Not tried: the .rfm1 in the RemoteFM1 app.
  The card and the question before the install say what an install costs another firmware on the same FM-1: a song
  FMLOOP saved, the loops FINGERPAINT kept, a sample bank written for AFTERGLOW, and (once a scene is saved)
  FINGERPAINT's settings.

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
