# Deterministic model spec contract

The LLM/VLM must author every class, coordinate, dimension, relationship, and
visibility choice. The exporter does not inspect the source drawing.

## Project and levels

Use one project unit throughout: `mm`, `cm`, `m`, `in`, or `ft`.

```json
{
  "project": {"name": "Example", "units": "m"},
  "levels": [
    {
      "id": "LEVEL-001",
      "name": "Ground Floor",
      "elevation": 0,
      "height": 3,
      "claim_state": "observed",
      "confidence": "high",
      "source_refs": ["sheet:A101@x=0.1,y=0.1,w=0.2,h=0.2"],
      "assumption": ""
    }
  ]
}
```

Element coordinates are local project coordinates. The runtime adds the
referenced level elevation to each element's Z value.

## Explicit geometry kinds

Choose `geometry.kind` explicitly. Geometry kind and IFC class are independent;
the runtime never guesses one from the other.

### Wall-like extrusion

Use for any explicitly authored straight, constant-thickness element:

```json
{
  "id": "WALL-001",
  "name": "Exterior wall",
  "ifc_class": "IfcWall",
  "level_id": "LEVEL-001",
  "geometry": {
    "kind": "wall",
    "path": [[0, 0], [6, 0]],
    "thickness": 0.2,
    "height": 3,
    "base_elevation": 0
  }
}
```

`path` must contain exactly two distinct 2D points. Thickness is centered on
the path. `base_elevation` is optional and defaults to zero.

### Polygon extrusion

Use for an explicitly authored simple footprint:

```json
{
  "id": "SLAB-001",
  "ifc_class": "IfcSlab",
  "level_id": "LEVEL-001",
  "geometry": {
    "kind": "extrusion",
    "footprint": [[0, 0], [6, 0], [6, 4], [0, 4]],
    "base_elevation": -0.2,
    "height": 0.2
  }
}
```

The footprint may be convex or concave but must be simple and have non-zero
area. The closing point is optional.

### Oriented box

Use for an explicitly authored rectangular solid:

```json
{
  "id": "COLUMN-001",
  "ifc_class": "IfcColumn",
  "level_id": "LEVEL-001",
  "geometry": {
    "kind": "box",
    "origin": [1, 1, 0],
    "size": [0.4, 0.4, 3],
    "rotation_z_degrees": 0
  }
}
```

`origin` is the lower corner before rotation. Rotation is optional and occurs
around that origin.

## IFC classes

The bundled runtime currently accepts these explicitly authored classes:

- `IfcWall`, `IfcSlab`, `IfcDoor`, `IfcWindow`, `IfcSpace`;
- `IfcColumn`, `IfcBeam`, `IfcRoof`, `IfcStair`, `IfcRailing`;
- `IfcFurniture`, `IfcOpeningElement`, `IfcBuildingElementProxy`.

Use `IfcBuildingElementProxy` only with a recorded reason. Do not choose a class
merely because its color or layer name looks plausible.

## Mesh visibility

Every element is serialized to IFC. GLB, OBJ, and STL include it unless the
model explicitly writes:

```json
"mesh_visible": false
```

This is useful for volumes such as `IfcSpace` that would obscure the physical
building in a surface viewer. The runtime does not make the choice.

## Relationships

Containment comes from each explicit `level_id`. Author opening relationships
only when the spec contains the referenced elements:

```json
{"id": "REL-001", "type": "voids", "host_id": "WALL-001", "opening_id": "OPENING-001"}
{"id": "REL-002", "type": "fills", "opening_id": "OPENING-001", "filling_id": "DOOR-001"}
```

The runtime serializes `voids` and `fills`. It does not invent openings, hosts,
or fillings and does not perform boolean repair.

## Traceability

Each level and element must include:

- `claim_state`: `observed`, `inferred`, `assumed`, or `unknown`;
- `confidence`: `low`, `medium`, `high`, or a number from zero to one;
- `source_refs`: stable evidence references;
- `assumption`: required when evidence is insufficient.

Passing validation proves only that the contract is mechanically exportable.
It does not prove the model matches the source drawing.
