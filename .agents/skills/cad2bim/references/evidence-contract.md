# Evidence contract

Keep the boundary between source evidence and model judgment visible.

## Allowed mechanical evidence

- File name, media type, byte size, checksum, page count, and canvas size.
- DXF entity type, handle, layer, raw coordinates, block name, and attributes.
- PDF page images and faithful vector exports.
- Crops selected by the model using page coordinates.
- Layer-isolated renders selected by the model.

Enumerating raw entities is not semantic recognition. Do not rank or label them
as walls, openings, rooms, or other building objects.

## Source reference forms

Use stable, inspectable references:

```text
sheet:001@x=0.12,y=0.20,w=0.30,h=0.18
dxf:handle=8A2
dxf:layer=A-WALL,handle=8A3
pdf:page=2,region=B4
user:message=3
```

An element supported by several views should contain several references.

## Claim states

- `observed`: directly visible or explicitly written in the source.
- `inferred`: reasoned from multiple pieces of source evidence.
- `assumed`: introduced because the source is incomplete.
- `unknown`: cannot be responsibly decided.

Never relabel an assumption as observed after it has been modeled.

## Required traceability

Every BIM element must have at least one non-empty `source_refs` entry or a
non-empty `assumption`. Every dimension that controls several elements should
cite its dimension string or user-provided calibration.

Keep the source immutable. Store transformations, crops, and renders separately.

## Input blockers

Stop and request input when:

- no vision-capable model or image-reading tool is available;
- the sheet render is blank or materially incomplete;
- scale changes the result and no reliable dimension or calibration exists;
- an xref, font, or proxy object hides essential content;
- multiple interpretations would create materially different buildings.

Do not use OCR, symbol recognition, fixed CAD conventions, or geometry rules as
a fallback.
