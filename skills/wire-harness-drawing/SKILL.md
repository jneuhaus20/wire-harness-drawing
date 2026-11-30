---
name: wire-harness-drawing
description: "Use when asked for a wire harness diagram or drawing: a manufacturing/formboard drawing package with lengths, BOM, wire list and checks, not a schematic."
license: MIT
---

# Wire harness drawing

"Wire harness diagram/drawing" means the **manufacturing document a shop builds and inspects the harness from**, not a schematic. A schematic shows electrical logic; a wiring diagram shows pin-to-pin connections with colours and gauges; the **harness (assembly/formboard) drawing** shows the physical harness laid flat: connectors, trunk, breakouts, branch lengths with tolerances, coverings, labels, ballooned find numbers, notes and a title block. A complete package is all of them, kept at the same revision, generated from one source.

## The package this skill produces

From one `harness.yaml`, `scripts/harnessgen.py` (in this skill's directory) writes:

| Output | What it is |
|---|---|
| `*.checks.txt` | Findings: ERROR / WARN / INFO. Exit code 1 on any ERROR, and every sheet then carries a red NOT FOR RELEASE mark. |
| `*.sheet1.svg` | Harness drawing: datum-to-breakout segment dimensions with tolerances, overall reference dimensions (REF, untoleranced) from the root to each leaf more than one segment from it, bundle thickness by wire count, wire-colour fan at each connector (striped wires dashed in their stripe colour), splices (diamond), breakouts (circle), coverings (shaded, ballooned "AR"), labels with their position dimension, balloons with find numbers and contact quantities ("4X"), notes, revision block, title block, zone grid. Not to scale, unless the source gives routing geometry: then to a standard scale, in plan for a 3D route. |
| `*.sheet2.svg` and up | BOM (find no., qty or AR with computed length, TBD where a length runs through a TBD segment, unit, P/N, description, mfr, refs), wire list (from-to, BOM find number, strip length at each end, signal, gauge, colour, cut length, twist/cable; left out when every conductor is in a cable), cable list (each cable's cut length, jacket and strip-back, then its conductors with their leads and twist), one table per connector (every cavity, empty ones marked). Flows onto extra sheets as needed. |
| last sheet | WireViz wiring diagram (connector pin tables, wires coloured and labelled; each twist group a named bundle, each harness cable drawn as that cable with its P/N and shield), embedded. |
| `*.pdf` | All sheets combined. |
| `*.bom.csv`, `*.wirelist.csv` | Same data for purchasing and cut/strip/crimp work (wire list includes routing path; a cable's conductors carry their lead at each end instead of a cut length). |
| `*.cables.csv` | One row per cable: cut length, jacket length, and the jacket to strip back at each end. |
| `*.harness.json` | The harness model the interactive explorer draws (see [explorer/README.md](explorer/README.md)). |
| `*.wireviz.yaml`, `*.wiring.svg`, `*.wiring.png` | The generated WireViz input and WireViz's own render of it, in case someone wants to tweak the diagram by hand. |

## Workflow

1. **Collect inputs. Do not guess any of these; fetch datasheets.**
   - Every connector: designator, family, gender, P/N + manufacturer, cavity numbering and face geometry (copied from the maker's drawing, and which face it is viewed from; see "Connector faces"), contact P/N and AWG range, strip length, backshell/accessories.
   - The connection source of truth (pin list, netlist, schematic). If the project already holds this as data, generate `harness.yaml` from that data rather than retyping it.
   - Routing: where the harness branches and each segment length (from CAD, a 3D model, or tape measure on the machine). Add service loop where a connector must be unplugged or the harness moves.
   - Wire: type (e.g. UL1007/1015, PTFE), gauge per current, colours (IEC 60757 two-letter codes: BK BN RD OG YE GN BU VT GY WH PK TQ; stripes concatenated, e.g. GNYE; common spellings such as BLK, black or WHT/BLU are read as their codes, and anything else is drawn grey with a WARN).
   - Coverings (braid, heat-shrink, spiral, conduit), labels, ties, and the IPC/WHMA-A-620 class.
2. **Write `harness.yaml`** (schema below). The generator reads YAML 1.2 booleans: only `true` and `false` are booleans, so a relay contact `NO` or a signal `OFF` stays text. Put the intended netlist in `expect.nets` independently of the wires, so the check compares two descriptions instead of one with itself.
3. **Check**: `python3 <skill-dir>/scripts/harnessgen.py harness.yaml --check-only`. Fix every ERROR. Read every WARN and either fix it or say why it stands.
4. **Generate**: `python3 <skill-dir>/scripts/harnessgen.py harness.yaml -o out/`.
5. **Look at it.** Render each sheet to PNG (`python3 -c "import cairosvg;cairosvg.svg2png(url='out/x.sheet1.svg',write_to='s1.png',output_width=1600)"`) and inspect: overlapping text, dimensions on the wrong side, balloons pointing at the wrong thing, a crowded branch. Adjust `layout` order/lengths or drawing data and regenerate. Never hand-edit the SVGs; they are regenerated.
6. **Deliver** the PDF plus CSVs, and state the dimensioning datum and tolerances used.

Setup (once per machine): `pip install pyyaml wireviz cairosvg pypdf` and Graphviz (`brew install graphviz` / `apt install graphviz`). Without WireViz/Graphviz the wiring-diagram sheet is skipped; without cairosvg/pypdf the PDF is skipped. Python 3.10+.

## Conventions the drawing follows (and where they come from)

- **Datum and length measurement** (external: L3 "Interpreting L3 Cable/Harness Drawings", doc 60102381; Altium/RapidHarness length model): lengths run from the connector datum to breakout centre or to the next connector datum. Industry uses either the mating face or the rear of the housing/backshell; this skill defaults to rear face and **prints the datum in note 2**. Set `drawing.datum` to change it. Breakouts are at the end of sleeving/jacket.
- **Tolerances** (convention, set per drawing): default ±5 to 300 mm, ±10 to 1000 mm, ±1 % above; in inches ±0.25 to 12 in, ±0.5 to 40 in, ±1 % above. Common in shop drawings but not mandated by IPC/WHMA-A-620; change `drawing.tolerance` to match the shop. Segment dimensions carry the tolerance and govern; overall dimensions are reference (REF), because toleranced overalls would contradict the stack-up of the segments.
- **Cut length** (consequence of the above): sum of segment lengths along the wire's route + `extra_per_wire` + each connector's `wire_allowance` (termination depth, service), rounded up to `round_to`. RapidHarness builds length the same way (insertion depth + backshell entry + bundle sum + extra length). Strip length is shown, not added.
- **Balloons / find numbers** (external, L3Harris): every BOM item is ballooned, referenced in a note, or listed in the wiring tables. Contacts carry an "nX" quantity at the connector; length items show "AR" (as required) with the computed length in brackets in the BOM.
- **Reference designators** (external, common practice/aerospace): P = plug (free connector), J = jack/receptacle (fixed), SP or BS = splice (don't mix), E = unterminated end/lug, W = wire or cable (a cable's conductors are named within it, W5-RD), T = twist group.
- **Labels** (external, IPC/WHMA-A-620 §12.4 as cited by L3 60102381): at most 12 in (300 mm) from the end of a breakout or the rear of the connector accessory; text reads toward the connector; position dimensioned from datum to label centre.
- **Twists** (external): "TWIST INDICATED WIRES PER IPC/WHMA-A-620"; L3Harris examples are ≥4 twists/inch pairs, 3 triples, 2.5 quads. The default note cites the standard without a rate; add a rate in notes when the signal needs one. Twisting shortens a wire's reach, so cut lengths add `drawing.twist_takeup` (default 3 %, a shop convention; set it from your twist rate) over the segments the group runs through together, and a note states it. A pair twisted inside a cable is the cable's own: it is shown in the cable list and takes no take-up.
- **Pinout view**: state whether a connector table is mating face or wire-insertion side (`view:`), because the two are mirror images. A pinout diagram is drawn only from a `face:` copied from the maker's drawing (see "Connector faces"); without one the connector gets its pin table and no diagram.
- **Sealed connectors**: `sealed: true` makes empty cavities show "(seal)" and adds an INFO line for sealing plugs.
- **Not to scale**: harness drawings are normally NTS; dimensions govern. With `layout.nodes`, sheet 1 is drawn to a standard scale (1:k on A3, stated in the title block). A segment whose length is unknown (TBD or a minimum) carries a break mark on the bundle. A 1:1 nailboard print is a separate step this tool does not do (see Limits).

## Checks performed

Every ERROR marks the package NOT FOR RELEASE. Read every WARN and fix it or say why it stands.

- **Source values**: a value of the wrong kind (gauge with no unit, length or `round_to` not a number above 0, `units` other than mm or in, `twist_takeup` not a percentage, an unknown `shape` or `gender`, a face that cites no source, has no face drawing, is a made-up `grid` or `ring`, or does not place every pin inside its drawing) is reported as an ERROR and left out. A colour that is not a colour is a WARN and drawn grey.
- **Wires**: undefined connector or pin; an end with no pin on a multi-pin connector; duplicate wire ids; a wire missing an end; more than one wire in a cavity without a splice or `double_crimp`; a signal name that differs from the pin label (WARN); a gauge outside the contact's `awg` range (WARN, one line per connector: the shop confirms the crimp), or not in AWG where a range is stated (WARN).
- **Connectors**: no part number (WARN, drawn generic); defined but unused (WARN); labelled pins left unwired (WARN); a splice joining fewer than 3 wires (WARN); empty sealed cavities (INFO).
- **Twists and cables**: a twist group of one wire, or whose wires end at different connectors (WARN); a conductor with neither colour nor number; `conductors` that is not a list of mappings (v1.0's conductor count) or a wire with the old `cable` key; a breakout that is not a length of 0 or more, or names a node the jacket does not end at; a cable with no conductors (WARN) or whose conductors share no run for its jacket.
- **Layout**: not a tree (loops, disconnected nodes, duplicate segments, root not on a segment); a connector not placed; a negative or malformed length; a segment carrying no wires or a leaf that is not a connector (WARN); TBD and minimum lengths (INFO, with the cut lengths they leave open). With `layout.nodes`: mixed 2D and 3D positions, and a stated length that differs from its route by more than its tolerance.
- **Coverings, labels and items**: a covering or label naming an unknown item, node or segment; a label beyond its segment, or farther than 300 mm (12 in) from its connector; a label item whose qty differs from the labels using it.
- **Netlist**, against `expect.nets`: crossings (wires swapped between the pins of two or more nets, reported once with how they are wired instead), opens (net split or member not wired), shorts (two expected nets joined), unexpected members, and wired connections no expected net claims. Splices and connector `loops` are merged into nets.
- **Drawing**: a tolerance table with no `upto: null` row; anything on sheet 1 that runs off the sheet or onto the notes, title, revision or release-mark blocks; anything on sheet 1 drawn over anything else (text, balloons, label boxes, connector bodies, bundles, break marks and dimension lines, and leaders or extension lines through text). A drawing not to scale is laid out so nothing overlaps: lanes are pushed apart where something on one lies over something on another, and balloons, dimensions and labels take the first clear place beside what they mark. One that does not fit is laid out tighter (closer lanes and dimension rows, then leaves drawn compact with balloons and caption beside the body); only one that does not fit, or still overlaps, even then is an ERROR.
- **Bodies**: a stated body with an unknown shape, a size that is not a number above 0, or a colour that is neither a name nor #rrggbb.

## harness.yaml schema

```yaml
drawing:
  title: str            number: str      rev: str      date: str
  drawn_by: str         checked_by: str  units: mm | in   # unit of every length entered; the BOM buys in m or ft
                                         # until checked_by is set, sheet 1's first note says NOT YET CHECKED
  ipc_class: 1|2|3                       # default 2
  datum: "connector rear face"           # printed in note 2
  tolerance: [{upto: 300, tol: 5}, {upto: 1000, tol: 10}, {upto: null, tol: "1%"}]
  round_to: 5           extra_per_wire: 0      loopback_length: 100   # mm defaults; in: 0.25, 0, 4
  twist_takeup: "3%"    # added to twisted wires over their shared run
  wire_type: "UL1007 hook-up wire"       # BOM description prefix
  notes: [str, ...]                      # appended after the standard notes
  revisions: [{rev, desc, date, by}]

connectors:
  P1:                                    # designator
    label: "TO CONTROLLER"               # shown under the designator and in tables
    type: DE-9     subtype: "plug, male"  desc: optional BOM text
    pn: str  manufacturer: str
    pincount: 9 | pins: [A, B, ...]
    pinlabels: [GND, +5V, ...] | {1: GND, ...}
    contact: {pn, desc, manufacturer, spare: 0}   # qty = pins used + spare; a double_crimp pin takes one contact
    accessories: [{pn, desc, manufacturer, qty}]  # backshell, seals, caps; a block of N single-way housings lists the housing here, qty N
    awg: [20, 28]          # contact range, checked
    wire_allowance: 0      # length added to cut length at this end
    strip: 3               # length, written to wirelist.csv
    sealed: false   view: "mating face"   double_crimp: [pin, ...]   loops: [[1, 2]]
    hide_unused: false     # hide empty pins in the WireViz diagram
    shape: rectangular | circular    gender: male | female    # optional; drawn on sheet 1
    face:                  # optional; copied from the maker's drawing (see "Connector faces"); draws a pinout diagram
      view: mating face | rear
      source: "TE C-5-747904-2 rev V, front view"   # the maker's drawing it is copied from
      drawing: faces/5-747904-2.svg                  # that drawing's face linework, mm, y down, beside the source
      cavities: {1: [-5.54, -1.42], 2: [-2.77, -1.42]}   # each pin where that drawing puts it, mm, same frame
      cavity: 1.02                                   # cavity or contact diameter from the drawing, mm (optional)
    # no pn: a generic connector (part not chosen). P1: {pincount: 6} is enough; it is drawn dashed and pale,
    # captioned GENERIC 6-PIN, its BOM line reads "Generic 6-position connector" with P/N TBD, and the checks WARN.
    body: {shape: box | cylinder | dsub, length: 6.35, width: 13.8, height: 4.5, color: natural}
                           # optional, from the datasheet drawing, in the drawing's units: length along the mating
                           # axis, width across the contacts (cylinder: diameter instead of width and height);
                           # color by name (natural, black, nickel, tin, zinc, white, grey, red, ...) or #rrggbb.
                           # The 3D view draws the body at that size and colour; without it, a faint placeholder.
    # or the maker's 3D model (see "Connector bodies" below):
    body: {model: "${KICAD10_3DMODEL_DIR}/Connector_JST.3dshapes/JST_PH_B6B-PH-K_1x06_P2.00mm_Vertical.step",
           rotate: [0, 90, 0]}   # degrees about x, then y, then z: after it, the mating face points +x and the top +z
    mpn: str   notes: str  # passed through to the WireViz diagram
  SP1: {type: splice, desc: str, pn: str}   # wires end at "SP1"

cables:                    # optional multi-conductor cables: each is one item, its designator a W-number
  W5:
    desc: str   pn: str   manufacturer: str
    gauge: "24 AWG"        # conductors inherit it
    color: BK              # jacket colour code
    breakout: 40           # jacket stops this short of a connector it runs up to (default 40 mm / 1.5 in);
                           # per end by node: {P1: 0} for a factory-terminated end, the other end keeping the default
    conductors:            # named by colour or number within the cable: W5-RD, W5-1
      - {color: RD, from: "P1:2", to: "J2:1", signal: A+, twist: T1}   # a pair twisted inside the cable
      - {number: 2, from: "P1:3", to: "J2:2", signal: A-, color: BK, twist: T1}
      - {drain: true, from: "P1:1", to: "J2:3"}   # the shield's drain wire: W5-SH, bare tinned (SR)
  # The jacket covers the run all conductors share. The generator gives the cable's cut length,
  # its jacket length, the jacket to strip back at each end, and each conductor's lead beyond it
  # (a cable that splits to two connectors at one end gets a lead per group). Conductors are not
  # listed in wires:, and a wire's cable key is refused.

wires:                     # the from-to list, one row per conductor
  - {id: W1, from: "P1:1", to: "J1:1", signal: GND, gauge: "22 AWG", color: BK,
     twist: T1, length: (override), pn, type, note,
     signal_differs_ok: true}   # accept a signal name that differs from the pin label
    # gauge TBD, or color TBD or omitted, while undecided: drawn with no colour, the diagram shows a wire count

layout:
  root: P1                 # leftmost connector; dimensions are measured from it
  segments:                # tree of bundle segments: [from, to, length]
    - [P1, B1, 300]        # nodes that are not connectors are breakouts
    - [B1, J2, TBD]        # length not known yet: prints TBD, drawn at a stand-in length, adds a DO NOT CUT note
    - [B1, J3, {min: 200}] # only a minimum known: prints ≥200, cut lengths and BOM quantities through it print as ≥ minimums
    - [B1, E1, 250, {via: [[300, 100], [400, 150]]}]   # bend points on the way, when layout.nodes is given
  nodes:                   # optional fixed routing geometry: every node or none, all [x, y] or all [x, y, z]
    P1: [0, 0]             # x right, y down the sheet as the harness lies on the table, z up from it
    B1: [300, 0]           # a stated segment length must match its route within tolerance (ERROR if not);
                           # a TBD or {min} length is taken from the route. Sheet 1 is then drawn to a
                           # standard scale (1:k on A3, in the title block), in plan for a 3D route.
  coverings:
    - {item: SLV1, segments: [P1-B1, B1-B2]}
      # optional: display_color: "#9aa7b8", display_width: 16 (how the covering is shaded on the sheet)
  labels:
    - {at: P1, text: "P1 CTRL", distance: 50, item: LBL}   # distance defaults to 50 mm / 2 in

items:                     # everything else on the BOM
  - {id: SLV1, desc: str, pn: str, manufacturer: str, qty: AR|number, unit: m|EA, refs: [P1, ...]}
  # qty AR on a covering item is computed from its segments; labels count themselves

expect:
  nets: {GND: ["P1:1", "J1:1"], ...}
```

## Connector faces

Connectors are standardised and drawn by their makers. **Never make up a face**: not its outline, keying, contact positions, spacing, numbering or viewing side, and not from memory, a generic pattern, a PCB footprint (footprints place pads, not contacts) or a picture of a similar part. Find the maker's drawing and copy it, or copy the standard that defines the face, and cite it.

1. Fetch the maker's drawing for the exact part number: its DXF or customer drawing first (Neutrik, TE and Molex publish them on the part page), else the sales drawing PDF. Ask the user before downloading, and never accept a site's terms for them.
2. Copy the view that shows the face from the stated side (front/mating view, or rear/wire side). Take the linework itself: DXF entities in mm, or a PDF's vector paths scaled by the view's own dimensions. Keep the outline, keying, ribs and cavities; leave out dimension lines, leaders, arrowheads and text.
3. Write it as an SVG in mm with y down, origin on the connector axis or housing centre: `viewBox` in mm, `data-units="mm"`, `data-view`, and `data-source` naming the drawing, its revision, file and URL, the view and its scale, and anything done to it.
4. A drawing made for a different circuit count (a series drawing with a DIM A/B table) is changed only by that drawing's own table: cut on the centre line and move each half, then add or remove cavities at the drawing's pitch. Say so in `data-source`.
5. Number the cavities only as the drawing (or the standard) numbers them, for example the "1" and "9" TE prints on a D-sub face or the circuit-1 mark Molex draws in a housing's bottom view. Put each pin's position in `face.cavities`, in the same frame, and the cavity or contact diameter in `face.cavity`.

**Failing to find the drawing is an error, not a reason to improvise.** Leave that connector without a `face:` and ask the user for the drawing: a download link they can fetch, the file, or a screenshot of the face view. If the drawing does not say which cavity is circuit 1, ask the user for a source that does.

## Connector bodies

The 3D view draws each connector body from the best source there is, in this order. Never guess a dimension.

1. **The maker's 3D model.** Search the maker's part page for the part number's STEP model (Molex, TE, JST, Amphenol, Neutrik and most others publish one).
   - Ask the user before downloading it, naming the file, the site and its size. Save it as `~/.cache/wire-harness-drawing/models/<part number>.step`; the generator finds it there by the connector's `pn`, for every harness that uses the part.
   - If the download needs a login or a licence click, give the user the exact link and ask them to download it. Then move it out of their Downloads folder: the newest `.step`, `.stp` or `.zip` for that part (unzip it first) to `models/<part number>.step` in the cache, and anything that came with it to `downloads/` there. Leave nothing behind in Downloads.
   - A board-side part may already be in KiCad's library, or in the user's own: name it with `body: {model: ...}`, using `${KICAD10_3DMODEL_DIR}` or a path relative to the harness source.
   - Set `rotate` so the mating face points +x and the top +z; open the explorer and check it.
   - The generator converts the model once with `scripts/model_mesh.mjs` and bakes a compact mesh (at most 8,000 triangles) into `harness.json`; the STEP file stays in the cache. Never commit a maker's STEP file. To let a harness build anywhere, copy the converted mesh (`meshes/<hash>.json` in the cache) beside the source and name it as the model, for example `model: meshes/22-01-3047.json`. Before publishing a harness that carries a maker's mesh, read the maker's terms and tell the user what they say: Molex's models come through TraceParts, whose terms bar posting their data on a website, and TE's site terms allow personal, non-commercial use.
   - The converter needs Node.js and occt-import-js. If the generator reports it is not installed, ask the user once, then run `npm install --prefix ~/.cache/wire-harness-drawing/converter occt-import-js`.
2. **The datasheet body**: `shape`, `length`, `width`, `height` and `color` read from the maker's drawing. The 3D view draws the cavities of a stated `face` on it.
3. **Nothing stated**: a faint placeholder, labelled as one in the explorer.

## Interactive explorer

To give a harness an interactive 2D/3D view (in a build guide, a README, a docs site), follow [explorer/README.md](explorer/README.md). It uses the `*.harness.json` above and the one component file in `explorer/`; never write a second view of the harness by hand.

## Limits (say these when they matter)

- Connector bodies on sheet 1 are boxes. A pinout diagram is drawn only from a `face:` copied from the maker's drawing, to scale; the diagram shows that drawing's keying, and anything the face view cannot show goes in a note with the drawing.
- Layout is automatic: the farthest-reaching child continues the trunk, other branches alternate above and below, and branches leaving a node on one side bend together so none cross. A crowded harness is drawn tighter to fit one A3 sheet; one that still does not fit, or cannot be drawn without overlaps, is reported as an ERROR, and is best split into sub-harnesses joined at an in-line connector.
- A cable's `shield: true` is drawn on the cable in the 3D view and the wiring diagram; list its drain wire as a `drain: true` conductor. Overbraid termination goes in the notes.
- No 1:1 formboard/nailboard print. With routing geometry, sheet 1 is to a standard scale, not full size.
