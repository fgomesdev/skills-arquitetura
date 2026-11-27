# Visual review contract

Review one modeling pass at a time from a compact comparison sheet.

## Required views

- source drawing at readable scale;
- reconstructed orthographic view using a matching crop and projection;
- semi-transparent overlay when alignment permits;
- one axonometric render to reveal missing or floating geometry;
- section/elevation comparison when vertical evidence exists.

## Score dimensions

Score each from 0–10 and cite visible evidence:

- `scale_and_alignment`
- `envelope`
- `primary_structure`
- `openings`
- `vertical_geometry`
- `spaces_and_adjacency`
- `source_traceability`

Any high-severity finding blocks continuation regardless of average score.

## Review record

Author a JSON object:

```json
{
  "pass": "architectural-pass",
  "reviewer": "host-vlm",
  "decision": "refine-code",
  "pass_targets": ["openings", "source_traceability"],
  "scores": {
    "scale_and_alignment": 9,
    "envelope": 8,
    "primary_structure": 8,
    "openings": 6,
    "vertical_geometry": 7,
    "spaces_and_adjacency": 7,
    "source_traceability": 8
  },
  "render_evidence": [
    {
      "kind": "comparison-sheet",
      "path": "output/comparison-sheet.png",
      "sha256": "<sha256-of-the-current-file>"
    }
  ],
  "issues": [
    {
      "severity": "high",
      "region": "sheet:001@x=0.68,y=0.10,w=0.18,h=0.16",
      "element_ids": ["WIN-012"],
      "observation": "The north bedroom window is absent in the render.",
      "action": "Add the evidenced opening to W-014."
    }
  ],
  "summary": "Envelope aligns; one supported window is missing."
}
```

All seven score keys are required. `pass_targets` names the score dimensions
being advanced by this pass. `render_evidence` must include a comparison image
inside the job and the actual SHA-256 of that current file; the recorder
verifies the path and digest before appending history.

Use only these decisions:

- `continue`
- `refine-spec`
- `refine-code`
- `request-input`
- `stop`

## Acceptance

Continue only when:

- no unresolved high-severity issue remains;
- scale and main envelope score at least 8;
- the current pass target scores at least 7;
- unsupported geometry is marked as assumption;
- the comparison uses actual current renders.

Never score from code, a spec, or memory of a previous render.

## Final audit

Prefer a fresh context. First list observed mismatches without reading the
builder's rationale. Then classify each mismatch and decide whether it blocks
delivery.

If two consecutive cycles do not materially improve the same issue, stop and
deliver `needs-confirmation` or `blocked` with the evidence.
