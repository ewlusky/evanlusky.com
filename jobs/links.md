role: worker
give: jobs/links-check.py, test/test_packages.py, index.html, arcade.html, public/fm1/vibes/index.html, public/atelier/index.html, public/atelier/atelier.css, public/atelier/manifest.webmanifest, src/site/resumeInterface.ts
edit: test/test_links.py
check: python jobs/links-check.py
tries: 3
minutes: 25
---
Write test/test_links.py: does everything exist that this site's own files name? It takes the site's folder as its one
argument, or the repo it is in without one, prints every fault as "FILE: LINK: what is wrong" with the file's path from
that folder, and ends with exit code 1 when there is one, else 0. Python 3.9 or newer, only the standard library, in the
manner of test/test_packages.py. The site has two parts: `index.html` and `arcade.html` with `src/` in the root (Vite
builds them), and `public/`, which is served as it is from `/`.

What it looks at:
- pages (`*.html` in the root and anywhere in `public/`): `href`, `src` and `poster` in any quotes, `url(...)` in style
  elements and attributes, and imports in module scripts. Not what stands in a comment or inside a script's own text.
- `*.js` in `public/`: `import ... from`, `import '...'` and `export ... from` with a path that begins with `./`, `../` or
  `/`. Not in comments.
- `*.css` in `public/`: `url(...)`. `*.webmanifest` in `public/`: `start_url` and the icons.

How a link is read:
- Other sites, `mailto:` and `data:` are left alone. `?...` is cut off, `%20` is a space.
- `/x` is `public/x`, or `x` in the root. Any other path starts at the folder of the file that names it. A folder means the
  `index.html` in it, `/` the one in the root, and `/arcade` means `arcade.html`.
- Letters count: `Clip.mp4` is not `clip.mp4`, also on a computer that doesn't care.
- `#place` must be an `id`, or the `name` of an `a`, on the page it leads to. On the two pages in the root it may also be an
  id that a script in `src/` writes (`id="place"` in a `.ts` file).

jobs/links-check.py tries it on small made-up sites with one fault each, on a sound one, and on this site, which is
sound. Done means that check passes and nothing in the test knows those sites.
