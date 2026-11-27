"""Deterministically serialize explicit CAD2BIM specs to open 3D formats.

This module intentionally has no drawing reader, OCR, computer-vision model,
layer classifier, or semantic inference. Every IFC class and every geometric
primitive must already be present in the input specification.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
from typing import Any, Iterable, Sequence
import uuid


SUPPORTED_FORMATS = ("ifc", "glb", "obj", "stl")
UNIT_TO_METERS = {
    "mm": 0.001,
    "cm": 0.01,
    "m": 1.0,
    "in": 0.0254,
    "ft": 0.3048,
}
SUPPORTED_IFC_CLASSES = {
    "IfcBeam",
    "IfcBuildingElementProxy",
    "IfcColumn",
    "IfcDoor",
    "IfcFurniture",
    "IfcOpeningElement",
    "IfcRailing",
    "IfcRoof",
    "IfcSlab",
    "IfcSpace",
    "IfcStair",
    "IfcWall",
    "IfcWindow",
}
IFC_CLASS_PATTERN = re.compile(r"^Ifc[A-Z][A-Za-z0-9_]*$")
SAFE_STEM_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
SOURCE_REFERENCE_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:.+$")
CLAIM_STATES = {"observed", "inferred", "assumed", "unknown"}
CONFIDENCE_LABELS = {"low", "medium", "high"}
STATUSES = {"draft", "built", "visually-reviewed", "needs-confirmation", "blocked"}
EPSILON = 1e-9

Point2 = tuple[float, float]
Point3 = tuple[float, float, float]
Face = tuple[int, int, int]


class ExportError(ValueError):
    """Raised when an explicit spec cannot be mechanically exported."""


@dataclass(frozen=True)
class Level:
    identifier: str
    name: str
    elevation: float
    height: float | None


@dataclass(frozen=True)
class ElementMesh:
    identifier: str
    name: str
    ifc_class: str
    level_id: str
    vertices: tuple[Point3, ...]
    faces: tuple[Face, ...]
    mesh_visible: bool
    source_refs: tuple[str, ...]
    claim_state: str
    confidence: str
    assumption: str


@dataclass(frozen=True)
class Model:
    spec_path: Path
    raw: dict[str, Any]
    project_name: str
    source_units: str
    levels: tuple[Level, ...]
    elements: tuple[ElementMesh, ...]
    relationships: tuple[dict[str, Any], ...]


def _number(value: Any, path: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ):
        raise ExportError(f"{path}: expected a finite number")
    return float(value)


def _positive(value: Any, path: str) -> float:
    result = _number(value, path)
    if result <= 0:
        raise ExportError(f"{path}: expected a number greater than zero")
    return result


def _string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ExportError(f"{path}: expected a non-empty string")
    return value.strip()


def _traceability(value: dict[str, Any], path: str) -> None:
    claim_state = _string(value.get("claim_state"), f"{path}.claim_state")
    if claim_state not in CLAIM_STATES:
        raise ExportError(
            f"{path}.claim_state: expected one of {', '.join(sorted(CLAIM_STATES))}"
        )
    confidence = value.get("confidence")
    if isinstance(confidence, str):
        if confidence not in CONFIDENCE_LABELS:
            raise ExportError(
                f"{path}.confidence: expected low, medium, high, or 0..1"
            )
    elif (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not math.isfinite(float(confidence))
        or not 0 <= float(confidence) <= 1
    ):
        raise ExportError(
            f"{path}.confidence: expected low, medium, high, or 0..1"
        )
    source_refs = value.get("source_refs")
    if not isinstance(source_refs, list) or not all(
        isinstance(reference, str)
        and SOURCE_REFERENCE_PATTERN.fullmatch(reference)
        for reference in source_refs
    ):
        raise ExportError(
            f"{path}.source_refs: expected stable prefixed references"
        )
    assumption_value = value.get("assumption")
    if not isinstance(assumption_value, str):
        raise ExportError(f"{path}.assumption: expected a string")
    has_assumption = bool(assumption_value.strip())
    if not source_refs and not has_assumption:
        raise ExportError(f"{path}: source_refs or assumption is required")
    if claim_state in {"observed", "inferred"} and not source_refs:
        raise ExportError(
            f"{path}.source_refs: required for {claim_state} claims"
        )
    if claim_state == "observed" and has_assumption:
        raise ExportError(
            f"{path}: an observed claim cannot also declare an assumption"
        )
    if claim_state in {"assumed", "unknown"} and not has_assumption:
        raise ExportError(
            f"{path}.assumption: required for {claim_state} claims"
        )


def _point(
    value: Any,
    dimensions: int,
    path: str,
    scale: float,
) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != dimensions:
        raise ExportError(f"{path}: expected an array of {dimensions} numbers")
    return tuple(_number(item, f"{path}[{index}]") * scale for index, item in enumerate(value))


def _polygon_area(points: Sequence[Point2]) -> float:
    return 0.5 * sum(
        x1 * y2 - x2 * y1
        for (x1, y1), (x2, y2) in zip(points, (*points[1:], points[0]))
    )


def _cross_2d(a: Point2, b: Point2, c: Point2) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _point_in_triangle(point: Point2, a: Point2, b: Point2, c: Point2) -> bool:
    cross_a = _cross_2d(a, b, point)
    cross_b = _cross_2d(b, c, point)
    cross_c = _cross_2d(c, a, point)
    return cross_a >= -EPSILON and cross_b >= -EPSILON and cross_c >= -EPSILON


def _point_on_segment(point: Point2, a: Point2, b: Point2) -> bool:
    return (
        abs(_cross_2d(a, b, point)) <= EPSILON
        and min(a[0], b[0]) - EPSILON
        <= point[0]
        <= max(a[0], b[0]) + EPSILON
        and min(a[1], b[1]) - EPSILON
        <= point[1]
        <= max(a[1], b[1]) + EPSILON
    )


def _segments_intersect(a: Point2, b: Point2, c: Point2, d: Point2) -> bool:
    ab_c = _cross_2d(a, b, c)
    ab_d = _cross_2d(a, b, d)
    cd_a = _cross_2d(c, d, a)
    cd_b = _cross_2d(c, d, b)
    if (
        ((ab_c > EPSILON and ab_d < -EPSILON) or (ab_c < -EPSILON and ab_d > EPSILON))
        and ((cd_a > EPSILON and cd_b < -EPSILON) or (cd_a < -EPSILON and cd_b > EPSILON))
    ):
        return True
    return (
        (abs(ab_c) <= EPSILON and _point_on_segment(c, a, b))
        or (abs(ab_d) <= EPSILON and _point_on_segment(d, a, b))
        or (abs(cd_a) <= EPSILON and _point_on_segment(a, c, d))
        or (abs(cd_b) <= EPSILON and _point_on_segment(b, c, d))
    )


def _validate_simple_polygon(points: Sequence[Point2], path: str) -> None:
    count = len(points)
    if count < 3:
        raise ExportError(f"{path}: expected at least three footprint points")
    for index, point in enumerate(points):
        if point == points[(index + 1) % count]:
            raise ExportError(f"{path}: adjacent footprint points must be distinct")
    for first in range(count):
        a = points[first]
        b = points[(first + 1) % count]
        for second in range(first + 1, count):
            if second in {first, (first + 1) % count}:
                continue
            if first == 0 and second == count - 1:
                continue
            c = points[second]
            d = points[(second + 1) % count]
            if _segments_intersect(a, b, c, d):
                raise ExportError(
                    f"{path}: footprint must be a simple polygon; "
                    f"edges {first} and {second} intersect"
                )


def _triangulate_polygon(points: Sequence[Point2], path: str) -> list[Face]:
    if len(points) < 3:
        raise ExportError(f"{path}: expected at least three footprint points")
    clean = list(points)
    if len(clean) > 3 and clean[0] == clean[-1]:
        clean.pop()
    _validate_simple_polygon(clean, path)
    if abs(_polygon_area(clean)) <= EPSILON:
        raise ExportError(f"{path}: footprint area must be non-zero")
    if _polygon_area(clean) < 0:
        clean.reverse()

    remaining = list(range(len(clean)))
    triangles: list[Face] = []
    guard = 0
    while len(remaining) > 3:
        ear_found = False
        for cursor, current in enumerate(remaining):
            previous = remaining[cursor - 1]
            following = remaining[(cursor + 1) % len(remaining)]
            a, b, c = clean[previous], clean[current], clean[following]
            if _cross_2d(a, b, c) <= EPSILON:
                continue
            if any(
                _point_in_triangle(clean[candidate], a, b, c)
                for candidate in remaining
                if candidate not in {previous, current, following}
            ):
                continue
            triangles.append((previous, current, following))
            del remaining[cursor]
            ear_found = True
            break
        guard += 1
        if not ear_found or guard > len(clean) * len(clean):
            raise ExportError(
                f"{path}: footprint must be a simple polygon without self-intersections"
            )
    triangles.append((remaining[0], remaining[1], remaining[2]))
    return triangles


def _extrude_polygon(
    footprint: Sequence[Point2],
    base_z: float,
    height: float,
    path: str,
) -> tuple[tuple[Point3, ...], tuple[Face, ...]]:
    clean = list(footprint)
    if len(clean) > 3 and clean[0] == clean[-1]:
        clean.pop()
    _validate_simple_polygon(clean, path)
    if _polygon_area(clean) < 0:
        clean.reverse()
    top_triangles = _triangulate_polygon(clean, path)
    vertex_count = len(clean)
    vertices = tuple(
        [(x, y, base_z) for x, y in clean]
        + [(x, y, base_z + height) for x, y in clean]
    )
    faces: list[Face] = []
    faces.extend((a, c, b) for a, b, c in top_triangles)
    faces.extend(
        (a + vertex_count, b + vertex_count, c + vertex_count)
        for a, b, c in top_triangles
    )
    for index in range(vertex_count):
        following = (index + 1) % vertex_count
        faces.append((index, following, following + vertex_count))
        faces.append((index, following + vertex_count, index + vertex_count))
    return vertices, tuple(faces)


def _wall_geometry(
    geometry: dict[str, Any],
    scale: float,
    level_elevation: float,
    path: str,
) -> tuple[tuple[Point3, ...], tuple[Face, ...]]:
    raw_path = geometry.get("path")
    if not isinstance(raw_path, list) or len(raw_path) != 2:
        raise ExportError(f"{path}.path: wall geometry requires exactly two 2D points")
    p1 = _point(raw_path[0], 2, f"{path}.path[0]", scale)
    p2 = _point(raw_path[1], 2, f"{path}.path[1]", scale)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length <= EPSILON:
        raise ExportError(f"{path}.path: wall endpoints must be different")
    thickness = _positive(geometry.get("thickness"), f"{path}.thickness") * scale
    height = _positive(geometry.get("height"), f"{path}.height") * scale
    base = (
        _number(geometry.get("base_elevation", 0), f"{path}.base_elevation") * scale
        + level_elevation
    )
    normal_x = -dy / length * thickness / 2
    normal_y = dx / length * thickness / 2
    footprint: list[Point2] = [
        (p1[0] - normal_x, p1[1] - normal_y),
        (p2[0] - normal_x, p2[1] - normal_y),
        (p2[0] + normal_x, p2[1] + normal_y),
        (p1[0] + normal_x, p1[1] + normal_y),
    ]
    return _extrude_polygon(footprint, base, height, f"{path}.path")


def _extrusion_geometry(
    geometry: dict[str, Any],
    scale: float,
    level_elevation: float,
    path: str,
) -> tuple[tuple[Point3, ...], tuple[Face, ...]]:
    raw_footprint = geometry.get("footprint")
    if not isinstance(raw_footprint, list):
        raise ExportError(f"{path}.footprint: expected an array of 2D points")
    footprint = [
        _point(point, 2, f"{path}.footprint[{index}]", scale)
        for index, point in enumerate(raw_footprint)
    ]
    height = _positive(geometry.get("height"), f"{path}.height") * scale
    base = (
        _number(geometry.get("base_elevation", 0), f"{path}.base_elevation") * scale
        + level_elevation
    )
    return _extrude_polygon(footprint, base, height, f"{path}.footprint")


def _box_geometry(
    geometry: dict[str, Any],
    scale: float,
    level_elevation: float,
    path: str,
) -> tuple[tuple[Point3, ...], tuple[Face, ...]]:
    origin = _point(geometry.get("origin"), 3, f"{path}.origin", scale)
    raw_size = geometry.get("size")
    if not isinstance(raw_size, list) or len(raw_size) != 3:
        raise ExportError(f"{path}.size: expected an array of three positive numbers")
    size = tuple(
        _positive(value, f"{path}.size[{index}]") * scale
        for index, value in enumerate(raw_size)
    )
    angle = math.radians(
        _number(geometry.get("rotation_z_degrees", 0), f"{path}.rotation_z_degrees")
    )
    cosine, sine = math.cos(angle), math.sin(angle)

    def rotate(local_x: float, local_y: float) -> Point2:
        return (
            origin[0] + local_x * cosine - local_y * sine,
            origin[1] + local_x * sine + local_y * cosine,
        )

    footprint = [
        rotate(0, 0),
        rotate(size[0], 0),
        rotate(size[0], size[1]),
        rotate(0, size[1]),
    ]
    return _extrude_polygon(
        footprint,
        origin[2] + level_elevation,
        size[2],
        f"{path}.size",
    )


def _element_mesh(
    element: dict[str, Any],
    index: int,
    scale: float,
    levels: dict[str, Level],
) -> ElementMesh:
    path = f"$.elements[{index}]"
    identifier = _string(element.get("id"), f"{path}.id")
    name = _string(element.get("name", identifier), f"{path}.name")
    ifc_class = _string(element.get("ifc_class"), f"{path}.ifc_class")
    if not IFC_CLASS_PATTERN.fullmatch(ifc_class):
        raise ExportError(f"{path}.ifc_class: invalid IFC class name")
    if ifc_class not in SUPPORTED_IFC_CLASSES:
        raise ExportError(
            f"{path}.ifc_class: {ifc_class} is not in this runtime's explicit "
            f"export allowlist ({', '.join(sorted(SUPPORTED_IFC_CLASSES))})"
        )
    level_id = _string(element.get("level_id"), f"{path}.level_id")
    if level_id not in levels:
        raise ExportError(f"{path}.level_id: unresolved level {level_id!r}")
    geometry = element.get("geometry")
    if not isinstance(geometry, dict):
        raise ExportError(f"{path}.geometry: expected an object")
    kind = _string(geometry.get("kind"), f"{path}.geometry.kind")
    if kind == "wall":
        vertices, faces = _wall_geometry(
            geometry, scale, levels[level_id].elevation, f"{path}.geometry"
        )
    elif kind == "extrusion":
        vertices, faces = _extrusion_geometry(
            geometry, scale, levels[level_id].elevation, f"{path}.geometry"
        )
    elif kind == "box":
        vertices, faces = _box_geometry(
            geometry, scale, levels[level_id].elevation, f"{path}.geometry"
        )
    else:
        raise ExportError(
            f"{path}.geometry.kind: expected wall, extrusion, or box; got {kind!r}"
        )
    mesh_visible = element.get("mesh_visible", True)
    if not isinstance(mesh_visible, bool):
        raise ExportError(f"{path}.mesh_visible: expected a boolean")
    raw_refs = element.get("source_refs", [])
    if not isinstance(raw_refs, list) or not all(isinstance(ref, str) for ref in raw_refs):
        raise ExportError(f"{path}.source_refs: expected an array of strings")
    confidence_value = element.get("confidence", "")
    confidence = str(confidence_value) if confidence_value != "" else ""
    return ElementMesh(
        identifier=identifier,
        name=name,
        ifc_class=ifc_class,
        level_id=level_id,
        vertices=vertices,
        faces=faces,
        mesh_visible=mesh_visible,
        source_refs=tuple(raw_refs),
        claim_state=str(element.get("claim_state", "")),
        confidence=confidence,
        assumption=str(element.get("assumption", "")),
    )


def load_model(spec_path: str | Path) -> Model:
    """Load and mechanically validate an explicit model spec."""

    path = Path(spec_path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExportError(f"cannot read model spec {path}: {error}") from error
    if not isinstance(raw, dict):
        raise ExportError("$: expected a JSON object")
    schema_version = _string(raw.get("schema_version"), "$.schema_version")
    if schema_version != "0.2":
        raise ExportError(
            f"$.schema_version: exporter 0.2 requires contract version 0.2, "
            f"got {schema_version!r}"
        )
    status = _string(raw.get("status"), "$.status")
    if status not in STATUSES:
        raise ExportError(f"$.status: expected one of {', '.join(sorted(STATUSES))}")
    project = raw.get("project")
    if not isinstance(project, dict):
        raise ExportError("$.project: expected an object")
    project_name = _string(project.get("name"), "$.project.name")
    units = _string(project.get("units"), "$.project.units")
    if units not in UNIT_TO_METERS:
        raise ExportError(
            f"$.project.units: expected one of {', '.join(UNIT_TO_METERS)}"
        )
    scale = UNIT_TO_METERS[units]
    source = raw.get("source")
    if not isinstance(source, dict):
        raise ExportError("$.source: expected an object")
    _string(source.get("manifest"), "$.source.manifest")
    for key in ("scale_evidence", "limitations"):
        value = source.get(key)
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            raise ExportError(f"$.source.{key}: expected an array of strings")

    raw_levels = raw.get("levels")
    if not isinstance(raw_levels, list) or not raw_levels:
        raise ExportError("$.levels: expected at least one level")
    levels: list[Level] = []
    level_ids: set[str] = set()
    for index, value in enumerate(raw_levels):
        level_path = f"$.levels[{index}]"
        if not isinstance(value, dict):
            raise ExportError(f"{level_path}: expected an object")
        _traceability(value, level_path)
        identifier = _string(value.get("id"), f"{level_path}.id")
        if identifier in level_ids:
            raise ExportError(f"{level_path}.id: duplicate id {identifier!r}")
        level_ids.add(identifier)
        height_value = value.get("height")
        height = (
            None
            if height_value is None
            else _positive(height_value, f"{level_path}.height") * scale
        )
        levels.append(
            Level(
                identifier=identifier,
                name=_string(value.get("name", identifier), f"{level_path}.name"),
                elevation=_number(value.get("elevation"), f"{level_path}.elevation")
                * scale,
                height=height,
            )
        )
    levels_by_id = {level.identifier: level for level in levels}

    raw_elements = raw.get("elements")
    if not isinstance(raw_elements, list) or not raw_elements:
        raise ExportError("$.elements: expected at least one explicit element")
    elements: list[ElementMesh] = []
    element_ids: set[str] = set()
    for index, value in enumerate(raw_elements):
        if not isinstance(value, dict):
            raise ExportError(f"$.elements[{index}]: expected an object")
        _traceability(value, f"$.elements[{index}]")
        mesh = _element_mesh(value, index, scale, levels_by_id)
        if mesh.identifier in element_ids:
            raise ExportError(
                f"$.elements[{index}].id: duplicate id {mesh.identifier!r}"
            )
        element_ids.add(mesh.identifier)
        elements.append(mesh)

    raw_relationships = raw.get("relationships", [])
    if not isinstance(raw_relationships, list):
        raise ExportError("$.relationships: expected an array")
    relationships: list[dict[str, Any]] = []
    relationship_ids: set[str] = set()
    elements_by_id = {element.identifier: element for element in elements}
    voided_openings: set[str] = set()
    filled_openings: set[str] = set()
    filling_elements: set[str] = set()
    for index, relation in enumerate(raw_relationships):
        relation_path = f"$.relationships[{index}]"
        if not isinstance(relation, dict):
            raise ExportError(f"{relation_path}: expected an object")
        relation_id = _string(relation.get("id"), f"{relation_path}.id")
        if relation_id in relationship_ids:
            raise ExportError(f"{relation_path}.id: duplicate id {relation_id!r}")
        relationship_ids.add(relation_id)
        relation_type = _string(relation.get("type"), f"{relation_path}.type")
        if relation_type == "voids":
            fields = ("host_id", "opening_id")
        elif relation_type == "fills":
            fields = ("opening_id", "filling_id")
        else:
            raise ExportError(
                f"{relation_path}.type: runtime supports explicit voids and fills relationships"
            )
        normalized: dict[str, Any] = {"id": relation_id, "type": relation_type}
        for field in fields:
            target = _string(relation.get(field), f"{relation_path}.{field}")
            if target not in element_ids:
                raise ExportError(
                    f"{relation_path}.{field}: unresolved element {target!r}"
                )
            normalized[field] = target
        opening_id = normalized["opening_id"]
        if elements_by_id[opening_id].ifc_class != "IfcOpeningElement":
            raise ExportError(
                f"{relation_path}.opening_id: {opening_id!r} must reference "
                "an IfcOpeningElement"
            )
        if relation_type == "voids":
            host_id = normalized["host_id"]
            if host_id == opening_id or elements_by_id[host_id].ifc_class in {
                "IfcOpeningElement",
                "IfcSpace",
            }:
                raise ExportError(
                    f"{relation_path}.host_id: expected a physical host element"
                )
            if opening_id in voided_openings:
                raise ExportError(
                    f"{relation_path}.opening_id: {opening_id!r} already voids "
                    "another host"
                )
            voided_openings.add(opening_id)
        else:
            filling_id = normalized["filling_id"]
            if filling_id == opening_id or elements_by_id[filling_id].ifc_class in {
                "IfcOpeningElement",
                "IfcSpace",
            }:
                raise ExportError(
                    f"{relation_path}.filling_id: expected a physical filling element"
                )
            if opening_id in filled_openings:
                raise ExportError(
                    f"{relation_path}.opening_id: {opening_id!r} already has a filling"
                )
            if filling_id in filling_elements:
                raise ExportError(
                    f"{relation_path}.filling_id: {filling_id!r} already fills "
                    "another opening"
                )
            filled_openings.add(opening_id)
            filling_elements.add(filling_id)
        relationships.append(normalized)

    return Model(
        spec_path=path,
        raw=raw,
        project_name=project_name,
        source_units=units,
        levels=tuple(levels),
        elements=tuple(elements),
        relationships=tuple(relationships),
    )


def _face_normal(a: Point3, b: Point3, c: Point3) -> Point3:
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    length = math.sqrt(sum(value * value for value in cross))
    if length <= EPSILON:
        return (0.0, 0.0, 0.0)
    return tuple(value / length for value in cross)  # type: ignore[return-value]


def _artifact_record(path: Path, validation: dict[str, Any]) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "validation": validation,
    }


def _visible_meshes(model: Model, format_name: str) -> list[ElementMesh]:
    meshes = [mesh for mesh in model.elements if mesh.mesh_visible]
    if not meshes:
        raise ExportError(
            f"{format_name.upper()} export requires at least one element with "
            "mesh_visible=true"
        )
    return meshes


def _stable_ifc_guid(seed: str) -> str:
    import ifcopenshell.guid

    value = uuid.uuid5(uuid.NAMESPACE_URL, f"https://cad2bim.dev/{seed}")
    return ifcopenshell.guid.compress(value.hex)


def _export_ifc(model: Model, path: Path) -> dict[str, Any]:
    try:
        import ifcopenshell
        import ifcopenshell.api.aggregate
        import ifcopenshell.api.context
        import ifcopenshell.api.feature
        import ifcopenshell.api.geometry
        import ifcopenshell.api.project
        import ifcopenshell.api.pset
        import ifcopenshell.api.root
        import ifcopenshell.api.spatial
        import ifcopenshell.api.unit
    except ImportError as error:
        raise ExportError(
            "IFC export requires IfcOpenShell. Install the project with "
            "`python3 -m pip install .` using Python 3.10 or newer."
        ) from error

    ifc = ifcopenshell.api.project.create_file(version="IFC4")
    project = ifcopenshell.api.root.create_entity(
        ifc, ifc_class="IfcProject", name=model.project_name
    )
    length = ifcopenshell.api.unit.add_si_unit(ifc, unit_type="LENGTHUNIT")
    area = ifcopenshell.api.unit.add_si_unit(ifc, unit_type="AREAUNIT")
    volume = ifcopenshell.api.unit.add_si_unit(ifc, unit_type="VOLUMEUNIT")
    ifcopenshell.api.unit.assign_unit(ifc, units=[length, area, volume])
    model_context = ifcopenshell.api.context.add_context(
        ifc, context_type="Model"
    )
    body_context = ifcopenshell.api.context.add_context(
        ifc,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_context,
    )

    site = ifcopenshell.api.root.create_entity(
        ifc, ifc_class="IfcSite", name=f"{model.project_name} Site"
    )
    building = ifcopenshell.api.root.create_entity(
        ifc, ifc_class="IfcBuilding", name=model.project_name
    )
    ifcopenshell.api.aggregate.assign_object(
        ifc, products=[site], relating_object=project
    )
    ifcopenshell.api.aggregate.assign_object(
        ifc, products=[building], relating_object=site
    )

    storeys: dict[str, Any] = {}
    for level in model.levels:
        storey = ifcopenshell.api.root.create_entity(
            ifc, ifc_class="IfcBuildingStorey", name=level.name
        )
        storey.Elevation = level.elevation
        ifcopenshell.api.aggregate.assign_object(
            ifc, products=[storey], relating_object=building
        )
        storeys[level.identifier] = storey

    products: dict[str, Any] = {}
    for element in model.elements:
        product = ifcopenshell.api.root.create_entity(
            ifc, ifc_class=element.ifc_class, name=element.name
        )
        if hasattr(product, "Tag"):
            product.Tag = element.identifier
        representation = ifcopenshell.api.geometry.add_mesh_representation(
            ifc,
            context=body_context,
            vertices=[list(element.vertices)],
            faces=[[list(face) for face in element.faces]],
        )
        for item in representation.Items:
            if item.is_a("IfcPolygonalFaceSet"):
                item.Closed = True
        ifcopenshell.api.geometry.assign_representation(
            ifc, product=product, representation=representation
        )
        ifcopenshell.api.geometry.edit_object_placement(ifc, product=product)
        if element.ifc_class == "IfcSpace":
            ifcopenshell.api.aggregate.assign_object(
                ifc,
                products=[product],
                relating_object=storeys[element.level_id],
            )
        elif element.ifc_class != "IfcOpeningElement":
            ifcopenshell.api.spatial.assign_container(
                ifc,
                products=[product],
                relating_structure=storeys[element.level_id],
            )
        pset = ifcopenshell.api.pset.add_pset(
            ifc, product=product, name="Pset_CAD2BIMTraceability"
        )
        ifcopenshell.api.pset.edit_pset(
            ifc,
            pset=pset,
            properties={
                "ElementId": element.identifier,
                "SourceRefs": " | ".join(element.source_refs),
                "ClaimState": element.claim_state,
                "Confidence": element.confidence,
                "Assumption": element.assumption,
            },
        )
        products[element.identifier] = product

    for relation in model.relationships:
        if relation["type"] == "voids":
            ifcopenshell.api.feature.add_feature(
                ifc,
                feature=products[relation["opening_id"]],
                element=products[relation["host_id"]],
            )
        elif relation["type"] == "fills":
            ifcopenshell.api.feature.add_filling(
                ifc,
                opening=products[relation["opening_id"]],
                element=products[relation["filling_id"]],
            )

    def related_object_key(entity: Any) -> tuple[str, str, int]:
        return (
            str(getattr(entity, "Tag", "") or ""),
            str(getattr(entity, "Name", "") or ""),
            entity.id(),
        )

    # IfcOpenShell's aggregate helpers intentionally de-duplicate through sets.
    # Sort the resulting relationship arrays so repeated exports are byte-stable.
    for relation in ifc.by_type("IfcRelContainedInSpatialStructure"):
        relation.RelatedElements = tuple(
            sorted(relation.RelatedElements, key=related_object_key)
        )
    for relation in ifc.by_type("IfcRelAggregates"):
        relation.RelatedObjects = tuple(
            sorted(relation.RelatedObjects, key=related_object_key)
        )
    for assignment in ifc.by_type("IfcUnitAssignment"):
        assignment.Units = tuple(
            sorted(
                assignment.Units,
                key=lambda unit: (
                    str(getattr(unit, "UnitType", "") or ""),
                    str(getattr(unit, "Name", "") or ""),
                    unit.id(),
                ),
            )
        )

    for index, root in enumerate(ifc.by_type("IfcRoot")):
        label = getattr(root, "Tag", None) or getattr(root, "Name", None) or index
        root.GlobalId = _stable_ifc_guid(
            f"{model.project_name}/{root.is_a()}/{label}/{index}"
        )

    ifc.header.file_description.description = (
        "ViewDefinition [DesignTransferView]",
        "CAD2BIM explicit-spec export",
    )
    ifc.header.file_name.name = path.name
    ifc.header.file_name.time_stamp = "1970-01-01T00:00:00"
    ifc.header.file_name.author = ("CAD2BIM",)
    ifc.header.file_name.organization = ("CAD2BIM",)
    ifc.header.file_name.preprocessor_version = "CAD2BIM 0.2.0"
    ifc.header.file_name.originating_system = "CAD2BIM deterministic exporter"
    ifc.write(str(path))

    reopened = ifcopenshell.open(str(path))
    if reopened.schema != "IFC4":
        raise ExportError(f"IFC reopen validation returned schema {reopened.schema}")
    if len(reopened.by_type("IfcProject")) != 1:
        raise ExportError("IFC reopen validation expected exactly one IfcProject")
    if len(reopened.by_type("IfcBuildingStorey")) != len(model.levels):
        raise ExportError("IFC reopen validation found an unexpected storey count")
    expected_classes: dict[str, int] = {}
    for element in model.elements:
        expected_classes[element.ifc_class] = (
            expected_classes.get(element.ifc_class, 0) + 1
        )
    actual_classes = {
        ifc_class: len(reopened.by_type(ifc_class))
        for ifc_class in sorted(expected_classes)
    }
    for ifc_class, expected in expected_classes.items():
        if actual_classes[ifc_class] != expected:
            raise ExportError(
                f"IFC reopen validation expected {expected} {ifc_class} "
                f"entities, found {actual_classes[ifc_class]}"
            )
    expected_voids = {
        (relation["host_id"], relation["opening_id"])
        for relation in model.relationships
        if relation["type"] == "voids"
    }
    actual_voids = {
        (
            str(relation.RelatingBuildingElement.Tag),
            str(relation.RelatedOpeningElement.Tag),
        )
        for relation in reopened.by_type("IfcRelVoidsElement")
    }
    if actual_voids != expected_voids:
        raise ExportError(
            "IFC reopen validation found unexpected void relationship endpoints"
        )
    expected_fills = {
        (relation["opening_id"], relation["filling_id"])
        for relation in model.relationships
        if relation["type"] == "fills"
    }
    actual_fills = {
        (
            str(relation.RelatingOpeningElement.Tag),
            str(relation.RelatedBuildingElement.Tag),
        )
        for relation in reopened.by_type("IfcRelFillsElement")
    }
    if actual_fills != expected_fills:
        raise ExportError(
            "IFC reopen validation found unexpected fill relationship endpoints"
        )
    return {
        "reopened": True,
        "schema": reopened.schema,
        "project_count": 1,
        "storey_count": len(model.levels),
        "element_count": len(model.elements),
        "classes": actual_classes,
        "relationships": {
            "voids": len(actual_voids),
            "fills": len(actual_fills),
        },
    }


def _pack_floats(values: Iterable[float]) -> bytes:
    items = tuple(values)
    return struct.pack(f"<{len(items)}f", *items)


def _pack_uint32(values: Iterable[int]) -> bytes:
    items = tuple(values)
    return struct.pack(f"<{len(items)}I", *items)


def _export_glb(model: Model, path: Path) -> dict[str, Any]:
    meshes = _visible_meshes(model, "glb")

    binary = bytearray()
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    gltf_meshes: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    material_indexes: dict[str, int] = {}
    palette = {
        "IfcWall": [0.88, 0.86, 0.80, 1.0],
        "IfcSlab": [0.58, 0.62, 0.69, 1.0],
        "IfcDoor": [0.60, 0.38, 0.22, 1.0],
        "IfcWindow": [0.18, 0.55, 0.76, 0.68],
        "IfcColumn": [0.74, 0.76, 0.79, 1.0],
        "IfcBeam": [0.68, 0.70, 0.74, 1.0],
    }

    def append_view(data: bytes, target: int) -> int:
        while len(binary) % 4:
            binary.append(0)
        offset = len(binary)
        binary.extend(data)
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": offset,
                "byteLength": len(data),
                "target": target,
            }
        )
        return len(buffer_views) - 1

    def material_index(ifc_class: str) -> int:
        if ifc_class not in material_indexes:
            color = palette.get(ifc_class, [0.78, 0.79, 0.82, 1.0])
            material_indexes[ifc_class] = len(materials)
            material: dict[str, Any] = {
                "name": ifc_class,
                "pbrMetallicRoughness": {
                    "baseColorFactor": color,
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.86,
                },
                "doubleSided": True,
            }
            if color[3] < 1:
                material["alphaMode"] = "BLEND"
            materials.append(material)
        return material_indexes[ifc_class]

    for mesh in meshes:
        # glTF is Y-up. Duplicate face vertices so architectural edges retain
        # flat normals instead of being smoothed across adjacent wall faces.
        positions: list[Point3] = []
        normals: list[Point3] = []
        for face in mesh.faces:
            source_vertices = tuple(mesh.vertices[index] for index in face)
            source_normal = _face_normal(*source_vertices)
            transformed_normal = (
                source_normal[0],
                source_normal[2],
                -source_normal[1],
            )
            for x, y, z in source_vertices:
                positions.append((x, z, -y))
                normals.append(transformed_normal)
        indices = list(range(len(positions)))
        position_view = append_view(
            _pack_floats(value for point in positions for value in point),
            34962,
        )
        normal_view = append_view(
            _pack_floats(value for point in normals for value in point),
            34962,
        )
        index_view = append_view(
            _pack_uint32(indices),
            34963,
        )
        minimum = [min(point[axis] for point in positions) for axis in range(3)]
        maximum = [max(point[axis] for point in positions) for axis in range(3)]
        position_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": position_view,
                "componentType": 5126,
                "count": len(positions),
                "type": "VEC3",
                "min": minimum,
                "max": maximum,
            }
        )
        normal_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": normal_view,
                "componentType": 5126,
                "count": len(normals),
                "type": "VEC3",
            }
        )
        index_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": index_view,
                "componentType": 5125,
                "count": len(mesh.faces) * 3,
                "type": "SCALAR",
                "min": [0],
                "max": [len(positions) - 1],
            }
        )
        gltf_meshes.append(
            {
                "name": mesh.identifier,
                "primitives": [
                    {
                        "attributes": {
                            "POSITION": position_accessor,
                            "NORMAL": normal_accessor,
                        },
                        "indices": index_accessor,
                        "material": material_index(mesh.ifc_class),
                        "mode": 4,
                    }
                ],
                "extras": {
                    "ifcClass": mesh.ifc_class,
                    "elementId": mesh.identifier,
                },
            }
        )
        nodes.append(
            {
                "name": mesh.identifier,
                "mesh": len(gltf_meshes) - 1,
                "extras": {"ifcClass": mesh.ifc_class},
            }
        )

    document = {
        "asset": {
            "version": "2.0",
            "generator": "CAD2BIM deterministic exporter 0.2.0",
            "extras": {
                "project": model.project_name,
                "semanticInference": False,
            },
        },
        "scene": 0,
        "scenes": [{"name": model.project_name, "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": gltf_meshes,
        "materials": materials,
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_chunk = json.dumps(
        document, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    while len(json_chunk) % 4:
        json_chunk += b" "
    while len(binary) % 4:
        binary.append(0)
    total_length = 12 + 8 + len(json_chunk) + 8 + len(binary)
    payload = (
        struct.pack("<4sII", b"glTF", 2, total_length)
        + struct.pack("<II", len(json_chunk), 0x4E4F534A)
        + json_chunk
        + struct.pack("<II", len(binary), 0x004E4942)
        + bytes(binary)
    )
    path.write_bytes(payload)

    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise ExportError("GLB validation failed its binary header")
    json_length, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise ExportError("GLB validation did not find a JSON chunk")
    reopened = json.loads(data[20 : 20 + json_length].decode("utf-8"))
    if reopened.get("asset", {}).get("version") != "2.0":
        raise ExportError("GLB validation did not reopen a glTF 2.0 asset")
    if len(reopened.get("meshes", [])) != len(meshes):
        raise ExportError("GLB validation found an unexpected mesh count")
    return {
        "reopened": True,
        "gltf_version": "2.0",
        "mesh_count": len(meshes),
        "node_count": len(nodes),
        "triangle_count": sum(len(mesh.faces) for mesh in meshes),
    }


def _export_obj(model: Model, path: Path) -> dict[str, Any]:
    meshes = _visible_meshes(model, "obj")
    lines = [
        "# CAD2BIM deterministic OBJ export",
        f"# project: {model.project_name}",
        "# semantic_inference: false",
    ]
    vertex_offset = 1
    face_count = 0
    for mesh in meshes:
        lines.append(f"o {mesh.identifier}")
        lines.append(f"g {mesh.ifc_class}")
        lines.extend(
            f"v {x:.9f} {y:.9f} {z:.9f}" for x, y, z in mesh.vertices
        )
        for a, b, c in mesh.faces:
            lines.append(
                f"f {a + vertex_offset} {b + vertex_offset} {c + vertex_offset}"
            )
            face_count += 1
        vertex_offset += len(mesh.vertices)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    reopened_lines = path.read_text(encoding="utf-8").splitlines()
    vertex_count = sum(line.startswith("v ") for line in reopened_lines)
    reopened_faces = sum(line.startswith("f ") for line in reopened_lines)
    if vertex_count != vertex_offset - 1 or reopened_faces != face_count:
        raise ExportError("OBJ validation found an unexpected vertex or face count")
    return {
        "reopened": True,
        "object_count": len(meshes),
        "vertex_count": vertex_count,
        "triangle_count": reopened_faces,
    }


def _export_stl(model: Model, path: Path) -> dict[str, Any]:
    meshes = _visible_meshes(model, "stl")
    lines = ["solid cad2bim"]
    face_count = 0
    for mesh in meshes:
        for a, b, c in mesh.faces:
            vertices = (mesh.vertices[a], mesh.vertices[b], mesh.vertices[c])
            normal = _face_normal(*vertices)
            lines.append(
                f"  facet normal {normal[0]:.9f} {normal[1]:.9f} {normal[2]:.9f}"
            )
            lines.append("    outer loop")
            lines.extend(
                f"      vertex {x:.9f} {y:.9f} {z:.9f}" for x, y, z in vertices
            )
            lines.append("    endloop")
            lines.append("  endfacet")
            face_count += 1
    lines.append("endsolid cad2bim")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    reopened = path.read_text(encoding="ascii")
    reopened_faces = reopened.count("  facet normal ")
    if not reopened.startswith("solid cad2bim\n") or reopened_faces != face_count:
        raise ExportError("STL validation found an invalid header or facet count")
    return {
        "reopened": True,
        "solid_count": 1,
        "source_object_count": len(meshes),
        "triangle_count": reopened_faces,
    }


def export_bundle(
    spec_path: str | Path,
    output_directory: str | Path,
    *,
    formats: Sequence[str] = SUPPORTED_FORMATS,
    stem: str = "model",
) -> dict[str, Any]:
    """Export requested formats and mechanically reopen every artifact."""

    if not SAFE_STEM_PATTERN.fullmatch(stem):
        raise ExportError(
            "--stem must start with an alphanumeric character and contain only "
            "letters, numbers, dots, underscores, or hyphens"
        )
    normalized_formats = tuple(dict.fromkeys(value.lower() for value in formats))
    unknown = sorted(set(normalized_formats) - set(SUPPORTED_FORMATS))
    if unknown:
        raise ExportError(f"unsupported format(s): {', '.join(unknown)}")
    if not normalized_formats:
        raise ExportError("at least one export format is required")

    model = load_model(spec_path)
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    copied_spec = output / "model-spec.json"
    if model.spec_path.resolve() != copied_spec.resolve():
        shutil.copyfile(model.spec_path, copied_spec)

    exporters = {
        "ifc": _export_ifc,
        "glb": _export_glb,
        "obj": _export_obj,
        "stl": _export_stl,
    }
    artifacts: dict[str, Any] = {}
    for format_name in SUPPORTED_FORMATS:
        if format_name not in normalized_formats:
            continue
        target = output / f"{stem}.{format_name}"
        validation = exporters[format_name](model, target)
        artifacts[format_name] = _artifact_record(target, validation)
    artifacts["spec"] = _artifact_record(
        copied_spec,
        {
            "reopened": True,
            "element_count": len(model.elements),
            "level_count": len(model.levels),
        },
    )
    return {
        "exported": True,
        "semantic_inference": False,
        "project": model.project_name,
        "source_units": model.source_units,
        "element_count": len(model.elements),
        "visible_mesh_count": sum(element.mesh_visible for element in model.elements),
        "formats": list(normalized_formats),
        "artifacts": artifacts,
    }
