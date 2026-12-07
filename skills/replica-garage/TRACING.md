# Tracing the lines

Traces are the lines of the vehicle marked on its reference pictures: outlines, shut lines, openings, lamps.
Builders fit their curves to them, so a wrong trace becomes a wrong car. **The agent decides which line is
which; the script places the pixels.** Reading coordinates off a picture by eye is the weak step, so no trace is
accepted as clicked: each one follows an edge the tracer has seen drawn on the picture and picked by number.

Do this after the cameras are solved (SKILL.md Step 3).

## 1. Say what each name means, first

`tools/trace_names.json` defines the common lines. Add the vehicle's own to `data/trace_names.json`, one entry
per name, before tracing it:

```json
{ "side_blade": { "means": "Edges of the thin blade lying in the side intake.", "kind": "edge" } }
```

- `means` says exactly which edge: the gap, the outer or inner side of a seal, the paint or the dark core.
- `kind`: `gap` (centre of a thin dark line), `bright` (centre of a thin bright line), `edge` (a step between
  two tones), `outline` (the strongest boundary, either way round: silhouettes, tyres).
- `"view_dependent": true` for lines that are a different place on the car from each view (silhouettes, the
  outline of anything rounded). `"steers": true` for lines that turn with the front wheels.

Names are `lower_snake`. `_l` and `_r` are the vehicle's own left and right, `_1`, `_2` number repeats, and
`_b`, `_c` are further pieces of the same line in one view. One name is one physical line: a gap that runs
across and a gap that runs fore and aft are two names.

## 2. Write the spec

One file per view, `data/trace_spec/<view>.json`:

```json
{ "lines": [
  { "name": "door_shut_l", "anchors": [[1812, 940], [1950, 1010], [2080, 1150]], "corners": [1] },
  { "name": "tail_lamp_outer_l", "ellipse": true, "anchors": [[…5 or more points round it…]] },
  { "name": "side_window_l", "closed": true, "anchors": [[…]], "note": "lower rear corner hidden by the mirror" }
] }
```

- Anchors are whole-file pixels, read on magnified crops (`tools/zoom.py`). They need only be near the edge
  (within about 15 px on a 4000 px picture), with one at every change of bend. The search reaches 28 px either
  side on a 4000 px picture; set `"band"` to narrow it where like edges lie close together.
- `corners`: the numbers of the anchors where the line turns sharply. `closed` for loops. `ellipse` (five or
  more anchors) for anything circular in the real world, with `"arc": [from, to]` in screen degrees (0 right,
  90 down) when only part shows.
- `kind` overrides the definition's kind where this picture shows the line differently (a shut line seen as a
  step between a lit and a shaded panel is `edge`; as a lit ridge, `bright`). Give a list, one per run, where only
  some runs differ: `"kind": ["gap", "bright", "gap"]`.
- Where the line is hidden, in glare or cannot be told from a reflection, end it there and start another with
  `_b`. Never complete a line from memory of the vehicle.
- A line that only fades or lies in shadow is not hidden: brighten it (`zoom.py … --lift`) and follow it as far
  as it can be seen. Do not cut a line short to be rid of a doubt; where you do end it, say why in `note`.

## 3. Candidates, then pick

```
python tools/trace_lines.py candidates --view <view>
```

Each line gets sheets in `evidence/trace-picks/<view>/`: the photograph round it (clean and marked), and the
line **unrolled** into a straight strip, along it from left to right and magnified across it, with each edge
found there drawn and numbered. 1 is the script's first guess. The distances marked on the photograph match the
ruler under the strip and stand on the side of the line that is the top of the strip. A strip that is mostly dark
or flat is repeated brightened. Fix any `check` line the command prints (anchors that turn back, a loop not
marked `closed`) before reading its sheets. **Look at every sheet** and write the number of the edge the
definition names:

- `"pick": 2`, or one number per run where corners split the line: `"pick": [1, 2]`.
- `"switch": [[0, 340, 1]]`: in run 0, from 340 px along (the ruler under the strip) use number 1, up to the next
  switch of that run. They hold by distance, in whatever order they are written.
- `"pick": 0`: keep the line as clicked, only when no number follows the edge. Try better anchors first.

Do not pick 1 without looking: it is only the strongest and nearest, and is often not the edge the definition
names. Where a seal, a gap or a reflection runs beside the edge, several numbers look plausible; the definition
says which.

Follow your number along the whole strip. A candidate can leave one edge for another part way: use `"switch"`,
or add anchors there, or narrow the `"band"`. On glossy paint a change of tone may be a reflection, not an edge:
where the edge you were following fades and another starts beside it, do not take it for the same one without
looking at the whole feature, contrast raised. A rounded nose or tip bends the strip until it cannot be read:
put a corner on it so that each side unrolls straight. After changing anchors, draw that line again with
`candidates --view <view> --line <name>`; numbers are only good for the anchors they were drawn from.

To see which number is which at a place on the photograph, and how far along its run that place is (the value
`switch` takes):

```
python tools/trace_lines.py at --view <view> --line <name> u,v [u,v ...]
```

Small features (a mirror, a lamp lens) and places with several edges side by side need `"band"` set to about a
third of the usual: with the wide search none of the numbers may follow the outline.

## 4. Build, and read the doubts

```
python tools/trace_lines.py build
```

writes `data/traces.json` (it replaces only the lines named in the specs) and exits 1 while any line has no
pick. A trace carries `doubt` entries, each a stretch to look at:

| why | Meaning |
|---|---|
| `far` | The edge followed lies well away from the anchors: usually a real fault |
| `step` | The line steps sideways, mostly at a `switch`; build prints where |
| `as_clicked`, `unreviewed` | Not following a picked edge |
| `doubles_back` | The line turns back on itself at a place not marked as a corner |
| `rival` | Another edge of the same kind, as strong, runs close by (a hint only) |
| `weak` | No edge to see there; the line is carried across from either side (a hint only) |

`rival` and `weak` are poor at finding faults: most marked stretches are right, and many faults are unmarked. So
the doubts never replace looking. Draw the traces and look at all of every line:
`python tools/trace_overlay.py --view <name>` (the first four are drawn in red, the hints in violet). For a close
look at any place, brightened if it is dark:

```
python tools/zoom.py <picture> <out.jpg> u,v [u,v ...] --traces data/traces.json --view <view> [--lift]
```

`python tools/trace_mask.py` turns each `silhouette` trace into the view's mask.

## 5. Check the pictures against each other

```
python tools/trace_check.py
```

With the solved cameras it builds each line in 3D from pairs of views and tests it in the rest; `_r` lines
count as mirrored views of `_l` lines. A view is named as the suspect only when the others agree once it is left
out, which takes four views or more; its picture shows its trace in magenta, the places that disagree ringed red,
and where the other views put the line in orange. Otherwise the flag says `cannot tell`, and the picture sets
every view's trace side by side: compare them against the definition.

The suspect is the odd one out: where several views share a wrong name, the one that is right can be named.
A camera that is not graded precise can raise a flag by itself; the flag says so when the line passes without that
view. Treat flags as places to look, not verdicts. A wrong name or the wrong side of a feature shows up here; an error
of a few pixels never will, and neither will a line seen in only one view (two views are only checked for
meeting at all). Fix, rebuild and run it again; write down why any flag you leave is not a fault.

A long, bent line that some views trace only part of can raise a large flag by itself: a view is taken to reach
a place whenever the nearest point of its trace is not an end, so it can be counted as disagreeing about a part it
never traced. Before changing such a trace, build the doubted part from the two views that show it and look for it
in another picture.

After correcting traces, compare each line's per-view medians in `trace_check.json` with the earlier run (keep a
copy). A view that got much worse has probably moved to another edge, even where no new flag appears.

## 6. A second reader

Give the overlays, the doubt list and the flags to an agent that did not trace them, which checks every line
against the photograph and the definition and changes nothing (BRIEFS.md, trace check brief).
