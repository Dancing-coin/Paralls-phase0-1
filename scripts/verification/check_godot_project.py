from __future__ import annotations

import os
import re
from pathlib import Path

from common import artifact_ref, read_text, repo_root, verification_dir, write_json, write_markdown


RESOURCE_PATTERN = re.compile(r"res://([^\"'\)\],\s]+)")
GENERATED_ARTIFACT_ROOT = ".harness/verification/"


def _result(result_id: str, title: str, proved: bool, evidence: list[str], notes: str = "") -> dict[str, object]:
    return {
        "id": result_id,
        "title": title,
        "status": "proved" if proved else "missing",
        "evidence": evidence if proved else [],
        "notes": notes,
    }


def _resource_to_path(project_root: Path, resource: str) -> Path:
    return project_root / resource.removeprefix("res://")


def _is_dynamic_resource_reference(resource: str) -> bool:
    """Ignore runtime-composed GDScript paths while checking literal resources."""
    return "%" in resource or "{" in resource or "}" in resource


def _project_resources(project_root: Path) -> list[tuple[Path, str]]:
    resources: list[tuple[Path, str]] = []
    scan_roots = [project_root / "project.godot", project_root / "scenes", project_root / "scripts"]
    for root in scan_roots:
        paths = [root] if root.is_file() else list(root.rglob("*"))
        for path in paths:
            if not path.is_file() or path.suffix not in {".godot", ".tscn", ".gd", ".tres"}:
                continue
            # MainDemo and generated scene sources can be very large. Resource
            # references are line-local in Godot text formats, so scan without
            # materializing an entire scene in memory.
            with path.open(encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    for match in RESOURCE_PATTERN.finditer(line):
                        resource = match.group(1)
                        if resource.startswith(GENERATED_ARTIFACT_ROOT):
                            continue
                        resources.append((path, "res://" + resource))
    return resources


def _main_scene(project_root: Path) -> str:
    match = re.search(r'run/main_scene="(res://[^"]+)"', read_text(project_root / "project.godot"))
    return match.group(1) if match else ""


def _autoload_resources(project_root: Path) -> list[str]:
    resources: list[str] = []
    in_autoload = False
    for line in read_text(project_root / "project.godot").splitlines():
        stripped = line.strip()
        if stripped == "[autoload]":
            in_autoload = True
            continue
        if in_autoload and stripped.startswith("[") and stripped.endswith("]"):
            break
        if in_autoload and "res://" in stripped:
            match = re.search(r'"?\*?(res://[^"]+)"?', stripped)
            if match:
                resources.append(match.group(1))
    return resources


def _blend_files(project_root: Path) -> list[str]:
    files = []
    for directory, subdirs, names in os.walk(project_root):
        subdirs[:] = [name for name in subdirs if name not in {".git", ".godot", ".venv", ".worktrees"}]
        files.extend(artifact_ref(project_root, Path(directory) / name).replace("\\", "/")
                     for name in names if name.endswith(".blend"))
    return sorted(files)


def _blend_import_is_noninteractive(project_root: Path, blend_files: list[str]) -> bool:
    if not blend_files:
        return True
    return bool(re.search(r"(?m)^import/blender/enabled=false$", read_text(project_root / "project.godot")))


def evaluate_godot_project(project_root: Path) -> dict[str, object]:
    main_scene = _main_scene(project_root)
    autoloads = _autoload_resources(project_root)
    blend_files = _blend_files(project_root)
    missing_autoloads = [resource for resource in autoloads if not _resource_to_path(project_root, resource).exists()]
    missing_resources = [
        f"{source.relative_to(project_root)} -> {resource}"
        for source, resource in _project_resources(project_root)
        if not _is_dynamic_resource_reference(resource)
        if not _resource_to_path(project_root, resource).exists()
    ]

    results = [
        _result(
            "project_main_scene_exists",
            "Godot project declares a main scene and the scene exists",
            bool(main_scene) and _resource_to_path(project_root, main_scene).exists(),
            [main_scene] if main_scene else [],
            main_scene or "run/main_scene missing",
        ),
        _result(
            "autoload_scripts_exist",
            "Godot autoload entries point at existing scripts",
            bool(autoloads) and not missing_autoloads,
            autoloads,
            "\n".join(missing_autoloads),
        ),
        _result(
            "scene_resource_paths_exist",
            "Godot scenes and scripts reference existing res:// resources",
            not missing_resources,
            ["project.godot", "scenes", "scripts"],
            "\n".join(missing_resources),
        ),
        _result(
            "blend_import_is_noninteractive",
            "Godot .blend import is disabled when Blender is not a project prerequisite",
            _blend_import_is_noninteractive(project_root, blend_files),
            ["project.godot", *blend_files],
            "\n".join(blend_files),
        ),
    ]
    return {
        "results": results,
        "overall_godot_project_passed": all(str(entry["status"]) == "proved" for entry in results),
    }


def main() -> int:
    project_root = repo_root()
    report = evaluate_godot_project(project_root)
    log_dir = verification_dir(project_root)
    json_path = log_dir / "godot-project-report.json"
    md_path = log_dir / "godot-project-report.md"
    write_json(json_path, report)
    write_markdown(md_path, "Godot Project Verification Report", report, "overall_godot_project_passed")

    print(f"godot_project_report_json={json_path}")
    print(f"godot_project_report_md={md_path}")
    print(f"overall_godot_project_passed={report['overall_godot_project_passed']}")
    for entry in report["results"]:
        print(f"{entry['id']}={entry['status']}")
    return 0 if report["overall_godot_project_passed"] else 1


if __name__ == "__main__":
    from pathlib import Path
    from run_context import run_scope

    with run_scope(Path(__file__).resolve().parents[2]):
        raise SystemExit(main())
