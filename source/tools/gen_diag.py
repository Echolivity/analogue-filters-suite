"""gen~ compile diagnostics: minimal Max for Live audio effects, each holding one gen~ codebox, to find which construct
Max's gen compiler rejects ("gen2.dsp.Model:1455: assertion failed"). Each device is just plugin~ -> gen~ -> plugout~;
gen~ compiles when the device loads, and the Max Console shows the result.

Usage: python3 tools/gen_diag.py <out_dir>"""
import json, os, re, struct, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)


def io_counts(code):
    ins = max([int(x) for x in re.findall(r"\bin(\d+)\b", code)] or [1])
    outs = max([int(x) for x in re.findall(r"\bout(\d+)\b", code)] or [1])
    return max(ins, 2), max(outs, 2)


def device(code, title):
    ni, no = io_counts(code)
    inner, lines = [], []
    for i in range(ni):
        inner.append({"box": {"id": f"gi{i}", "maxclass": "newobj", "text": f"in {i + 1}", "numinlets": 0, "numoutlets": 1,
                              "outlettype": [""], "patching_rect": [20 + 60 * i, 20, 40, 22]}})
        lines.append({"patchline": {"source": [f"gi{i}", 0], "destination": ["cb", i]}})
    inner.append({"box": {"id": "cb", "maxclass": "codebox", "code": code, "fontface": 0, "fontname": "<Monospaced>",
                          "fontsize": 11.0, "numinlets": ni, "numoutlets": no, "outlettype": [""] * no,
                          "patching_rect": [20, 60, 600, 400]}})
    for o in range(no):
        inner.append({"box": {"id": f"go{o}", "maxclass": "newobj", "text": f"out {o + 1}", "numinlets": 1, "numoutlets": 0,
                              "patching_rect": [20 + 50 * o, 480, 40, 22]}})
        lines.append({"patchline": {"source": ["cb", o], "destination": [f"go{o}", 0]}})
    gen = {"id": "gen", "maxclass": "newobj", "text": "gen~", "numinlets": ni, "numoutlets": no, "outlettype": ["signal"] * no,
           "patching_rect": [30, 120, 300, 22],
           "patcher": {"fileversion": 1, "appversion": {"major": 8, "minor": 6, "revision": 2, "architecture": "x64", "modernui": 1},
                       "classnamespace": "dsp.gen", "rect": [100, 100, 900, 700], "boxes": inner, "lines": lines}}
    boxes = [{"box": {"id": "pin", "maxclass": "newobj", "text": "plugin~", "numinlets": 2, "numoutlets": 2,
                      "outlettype": ["signal", "signal"], "patching_rect": [30, 60, 60, 22]}},
             {"box": gen},
             {"box": {"id": "pout", "maxclass": "newobj", "text": "plugout~", "numinlets": 2, "numoutlets": 0,
                      "patching_rect": [30, 200, 60, 22]}},
             {"box": {"id": "lbl", "maxclass": "comment", "text": title, "presentation": 1, "presentation_rect": [8, 8, 280, 40],
                      "patching_rect": [30, 20, 400, 22], "numinlets": 1, "numoutlets": 0, "linecount": 3}}]
    pl = [{"patchline": {"source": ["pin", 0], "destination": ["gen", 0]}},
          {"patchline": {"source": ["pin", 1], "destination": ["gen", 1]}},
          {"patchline": {"source": ["gen", 0], "destination": ["pout", 0]}},
          {"patchline": {"source": ["gen", 1], "destination": ["pout", 1]}}]
    P = {"patcher": {"fileversion": 1, "appversion": {"major": 8, "minor": 6, "revision": 2, "architecture": "x64", "modernui": 1},
                     "classnamespace": "box", "rect": [60, 80, 900, 600], "openrect": [0, 0, 300, 169], "openinpresentation": 1,
                     "devicewidth": 300.0, "boxes": boxes, "lines": pl, "dependency_cache": [], "autosave": 0}}
    payload = json.dumps(P, indent=1).encode("utf-8") + b"\n\x00"
    return b"ampf" + struct.pack("<I", 4) + b"aaaa" + b"meta" + struct.pack("<I", 4) + b"\x00\x00\x00\x00" + \
        b"ptch" + struct.pack("<I", len(payload)) + payload


def unloop(code):
    """Every for-loop becomes a single pass (compile test only: not the same DSP)."""
    out = re.sub(r"for \((\w+) = 0; \1 < [^;]+; \1 \+= 1\) \{", lambda m: f"{m.group(1)} = 0;\n\tif (1) {{", code)
    return out


def funcs_first(code):
    """Move top-level Param / History declarations after the function definitions (the first fix)."""
    lines = code.split("\n")
    decl = [l for l in lines if re.match(r"^(Param|History|Buffer|Data|Delay)\b", l)]
    rest = [l for l in lines if not re.match(r"^(Param|History|Buffer|Data|Delay)\b", l)]
    depth, first_stmt = 0, len(rest)
    for i, l in enumerate(rest):
        st = l.strip()
        if depth == 0 and st and not st.startswith("//") and not re.match(r"^\w+\([^)]*\)\s*\{", st):
            first_stmt = i
            break
        depth += l.count("{") - l.count("}")
    return "\n".join(rest[:first_stmt] + decl + rest[first_stmt:])


def v15_code():
    P = json.load(open(os.path.join(SRC, "tests", "baseline", "DubFilter_v1.5.maxpat")))

    def walk(bs):
        for b in bs:
            yield b["box"]
            if "patcher" in b["box"]:
                yield from walk(b["box"]["patcher"]["boxes"])
    return next(b["code"] for b in walk(P["patcher"]["boxes"]) if "code" in b)


SMALL = {
    "T04_loop_variable_count_writes_history": """History h(0);
Param n(4, min=1, max=16);
for (k = 0; k < n; k += 1) {
	h = h * 0.5 + in1 * 0.5;
}
out1 = h;
out2 = in2;
""",
    "T05_loop_inside_function": """f_s(v) {
	u = v;
	for (k = 0; k < 4; k += 1) {
		ee = exp(u * 0.1);
		u = u - 0.01 * ee;
	}
	return u;
}
out1 = in1 + 0 * f_s(in1);
out2 = in2;
""",
    "T06_loop_calling_loop_function_in_if": """f_s(v) {
	u = v;
	for (k = 0; k < 4; k += 1) {
		ee = exp(u * 0.1);
		u = u - 0.01 * ee;
	}
	return u;
}
Param thr(-20, min=-50, max=0);
m = 0;
if (thr < 0) {
	lo = -80;
	hi = 0;
	for (k = 0; k < 30; k += 1) {
		mm = 0.5 * (lo + hi);
		if (f_s(mm) > thr) {
			hi = mm;
		} else {
			lo = mm;
		}
	}
	m = lo;
}
out1 = in1 + 0 * m;
out2 = in2;
""",
    "T07_multireturn_function_in_variable_loop": """f_g(a, b) {
	return a + b * 0.5, b * 0.5 + a * 0.1;
}
History s(0);
Param n(2, min=1, max=16);
y = 0;
for (k = 0; k < n; k += 1) {
	y, s = f_g(in1, s);
}
out1 = in1 + 0 * y;
out2 = in2;
""",
    "T10_T06_with_call_hoisted_out_of_if": """f_s(v) {
	u = v;
	for (k = 0; k < 4; k += 1) {
		ee = exp(u * 0.1);
		u = u - 0.01 * ee;
	}
	return u;
}
Param thr(-20, min=-50, max=0);
m = 0;
if (thr < 0) {
	lo = -80;
	hi = 0;
	for (k = 0; k < 30; k += 1) {
		mm = 0.5 * (lo + hi);
		fm = f_s(mm);
		if (fm > thr) {
			hi = mm;
		} else {
			lo = mm;
		}
	}
	m = lo;
}
out1 = in1 + 0 * m;
out2 = in2;
""",
    "T08_no_loops_passthrough": """out1 = in1;
out2 = in2;
""",
}

if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SRC, "build", "gen_diag")
    os.makedirs(out_dir, exist_ok=True)
    v16 = open(os.path.join(SRC, "build", "dubfilter.genexpr")).read()
    tests = {"T01_v15_engine": funcs_first(v15_code()), "T02_v16_engine": v16, "T03_v16_engine_without_loops": unloop(v16)}
    tests.update(SMALL)
    if len(sys.argv) > 2 and sys.argv[2] == "--round2":
        tests = {"T09_v16_engine_fixed": v16, "T10_T06_with_call_hoisted_out_of_if": SMALL["T10_T06_with_call_hoisted_out_of_if"]}
    for name, code in tests.items():
        with open(os.path.join(out_dir, name + ".amxd"), "wb") as f:
            f.write(device(code, name.replace("_", " ")))
    with open(os.path.join(out_dir, "README.txt"), "w") as f:
        f.write("""gen~ COMPILE DIAGNOSTICS

Each .amxd is a tiny audio effect holding one gen~ engine or test. gen~ compiles when the device loads.

For each file, in order T01 ... T08:
1. Clear the Max Console (open it from any Max device: Edit, then Window > Max Console; the console's Clear button).
2. Drag the .amxd onto an audio track in Live.
3. Note what the Max Console says: nothing (compiled fine), or the red error lines.
4. Delete the device and go on to the next file.

Send back one line per file, e.g.  "T01 ok", "T02 assertion failed", "T03 ok" ...
T01 and T02 contain the full engines and can take a little while to compile; the others are tiny.

T01 v1.5 engine (no loops)                  T02 v1.6 engine (as in DubFilter)
T03 v1.6 engine with every loop as one pass  T04 loop with variable count writing a History
T05 loop inside a function                   T06 loop calling a looping function, inside an if
T07 two-value function called in a loop      T08 empty passthrough (control: must compile)
Round 2: T09 v1.6 engine with the fix (no function call inside an if-condition)
         T10 T06 with the function call moved out of the if-condition
""")
    z = os.path.join(os.path.dirname(out_dir), "gen_diag.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(os.listdir(out_dir)):
            zf.write(os.path.join(out_dir, fn), os.path.join("gen_diag", fn))
    print("wrote", z, sorted(os.listdir(out_dir)))
