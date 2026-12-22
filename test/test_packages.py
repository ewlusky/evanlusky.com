"""Every firmware package and Vibe the site offers is there, and is the one its list says: size, SHA-256, identity.
The installer refuses a package that differs from native.json, so a wrong line means that nobody can install it."""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
bad, seen = [], 0


def identity(pkg):
    """The name inside a package: one marker byte after each of the first 20 blocks of 0x30."""
    marks = [pkg[i * 0x30 + 0x2F] for i in range(20)] if len(pkg) >= 20 * 0x30 else []
    return "".join(chr((m - i - 1) & 0xFF) for i, m in enumerate(marks) if m != 0x7D)


native = ROOT / "public/fm1/native"
for key, fw in json.loads((native / "native.json").read_text(encoding="utf-8"))["firmwares"].items():
    seen += 1
    f = native / fw["file"]
    if not f.is_file():
        bad.append("%s: %s is not there" % (key, fw["file"]))
        continue
    pkg = f.read_bytes()
    for what, is_, says in (("size", len(pkg), fw["bytes"]), ("SHA-256", hashlib.sha256(pkg).hexdigest(), fw["sha256"]),
                            ("identity", identity(pkg), fw["identity"])):
        if is_ != says:
            bad.append("%s: the %s of %s is %s, native.json says %s" % (key, what, fw["file"], is_, says))

vibes = ROOT / "public/fm1/vibes"
for slot, v in json.loads((vibes / "vibes.json").read_text(encoding="utf-8"))["vibes"].items():
    seen += 1
    for end, says in (("wasm", v["wasmBytes"]), ("zip", v["zipBytes"])):
        files = list((vibes / slot).glob("*." + end))
        if len(files) != 1:
            bad.append("%s: %d .%s files instead of one" % (slot, len(files), end))
        elif files[0].stat().st_size != says:
            bad.append("%s: %s has %d bytes, vibes.json says %d" % (slot, files[0].name, files[0].stat().st_size, says))

print("\n".join(bad) or "%d packages and Vibes are what their lists say" % seen)
sys.exit(1 if bad or not seen else 0)
