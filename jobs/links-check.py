"""Judges test/test_links.py: on small made-up sites with one fault each, on a sound one, and on this site.
Exit code 0 when it finds every fault, names the file it is in, and complains about nothing that is sound."""
import subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "test" / "test_links.py"
PAGE = '<!doctype html>\n<html lang="en"><head><title>%s</title>\n<link rel="stylesheet" href="%s">\n</head><body>\n%s\n</body></html>\n'
SOUND = {
    "index.html": PAGE % ("Home", "/src/styles.css", '<a href="/tools/">Tools</a> <a href="/tools/#two">Two</a> <a href="#here">Here</a> <a href="#made">Made</a> <p id="here"></p>\n'
                          '<img src="/pic.png?v=2" alt=""><script type="module" src="/src/main.ts"></script><a href="/arcade">Play</a>\n'
                          '<!-- <a href="/gone.html">an old link</a> --><a href="https://example.com/x">out</a><a href="mailto:a@example.com">mail</a>'),
    "arcade.html": PAGE % ("Arcade", "/src/styles.css", '<a href="/">Home</a>'),
    "src/styles.css": "body { color: #222; background: url(/pic.png) }\n",
    "src/main.ts": "import './styles.css';\nimport './site/show';\n",
    "src/site/show.ts": "export const html = `<main id=\"made\" class=\"x\"></main>`;\n",
    "public/pic.png": "png", "public/sub dir/a.txt": "a", "public/tools/snd.mp3": "mp3", "public/tools/clip.mp4": "mp4",
    "public/tools/index.html": PAGE % ("Tools", "look.css", '<h2 id="two">Two</h2><a href="../">Up</a> <a href="other.html#three">Three</a> <a href="../sub%20dir/a.txt" download>a</a>\n'
                                       '<audio src=\'snd.mp3\'></audio><video poster="../pic.png"><source src="clip.mp4"></video><a href="?theme=dark">Dark</a>\n'
                                       '<img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" alt=""><script type="module">\nimport { a } from \'./a.js?v=3\'\na(`<a href="${a}">`)\n</script>'),
    "public/tools/other.html": PAGE % ("Other", "/tools/look.css", '<p><a name="three"></a></p><a href="/tools/index.html">Back</a>'),
    "public/tools/look.css": "@font-face { src: url('fonts/f.woff2') format('woff2') }\n.x { background: url(\"data:image/png;base64,AA\") }\n",
    "public/tools/fonts/f.woff2": "font",
    "public/tools/a.js": "import { b } from './lib/b.js'\nexport { c } from \"./lib/c.js\"\nexport const a = b\n// import { old } from './old.js'\n",
    "public/tools/lib/b.js": "export const b = 1\n", "public/tools/lib/c.js": "export const c = 1\n",
    "public/tools/app.webmanifest": '{ "name": "T", "start_url": "./", "icons": [ { "src": "../pic.png", "sizes": "9x9" } ] }\n',
}
# a name, the file that is changed, what is taken out, what is put in (None: the file itself goes), the file the test has to name
FAULTS = [
    ("a page that is gone", "index.html", 'href="/tools/"', 'href="/tool/"', "index.html"),
    ("a place that is gone on another page", "index.html", "/tools/#two", "/tools/#too", "index.html"),
    ("a place that is gone on the same page", "index.html", 'href="#here"', 'href="#there"', "index.html"),
    ("a place that no script makes any more", "src/site/show.ts", 'id="made"', 'id="mad"', "index.html"),
    ("a picture that is gone", "public/pic.png", None, None, "index.html"),
    ("a sound in single quotes", "public/tools/snd.mp3", None, None, "tools/index.html"),
    ("a film in a source element", "public/tools/clip.mp4", None, None, "tools/index.html"),
    ("a folder without an index.html", "public/tools/index.html", 'href="../sub%20dir/a.txt"', 'href="../sub%20dir/"', "tools/index.html"),
    ("a file whose name has a space", "public/sub dir/a.txt", None, None, "tools/index.html"),
    ("a style sheet that is gone", "public/tools/look.css", None, None, "tools/index.html"),
    ("a font that is gone", "public/tools/fonts/f.woff2", None, None, "look.css"),
    ("a script that a script loads", "public/tools/lib/b.js", None, None, "a.js"),
    ("a script that a script passes on", "public/tools/lib/c.js", None, None, "a.js"),
    ("a script that a page loads", "public/tools/index.html", "./a.js?v=3", "./aa.js?v=3", "tools/index.html"),
    ("an icon of the web app", "public/tools/app.webmanifest", "../pic.png", "../pix.png", "app.webmanifest"),
    ("a name in the wrong case", "public/tools/index.html", 'src="clip.mp4"', 'src="Clip.mp4"', "tools/index.html"),
]


def look(files):
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            (Path(d) / name).parent.mkdir(parents=True, exist_ok=True)
            (Path(d) / name).write_text(text, encoding="utf-8")
        return run(d)


def run(*root):
    r = subprocess.run([sys.executable, str(TEST), *root], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, (r.stdout + r.stderr).replace("\\", "/")


bad = []
code, said = look(SOUND)
if code: bad.append("the sound site: exit code %d\n%s" % (code, said[-1500:]))
for name, where, out, put, names in FAULTS:
    files = dict(SOUND)
    if out is None: del files[where]
    else:
        assert out in files[where], name
        files[where] = files[where].replace(out, put, 1)
    code, said = look(files)
    if code != 1: bad.append("%s: exit code %d instead of 1\n%s" % (name, code, said[-600:]))
    elif names not in said: bad.append("%s: found, but it doesn't name %s:\n%s" % (name, names, said[-600:]))
code, said = run()
if code: bad.append("this site: exit code %d\n%s" % (code, said[-3000:]))
print("\n\n".join(bad) or "a sound site, %d faults and this site: all right" % len(FAULTS))
sys.exit(1 if bad else 0)
