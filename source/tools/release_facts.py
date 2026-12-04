"""Release facts, generated from the actual build: version, parameter count, jsui dependencies, model catalogue,
oversampling options and test results. Rewrites the marked blocks in the release documentation so the numbers
cannot drift from what was built and tested.

  python3 tools/release_facts.py --write   rewrite the blocks (build.sh does this after the tests)
  python3 tools/release_facts.py --check   exit 1 if any block is out of date

A block is everything between <!-- facts:NAME --> and <!-- /facts:NAME --> in README.md, docs/INSTALL.md or
docs/V1.6_ENGINE.md. Facts also go to docs/RELEASE_FACTS.json."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(SRC, "device"))
from catalog import LP_ITEMS, HP_ITEMS, CHAR_LP, CHAR_HP, BP_ITEMS  # noqa: E402


def load(p):
    with open(p) as f:
        return json.load(f)


def params_of(maxpat):
    boxes = [b["box"] for b in load(maxpat)["patcher"]["boxes"]]
    out = {}
    for b in boxes:
        if b.get("parameter_enable"):
            v = b.get("saved_attribute_attributes", {}).get("valueof", {})
            out[b.get("varname")] = v
    return boxes, out


def facts():
    boxes, P = params_of(os.path.join(SRC, "build", "device", "DubFilter.maxpat"))
    _, P15 = params_of(os.path.join(SRC, "tests", "baseline", "DubFilter_v1.5.maxpat"))
    jsui = sorted({b["filename"] for b in boxes if b.get("maxclass") == "jsui" and b.get("filename")})
    val = load(os.path.join(SRC, "docs", "validation", "results.json"))["summary"]
    v16 = load(os.path.join(SRC, "build", "v16_results.json"))["results"]
    ui = load(os.path.join(SRC, "build", "ui_results.json"))
    fs4 = next(r for r in v16 if r["name"].startswith("fs/4 sweep: all"))
    added = [P[k].get("parameter_longname", k) for k in P if k not in P15]
    hi = P.get("os_hi", {}).get("parameter_enum") or next(
        (v.get("parameter_enum") for v in P.values() if v.get("parameter_longname") == "High Oversampling"), [])
    lo = next((v.get("parameter_enum") for v in P.values() if v.get("parameter_longname") == "Oversampling"), [])
    envf = sorted({v.get("parameter_longname") for v in P.values() if str(v.get("parameter_longname", "")).startswith("EnvF")})
    return dict(
        version=open(os.path.join(ROOT, "VERSION")).read().strip(),
        parameters=len(P), parameters_v15=len(P15), parameters_added_v16=len(added), parameters_added_names=added,
        jsui_files=jsui,
        lpf_models=[i[3:] for i in LP_ITEMS], hpf_models=[i[3:] for i in HP_ITEMS], bpf_models=[i[3:] for i in BP_ITEMS],
        character_lpf=CHAR_LP, character_hpf=CHAR_HP,
        oversampling=lo, high_oversampling=hi,
        envelope_filter_controls=len(envf),
        dsp_checks=dict(total=val["total"], passed=val["passed"]),
        v16_checks=dict(total=len(v16), passed=sum(1 for r in v16 if r["ok"])),
        ui_checks=dict(total=len(ui), passed=sum(1 for r in ui if r["pass"])),
        fs4_lpf=fs4["detail"],
    )


def badge(label, msg, colour="ece4d4"):
    q = lambda t: t.replace("-", "--").replace("_", "__").replace(" ", "%20").replace("/", "%2F")
    return f'  <img alt="{label}" src="https://img.shields.io/badge/{q(label)}-{q(msg)}-{colour}?style=flat-square&labelColor=211f1d">'


def blocks(F):
    d, s, u = F["dsp_checks"], F["v16_checks"], F["ui_checks"]
    nlp, nhp, nbp = len(F["lpf_models"]), len(F["hpf_models"]), len(F["bpf_models"])
    B = {}
    B["badges"] = "\n".join([badge("Version", F["version"]), badge("DSP tests", f"{d['passed']}/{d['total']}"),
                             badge("v1.6 tests", f"{s['passed']}/{s['total']}"), badge("UI tests", f"{u['passed']}/{u['total']}")])
    B["intro_counts"] = (f"It has three filter engines with {nlp + nhp + nbp} analogue-inspired models between them "
                         f"({nlp} low-pass, {nhp} high-pass, {nbp} band-pass), which you can route in series, in parallel or both, "
                         "plus an envelope filter after the Mu-Tron III.")
    rows = ["| # | Model | LPF | HPF | Character knob |", "|---|---|:-:|:-:|---|"]
    for i, m in enumerate(F["lpf_models"]):
        hp = F["hpf_models"][i] if i < nhp else None
        hp_cell = "—" if hp is None else ("✓" if hp == m else f"✓ ({hp})")
        cap = " ".join(w if len(w) <= 2 else w.title() for w in F["character_lpf"][i].split())
        rows.append(f"| {i + 1:02d} | {m} | ✓ | {hp_cell} | {cap} |")
    B["lp_hp_table"] = "\n".join(rows)
    B["oversampling"] = (f"oversampling {' / '.join(F['oversampling'])} in the centre strip; the ENGINE strip adds "
                         f"High Oversampling ({' / '.join(F['high_oversampling'][1:])}) and Reference mode, which picks each model's "
                         "minimum factor for the aliasing target.")
    B["flow_counts"] = (f'        LP[Low-pass<br/>{nlp} models] --- HP[High-pass<br/>{nhp} models] --- '
                        f'BP[Band-pass<br/>{nbp} models × 3 structures]')
    B["build_counts"] = (f"4. Runs the {s['total']} v1.6 engine checks and the {d['total']} DSP checks.\n"
                         "5. Builds `DubFilter.amxd` and `DubFilter.maxpat`.\n"
                         "6. Checks compatibility with every earlier release.\n"
                         f"7. Runs the {u['total']} UI checks.\n"
                         "8. Renders the previews and rewrites these release facts (`source/tools/release_facts.py`).")
    B["status"] = "\n".join([
        "| Area | State |", "|---|---|",
        f"| DSP engine | {d['passed']}/{d['total']} DSP checks and {s['passed']}/{s['total']} v1.6 engine checks pass offline, running "
        "the exact gen~ code transpiled to C. Every render that changed against v1.1–v1.5 is a documented change (see CHANGELOG). |",
        f"| Parameters | {F['parameters']} Live parameters: the {F['parameters_v15']} of v1.5 unchanged, {F['parameters_added_v16']} appended in v1.6. "
        "Every earlier parameter, connection and gen~ Param is intact against all earlier releases. |",
        f"| Interface | {u['passed']}/{u['total']} offline checks pass: structure, wiring, layout, contrast, and the jsui code run outside Max. |",
        "| **In Max / Live** | **Compiles and plays in Ableton Live 12 / Max 9** (Windows, 4 Dec 2026): the gen~ engine "
        "compiles with no errors, audio passes with the device on, and the switches, section plates, tabs and sidechain menus "
        "work. **Not yet run in Live:** the full checklists in [VALIDATION.md](docs/VALIDATION.md) and "
        "[UI_VALIDATION.md](docs/UI_VALIDATION.md): CPU, automation, preset and set recall, MIDI mapping, sample rates. |",
    ])
    js = ", ".join(f"`{j}`" for j in F["jsui_files"])
    B["install_requirements"] = (
        "- Ableton Live 12 Suite, or Live 12 Standard with the Max for Live add-on. Max 8.6+ is bundled with Live 12.\n"
        f"- The device file `DubFilter.amxd` plus its {len(F['jsui_files'])} interface scripts: {js}. Keep them in the same folder "
        "(the release ZIP has them together). A device saved with Max's **Freeze Device** embeds the scripts and is a single file.\n"
        "- No externals. The DSP is embedded in the device's gen~ object.")
    B["v16_params"] = (f"v1.6 appends {F['parameters_added_v16']} Live parameters at the end of the list "
                       f"({', '.join(F['parameters_added_names'])}). All {F['parameters_v15']} v1.5 parameters keep their ids, names and "
                       f"definitions; the device has {F['parameters']} in total.")
    runs, worst = F["fs4_lpf"].split(", worst ")
    worst = worst.replace(" dBFS", "")
    B["v16_fs4"] = (f"**fs/4 sweep, all LPF models (current build):** {nlp} models, ±100 cents around fs/4, resonance 92–100 %, "
                    f"44.1 and 48 kHz at 1x: {runs}, worst peak {float(worst):+.1f} dBFS (limit +6 dBFS).")
    return B


FILES = [os.path.join(ROOT, "README.md"), os.path.join(ROOT, "docs", "INSTALL.md"), os.path.join(ROOT, "docs", "V1.6_ENGINE.md")]


def apply(text, B):
    def rep(m):
        name = m.group(1)
        if name not in B:
            raise SystemExit(f"unknown facts block {name}")
        return f"<!-- facts:{name} -->\n{B[name]}\n<!-- /facts:{name} -->"
    return re.sub(r"<!-- facts:(\w+) -->.*?<!-- /facts:\1 -->", rep, text, flags=re.S)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    F = facts()
    B = blocks(F)
    stale = []
    for p in FILES:
        old = open(p).read()
        new = apply(old, B)
        if new != old:
            stale.append(os.path.relpath(p, ROOT))
            if mode == "--write":
                open(p, "w").write(new)
    fj = os.path.join(ROOT, "docs", "RELEASE_FACTS.json")
    js = json.dumps(F, indent=1, ensure_ascii=False) + "\n"
    if not os.path.exists(fj) or open(fj).read() != js:
        stale.append("docs/RELEASE_FACTS.json")
        if mode == "--write":
            open(fj, "w").write(js)
    if mode == "--check" and stale:
        print("release facts out of date in: " + ", ".join(stale) + " (run tools/release_facts.py --write)")
        sys.exit(1)
    print(("rewrote: " + ", ".join(stale)) if (mode == "--write" and stale) else "release facts up to date")
