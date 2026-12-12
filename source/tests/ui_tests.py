#!/usr/bin/env python3
"""v1.5 UI validation (offline). Checks what can be checked without Max/Live:
patch structure, parameter identity, sync wiring, layout, contrast, availability
rules against the DSP source, and the jsui JavaScript run through tools/jsui_sim.js.
It cannot check Max's rendering or Live's behaviour; see docs/UI_VALIDATION.md."""
import json, os, re, subprocess, sys, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "device")); sys.path.insert(0, os.path.join(ROOT, "src"))
import ui_theme as T, dyn as DYN
P = json.load(open(os.path.join(ROOT, "build/device/DubFilter.maxpat")))["patcher"]
OLD = json.load(open(os.path.join(HERE, "baseline/DubFilter_v1.4.maxpat")))["patcher"]
OLD15 = json.load(open(os.path.join(HERE, "baseline/DubFilter_v1.5.maxpat")))["patcher"]
AV = json.load(open(os.path.join(ROOT, "build/device/ui_availability.json")))
B = [b["box"] for b in P["boxes"]]; byid = {b["id"]: b for b in B}; byv = {b["varname"]: b for b in B if b.get("varname")}
L = [l["patchline"] for l in P["lines"]]
results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail)); print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))
def wired(a, b):
    return any(l["source"][0] == a and l["destination"][0] == b for l in L)
def wired_via(a, b):   # a -> (one object) -> b
    mids = {l["destination"][0] for l in L if l["source"][0] == a}
    return any(wired(m, b) for m in mids)
SIM = os.path.join(ROOT, "tools/jsui_sim.js"); JS = os.path.join(ROOT, "device/jsui")
def sim(f, w, h, args, script):
    r = subprocess.run(["node", SIM, os.path.join(JS, f), str(w), str(h), json.dumps(args), json.dumps(script)], capture_output=True, text=True)
    return json.loads(r.stdout)

# 1 parameters: same set, same definitions, same box ids as v1.4
par = lambda X: {b["box"]["id"]: (b["box"]["varname"], b["box"]["saved_attribute_attributes"]) for b in X["boxes"] if b["box"].get("parameter_enable")}
po, pn = par(OLD), par(P)
def _same_param(o_, n_):
    # v1.6: an HPF menu item renamed in place ("03 Ladder HP - ALT pole-mix" -> "03 Moog 904B HP") is index-stable
    if o_ == n_:
        return True
    if not (o_ and n_) or o_[0] != n_[0]:
        return False
    ov, nv = o_[1]["valueof"], n_[1]["valueof"]
    oe, ne = ov.get("parameter_enum", []), nv.get("parameter_enum", [])
    rest = lambda v: {k: x for k, x in v.items() if k not in ("parameter_enum", "parameter_mmax")}
    if o_[0] == "h_model":     # item 03 renamed in place
        return len(oe) == len(ne) and rest(ov) == rest(nv)
    if o_[0] == "l_model":     # item 07 (ARP 2600 4012) appended
        return ne[:len(oe)] == oe and len(ne) == len(oe) + 1 and rest(ov) == rest(nv)
    return False
check("all 79 v1.4 parameters kept: identical ids, names and definitions (v1.6 appends 23 incl. VCA Detector; HPF item 03 renamed in place, LPF item 07 appended)",
      all(_same_param(v, pn.get(i)) for i, v in po.items()) and len(pn) == 102, f"{len(pn)} parameters")
check("parameter table (Live identity): every v1.4 entry unchanged", all(P["parameters"].get(k) == v for k, v in OLD["parameters"].items()))
gc = lambda X: next(b["box"]["patcher"]["boxes"][2]["box"]["code"] for b in X["boxes"] if b["box"].get("text") == "gen~")
check("v1.6 is a DSP release: gen~ code differs from v1.5 (intended; see docs/V1.6_ENGINE.md)", gc(OLD15) != gc(P))
ol = {json.dumps(l["patchline"], sort_keys=True) for l in OLD15["lines"]}
_nb = {x["box"]["id"]: x["box"] for x in P["boxes"]}
def _toggle_resend(m):
    # v1.6.2: a load bang into a toggle-mode live.text may go if trig -> [i] -> switch replaces it (see test_load_init.py)
    pl = json.loads(m); src, dst = pl["source"], pl["destination"]
    if dst[1] != 0 or _nb.get(dst[0], {}).get("maxclass") != "live.text" or _nb[dst[0]].get("mode", 0) != 1:
        return False
    st = [l["source"][0] for l in L if l["destination"] == [dst[0], 0] and _nb[l["source"][0]].get("text", "").startswith("i ")]
    return any({"source": src, "destination": [s_, 0]} in L and {"source": [dst[0], 0], "destination": [s_, 1]} in L for s_ in st)
_gone = ol - {json.dumps(l, sort_keys=True) for l in L}
check("all v1.5 connections kept (except load bangs into on/off switches, now re-sent from a store: v1.6.2)",
      all(_toggle_resend(m) for m in _gone), f"{len(_gone)} replaced")
check("every parameter control visible in presentation", all(byid[i].get("presentation") == 1 for i in pn))

# 2 Info View text
pb = [b for b in B if b.get("parameter_enable")]
check("every parameter has annotation_name, annotation and hint", all(b.get("annotation") and b.get("annotation_name") and b.get("hint") for b in pb))
check("annotations state range/options and default", all(("Default" in b["annotation"]) for b in pb))
check("jsui controls annotated", all(b.get("annotation") for b in B if b["maxclass"] == "jsui"))

# 3 layout: bounds + no overlapping interactive controls (per edit page / chain order)
W = P["devicewidth"]
# v1.6 core + tabbed panel: an object shown by a section tab counts as visible; tabs may overlap each other,
# never the core (the filters) or another object in the same tab
_TP = os.path.join(ROOT, "build", "device", "tabs.json")
TABMAP = json.load(open(_TP)) if os.path.exists(_TP) else {"members": {}, "shown": {}}
tab_of = {v: t for t, vs in TABMAP["members"].items() for v in vs}
tab_shown = {v for vs in TABMAP["shown"].values() for v in vs}
vis = [b for b in B if b.get("presentation") and (b.get("varname") in tab_shown or not (b.get("hidden") and not b.get("varname", "").startswith("pg") and not b.get("parameter_enable")))]
oob = [b.get("varname", b["id"]) for b in vis if (r := b["presentation_rect"]) and (r[0] < 0 or r[1] < 0 or r[0] + r[2] > W + 0.01 or r[1] + r[3] > T.H + 0.01)]
check("all presented objects inside the device (w=%d, h=169)" % W, not oob, ", ".join(map(str, oob[:5])))
INTER = {"live.dial", "live.tab", "live.text", "live.menu", "live.slider", "live.routing", "live.numbox", "umenu"}
def page_of(b):
    vn = b.get("varname", "")
    if b.get("parameter_enable") and vn[:2] in ("t_", "o_", "v_", "g_") and not vn.endswith("_on"):
        return "tovg".index(vn[0])
    m = re.match(r"pg(\d)_", vn); return int(m.group(1)) if m else None
ctrls = [b for b in vis if (b["maxclass"] in INTER and not (b.get("hidden") and page_of(b) is None and b.get("varname") not in tab_shown)) or b.get("filename") == "df_button.js"]
def ov(a, b):
    r, s = a["presentation_rect"], b["presentation_rect"]
    return r[0] < s[0] + s[2] - 0.5 and s[0] < r[0] + r[2] - 0.5 and r[1] < s[1] + s[3] - 0.5 and s[1] < r[1] + r[3] - 0.5
bad = [(a.get("varname"), b.get("varname")) for a, b in itertools.combinations(ctrls, 2)
       if ov(a, b) and (page_of(a) is None or page_of(b) is None or page_of(a) == page_of(b))
       and (tab_of.get(a.get("varname")) is None or tab_of.get(b.get("varname")) is None
            or tab_of.get(a.get("varname")) == tab_of.get(b.get("varname")))]
check("no two interactive controls overlap (each section tab and edit page)", not bad, str(bad[:4]))
# v1.6 tabbed panel: narrow device; every object right of the core in exactly one tab; each tab's selector message
# hides every other tab and shows its own; CHAIN re-sends the edit page (its own page logic)
if TABMAP.get("tabs"):
    core_right = 702
    right = [b for b in B if b.get("presentation") and b["presentation_rect"][0] >= core_right and b.get("varname") not in TABMAP["selector_buttons"]
             and not (b["maxclass"] == "panel" and b["presentation_rect"][0] <= core_right)]
    untabbed = [b.get("varname", b["id"]) for b in right if b.get("varname") not in tab_of and b["presentation_rect"][0] >= core_right + 72]
    sel_ok = True
    for t in TABMAP["tabs"]:
        mt = [b["text"] for b in B if b["maxclass"] == "message" and TABMAP["shown"][t] and f"script show {TABMAP['shown'][t][0]}," in b.get("text", "") + ","]
        if not mt:
            sel_ok = False; continue
        others = {v for u, vs in TABMAP["members"].items() if u != t for v in vs}
        sel_ok &= all(f"script hide {v}" in mt[0] for v in others) and all(f"script show {v}" in mt[0] for v in TABMAP["shown"][t])
    # CHAIN re-sends the stored page: a "t b b" bangs the [int] that feeds the page selector ("sel 0 1 2 3")
    feeds = lambda i: {l["patchline"]["destination"][0] for l in P["lines"] if l["patchline"]["source"][0] == i}
    ints = [b["id"] for b in B if b.get("text") == "int" and any(byid[d].get("text") == "t i i" and any(byid[e].get("text") == "sel 0 1 2 3" for e in feeds(d)) for d in feeds(b["id"]))]
    re_sent = any(l["patchline"]["destination"][0] in ints and byid[l["patchline"]["source"][0]].get("text") == "t b b" for l in P["lines"])
    ep_hidden = next(b for b in B if b.get("varname") == "edit_page").get("hidden") == 1 and "edit_page" not in tab_shown
    jsel = all(byv[v]["maxclass"] == "jsui" for v in TABMAP["selector_buttons"] + TABMAP["page_buttons"])
    sel_ok = sel_ok and ep_hidden and jsel
    check("v1.6 core + tabbed panel: device <= 1600 px, every object right of the core belongs to one tab, each tab shows "
          "itself and hides the rest, CHAIN re-sends the edit page; both selectors are jsui buttons (a non-parameter "
          "live.tab draws no items in Live) and the v1.3 edit_page tab stays hidden",
          W <= 1600 and not untabbed and sel_ok and re_sent,
          f"width {W:.0f}, objects per tab: " + ", ".join(f"{t} {len(TABMAP['members'][t])}" for t in TABMAP["tabs"])
          + (f"; untabbed {untabbed[:4]}" if untabbed else "") + ("" if re_sent else "; edit page not re-sent"))
# chain block positions for all six orders (from the scripting messages)
blocks_ok = True
msgs = [b["text"] for b in B if b["maxclass"] == "message" and b.get("text", "").startswith("script sendbox")]
names = set(byv)
ref = {c.split()[2] for t in msgs for c in t.split(", ")}
check("scripting messages reference only existing objects", ref <= names, str(sorted(ref - names)[:5]))
for t in msgs:
    rects = {}
    for c in t.split(", "):
        f = c.split(); rects[f[2]] = list(map(float, f[4:8]))
    bgs = [rects[k] for k in rects if k.endswith("_bg")]
    for a_, b_ in itertools.combinations(bgs, 2):
        if a_[0] < b_[0] + b_[2] and b_[0] < a_[0] + a_[2]:
            blocks_ok = False
    gate = byv["blk_G_bg"]["presentation_rect"]
    if any(r[0] + r[2] > gate[0] for r in bgs):
        blocks_ok = False
check("6 chain orders: blocks never overlap each other or the gate block", blocks_ok and len(msgs) == 6)

# 4 sync wiring of custom graphics to native parameters
ordm = byv["c_order"]["id"]
for idx in DYN.PRESETS.values():
    j = byv[f"presetbtn_{idx}"]["id"]
    check(f"preset button {idx}: Chain Order -> button and button -> Chain Order", wired(ordm, j) and wired(j, ordm))
rd = byv["route_diagram"]["id"]
for vn in ("flt_route", "order_sel", "b_pos", "l_on", "h_on", "b_on"):
    check(f"routing diagram follows {vn}", wired_via(byv[vn]["id"], rd))
ag = byv["bpf_arch_glyph"]["id"]
check("arch glyph follows b_arch and b_on", wired_via(byv["b_arch"]["id"], ag) and wired_via(byv["b_on"]["id"], ag))
check("jsui displays have no outlet into the patch", all(not any(l["source"][0] == byv[v]["id"] for l in L) for v in ("route_diagram", "bpf_arch_glyph")))
check("no 'active' message sent to any control (all stay editable)", not any(re.match(r"\s*active\b", b.get("text", "")) for b in B if b["maxclass"] == "message"))

# 5 availability rules vs DSP source
bsrc = open(os.path.join(ROOT, "src/bpf.py")).read()
svf = bsrc[bsrc.index("# --- SVF ---"):bsrc.index("# --- CASCADE ---")]
casc = bsrc[bsrc.index("# --- CASCADE ---"):bsrc.index("# --- MULTIMODE ---")]
_mi = bsrc.index("# --- MULTIMODE ---"); multi = bsrc[_mi:bsrc.index("ARP 4072", _mi)]
check("DSP: SVF reads Q (_R) and not Bandwidth (_gh/_gl/_wb)", "_R" in svf and not re.search(r"_g[hl]\b|_wb", svf))
check("DSP: CASC reads Bandwidth (_gh/_gl) and Q (_R)", "_gh" in casc and "_gl" in casc and "_R" in casc)
check("DSP: MULTI reads Bandwidth (_wb), not Q (_R)", "_wb" in multi and "_R" not in multi)
check("DSP: MULTI raw gain is 1, so Compensation has no effect", "_a < 1.5 ? 1 / {p}_cn : 1)" in bsrc)
dom = lambda vn: range(int(byv[vn]["saved_attribute_attributes"]["valueof"]["parameter_mmax"]) + 1)
def ev(r, vals):
    ex = r["expr"].replace("&&", " and ")
    return bool(eval(re.sub(r"\$i(\d)", lambda m: str(vals[int(m.group(1)) - 1]), ex)))
both = all({ev(r, v) for v in itertools.product(*[dom(s) for s in r["sources"]])} == {True, False} for r in AV)
check(f"{len(AV)} availability rules: every rule reaches both states", both)
check("every availability target is a parameter control", all(byv[t].get("parameter_enable") for r in AV for t in r["targets"]))
def avail_at(vn, st):
    return all(ev(r, [st[s] for s in r["sources"]]) for r in AV if vn in r["targets"])
arch_ok = all(avail_at("b_bw", {"b_on": 1, "b_arch": a}) == (a != 0) and avail_at("b_q", {"b_on": 1, "b_arch": a}) == (a != 2)
              and avail_at("b_comp", {"b_on": 1, "b_arch": a}) == (a != 2) for a in range(3))
r = sim("df_arch.js", 62, 112, [], [["eval", "JSON.stringify([uses(0),uses(1),uses(2)])"]])
U = json.loads(r["evals"][0])
check("arch glyph 'USES' labels agree with the dimming rules and the DSP", arch_ok and [u["bw"] for u in U] == [0, 1, 1] and [u["q"] for u in U] == [1, 1, 0])
rs = open(os.path.join(ROOT, "src/routing.py")).read()
check("DSP: PARALLEL sums rt_rl, rt_rh, rt_rb; HYBRID adds only rt_rb", "rt_rl * rdl" in rs and "z{sub}_{ch} + rt_rb * rdb" in rs)
check("level dials dimmed exactly where the DSP ignores them",
      [avail_at("par_l", {"flt_route": x}) for x in range(3)] == [False, True, False] and [avail_at("par_b", {"flt_route": x}) for x in range(3)] == [False, True, True])

# 6 routing diagram: all 96 states run, topology matches the engine's flow table
flow = [b["text"][4:] for b in B if b["maxclass"] == "message" and b.get("text", "").startswith("set IN >")]
errs, mism = [], []
for route, order, bpos, lo, ho, bo in itertools.product(range(3), range(2), range(2), range(2), range(2), range(2)):
    st = [["route", route], ["order", order], ["bpos", bpos], ["lon", lo], ["hon", ho], ["bon", bo]]
    r = sim("df_routing.js", 188, 49, [], st + [["eval", "JSON.stringify(topology(S))"]])
    errs += r["errors"]
    t = json.loads(r["evals"][0])
    idx = (bpos + 2 * order) if route == 0 else (4 if route == 1 else 5 + order)
    exp = flow[idx]
    if route == 0:
        got = "IN > " + " > ".join(t["series"]) + " > OUT"
    elif route == 1:
        got = "IN > ( LP + HP + BP ) > OUT" if [x[0] for x in t["branches"]] == ["LP", "HP", "BP"] else "?"
    else:
        got = "IN > ( " + " > ".join(t["branches"][0]) + " ) + BP > OUT"
    if got != exp:
        mism.append((route, order, bpos, got, exp))
    if route == 1 and t["dry"] != (not (lo or ho or bo)):
        mism.append(("dry", lo, ho, bo))
check("routing diagram: 96 states draw without error", not errs, str(errs[:2]))
check("routing diagram topology == engine flow for all 96 states", not mism, str(mism[:3]))

# 7 button component: state matrix and click behaviour
r = sim("df_button.js", 70, 15, ["WARM_DUB", 0, "select"], [
    ["int", 3], ["eval", "state()"], ["hover", 2, 2], ["eval", "state()"], ["click", 2, 2], ["eval", "state()"], ["release", 2, 2],
    ["int", 0], ["leave"], ["eval", "state()"], ["hover", 2, 2], ["eval", "state()"], ["click", 2, 2], ["eval", "state()"], ["release", 90, 2],
    ["leave"], ["unavailable", 1], ["eval", "state()"], ["click", 2, 2], ["release", 2, 2], ["int", 3], ["eval", "state()"]])
check("button select mode: off/hover/pressed/selected/selected_hover/selected_pressed/unavailable states",
      r["evals"] == ["off", "hover", "pressed", "selected", "selected_hover", "selected_pressed", "unavailable_on", "unavailable"], str(r["evals"]))
check("button: click inside outputs its index, release outside cancels, unavailable ignores clicks", r["outlets"] == [[0, 0]] and not r["errors"], str(r["outlets"]))
r = sim("df_button.js", 40, 14, ["ON", 1, "toggle"], [["int", 0], ["click", 2, 2], ["release", 2, 2], ["eval", "state()"], ["int", 1], ["click", 2, 2], ["release", 2, 2]])
check("button toggle: requests the opposite value and waits for the parameter echo", r["outlets"] == [[0, 1], [0, 0]] and r["evals"] == ["off"])
r = sim("df_button.js", 40, 14, ["TAP", 1, "momentary"], [["click", 2, 2], ["release", 50, 50]])
check("button momentary: 1 on press, 0 on release", r["outlets"] == [[0, 1], [0, 0]])

# 8 contrast (WCAG ratio)
pairs = [("TEXT on PLATE", T.TEXT, T.PLATE, 7), ("LABEL on PLATE", T.LABEL, T.PLATE, 4.5), ("LABEL on HEADER", T.LABEL, T.HEADER, 4.5),
         ("LABEL on OFF button", T.LABEL, T.OFF, 3.5), ("TEXT_ON on AMBER", T.TEXT_ON, T.AMBER, 7), ("AMBER on PLATE", T.AMBER, T.PLATE, 4.5)]
for n, a, b, need in pairs:
    check(f"contrast {n} >= {need}:1", T.contrast(a, b) >= need, f"{T.contrast(a, b):.1f}:1")
cd = T.contrast(T.TEXT_DIM, T.PLATE)
check("unavailable labels are reduced but visible (1.8..3:1 on plate)", 1.8 <= cd < 3, f"{cd:.1f}:1")
check("unavailable arc distinct from active arc", T.contrast(T.AMBER, T.ARC_OFF) > 2.5, f"{T.contrast(T.AMBER, T.ARC_OFF):.1f}:1")

n_ok = sum(1 for _, ok, _ in results if ok)
print(f"\nUI tests: {n_ok}/{len(results)} passed")
json.dump([{"name": n, "pass": ok, "detail": d} for n, ok, d in results], open(os.path.join(ROOT, "build/ui_results.json"), "w"), indent=1)
sys.exit(0 if n_ok == len(results) else 1)
