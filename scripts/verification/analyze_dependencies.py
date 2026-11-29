"""Build the backend pytest source dependency graph without importing tests."""
from __future__ import annotations

import argparse
import ast
from functools import cache
from importlib.util import resolve_name
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from tokenize import open as open_source

ROOT = Path(__file__).resolve().parents[2]
GRAPH_PATH = Path(".harness/test-dependencies.json")


def _test_names(nodes, prefix=""):
    for node in nodes:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            yield prefix + node.name
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            yield from _test_names(node.body, f"{prefix}{node.name}::")


def build_dependency_graph(root: Path) -> dict[str, list[str]]:
    backend = root / "backend"
    app_files = sorted((backend / "app").rglob("*.py"))
    test_root = backend / "tests"
    test_files = sorted(test_root.rglob("test_*.py"))
    modules = {}
    for path in [*app_files, *sorted(test_root.rglob("*.py"))]:
        parts = path.relative_to(backend).with_suffix("").parts
        parts = parts[:-1] if parts[-1] == "__init__" else parts
        modules[".".join(parts)] = path
        if path.parent == test_root and path.name != "__init__.py":
            modules.setdefault(path.stem, path)

    @cache
    def parse(path):
        with open_source(path) as source:
            return ast.parse(source.read(), filename=str(path))

    @cache
    def imports(path):
        package = ".".join(path.relative_to(backend).parts[:-1]) if path.is_relative_to(backend) else ""
        targets = set()
        for node in ast.walk(parse(path)):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    try:
                        base = resolve_name("." * node.level + base, package)
                    except ImportError:
                        continue
                names = [base, *(f"{base}.{alias.name}" for alias in node.names)]
            else:
                continue
            for name in names:
                parts = name.split(".")
                for depth in range(1, len(parts) + 1):
                    target = modules.get(".".join(parts[:depth]))
                    if target is not None:
                        targets.add(target)
        return targets

    graph = {}
    for path in test_files:
        dependencies = {path}
        for directory in path.parents:
            conftest = directory / "conftest.py"
            if conftest.is_file():
                dependencies.add(conftest)
            if directory == root:
                break
        pending = list(dependencies)
        while pending:
            new_paths = imports(pending.pop()) - dependencies
            dependencies.update(new_paths)
            pending.extend(new_paths)
        refs = sorted(dep.relative_to(root).as_posix() for dep in dependencies)
        for name in _test_names(parse(path).body):
            graph[f"{path.relative_to(root).as_posix()}::{name}"] = refs
    return graph


def load_graph(path: Path) -> dict[str, list[str]]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_graph(path: Path, graph: dict[str, list[str]]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, encoding="utf-8", mode="w", delete=False) as stream:
        temporary = Path(stream.name)
    payload = (json.dumps(graph, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        temporary.write_bytes(payload)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return payload


def verify_graph(root: Path, graph: dict[str, list[str]]) -> None:
    if not isinstance(graph, dict) or not graph:
        raise ValueError("Expected a non-empty test dependency graph")
    dependencies = set()
    for node, paths in graph.items():
        if "::" not in node or not isinstance(paths, list) or not paths:
            raise ValueError(f"Invalid test dependency entry: {node}")
        if any(not isinstance(path, str) for path in paths):
            raise ValueError(f"Invalid dependency path in {node}")
        dependencies.update(paths)
    for path in sorted(dependencies):
        target = (root / path).resolve()
        if Path(path).is_absolute() or not target.is_relative_to(root) or not target.is_file():
            raise ValueError(f"Dependency is missing or outside the repository: {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true")
    mode.add_argument("--force-rebuild", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    path = root / GRAPH_PATH
    try:
        if args.force_rebuild or (not args.verify and not path.exists()):
            graph = build_dependency_graph(root)
            verify_graph(root, graph)
            write_graph(path, graph)
        else:
            graph = load_graph(path)
            verify_graph(root, graph)
    except (OSError, SyntaxError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Analyzed {len(graph)} tests, found {len({p for deps in graph.values() for p in deps})} dependencies")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
