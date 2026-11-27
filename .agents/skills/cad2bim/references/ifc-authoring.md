# IFC authoring guidance

Generate open, inspectable IFC rather than treating a triangulated mesh as the
only delivery. Use the bundled exporter to serialize the LLM/VLM-authored class,
geometry, level, and relationships.

## Minimum hierarchy

Author:

```text
IfcProject
└── IfcSite
    └── IfcBuilding
        └── IfcBuildingStorey
            ├── elements
            └── spaces
```

Use consistent units, world coordinates, and storey elevations. Prefer local
placements relative to the containing storey.

## Common classes

| Drawing intent | IFC class |
|---|---|
| wall | `IfcWall` or `IfcWallStandardCase` when supported |
| floor/roof slab | `IfcSlab` |
| column | `IfcColumn` |
| beam | `IfcBeam` |
| door | `IfcDoor` |
| window | `IfcWindow` |
| opening | `IfcOpeningElement` |
| stair | `IfcStair` with components where justified |
| room/area | `IfcSpace` |
| roof | `IfcRoof` plus slabs when appropriate |
| unclassified proxy | `IfcBuildingElementProxy` with an explicit reason |

The model decides the class. The runtime must not map layers or shapes to
classes automatically.

## Relationships

Explicitly author:

- spatial containment;
- aggregation of site, building, storeys, and composite elements;
- void relationships from openings to hosts;
- fill relationships from doors/windows to openings;
- type assignments and property sets only when supported.

Validate that every referenced object exists and that GUIDs are unique.

## Geometry

Prefer parametric swept solids for simple walls, slabs, columns, and openings.
Use profile and extrusion dimensions grounded in the source. Do not invent
hidden construction or detailed assemblies to make the render look richer.

## Bundled deterministic exporter

Prefer the bundled `scripts/export_model.py` route. It accepts only an explicit
model spec and:

- creates an IFC4 project, site, building, and storeys;
- writes each explicit IFC product with mesh geometry and traceability
  properties;
- assigns containment from each authored `level_id`;
- serializes authored `voids` and `fills` relationships;
- writes GLB 2.0, OBJ, and STL geometric derivatives;
- reopens every requested artifact and checks counts;
- produces byte-stable output for the same spec and exporter version.

Do not generate or execute arbitrary `build_model.py` code for geometry covered
by the contract. Extend the model spec or deterministic runtime through a
reviewed code change when a new primitive is required.

The exporter does not perform boolean repair. A `voids` relationship preserves
IFC semantics, but the authored geometry must already describe the desired
result.

## Mechanical validation is not design validation

Reopening the IFC, validating references, and rendering geometry prove that the
artifact is structurally usable. They do not prove that the model matches the
drawing or meets a BIM delivery standard. Visual review and professional review
remain separate.
