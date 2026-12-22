"""Every file, folder and place the site's own pages, scripts, styles and manifests name is there.

The site is index.html and arcade.html with src/ in the root (Vite builds them) and public/, which is
served from /. Takes the site's folder as its one argument, or the repo it is in without one. Prints
one line per fault as FILE: LINK: what is wrong, and exits 1 when there is one, else 0."""
import html as _html
import json, os, posixpath, re, sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()

FILES, DIRS = set(), {""}
for _dirpath, _dirnames, _filenames in os.walk(ROOT):
    _rel = os.path.relpath(_dirpath, ROOT)
    _rel = "" if _rel == "." else _rel.replace(os.sep, "/")
    for _d in _dirnames:
        DIRS.add(_rel + "/" + _d if _rel else _d)
    for _f in _filenames:
        FILES.add(_rel + "/" + _f if _rel else _f)


def read_text(rel):
    try:
        return (ROOT / rel).read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


faults = []


def add_fault(src_rel, raw, why):
    faults.append("%s: %s: %s" % (src_rel, str(raw).replace("\n", " ").replace("\r", " "), why))


# --- ids that scripts in src/ write into the two root pages --------------------------------------

TS_ID_RE = re.compile(r"""(?<![\w.-])id\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
TS_IDS = set()
_src = ROOT / "src"
if _src.is_dir():
    for _p in _src.rglob("*.ts"):
        try:
            _t = _p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for _m in TS_ID_RE.finditer(_t):
            _v = _m.group(1) if _m.group(1) is not None else _m.group(2)
            TS_IDS.add(_html.unescape(_v))


# --- CSS url(...) ---------------------------------------------------------------------------------

def skip_css_string(s, i):
    q = s[i]
    j, n = i + 1, len(s)
    while j < n:
        if s[j] == "\\" and j + 1 < n:
            j += 2
            continue
        if s[j] == q:
            return j + 1
        j += 1
    return n


def strip_css_comments(css):
    out, i, n = [], 0, len(css)
    while i < n:
        c = css[i]
        if c in "\"'":
            j = skip_css_string(css, i)
            out.append(css[i:j])
            i = j
            continue
        if c == "/" and i + 1 < n and css[i + 1] == "*":
            j = css.find("*/", i + 2)
            i = n if j == -1 else j + 2
            out.append(" ")
            continue
        out.append(c)
        i += 1
    return "".join(out)


def css_urls(css):
    css = strip_css_comments(css)
    out, i, n = [], 0, len(css)
    while i < n:
        c = css[i]
        if c in "\"'":
            i = skip_css_string(css, i)
            continue
        if (c in "uU" and i + 3 <= n and css[i:i + 3].lower() == "url"
                and (i == 0 or not (css[i - 1].isalnum() or css[i - 1] in "_-"))
                and (i + 3 >= n or not (css[i + 3].isalnum() or css[i + 3] in "_-"))):
            j = i + 3
            while j < n and css[j] in " \t\r\n\f":
                j += 1
            if j < n and css[j] == "(":
                j += 1
                while j < n and css[j] in " \t\r\n\f":
                    j += 1
                if j < n and css[j] in "\"'":
                    q = css[j]
                    j += 1
                    buf = []
                    while j < n:
                        ch = css[j]
                        if ch == "\\" and j + 1 < n:
                            buf.append(css[j + 1])
                            j += 2
                            continue
                        if ch == q:
                            j += 1
                            break
                        buf.append(ch)
                        j += 1
                    val = "".join(buf)
                    while j < n and css[j] != ")":
                        if css[j] in "\"'":
                            j = skip_css_string(css, j)
                        else:
                            j += 1
                else:
                    k = j
                    while j < n and css[j] != ")":
                        j += 1
                    val = css[k:j].strip()
                if j < n and css[j] == ")":
                    j += 1
                out.append(val)
                i = j
                continue
        i += 1
    return out


# --- JavaScript tokens, comments and imports -------------------------------------------------------

def js_unescape(raw):
    if "\\" not in raw:
        return raw
    out, i, n = [], 0, len(raw)
    simple = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}
    while i < n:
        c = raw[i]
        if c == "\\" and i + 1 < n:
            d = raw[i + 1]
            if d == "x" and i + 4 <= n:
                try:
                    out.append(chr(int(raw[i + 2:i + 4], 16)))
                    i += 4
                    continue
                except ValueError:
                    pass
            if d == "u" and i + 6 <= n:
                try:
                    out.append(chr(int(raw[i + 2:i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            if d == "\r":
                i += 3 if i + 2 < n and raw[i + 2] == "\n" else 2
                continue
            if d == "\n":
                i += 2
                continue
            out.append(simple.get(d, d))
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def skip_js_braces(s, j):
    n, depth = len(s), 1
    while j < n:
        c = s[j]
        if c in "\"'":
            q = c
            j += 1
            while j < n:
                if s[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if s[j] == q:
                    j += 1
                    break
                j += 1
            continue
        if c == "`":
            j = skip_template(s, j + 1)
            continue
        if c == "/" and j + 1 < n:
            if s[j + 1] == "/":
                k = s.find("\n", j + 2)
                j = n if k == -1 else k + 1
                continue
            if s[j + 1] == "*":
                k = s.find("*/", j + 2)
                j = n if k == -1 else k + 2
                continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def skip_template(s, j):
    n = len(s)
    while j < n:
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "`":
            return j + 1
        if c == "$" and j + 1 < n and s[j + 1] == "{":
            j = skip_js_braces(s, j + 2)
            continue
        j += 1
    return n


JS_REGEX_PREV_PUNC = set("([{,;:=!?&|+-*%^~<>")
JS_REGEX_PREV_IDS = {"return", "typeof", "case", "in", "of", "new", "delete", "void", "yield",
                     "await", "else", "do", "instanceof"}


def may_start_regex(toks):
    if not toks:
        return True
    k, v = toks[-1]
    if k == "punc":
        if v in "+-" and len(toks) >= 2 and toks[-2] == ("punc", v):
            return False
        return v in JS_REGEX_PREV_PUNC
    if k == "id":
        return v in JS_REGEX_PREV_IDS
    return False


def skip_regex(s, j):
    n, in_class = len(s), False
    while j < n:
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c in "\r\n":
            return j
        if c == "[":
            in_class = True
        elif c == "]":
            in_class = False
        elif c == "/" and not in_class:
            j += 1
            while j < n and s[j].isalpha():
                j += 1
            return j
        j += 1
    return n


def js_tokens(s):
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if c == "/" and i + 1 < n:
            if s[i + 1] == "/":
                j = s.find("\n", i + 2)
                i = n if j == -1 else j + 1
                continue
            if s[i + 1] == "*":
                j = s.find("*/", i + 2)
                i = n if j == -1 else j + 2
                continue
        if c in "\"'":
            q = c
            j = i + 1
            buf = []
            while j < n:
                ch = s[j]
                if ch == "\\" and j + 1 < n:
                    buf.append(ch)
                    buf.append(s[j + 1])
                    j += 2
                    continue
                if ch == q:
                    j += 1
                    break
                buf.append(ch)
                j += 1
            toks.append(("str", js_unescape("".join(buf))))
            i = j
            continue
        if c == "`":
            j = skip_template(s, i + 1)
            toks.append(("tpl", s[i:j]))
            i = j
            continue
        if c == "/":
            if may_start_regex(toks):
                j = skip_regex(s, i + 1)
                toks.append(("regex", s[i:j]))
                i = j
                continue
            toks.append(("punc", "/"))
            i += 1
            continue
        if c.isalpha() or c in "_$" or ord(c) > 127:
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] in "_$" or ord(s[j]) > 127):
                j += 1
            toks.append(("id", s[i:j]))
            i = j
            continue
        if c.isdigit():
            j = i + 1
            while j < n and (s[j].isalnum() or s[j] in "._"):
                j += 1
            toks.append(("num", s[i:j]))
            i = j
            continue
        toks.append(("punc", c))
        i += 1
    return toks


def js_imports(src):
    toks = js_tokens(src)
    found, i = [], 0
    while i < len(toks):
        kind, val = toks[i]
        if kind == "id" and val in ("import", "export"):
            if i > 0 and toks[i - 1] == ("punc", "."):
                i += 1
                continue
            nxt = toks[i + 1] if i + 1 < len(toks) else None
            if val == "import":
                if nxt is None or nxt == ("punc", "."):
                    i += 1
                    continue
                if nxt[0] == "str":
                    found.append(nxt[1])
                    i += 2
                    continue
                if nxt == ("punc", "("):
                    i += 1
                    continue
                if nxt[0] == "punc" and nxt[1] not in "{*":
                    i += 1
                    continue
                j, depth = i + 1, 0
                limit = min(len(toks), i + 200)
                while j < limit:
                    k, v = toks[j]
                    if k == "punc":
                        if v in "{[(":
                            depth += 1
                        elif v in "}])":
                            depth -= 1
                        elif depth <= 0 and v in ";=":
                            break
                    elif k == "id" and v == "from" and depth == 0:
                        if j + 1 < limit and toks[j + 1][0] == "str":
                            found.append(toks[j + 1][1])
                            j += 1
                        j += 1
                        break
                    j += 1
                i = j
                continue
            else:
                if nxt is not None and nxt[0] == "punc" and nxt[1] in "{*":
                    j = i + 2
                    if nxt[1] == "{":
                        depth = 1
                        while j < len(toks) and depth > 0:
                            k, v = toks[j]
                            if k == "punc" and v == "{":
                                depth += 1
                            elif k == "punc" and v == "}":
                                depth -= 1
                            j += 1
                    limit = min(len(toks), j + 12)
                    while j < limit:
                        k, v = toks[j]
                        if k == "punc" and v == ";":
                            break
                        if k == "id" and v == "from":
                            if j + 1 < len(toks) and toks[j + 1][0] == "str":
                                found.append(toks[j + 1][1])
                                j += 1
                            break
                        j += 1
                    i = j
                    continue
        i += 1
    return [p for p in found if p.startswith("./") or p.startswith("../") or p.startswith("/")]


# --- HTML pages ------------------------------------------------------------------------------------

def read_tag(text, start):
    n, j = len(text), start + 1
    while j < n and text[j] not in " \t\r\n/>":
        j += 1
    name = text[start + 1:j].lower()
    attrs = []
    while j < n:
        while j < n and text[j] in " \t\r\n":
            j += 1
        if j >= n:
            break
        c = text[j]
        if c == ">":
            j += 1
            break
        if c == "/":
            j += 1
            continue
        k = j
        while j < n and text[j] not in " \t\r\n=>/":
            j += 1
        aname = text[k:j].lower()
        while j < n and text[j] in " \t\r\n":
            j += 1
        aval = ""
        if j < n and text[j] == "=":
            j += 1
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j < n and text[j] in "\"'":
                q = text[j]
                j += 1
                k2 = j
                while j < n and text[j] != q:
                    j += 1
                aval = text[k2:j]
                if j < n:
                    j += 1
            else:
                k2 = j
                while j < n and text[j] not in " \t\r\n>":
                    j += 1
                aval = text[k2:j]
        if aname:
            attrs.append((aname, aval))
    return name, attrs, j


def parse_html(text):
    links, ids, names = [], set(), set()
    n, i = len(text), 0
    while i < n:
        lt = text.find("<", i)
        if lt == -1:
            break
        if text.startswith("<!--", lt):
            end = text.find("-->", lt + 4)
            i = n if end == -1 else end + 3
            continue
        if lt + 1 >= n:
            break
        nxt = text[lt + 1]
        if nxt in "!?":
            gt = text.find(">", lt + 2)
            i = n if gt == -1 else gt + 1
            continue
        if nxt == "/":
            gt = text.find(">", lt + 2)
            i = n if gt == -1 else gt + 1
            continue
        if nxt.isalpha():
            name, attrs, end = read_tag(text, lt)
            module = False
            for an, av in attrs:
                val = _html.unescape(av)
                if an in ("href", "src", "poster"):
                    links.append(val)
                elif an == "style":
                    links.extend(css_urls(val))
                elif an == "id":
                    ids.add(val)
                elif an == "name" and name == "a":
                    names.add(val)
                elif an == "type" and val.strip().lower() == "module":
                    module = True
            if name == "script":
                m = re.search(r"</script\s*>", text[end:], re.I)
                stop = end + m.start() if m else n
                if module:
                    links.extend(js_imports(text[end:stop]))
                i = end + m.end() if m else n
                continue
            if name == "style":
                m = re.search(r"</style\s*>", text[end:], re.I)
                stop = end + m.start() if m else n
                links.extend(css_urls(text[end:stop]))
                i = end + m.end() if m else n
                continue
            i = end
            continue
        i = lt + 1
    return links, ids, names


_PAGES = {}


def page_data(rel):
    if rel not in _PAGES:
        _PAGES[rel] = parse_html(read_text(rel)) if rel in FILES else ([], set(), set())
    return _PAGES[rel]


# --- reading a link and finding what it names ------------------------------------------------------

def parse_ref(raw):
    s = raw.strip()
    if s == "":
        return "", None
    if s.startswith("//"):
        return None
    if re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:", s):
        return None
    if "#" in s:
        s, frag = s.split("#", 1)
    else:
        frag = None
    if "?" in s:
        s = s.split("?", 1)[0]
    s = unquote(s)
    if frag is not None:
        frag = unquote(frag)
    return s, frag


def url_path_of(rel):
    if rel.startswith("public/"):
        return "/" + rel[7:]
    return "/" + rel


def base_dir_of(rel):
    return posixpath.dirname(url_path_of(rel)) or "/"


def resolve(src_rel, path):
    if path == "":
        if src_rel in FILES:
            return "file", src_rel
        return "fault", "there is no such file or folder"
    combined = path if path.startswith("/") else posixpath.join(base_dir_of(src_rel), path)
    dir_hint = (path.endswith("/") or path in (".", "..")
                or path.endswith("/.") or path.endswith("/.."))
    norm = posixpath.normpath(combined)
    if norm == "/":
        if "index.html" in FILES:
            return "file", "index.html"
        return "fault", "there is no index.html in the root"
    if norm == "/arcade" and "arcade.html" in FILES:
        return "file", "arcade.html"
    rel = norm[1:] if norm.startswith("/") else norm
    candidates = ["public/" + rel, rel] if rel else []
    saw_dir = None
    for cand in candidates:
        if cand in FILES:
            if dir_hint:
                continue
            return "file", cand
        if cand in DIRS:
            idx = cand + "/index.html" if cand else "index.html"
            if idx in FILES:
                return "file", idx
            if saw_dir is None:
                saw_dir = cand
    if saw_dir is not None:
        return "fault", "there is no index.html in %s/" % saw_dir
    return "fault", "there is no such file or folder"


def check_link(src_rel, raw):
    parsed = parse_ref(raw)
    if parsed is None:
        return
    path, frag = parsed
    kind, target = resolve(src_rel, path)
    if kind != "file":
        add_fault(src_rel, raw, target)
        return
    if frag and target.lower().endswith(".html"):
        _, ids, names = page_data(target)
        ok = frag in ids or frag in names
        if not ok and target in ("index.html", "arcade.html") and frag in TS_IDS:
            ok = True
        if not ok:
            add_fault(src_rel, raw, "there is no id or a name '%s' on %s" % (frag, target))


# --- every source the job names --------------------------------------------------------------------

page_rels = sorted(r for r in FILES
                   if r.lower().endswith(".html") and ("/" not in r or r.startswith("public/")))
js_rels = sorted(r for r in FILES if r.startswith("public/") and r.lower().endswith(".js"))
css_rels = sorted(r for r in FILES if r.startswith("public/") and r.lower().endswith(".css"))
manifest_rels = sorted(r for r in FILES if r.startswith("public/") and r.lower().endswith(".webmanifest"))

for rel in page_rels:
    links, _, _ = page_data(rel)
    for raw in links:
        check_link(rel, raw)

for rel in js_rels:
    for raw in js_imports(read_text(rel)):
        check_link(rel, raw)

for rel in css_rels:
    for raw in css_urls(read_text(rel)):
        check_link(rel, raw)

for rel in manifest_rels:
    try:
        data = json.loads(read_text(rel))
    except ValueError:
        faults.append("%s: (manifest): not valid JSON" % rel)
        continue
    if isinstance(data, dict):
        start = data.get("start_url")
        if isinstance(start, str):
            check_link(rel, start)
        icons = data.get("icons")
        if isinstance(icons, list):
            for icon in icons:
                if isinstance(icon, dict) and isinstance(icon.get("src"), str):
                    check_link(rel, icon["src"])

print("\n".join(faults) or "%d pages and %d scripts and styles have every link they name" %
      (len(page_rels), len(js_rels) + len(css_rels)))
sys.exit(1 if faults else 0)
