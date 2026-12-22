# Job cards

One card is one bounded job for another model. Send it with

    python tools/handoff/handoff.py run jobs/NAME.md

The model gets copies of the files under `give` and nothing else, has no shell and no web, and may change only the
files under `edit`. Then `check` runs on the last commit plus those files. Exit code 0 is a pass, and the change
arrives uncommitted for the lead to read. Commit before sending: a job starts from a known state.

## A card that changes code

    role: worker
    give: src/envelope.c, src/envelope.h, test/test_envelope.py
    edit: src/envelope.c
    check: python check.py
    tries: 2
    minutes: 15
    ---
    The release stage stops one block early when its length is not a multiple of 64 samples.
    test/test_envelope.py has a failing case that shows it. Fix release() so that case passes.
    Done means the check passes and no other function in envelope.c changed.

## A card that looks for faults

    role: checker
    give: src/parser.py, docs/format.md
    ---
    src/parser.py claims to read every file that docs/format.md allows. Try to prove that wrong.
    Report each fault with the line and an input that shows it. If you find none, say what you tried.

## What makes a card work
- Name the one thing. A card that says "and also" is two cards.
- Say what done looks like in a way the check can decide.
- A result that has to be computed (a fit, a conversion) is asked for as a program, and the check runs the program.
- No check, no card: write the test first, yourself.
- `python tools/handoff/handoff.py score` shows what each model passed and what it used.
