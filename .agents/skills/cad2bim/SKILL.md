---
name: cad2bim
description: Reconstruct DXF, PDF, and architectural drawing images as explicit, evidence-backed BIM model specs with LLM/VLM reasoning, then deterministically export real IFC, GLB, OBJ, and STL files. Use for floor plans, construction drawings, elevations, sections, CAD exports, or scans when the host can inspect images and run Python 3.10+. Do not use OCR, computer vision, rule-based semantic detection, fixed CAD-layer mappings, or hidden geometry inference.
---

# CAD2BIM

Let the host LLM/VLM interpret architectural evidence and author every model
decision. Use the bundled runtime only to validate explicit data, build geometry,
serialize formats, and reopen outputs.

## Enforce the boundary

Apply this rule throughout the job:

> The model understands. The exporter builds.

Allow deterministic code to:

- inspect file metadata and enumerate raw vector entities without classifying them;
- convert a drawing page to a faithful image or SVG for model inspection;
- crop a model-requested region or compose a comparison sheet;
- validate an explicit model spec and its references;
- serialize the spec to IFC, GLB, OBJ, and STL;
- reopen files and count entities, meshes, vertices, and faces.

Never let deterministic code:

- detect or classify walls, doors, windows, rooms, text, or symbols;
- pair lines, close spaces, infer scale, or repair topology;
- map CAD layers, colors, blocks, or linetypes to IFC classes;
- invoke OCR, OpenCV, a specialist detector, or a fixed symbol library;
- silently add, move, resize, or reclassify model elements.

Require a vision-capable model or an image-reading tool. Stop and request one if
the current host cannot inspect the evidence. Never substitute OCR or rules.

## Resolve the Skill root

Resolve the absolute directory containing this loaded `SKILL.md` before the
first command. Refer to it as `<skill-root>`. Resolve every `scripts/`,
`references/`, `assets/`, and `cad2bim_runtime/` path from that directory, never
from the user's current working directory.

Prefer a Python 3.10+ executable that can import IfcOpenShell. Use that same
absolute executable for every CAD2BIM command in the job.

## Check capabilities

Run:

```text
python3 "<skill-root>/scripts/doctor.py" --input "<drawing>"
```

If `blockers` is non-empty or the command exits nonzero, report the blockers and
stop. Install the exporter dependency with a Python 3.10+ environment when the
user authorizes installation:

```text
python3 -m pip install "ifcopenshell>=0.8.4,<0.9"
```

Treat a missing renderer as a review limitation, not an export blocker. Export
and report status as `built`; do not claim `visually-reviewed` until a
mechanical renderer and VLM comparison are available.

## Create an isolated job

Run:

```text
python3 "<skill-root>/scripts/create_job.py" "<drawing>" --out "<job-directory>"
```

Preserve the source file. Write generated artifacts only under the job:

```text
job/
├── source/
├── evidence/
├── reconstruction/
│   ├── assessment.md
│   ├── evidence.jsonl
│   └── model-spec.json
├── output/
│   ├── model.ifc
│   ├── model.glb
│   ├── model.obj
│   ├── model.stl
│   └── comparison-sheet.png
└── review/
    ├── quality-report.json
    ├── review-history.jsonl
    └── uncertainties.md
```

Read `<skill-root>/references/evidence-contract.md`. Render or inspect an
overview of every supplied sheet before requesting detailed regions.

## Reconstruct in locked passes

Do not author the entire building in one pass.

### 1. Assess the evidence

Read `<skill-root>/references/drawing-reading.md`. Write
`reconstruction/assessment.md` with:

- sheets, views, levels, units, scale evidence, and dimension anchors;
- readable and unreadable regions;
- missing xrefs, fonts, dimensions, sections, or elevations;
- observed, inferred, assumed, and unknown information;
- questions that would materially change the result.

Cite a source region, raw vector entity ID, dimension, note, or explicit user
instruction for every claim.

### 2. Author the explicit model spec

Read `<skill-root>/references/model-spec-contract.md`. Copy
`<skill-root>/assets/model-spec.template.json` to
`reconstruction/model-spec.json`, then author:

- project units, coordinates, levels, and elevations;
- every element ID, name, IFC class, level, and geometry kind;
- all coordinates, footprints, dimensions, and mesh visibility choices;
- explicit `voids` and `fills` relationships when supported by evidence;
- `source_refs`, `claim_state`, `confidence`, and `assumption` values.

Choose `wall`, `extrusion`, or `box` geometry explicitly. Do not ask the runtime
to derive geometry kind from the IFC class.

Validate structure and traceability:

```text
python3 "<skill-root>/scripts/validate_spec.py" \
  "<job-directory>/reconstruction/model-spec.json" --strict
```

Treat a passing schema as mechanically valid, never visually or professionally
correct.

### 3. Export the blockout

Start with site extent, storeys, slab, exterior envelope, primary walls,
columns, and cores. Export directly from the explicit spec:

```text
python3 "<skill-root>/scripts/export_model.py" \
  "<job-directory>/reconstruction/model-spec.json" \
  --out "<job-directory>/output" \
  --formats ifc,glb,obj,stl
```

Require `exported: true`, `semantic_inference: false`, and successful reopen
validation for every requested artifact. The command must write
`model.ifc`, `model.glb`, `model.obj`, `model.stl`, and a copy of
`model-spec.json`.

Never edit generated files to fix a modeling error. Revise the explicit spec and
rerun the exporter.

### 4. Review the blockout

Read `<skill-root>/references/visual-review.md`. Render the IFC or GLB at a
camera and projection matching the source drawing. Compare scale, outline,
levels, coordinates, and primary structure. Decide exactly one:

- `continue`;
- `refine-spec`;
- `request-input`;
- `stop`.

Write a structured review JSON and record it:

```text
python3 "<skill-root>/scripts/record_review.py" \
  "<job-directory>" "<review.json>"
```

Do not continue while a high-severity scale, outline, level, or coordinate issue
remains.

### 5. Add architectural detail

Add internal walls, explicit openings, doors, windows, stairs, roofs, spaces,
and visible fixed elements in small passes. Require evidence or a declared
assumption for each element.

After each pass:

1. validate the spec;
2. rerun the deterministic exporter;
3. render matching plan, section, elevation, and axonometric views when available;
4. compare the current render with source evidence;
5. revise only the spec or request input.

### 6. Author IFC semantics explicitly

Read `<skill-root>/references/ifc-authoring.md`. Let the LLM/VLM decide IFC
classes, spatial containment through `level_id`, traceability properties,
openings, voids, and fills. Let the runtime serialize only those decisions.

Do not claim engineering verification based on a plausible class, property, or
render.

### 7. Run the final audit

Prefer a fresh context or independent agent. Give the auditor the source
evidence, final spec, final renders, and rubric.

Require:

- strict spec validation passes;
- IFC reopens as IFC4 with one project and the expected storeys and classes;
- GLB reopens as glTF 2.0 with the expected meshes and nodes;
- OBJ and STL contain the expected vertices and triangular faces;
- each element has evidence or an explicit assumption;
- no unresolved high-severity visual finding remains before using
  `visually-reviewed`;
- uncertainties and missing information remain explicit.

Stop after two review cycles without material progress. Deliver the current
`built` draft and blocker instead of looping indefinitely.

## Report status honestly

Use only:

- `built` — all requested files passed mechanical reopen validation;
- `visually-reviewed` — source/render comparison also passed the review contract;
- `needs-confirmation` — assumptions could materially change the result;
- `blocked` — evidence, scale, model capability, or runtime is insufficient.

Never say `engineering verified`, `construction ready`, `exact conversion`, or
`one-click conversion` unless an authorized professional independently
establishes that claim.

## Deliver real artifacts

Return only files that were produced and validated:

- `model.ifc`;
- `model.glb`;
- `model.obj`;
- `model.stl`;
- `model-spec.json`;
- comparison sheet and review history when visual review ran;
- uncertainties and assumptions.

Summarize observed, inferred, assumed, and unmodeled information. State which
views and dimensions were used for review. Explain that IFC preserves BIM
classes and hierarchy, while GLB, OBJ, and STL are geometric derivatives.

## References

- Read `<skill-root>/references/evidence-contract.md` at every job start.
- Read `<skill-root>/references/drawing-reading.md` before assessment or scale decisions.
- Read `<skill-root>/references/model-spec-contract.md` before authoring geometry.
- Read `<skill-root>/references/ifc-authoring.md` before assigning IFC semantics.
- Read `<skill-root>/references/visual-review.md` before each review decision.
- Read `<skill-root>/references/host-compatibility.md` only for host installation or invocation issues.
