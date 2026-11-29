"""Flag fixed network endpoints, shared writes and unscoped process globals in tests."""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import re
from tokenize import open as open_source

ROOT = Path(__file__).resolve().parents[2]
FIXED_PORT = re.compile(r"(?:localhost|127\.0\.0\.1):\d{4,5}\b")
NETWORK_CALLS = {"connect", "create_connection", "start_server", "bind", "urlopen", "request", "get", "post"}
PATH_MUTATORS = {"append", "clear", "extend", "insert", "pop", "remove", "reverse", "sort"}


def findings(path):
    with open_source(path) as source:
        tree = ast.parse(source.read(), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            target = ast.unparse(node.func)
            name = target.rsplit(".", 1)[-1]
            if name in NETWORK_CALLS:
                args = [*node.args, *(kw.value for kw in node.keywords)]
                for arg in args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and FIXED_PORT.search(arg.value):
                        yield node.lineno, "固定端口", "使用动态端口夹具"
                    if (name in {"bind", "connect", "create_connection", "start_server"}
                            and isinstance(arg, ast.Tuple) and len(arg.elts) == 2
                            and isinstance(arg.elts[0], ast.Constant)
                            and arg.elts[0].value in ("localhost", "127.0.0.1")
                            and isinstance(arg.elts[1], ast.Constant)
                            and type(arg.elts[1].value) is int and arg.elts[1].value >= 1000):
                        yield node.lineno, "固定端口", "使用动态端口夹具"
            if name == "open":
                owner = node.func.value if isinstance(node.func, ast.Attribute) else None
                positional = list(node.args)
                if owner is None or target in {"io.open", "builtins.open"}:
                    owner = positional.pop(0) if positional else None
                mode = next((kw.value for kw in node.keywords if kw.arg == "mode"),
                            positional[0] if positional else None)
                if (owner is not None and isinstance(mode, ast.Constant) and isinstance(mode.value, str)
                        and any(flag in mode.value for flag in "wax+")
                        and (isinstance(owner, ast.Constant) or ast.unparse(owner).startswith(("Path(", "ROOT /")))):
                    yield node.lineno, "共享文件写入", "写入 tmp_path 或运行专属目录"
            if (target.startswith("sys.path.") and name in PATH_MUTATORS
                    or target in {"os.putenv", "os.unsetenv", "os.environ.update", "os.environ.pop",
                                  "os.environ.clear", "os.environ.setdefault"}
                    or target in {"globals().update", "globals().pop", "globals().clear"}):
                yield node.lineno, "全局状态修改", "通过 monkeypatch 限定作用域"
        if isinstance(node, (ast.Subscript, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
            target = ast.unparse(node)
            if target.startswith(("os.environ[", "globals()[", "sys.path[")) or target in {"os.environ", "sys.path"}:
                yield node.lineno, "全局状态修改", "通过 monkeypatch 限定作用域"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", type=Path, default=ROOT / "backend/tests")
    args = parser.parse_args()
    if not args.tests.is_dir():
        parser.error(f"测试目录不存在: {args.tests}")
    problems = [(path, line, kind, remedy)
                for path in sorted(args.tests.rglob("*.py"))
                for line, kind, remedy in findings(path)]
    for path, line, kind, remedy in problems:
        print(f"{path.relative_to(args.tests)}:{line}: {kind}。{remedy}")
    print(f"测试隔离性检查发现 {len(problems)} 项问题" if problems else "测试隔离性静态检查通过")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
