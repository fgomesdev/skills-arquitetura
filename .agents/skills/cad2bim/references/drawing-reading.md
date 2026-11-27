# Reading architectural drawings with a VLM

## Read from whole to part

1. Inspect the complete sheet at readable resolution.
2. Identify the title block, view titles, north arrow, scale bars, grids, and
   dimension systems visually.
3. Inventory plans, elevations, sections, details, schedules, legends, and
   notes.
4. Select only the regions needed for the current modeling pass.
5. Revisit the whole sheet after reading tiles to avoid local
   misinterpretation.

## Establish coordinates and scale

Prefer evidence in this order:

1. explicit user calibration;
2. written dimension spanning identifiable endpoints;
3. several mutually consistent dimensions;
4. a graphical scale bar;
5. stated drawing scale only when page scaling is trustworthy.

Do not derive engineering scale from image DPI. Cross-check at least three
independent dimensions when they exist. Record conflicts rather than averaging
them away.

## Reconcile views

Use plans for horizontal topology, elevations and sections for vertical
geometry, and details for local construction. For each multi-view element:

- identify a shared grid, dimension, opening, or datum;
- state which view controls each axis;
- record inconsistencies;
- prefer explicit dimensions over apparent pixel alignment.

## Interpret without pretending certainty

The VLM may identify walls, doors, windows, stairs, columns, spaces, and notes
from visual context. It must cite the visible evidence and state confidence.

Use:

- high confidence for explicit, repeated, dimensioned evidence;
- medium confidence for conventional but visually clear evidence;
- low confidence for partial, occluded, conflicting, or single-view evidence.

Ask the user when a low-confidence decision materially affects geometry.

## Avoid confirmation bias

Do not let the current model explain away differences in the source. During
review, describe mismatches before proposing fixes. Distinguish:

- wrong interpretation or dimension → refine spec;
- correct spec but wrong geometry/code → refine code;
- missing or unreadable source → request input;
- minor visual styling difference → document, do not remodel.
