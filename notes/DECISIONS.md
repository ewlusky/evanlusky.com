# Decisions

Newest first. One entry a decision: the date, what was decided, why, and who decided. An entry is never rewritten:
a decision that changes gets a new entry that names the old one.

## 2026-12-29: FMLOOP FM-1 2.6.1 takes the card and is on GitHub as megamloop fmloop-v2.10.6
The owner asked for it in the project's chat: "do the test for FMLOOP then merge and release". 2.6.1 is 2.6 with the
repair of IMPROVISE that the VIBE edition has since 2.10.4, and it passed its run on a real FM-1 that evening. The
release carries the VIBE's 2.10.5 files unchanged beside the FM-1 package, because the Hub reads only a repository's
newest release. The card also names a limit the run showed and that is not mended: a loop filled almost to its 512
notes with IMPROVISE at 10 makes blocks of sound late, and on the built-in speaker a late block comes at full level
whatever MASTER says. The owner heard exactly that part of the run, so a test that can overload the FM-1 is run in the
emulator only from now on. Decided by the owner (the release) and by the lead model (the card's words, the rule).

## 2026-12-28: The Vibes page asks for votes for FMLOOP until 10 January
The public vote of the Hub's VIBE Box Challenge is open, with three votes an account. The line names FMLOOP alone, because
one person can win only one box and one ask is easier to follow than three. The page's builds of FMLOOP and FINGERPAINT
became 2.10.5 and 1.9.5 with it, the files the owner released on GitHub on 27 December. Decided by the owner, who saw the
line word for word.

## 2026-12-26: FMLOOP VIBE 2.10.4 is on GitHub as megamloop fmloop-v2.10.4
The owner said yes on a card that asked about this release by name. A part that improvises joined notes that the player
had never played in a row, against what the manual says; 2.10.4 mends it, and the Hub's contest, which takes entries until
27 December, counts the last version. The release carries the FM-1 edition 2.6 unchanged beside the VIBE's files,
because the Hub reads only a repository's newest release. The Vibes page had the same files some hours before the
release: a tested repair, about to be released, may take the main card. Decided by the owner; the page first, by the
lead model.

## 2026-12-23: PIKOVIBE FM-1 4.5 is on GitHub as pikovibe v2.7.4
The owner said yes on a card that asked about this release by name. The release carries the VIBE's 2.7.3 files
unchanged beside the FM-1 package and its .rfm1, because the Hub reads only a repository's newest release. The card
here links to it now (it took the card first: see "PIKOVIBE FM-1 4.5 takes the card before its GitHub release").
Decided by the owner.

## 2026-12-23: PIKOVIBE's card says that an install costs FINGERPAINT its kept loops and AFTERGLOW its bank
FINGERPAINT's and AFTERGLOW's cards said it already; PIKOVIBE's card and the question before its install named only
FMLOOP's song. The sources say why: PIKOVIBE's image reaches to 0xD4D58 in the flash, FINGERPAINT keeps its two copies
of the loops at 0xB3000 and 0xC7000, and a scene saved in PIKOVIBE is written where FINGERPAINT keeps its settings. On
a real FM-1 what FINGERPAINT had kept (16 bytes, with no loop in it) read 0 bytes after the PIKOVIBE installs of 23
December. That AFTERGLOW's bank goes is taken from AFTERGLOW's own card, not looked up in its sources. Whoever installs
should read it on the card they install from, with the way to save the song and the loops first. Decided by the lead
model.

## 2026-12-23: PIKOVIBE FM-1 4.5 takes the card before its GitHub release
4.5 carries the repairs that waited in PIKOVIBE's sources since 4.4 and what was built after it (ready-made kits, the
saves on a computer, the block's code in RAM), and whoever installs from this page should get them. It passed the
bench and the simulator, and its builds ran silent on a real FM-1 three times, the last the package itself; the card says what those runs
were of, what they found and what they did not try. The card says that GitHub's release is still 4.4 until the owner says yes to
publishing, and 4.4 stays among the older downloads. The same way FINGERPAINT 1.7.1 went on 22 December. Decided by the
lead model.

## 2026-12-22: FINGERPAINT FM-1 1.7.1 is on GitHub as fingerpaint v1.9.4
The owner said yes that night, on a card that asked about this release by name. The release carries the VIBE's 1.9.3
files unchanged beside the FM-1 package, because the Hub reads only a repository's newest release. The card here links
to it now (it took the card first: see "FINGERPAINT FM-1 1.7.1 takes the card before its GitHub release"). Decided by
the owner.

## 2026-12-22: test builds of the Vibes stand on the Vibes page, in a section of their own
So the owner can try one from any device before it is released, and nobody takes it for the version in the contest. A test
build never takes the main card's place: that card carries what is released or about to be. Decided by the lead model.

## 2026-12-22: the rules are in CLAUDE.md, not AGENTS.md
`.gitignore` keeps AGENTS.md out of this public repo: it holds planning notes on Evan's computer. A committed AGENTS.md
would publish them or overwrite his. OpenCode and the hand-off script read CLAUDE.md when no AGENTS.md is in git. Decided
by the lead model when the project was set up.

## 2026-12-22: work the homebase way
The lead model plans and builds, cheaper models do bulk work that a script checks, and the state lives in this repo
so that no single AI company or chat holds it. Set up by the lead model as the first use of the kit outside the project that
made it, at the owner's request.

## 2026-12-22: FINGERPAINT FM-1 1.7.1 takes the card before its GitHub release
It is 1.7 with repairs only, and one of them loses kept loops: whoever installs from this page should get the mended
package. It passed the bench, the simulator and its own silent run on a real FM-1 first, as every package here does. The
card says that GitHub's release is still 1.7 until the owner says yes to publishing, and 1.7 stays among the older
downloads. FMLOOP 2.5.2 went the same way that evening. Decided by the lead model.
