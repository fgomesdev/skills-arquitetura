# Host compatibility

The canonical skill uses only the shared `name` and `description` frontmatter
fields. Do not add host-specific fields to `SKILL.md`.

| Host | Project path | User path | Invoke |
|---|---|---|---|
| Codex | `.agents/skills/cad2bim` | `~/.agents/skills/cad2bim` | `$cad2bim ...` |
| Claude Code | `.claude/skills/cad2bim` | `~/.claude/skills/cad2bim` | `/cad2bim ...` |
| Qwen Code | `.qwen/skills/cad2bim` | `~/.qwen/skills/cad2bim` | `/cad2bim ...` |
| Kimi Code | `.kimi-code/skills/cad2bim` or `.agents/skills/cad2bim` | matching user path | `/skill:cad2bim ...` |

Use the repository installer to copy one canonical skill into host discovery
locations. Do not maintain divergent copies.

Portability covers the workflow format, not model capability. Before starting:

- confirm the active model can inspect images;
- confirm the host can run local commands and read generated files;
- confirm Python 3.10+ can import IfcOpenShell;
- stop rather than silently substituting OCR or semantic rules.

The installed Skill includes its deterministic exporter. Install the only
required IFC dependency into the Python environment used by the host:

```text
python3 -m pip install "ifcopenshell>=0.8.4,<0.9"
```

Verify and export through Skill-relative paths:

```text
python3 "<skill-root>/scripts/doctor.py" --input "<drawing>"
python3 "<skill-root>/scripts/export_model.py" "<model-spec.json>" \
  --out "<output-directory>" --formats ifc,glb,obj,stl
```

IfcOpenShell is required for IFC. GLB, OBJ, and STL serialization uses the
Python standard library, but the canonical four-format delivery requires all
four outputs to pass.

Codex-specific `agents/openai.yaml` improves UI presentation and is ignored by
other hosts.
