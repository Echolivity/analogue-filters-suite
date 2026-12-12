"""Gate: the load-time re-send must not toggle any on/off switch.

live.thisdevice -> [t b] bangs every control once so it re-sends its value. A bang into a toggle-mode live.text flips
it: in Live 12.4.15 (12 Dec 2026) every on/off switch came up inverted on a fresh load and inverted again on reopening a
saved Set. Each toggle must instead be re-sent through its own [i <initial>] store."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(os.path.join(ROOT, "build", "device", "DubFilter.maxpat")))["patcher"]
B = {b["box"]["id"]: b["box"] for b in P["boxes"]}
L = [l["patchline"] for l in P["lines"]]
fails = []
def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok: fails.append(name)

src = [i for i, b in B.items() if b.get("text", "").startswith("live.thisdevice")]
trig = [l["destination"][0] for l in L if l["source"] == [src[0], 0] and B[l["destination"][0]].get("text") == "t b"][0]
toggles = {i: b for i, b in B.items() if b["maxclass"] == "live.text" and b.get("mode", 0) == 1}
bangs = {i: b for i, b in B.items() if b["maxclass"] in ("live.dial", "live.tab", "live.menu", "live.numbox")}
check(f"no toggle-mode live.text is banged by the load trigger ({len(toggles)} toggles)",
      not [l for l in L if l["source"][0] == trig and l["destination"][0] in toggles])
for i, b in sorted(toggles.items(), key=lambda kv: kv[1]["saved_attribute_attributes"]["valueof"]["parameter_longname"]):
    name = b["saved_attribute_attributes"]["valueof"]["parameter_longname"]
    init = int(b["saved_attribute_attributes"]["valueof"]["parameter_initial"][0])
    stores = [l["source"][0] for l in L if l["destination"] == [i, 0] and B[l["source"][0]].get("text") == f"i {init}"]
    ok = len(stores) == 1 and [trig, 0] in [l["source"] for l in L if l["destination"] == [stores[0], 0]] \
        and {"source": [i, 0], "destination": [stores[0], 1]} in L
    check(f"{name}: re-sent from [i {init}], which stores the switch's own value", ok)
check(f"knobs, tabs and menus are still re-sent by the load bang ({len(bangs)})",
      all(any(l["source"][0] == trig and l["destination"][0] == i for l in L) for i in bangs if B[i].get("parameter_enable", 1)))
n = len(toggles) + 2
print(f"{n - len(fails)}/{n} load-init checks pass")
sys.exit(1 if fails else 0)
