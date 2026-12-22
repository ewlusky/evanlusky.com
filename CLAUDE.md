# evanlusky.com

Evan's site. `index.html`, `arcade.html` and `src/` are a portfolio (TypeScript, Phaser, Vite). Everything in `public/`
goes live as it is: the pages of the FM-1 firmwares PIKOVIBE, FMLOOP, FINGERPAINT and AFTERGLOW with their packages, the
Vibe editions that play in a browser, and the web apps ATELIER and AFTERGLOW for iPad.

## Start here
- Read `notes/STATUS.md` first: where the work stands and what comes next. Bring it up to date before you stop.
- A decision goes into `notes/DECISIONS.md` on the day it is made, with its reason.
- Any model, from any company, should be able to pick the work up from these files alone.

## The facts
- The repo is public, and so is every file in it. A merge to `main` puts the site live within a few minutes
  (`.github/workflows/deploy.yml`, GitHub Pages).
- People install firmware from `public/fm1/native/`. Its page reads `native.json` and refuses a package whose size or
  SHA-256 differs from what is written there, so a wrong line there means that nobody can install.
- Older packages stay while a page links to them.
- `AGENTS.md` is left out of git on purpose (see `.gitignore`), as every `*.local` file and `art-src/`: notes and
  licensed art that stay on Evan's computer. That is why the rules for every model are in this file.

## Prove it works
- `python check.py`: every `test/test_*.py`. Exit code 0 is a pass. Nothing is done until this passes.
- `npm ci && npm run build` for a change to `index.html`, `arcade.html` or `src/`.
- A change to a page is looked at in a browser, at a phone's width too.
- A claim of "done" names what was run and what it printed. Say what was not checked.

## Where things are
- `public/fm1/`: the FM-1's front page; `native/` the packages and their installer, `vibes/` the browser editions,
  `companion/` and `mirror/` two tools.
- `node tools/fm1-native.mjs ID PACKAGE VERSION` puts a new firmware package in place, `node tools/fm1-vibe.mjs ID
  FOLDER` a new Vibe. They write `native.json` and `vibes.json`: don't edit those by hand.
- `public/atelier/` and `public/afterglow/` are built in ewlusky/afterglow (`ipad/`) and copied here: change them there.
- `docs/design-baseline.md`: the portfolio's protected wording and looks. `ASSETS.md`: where the art comes from.
- `notes/`: status and decisions. `jobs/`: job cards for work that goes to another model. `tools/handoff/`: the script
  that sends a card and judges the result.

## How the work is shared
- The lead model plans, decides and builds. Work that reads or writes a lot and has a check that can fail goes to a
  cheaper model: `python tools/handoff/handoff.py run jobs/NAME.md`. A script decides whether it counts, never a model.
- Not handed off: decisions, design, small edits, anything without a check, private files.
- Every change reaches `main` through a pull request. A separate AI reviews it, and the check runs on it.
- Look things up before building them, and say which source was used.

## Never
- No key, token or password in a file, a log or a chat. No client's name in the résumé.
- No firmware package or pack that isn't Evan's own work or free to pass on.
- A job that was declined is told to the owner. It is not reworded, split or handed to another model.
