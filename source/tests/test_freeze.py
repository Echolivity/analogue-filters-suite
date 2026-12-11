"""Gate: DubFilter.amxd is a frozen single file, written in the exact layout Max 9 uses.

tests/fixtures/max9_frozen_reference.amxd was frozen by Max 9 itself (Live 12.4.15, Windows,
11 Dec 2026: Edit in Max -> Freeze Device -> Save As). The writer must rebuild it byte-for-byte,
and the built device must carry every script from device/jsui unchanged."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "device"))
from amxd_freeze import freeze, unfreeze

fails = []
def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok: fails.append(name)

ref = open(os.path.join(HERE, "fixtures", "max9_frozen_reference.amxd"), "rb").read()
f = unfreeze(ref)
check("Max 9 reference: writer rebuilds it byte-for-byte",
      freeze(f[0][0], f[0][2], [(n, d) for n, _, d, _, _ in f[1:]], mdat=[m for *_, m in f]) == ref)

dev = open(os.path.join(ROOT, "build", "device", "DubFilter.amxd"), "rb").read()
check("built device is frozen (meta 7, mx@c container)", dev[20:24] == b"\x07\0\0\0" and dev[32:36] == b"mx@c")
g = unfreeze(dev)
check("first entry is the patcher (JSON, flag 17)", g[0][0] == "DubFilter.amxd" and g[0][1] == b"JSON" and g[0][3] == 17)
pat = json.loads(g[0][2].rstrip(b"\0").decode("utf-8"))
built = json.load(open(os.path.join(ROOT, "build", "device", "DubFilter.maxpat")))
check("embedded patcher equals DubFilter.maxpat", pat == built)
js_dir = os.path.join(ROOT, "device", "jsui")
src = {n: open(os.path.join(js_dir, n), "rb").read() for n in os.listdir(js_dir) if n.endswith(".js")}
emb = {n: d for n, t, d, fl, _ in g[1:] if t == b"TEXT"}
check(f"all {len(src)} scripts embedded, byte-identical", emb == src)

def refs(p, out):
    for b in p["boxes"]:
        x = b["box"]
        if x.get("maxclass") == "jsui" and x.get("filename"): out.add(x["filename"])
        if x.get("maxclass") == "newobj" and x.get("text", "").split(" ")[0] in ("js", "v8"): out.add(x["text"].split(" ")[1])
        if "patcher" in x: refs(x["patcher"], out)
    return out
used = refs(pat["patcher"], set())
check(f"every script the patch uses is embedded ({', '.join(sorted(used))})", used <= set(emb))
check("no loose .js next to the built device", not [n for n in os.listdir(os.path.join(ROOT, "build", "device")) if n.endswith(".js")])
print(f"{7 - len(fails)}/7 freeze checks pass")
sys.exit(1 if fails else 0)
