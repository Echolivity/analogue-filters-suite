<div align="center">

# DUB FILTER

### A circuit-inspired dub mixing filter for Ableton Live 12

**Shape the low end. Sweep the mids. Ride the feedback.**

<img src="docs/media/hero.png" alt="Dub Filter — full Max for Live device panel" width="100%">

<p>
  <img alt="Ableton Live 12" src="https://img.shields.io/badge/Ableton%20Live-12-f2a03a?style=flat-square&labelColor=211f1d">
  <img alt="Max for Live" src="https://img.shields.io/badge/Max%20for%20Live-gen~-f2a03a?style=flat-square&labelColor=211f1d">
  <img alt="Version" src="https://img.shields.io/badge/Version-1.6.0-ece4d4?style=flat-square&labelColor=211f1d">
  <img alt="DSP tests" src="https://img.shields.io/badge/DSP%20tests-99%2F99-ece4d4?style=flat-square&labelColor=211f1d">
  <img alt="v1.6 tests" src="https://img.shields.io/badge/v1.6%20tests-29%2F29-ece4d4?style=flat-square&labelColor=211f1d">
  <img alt="UI tests" src="https://img.shields.io/badge/UI%20tests-48%2F48-ece4d4?style=flat-square&labelColor=211f1d">
  <img alt="Live status" src="https://img.shields.io/badge/in--Live%20testing-in%20progress-6b4a24?style=flat-square&labelColor=211f1d">
</p>

[**Quick start**](#quick-start) · [The instrument](#the-instrument) · [Signal flow](#signal-flow) · [Classic moves](#classic-moves) · [Documentation](#documentation) · [Validation](#status)

</div>

---

Dub Filter is a hands-on mixing instrument for dub, built around **three filter engines and a reorderable dynamics chain**. Go from a deep resonant low-pass sweep to a sudden bass cut, a narrow band-pass accent or a screaming feedback ride — without leaving the panel.

<div align="center">

| **17 filter models** | **3 routing modes** | **3 dynamics processors** | **External sidechain** |
|:---:|:---:|:---:|:---:|
| 7 LP · 5 HP · 5 BP | Series · Parallel · Hybrid | Tube · Opto · VCA | Opto · VCA · Gate |

</div>

### Built around the sound, not a pile of presets

- **Circuit-informed filter models.** Each model has its own engine. Where schematics or published circuit analysis exist, the implementation is derived from them; low-level transfer functions match the reference circuits within 0.05 dB. Hardware fidelity is graded in the [scorecard](docs/dsp-audit/HARDWARE_FIDELITY_SCORECARD.md).
- **A real routing choice.** Run LPF, HPF and BPF in series, parallel or hybrid, with selectable BPF placement.
- **A movable colour chain.** Reorder TUBE, OPTO and VCA in any of six permutations, then use the gate and external sidechain.
- **Designed for live moves.** Per-sample smoothing and crossfades keep model, slope, routing and chain changes click-free.
- **A transparent bypass point.** Fully open LPF and fully closed HPF crossfade the filter stage to dry.

> **Development status:** 1.6.0. The offline suites currently report 99/99 DSP checks, 29/29 v1.6 engine checks and 48/48 UI checks. **The device compiles and plays in Ableton Live 12 / Max 9** (Windows, 4 Dec 2026). The full in-Live checklists (CPU, automation, preset recall, sample rates) have not been run yet; see [Status](#status).

---

## Quick start

1. Download the release ZIP (or clone this repository).
2. Keep **`DubFilter.amxd`** and the three **`df_*.js`** files together in one folder.
3. Drag `DubFilter.amxd` onto an audio track in Ableton Live 12.
4. Sweep **LPF Cut**, and you're dubbing.

If the device won't load, see [docs/INSTALL.md](docs/INSTALL.md). To share the device as a single file, open it in the Max editor and choose **Freeze Device**, which embeds the `.js` files.

## The instrument

<img src="docs/media/section_filters.png" alt="LOW-PASS, DUB FILTER and HIGH-PASS sections" width="100%">

### Low-pass & high-pass

Model notes for v1.6: **07 ARP 2600 (4012)** is built from the 2600 service manual and the 4012 filter schematic; **03** on the HPF is the Moog 904B (no resonance, like the original); **02 Korg 35** has a **K35 Circuit** switch between the LM13600 OTA version (Mk2) and the original Korg35 chip (Mk1).

The LPF and HPF have the same layout:
- a large cutoff knob
- Resonance, Drive and Compensation
- a **Character** knob whose job changes with the model
- slope: 12 / 24 / 36 / 48 dB per octave
- an ON switch

<!-- facts:lp_hp_table -->
| # | Model | LPF | HPF | Character knob |
|---|---|:-:|:-:|---|
| 01 | Sherman Filterbank | ✓ | ✓ | Feedback |
| 02 | Korg 35 / MS-20 | ✓ | ✓ | FB Clip |
| 03 | Moog-style Ladder | ✓ | ✓ (Moog 904B HP) | Stage Sat |
| 04 | Steiner-Parker | ✓ | ✓ | BP Blend |
| 05 | Oberheim SEM | ✓ | ✓ | Notch Morph |
| 06 | TB-303 Diode Ladder | ✓ | — | Squelch |
| 07 | ARP 2600 (4012) | ✓ | — | Stage Sat |
<!-- /facts:lp_hp_table -->

The **centre strip** has two groups:
- **Routing:** the stage order, LP>HP or HP>LP.
- **Processing:** output level, the soft clipper and <!-- facts:oversampling -->
oversampling 1x / 2x in the centre strip; the ENGINE strip adds High Oversampling (4x / 8x / 16x) and Reference mode, which picks each model's minimum factor for the aliasing target.
<!-- /facts:oversampling -->

### Band-pass

<img src="docs/media/section_bandpass.png" alt="BAND-PASS section" width="58%"> <img src="docs/media/bpf_architectures_glyphs.png" alt="SVF, CASCADE and MULTIMODE topology glyphs" width="38%">

There are five models: Oberheim SEM, Steiner-Parker, Korg 35 / MS-20, ARP 2600 and EMS VCS3. SEM, Steiner and MS-20 run on their own circuit cores. The ARP and EMS models are labelled *derived*, because those instruments have no native band-pass mode: the ARP MULTIMODE mixes the poles of the real 4012 circuit core, and the EMS model shares the generic structures with its own constants.

Each model can run as one of three structures, and each structure reads different width controls. The panel dims any control the current structure doesn't use, and the glyph beside it shows the structure:

| Structure | How it works | Width controls it reads |
|---|---|---|
| SVF | A 2-pole state-variable filter | Q only |
| CASCADE | A 2-pole high-pass feeding a 2-pole low-pass | Bandwidth and Q |
| MULTIMODE | A 4-pole ladder with its poles mixed | Bandwidth only |

The band-pass also has Mix and a PRE/POST position for series routing.

### Processing chain

<img src="docs/media/section_chain.png" alt="PROCESSING CHAIN with VCA > TUBE > OPTO order" width="100%">

**TUBE, OPTO and VCA** can run in any of the six possible orders:
- **TUBE:** triode saturation, 2× oversampled, with auto gain.
- **OPTO:** inspired by the LA-2A: feedback detection and the T4 cell's two-stage memory, with the emphasis network from the Teletronix schematic.
- **VCA:** API 2500-inspired. Thrust is the patent circuit the 2500 manual cites; the knee and control-voltage stage come from a trace of its predecessor, the API 225L, so this is not a full 2500 circuit. Its page is styled after the 2500's front panel, with a Detector switch (RMS, as the manuals say, or PEAK, as the 225L trace suggests).

To change the order, drag a block's grip or pick from the menu. Three buttons give suggested starting orders, and the matching one lights up:

| Button | Order |
|---|---|
| WARM DUB | TUBE → OPTO → VCA |
| PUNCH & COLOUR | VCA → TUBE → OPTO |
| FINAL COLOUR | OPTO → VCA → TUBE |

An **envelope filter** after the Musitronics Mu-Tron III sits before the filters, with its own envelope follower and routes to the LPF, HPF and BPF cutoffs.

A **GATE** follows the chain. The opto, the VCA and the gate can each be keyed from their own input, from the chain input, or from an **external sidechain** track. **Key Listen** lets you hear any of the three detectors.

### Filter routing

<img src="docs/media/routing_modes.png" alt="Routing diagrams for SERIES, PARALLEL and HYBRID" width="70%">

| Mode | Signal path |
|---|---|
| **SERIES** (default) | The filters are chained. The BPF goes before or after LP/HP. |
| **PARALLEL** | LP, HP and BP all take the input and are summed, each with its own level. |
| **HYBRID** | LP/HP in series, with the BPF added in parallel. |

The diagram is drawn from the same state the engine uses, and it marks bypassed stages.

## Signal flow

```mermaid
flowchart LR
    IN([Audio in]) --> FR
    subgraph FR [Filter routing · SERIES / PARALLEL / HYBRID]
        direction LR
<!-- facts:flow_counts -->
        LP[Low-pass<br/>7 models] --- HP[High-pass<br/>5 models] --- BP[Band-pass<br/>5 models × 3 structures]
<!-- /facts:flow_counts -->
    end
    FR --> CH
    subgraph CH [Processing chain · any of 6 orders]
        direction LR
        T[TUBE] --- O[OPTO] --- V[VCA]
    end
    CH --> G[GATE] --> OUT[Output + soft clip] --> OUTX([Audio out])
    KEY([External key<br/>sidechain]) -.-> O & V & G
```

## Classic moves

| Move | How |
|---|---|
| **The drop** | HPF to about 300–600 Hz on the downbeat, back to OPEN on the "one". Map it to a pad. |
| **The long sweep** | Ladder or Sherman LPF, Resonance 60–80 %. Sweep slowly from OPEN down to 200 Hz over a few bars. |
| **The scream** | Sherman with Feedback at 40–70 % and resonance at 85–100 % (it rings but no longer sustains on its own). Ride the cutoff. |
| **MS-20 rig** | Both stages on K35, order HP>LP, resonance up on both. Narrow the band and sweep. |
| **Dub split** | PARALLEL: the LPF on the bass weight, and the BPF swept through the mids at −6 dB. |
| **Warm bus** | WARM DUB order: tube colour, then the opto gently levelling, then the VCA catching peaks. |

## Documentation

| Topic | Document |
|---|---|
| Installing, and what to do if the device won't load | [INSTALL.md](docs/INSTALL.md) |
| Interface: design system, components, the dimming rules, a map of the parameters | [UI.md](docs/UI.md) |
| LPF/HPF models, capability matrix, sources | [MODELS.md](docs/MODELS.md) |
| v1.6 engine: stability fix, fault containment, 4x–16x oversampling, Reference mode (before/after numbers) | [V1.6_ENGINE.md](docs/V1.6_ENGINE.md) |
| Band-pass engine: structures, native and derived models | [BPF.md](docs/BPF.md) |
| Filter routing and how the parallel sum works | [ROUTING.md](docs/ROUTING.md) |
| Processing chain: modules, reordering, sidechain, latency | [CHAIN.md](docs/CHAIN.md) |
| LPF/HPF parameters, Character per model, MIDI-mapping tips | [PARAMETERS.md](docs/PARAMETERS.md) |
| Engine internals: topologies, smoothing, state, CPU | [ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| DSP validation: plots, tables, CPU benchmark | [VALIDATION.md](docs/VALIDATION.md) |
| UI validation and the in-Live checklist | [UI_VALIDATION.md](docs/UI_VALIDATION.md) |
| Hardware fidelity: what is circuit-derived, what is behavioural | [HARDWARE_FIDELITY_SCORECARD.md](docs/dsp-audit/HARDWARE_FIDELITY_SCORECARD.md) |
| Release history | [CHANGELOG.md](CHANGELOG.md) |

## Building from source

The device is generated, not hand-patched. `./build.sh` regenerates everything and stops at the first failure. It needs Python 3 with numpy, scipy, matplotlib, Pillow and soundfile, a C compiler, Node.js and `rsvg-convert`; the CI workflow (`.github/workflows/build.yml`) installs exactly these. In order, it:

1. Generates the GenExpr engine (`source/src/`).
2. Transpiles the engine to C and statically checks it (`source/tools/genexpr2c.py`).
3. Runs the exact shipped gen~ code offline against bit-exact golden renders.
<!-- facts:build_counts -->
4. Runs the 29 v1.6 engine checks and the 99 DSP checks.
5. Builds `DubFilter.amxd` and `DubFilter.maxpat`.
6. Checks compatibility with every earlier release.
7. Runs the 48 UI checks.
8. Renders the previews and rewrites these release facts (`source/tools/release_facts.py`).
<!-- /facts:build_counts -->

```
.
├── DubFilter.amxd / .maxpat   the device
├── df_*.js                    jsui components (keep beside the device)
├── docs/                      documentation, validation plots, renders
└── source/
    ├── src/                   engine generator: filters, BPF, dynamics, routing
    ├── device/                patch builder, design tokens, jsui sources, preview renderer
    ├── tools/                 GenExpr→C transpiler, jsui simulator, filter design
    └── tests/                 golden renders, validation suites, compatibility snapshots
```

## Status

<!-- facts:status -->
| Area | State |
|---|---|
| DSP engine | 99/99 DSP checks and 29/29 v1.6 engine checks pass offline, running the exact gen~ code transpiled to C. Every render that changed against v1.1–v1.5 is a documented change (see CHANGELOG). |
| Parameters | 102 Live parameters: the 79 of v1.5 unchanged, 23 appended in v1.6. Every earlier parameter, connection and gen~ Param is intact against all earlier releases. |
| Interface | 48/48 offline checks pass: structure, wiring, layout, contrast, and the jsui code run outside Max. |
| **In Max / Live** | **Compiles and plays in Ableton Live 12 / Max 9** (Windows, 4 Dec 2026): the gen~ engine compiles with no errors, audio passes with the device on, and the switches, section plates, tabs and sidechain menus work. **Not yet run in Live:** the full checklists in [VALIDATION.md](docs/VALIDATION.md) and [UI_VALIDATION.md](docs/UI_VALIDATION.md): CPU, automation, preset and set recall, MIDI mapping, sample rates. |
<!-- /facts:status -->

The panel images on this page are approximate renders generated from the patch file. They are not Max screenshots.

## Licence

Copyright © 2026 Echolivity. All rights reserved. The source is published for reference; no licence is granted to copy, modify or redistribute the device or its source without written permission. See [LICENSE](LICENSE).

---

<sub>The models are inspired by the named instruments. They are not affiliated with, endorsed by, or claimed to be equivalent to products of Sherman, Korg, Moog, Steiner-Parker, Oberheim, Roland, ARP, EMS, Teletronix/Universal Audio or API. All trademarks belong to their owners.</sub>
