# 测试优化实现计划

> **目标受众**：接手实现的 AI Agent  
> **实施范围**：Phase 2（增量测试）和 Phase 3（并行执行）  
> **预期收益**：在 Phase 1 基础上再节省 70-80% 测试时间

---

## 背景与现状

### 已完成（Phase 1）
- ✅ 分层测试策略：quick/unit-only/integration-only/smart suites
- ✅ 智能选择：基于 git diff 的测试选择（`select_tests_by_diff.py`）
- ✅ 清理工具：历史运行数据清理（`cleanup_old_runs.py`）
- ✅ 性能基准：测试时间分析（`benchmark_primitives.py`）
- ✅ 快捷入口：`./scripts/test` 统一命令

**现状**：日常开发测试从数小时降至 2-15 分钟（90%+ 节省）

### 待实现（Phase 2 & 3）
- 🔲 Phase 2: 增量测试（基于缓存跳过未变更测试）
- 🔲 Phase 3: 并行执行（Profile 级和 Pytest 级并行）

---

## Phase 2: 增量测试实现计划

### 目标
跳过源文件未变更的测试，只运行受影响的测试。

### 实施步骤

#### Step 2.1: 设计缓存结构

**文件路径**：`.harness/test-cache.db`（使用 SQLite）

**Schema 设计**：
```sql
CREATE TABLE test_cache (
    test_id TEXT PRIMARY KEY,           -- 测试唯一标识，如 "tests/test_foo.py::test_bar"
    source_hash TEXT NOT NULL,          -- 相关源文件的 git tree hash
    last_run_time TEXT NOT NULL,        -- ISO 8601 时间戳
    last_result TEXT NOT NULL,          -- "passed" | "failed" | "skipped"
    dependencies TEXT NOT NULL,         -- JSON 数组，依赖的源文件路径列表
    profile TEXT NOT NULL               -- 所属 profile
);

CREATE INDEX idx_profile ON test_cache(profile);
CREATE INDEX idx_last_run ON test_cache(last_run_time);
```

**为什么用 SQLite**：
- 比 JSON 更高效（千量级测试查询）
- 支持事务和并发
- 标准库支持，无额外依赖

#### Step 2.2: 构建测试依赖图

**文件路径**：`scripts/verification/analyze_dependencies.py`

**核心逻辑**：
1. 静态分析每个测试文件的 import 语句
2. 递归解析依赖链（包括间接依赖）
3. 映射测试 → 源文件列表

**实现伪代码**：
```python
import ast
from pathlib import Path

def extract_imports(test_file: Path) -> set[str]:
    """解析测试文件的所有 import"""
    tree = ast.parse(test_file.read_text(encoding="utf-8"))
    imports = set()
    
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module)
    
    return imports

def resolve_import_to_file(import_name: str, project_root: Path) -> Path | None:
    """将 import 名称解析为实际文件路径"""
    # 假设项目结构：app/gameplay/resource.py -> "app.gameplay.resource"
    module_path = import_name.replace(".", "/") + ".py"
    full_path = project_root / "backend" / module_path
    
    if full_path.exists():
        return full_path
    
    # 处理包 __init__.py
    pkg_path = project_root / "backend" / import_name.replace(".", "/") / "__init__.py"
    if pkg_path.exists():
        return pkg_path
    
    return None

def build_dependency_graph(project_root: Path) -> dict[str, set[Path]]:
    """构建 test_id -> [依赖文件] 映射"""
    graph = {}
    test_files = list((project_root / "backend" / "tests").rglob("test_*.py"))
    
    for test_file in test_files:
        imports = extract_imports(test_file)
        dependencies = set()
        
        for imp in imports:
            if imp.startswith("app."):  # 只关心项目内部依赖
                dep_file = resolve_import_to_file(imp, project_root)
                if dep_file:
                    dependencies.add(dep_file)
        
        # 每个测试用例作为独立 test_id
        # 这里简化为文件级，实际可用 pytest --collect-only 获取
        test_id = f"{test_file.relative_to(project_root)}"
        graph[test_id] = dependencies
    
    return graph
```

**输出示例**：
```json
{
  "backend/tests/test_gameplay_resource.py::test_resource_grant": [
    "backend/app/gameplay/resource.py",
    "backend/app/models/gameplay_resource.py",
    "backend/app/core/event_bus.py"
  ]
}
```

#### Step 2.3: 计算源文件哈希

**文件路径**：`scripts/verification/cache_manager.py`

**核心函数**：
```python
import hashlib
import subprocess
from pathlib import Path

def compute_source_hash(file_paths: list[Path], repo_root: Path) -> str:
    """计算一组文件的联合哈希（使用 git hash-object）"""
    if not file_paths:
        return "empty"
    
    # 使用 git hash-object 保证稳定性（忽略 mtime 等元数据）
    hashes = []
    for path in sorted(file_paths):  # 排序保证顺序稳定
        try:
            result = subprocess.run(
                ["git", "hash-object", str(path)],
                cwd=repo_root,
                capture_output=True,
                text=True,
                check=True
            )
            hashes.append(result.stdout.strip())
        except subprocess.CalledProcessError:
            # 文件可能未纳入 git，回退到内容哈希
            content = path.read_bytes()
            hashes.append(hashlib.sha1(content).hexdigest())
    
    # 联合哈希
    combined = "".join(hashes)
    return hashlib.sha256(combined.encode()).hexdigest()[:16]  # 截短为 16 位

def get_changed_files_since_commit(repo_root: Path, base_commit: str = "HEAD") -> set[Path]:
    """获取自某次 commit 以来变更的文件"""
    result = subprocess.run(
        ["git", "diff", "--name-only", base_commit],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True
    )
    
    changed = set()
    for line in result.stdout.strip().splitlines():
        changed.add(repo_root / line)
    
    return changed
```

#### Step 2.4: 缓存管理器

**文件路径**：`scripts/verification/cache_manager.py`（续）

**核心类**：
```python
import sqlite3
from datetime import datetime
from dataclasses import dataclass

@dataclass
class CacheEntry:
    test_id: str
    source_hash: str
    last_result: str
    dependencies: list[Path]
    profile: str

class TestCacheManager:
    def __init__(self, cache_path: Path):
        self.conn = sqlite3.connect(cache_path)
        self._init_schema()
    
    def _init_schema(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS test_cache (
                test_id TEXT PRIMARY KEY,
                source_hash TEXT NOT NULL,
                last_run_time TEXT NOT NULL,
                last_result TEXT NOT NULL,
                dependencies TEXT NOT NULL,
                profile TEXT NOT NULL
            )
        """)
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_profile ON test_cache(profile)")
        self.conn.commit()
    
    def get_cached_result(self, test_id: str) -> CacheEntry | None:
        """查询缓存"""
        cursor = self.conn.execute(
            "SELECT source_hash, last_result, dependencies, profile FROM test_cache WHERE test_id = ?",
            (test_id,)
        )
        row = cursor.fetchone()
        if not row:
            return None
        
        return CacheEntry(
            test_id=test_id,
            source_hash=row[0],
            last_result=row[1],
            dependencies=json.loads(row[2]),
            profile=row[3]
        )
    
    def should_skip_test(self, test_id: str, current_hash: str) -> bool:
        """判断是否可以跳过测试"""
        cached = self.get_cached_result(test_id)
        if not cached:
            return False  # 没有缓存，必须运行
        
        if cached.last_result != "passed":
            return False  # 上次失败，必须重跑
        
        return cached.source_hash == current_hash  # 源文件未变更才跳过
    
    def update_cache(self, test_id: str, result: str, source_hash: str, 
                     dependencies: list[Path], profile: str):
        """更新缓存"""
        self.conn.execute("""
            INSERT OR REPLACE INTO test_cache 
            (test_id, source_hash, last_run_time, last_result, dependencies, profile)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            test_id,
            source_hash,
            datetime.utcnow().isoformat(),
            result,
            json.dumps([str(p) for p in dependencies]),
            profile
        ))
        self.conn.commit()
    
    def clear_old_entries(self, days: int = 30):
        """清理 N 天前的缓存"""
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        self.conn.execute("DELETE FROM test_cache WHERE last_run_time < ?", (cutoff,))
        self.conn.commit()
```

#### Step 2.5: 集成到 harness.py

**修改文件**：`scripts/verification/harness.py`

**新增参数**：
```python
parser.add_argument("--use-cache", action="store_true", help="启用增量测试缓存")
parser.add_argument("--cache-db", type=Path, default=".harness/test-cache.db")
```

**修改 `_execute_profile` 函数**：
```python
def _execute_profile_with_cache(project_root, run, profile, config, python_exe, 
                                 godot_exe, revision, cache_manager=None):
    """支持缓存的 profile 执行"""
    
    if not cache_manager or config.get("skip_cache"):
        # 不使用缓存或该 profile 明确禁用缓存
        return _execute_profile(project_root, run, profile, config, 
                               python_exe, godot_exe, revision)
    
    # 1. 收集该 profile 下的所有测试
    command = _profile_command(profile, project_root, python_exe, godot_exe, {profile: config})
    collect_cmd = command + ["--collect-only", "-q"]
    
    result = run_command(collect_cmd, project_root, Path("/dev/null"))
    test_ids = [line.strip() for line in result.stdout.splitlines() 
                if "::" in line and not line.startswith("ERROR")]
    
    # 2. 构建依赖图（首次或依赖图过期时）
    dep_graph = load_or_build_dependency_graph(project_root)
    
    # 3. 判断哪些可以跳过
    skipped = []
    to_run = []
    
    for test_id in test_ids:
        dependencies = dep_graph.get(test_id, set())
        current_hash = compute_source_hash(list(dependencies), project_root)
        
        if cache_manager.should_skip_test(test_id, current_hash):
            skipped.append(test_id)
        else:
            to_run.append(test_id)
    
    # 4. 只运行需要的测试
    if not to_run:
        print(f"Profile {profile}: 所有测试已缓存，跳过执行")
        return {
            "profile": profile,
            "status": "passed",
            "exit_code": 0,
            "skipped_count": len(skipped),
            "cache_hit_rate": 100.0
        }
    
    print(f"Profile {profile}: 运行 {len(to_run)}/{len(test_ids)} 测试 "
          f"(缓存命中 {len(skipped)} 个)")
    
    # 5. 执行测试（使用 pytest -k 选择测试）
    test_filter = " or ".join(f"({t.split('::')[-1]})" for t in to_run)
    command_with_filter = command + ["-k", test_filter]
    
    result = _execute_profile(project_root, run, profile, 
                             {...config, "command_override": command_with_filter},
                             python_exe, godot_exe, revision)
    
    # 6. 更新缓存
    for test_id in to_run:
        dependencies = dep_graph.get(test_id, set())
        current_hash = compute_source_hash(list(dependencies), project_root)
        test_result = "passed" if result["exit_code"] == 0 else "failed"
        
        cache_manager.update_cache(test_id, test_result, current_hash, 
                                   list(dependencies), profile)
    
    result["skipped_count"] = len(skipped)
    result["cache_hit_rate"] = round(100 * len(skipped) / len(test_ids), 1)
    
    return result
```

**修改 main 函数**：
```python
def main() -> int:
    args = parser.parse_args()
    
    cache_manager = None
    if args.use_cache:
        cache_manager = TestCacheManager(args.cache_db)
        # 定期清理旧缓存
        cache_manager.clear_old_entries(days=30)
    
    # ... 其余逻辑
    
    for profile in selected:
        row = _execute_profile_with_cache(
            project_root, run, profile, registry.profiles[profile],
            resolve_python_exe(args.python_exe), 
            _resolve_godot_exe(args.godot_exe), 
            revision,
            cache_manager=cache_manager
        )
        rows.append(row)
```

#### Step 2.6: 新增 suite 配置

**修改文件**：`.harness/suites.json`

```json
{
  "suites": {
    "quick": ["harness-smoke", "boundaries"],
    "quick-cached": ["harness-smoke", "boundaries"],  // 新增，使用缓存
    "contract-cached": ["docs", "boundaries", "backend-contract", "godot-project"],
    ...
  },
  "cache_enabled_suites": ["quick-cached", "contract-cached"]
}
```

**修改 harness.py 加载逻辑**：
```python
registry = load_profile_registry(project_root)
use_cache = args.use_cache or (args.suite in registry.get("cache_enabled_suites", []))
```

#### Step 2.7: 验收标准

运行以下命令验证增量测试工作正常：

```bash
# 1. 首次运行（建立缓存）
python scripts/verification/harness.py --suite quick --use-cache
# 预期：正常运行所有测试，耗时 N 秒

# 2. 无变更重跑（全部命中缓存）
python scripts/verification/harness.py --suite quick --use-cache
# 预期：输出 "所有测试已缓存，跳过执行"，耗时 < 5 秒

# 3. 修改单个源文件
echo "# comment" >> backend/app/gameplay/resource.py
python scripts/verification/harness.py --suite quick --use-cache
# 预期：只运行依赖 resource.py 的测试，其余跳过

# 4. 查看缓存统计
sqlite3 .harness/test-cache.db "SELECT profile, COUNT(*), AVG(CASE WHEN last_result='passed' THEN 1.0 ELSE 0.0 END) FROM test_cache GROUP BY profile"
# 预期：显示每个 profile 的缓存条目数和通过率
```

---

## Phase 3: 并行执行实现计划

### 目标
并行执行独立的 profile，减少总耗时。

### 前置条件检查

**Step 3.0: 测试隔离性验证**

**文件路径**：`scripts/verification/check_test_isolation.py`

运行以下检查确保测试可以并行：

```python
import subprocess
import sys
from pathlib import Path

def check_port_conflicts():
    """检查测试是否硬编码端口"""
    repo_root = Path(__file__).parents[2]
    result = subprocess.run(
        ["grep", "-rn", "--include=test_*.py", r"\b[0-9]{4,5}\b", 
         str(repo_root / "backend" / "tests")],
        capture_output=True,
        text=True
    )
    
    hardcoded_ports = []
    for line in result.stdout.splitlines():
        if "localhost" in line or "127.0.0.1" in line:
            hardcoded_ports.append(line)
    
    if hardcoded_ports:
        print("⚠️ 发现硬编码端口（可能冲突）：")
        for line in hardcoded_ports[:10]:
            print(f"  {line}")
        return False
    
    print("✓ 未发现硬编码端口")
    return True

def check_shared_files():
    """检查是否有共享文件写入"""
    repo_root = Path(__file__).parents[2]
    result = subprocess.run(
        ["grep", "-rn", "--include=test_*.py", r"open\(.*['\"]w",
         str(repo_root / "backend" / "tests")],
        capture_output=True,
        text=True
    )
    
    shared_writes = []
    for line in result.stdout.splitlines():
        if "/tmp/" not in line and "tmpdir" not in line:
            shared_writes.append(line)
    
    if shared_writes:
        print("⚠️ 发现可能的共享文件写入：")
        for line in shared_writes[:10]:
            print(f"  {line}")
        return False
    
    print("✓ 文件写入已隔离")
    return True

def check_global_state():
    """检查全局状态修改"""
    repo_root = Path(__file__).parents[2]
    patterns = [
        r"globals\(\)",
        r"os\.environ\[",
        r"sys\.path\.",
    ]
    
    for pattern in patterns:
        result = subprocess.run(
            ["grep", "-rn", "--include=test_*.py", pattern,
             str(repo_root / "backend" / "tests")],
            capture_output=True,
            text=True
        )
        
        if result.stdout.strip():
            print(f"⚠️ 发现全局状态修改: {pattern}")
            for line in result.stdout.splitlines()[:5]:
                print(f"  {line}")
            return False
    
    print("✓ 未发现全局状态修改")
    return True

def main():
    print("=== 测试隔离性检查 ===\n")
    
    checks = [
        check_port_conflicts,
        check_shared_files,
        check_global_state,
    ]
    
    all_passed = all(check() for check in checks)
    
    print("\n" + "="*40)
    if all_passed:
        print("✓ 测试隔离性良好，可以启用并行执行")
        return 0
    else:
        print("✗ 存在隔离性问题，需要先修复")
        print("\n建议：")
        print("1. 端口使用动态分配（pytest-asyncio 的 unused_tcp_port fixture）")
        print("2. 文件写入使用 pytest 的 tmp_path fixture")
        print("3. 全局状态修改使用 monkeypatch fixture 恢复")
        return 1

if __name__ == "__main__":
    sys.exit(main())
```

**执行检查**：
```bash
python scripts/verification/check_test_isolation.py
```

如果发现问题，先修复后再继续。

### 实施步骤

#### Step 3.1: Profile 级并行

**修改文件**：`scripts/verification/harness.py`

**新增参数**：
```python
parser.add_argument("--parallel", type=int, default=1, 
                   help="并行执行的 profile 数量（默认 1，即串行）")
```

**新增函数**：
```python
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing

def _execute_profiles_parallel(project_root, run, profiles_dict, python_exe, 
                                godot_exe, revision, max_workers):
    """并行执行多个 profile"""
    
    # 检查 Godot 依赖的 profile 不能并行（共享 Godot 实例）
    godot_profiles = [p for p, cfg in profiles_dict.items() if cfg.get("requires_godot")]
    non_godot_profiles = [p for p, cfg in profiles_dict.items() if not cfg.get("requires_godot")]
    
    results = []
    
    # 1. 先并行执行不依赖 Godot 的 profile
    if non_godot_profiles:
        print(f"并行执行 {len(non_godot_profiles)} 个独立 profile（{max_workers} workers）")
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            future_to_profile = {
                executor.submit(
                    _execute_profile,
                    project_root, run, profile, profiles_dict[profile],
                    python_exe, godot_exe, revision
                ): profile
                for profile in non_godot_profiles
            }
            
            for future in as_completed(future_to_profile):
                profile = future_to_profile[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    if result["status"] != "passed":
                        print(f"⚠️ Profile {profile} 失败，取消剩余任务")
                        # 快速失败：取消所有未完成的任务
                        for f in future_to_profile:
                            f.cancel()
                        break
                        
                except Exception as exc:
                    print(f"Profile {profile} 执行异常: {exc}")
                    results.append({
                        "profile": profile,
                        "status": "failed",
                        "exit_code": 1,
                        "failure_kind": "exception",
                        "message": str(exc)
                    })
                    break
    
    # 2. 如果前面都通过，串行执行 Godot 相关 profile
    if godot_profiles and all(r["status"] == "passed" for r in results):
        print(f"串行执行 {len(godot_profiles)} 个 Godot profile")
        for profile in godot_profiles:
            result = _execute_profile(
                project_root, run, profile, profiles_dict[profile],
                python_exe, godot_exe, revision
            )
            results.append(result)
            
            if result["status"] != "passed":
                break
    
    return results
```

**修改 main 函数**：
```python
def main() -> int:
    args = parser.parse_args()
    
    # ... 前置逻辑
    
    max_workers = args.parallel if args.parallel > 1 else 1
    
    # 检查是否适合并行
    if max_workers > 1 and len(selected) < 2:
        print("只有 1 个 profile，无需并行")
        max_workers = 1
    
    if max_workers > multiprocessing.cpu_count():
        print(f"⚠️ 并行度 {max_workers} 超过 CPU 核心数 {multiprocessing.cpu_count()}，可能影响性能")
    
    with run_scope(project_root, export_to=args.export_evidence) as run:
        try:
            if max_workers > 1:
                rows = _execute_profiles_parallel(
                    project_root, run,
                    {p: registry.profiles[p] for p in selected},
                    resolve_python_exe(args.python_exe),
                    _resolve_godot_exe(args.godot_exe),
                    revision,
                    max_workers
                )
            else:
                # 串行执行（原逻辑）
                rows = []
                for profile in selected:
                    row = _execute_profile(...)
                    rows.append(row)
                    if row["status"] != "passed":
                        break
        
        # ... 后续逻辑
```

#### Step 3.2: Pytest 内部并行

**前置条件**：安装 pytest-xdist

```bash
# 修改 pyproject.toml
[project.optional-dependencies]
dev = [
  "pytest>=8.2",
  "pytest-asyncio>=0.23",
  "pytest-xdist>=3.5",  # 新增
  "httpx>=0.27"
]
```

**修改 profile 配置**：`.harness/profiles/backend-contract.json`

```json
{
  "script": "backend/run_pytest.py",
  "timeout_seconds": 900,
  "max_attempts": 1,
  "pytest_workers": "auto"  // 新增字段
}
```

**修改 pytest 执行脚本**：`backend/run_pytest.py`

```python
import sys
import subprocess

def main():
    # 从环境变量读取并行度配置
    workers = os.environ.get("PYTEST_WORKERS", "auto")
    
    cmd = [sys.executable, "-m", "pytest", "-v"]
    
    if workers and workers != "1":
        cmd.extend(["-n", workers])  # pytest-xdist 参数
    
    # ... 其余参数
    
    return subprocess.run(cmd).returncode
```

**更新 harness.py 传递配置**：
```python
def _profile_command(profile: str, project_root: Path, python_exe: str,
                     godot_exe: str | None, profiles=None) -> list[str]:
    config = (profiles or load_profile_registry(project_root).profiles)[profile]
    command = [python_exe, str(project_root / str(config["script"]))]
    
    # 传递 pytest workers 配置
    if "pytest_workers" in config:
        os.environ["PYTEST_WORKERS"] = str(config["pytest_workers"])
    
    # ... 其余逻辑
```

#### Step 3.3: 更新快捷脚本

**修改文件**：`scripts/test`

```bash
case "${1:-}" in
    quick)
        exec python "$REPO_ROOT/scripts/verification/harness.py" --suite quick --parallel 4 "${@:2}"
        ;;
    
    smart)
        echo "分析代码变更..."
        cmd=$(python "$REPO_ROOT/scripts/verification/select_tests_by_diff.py" --format command "${@:2}")
        if [ $? -eq 2 ]; then
            echo "检测到核心变更，建议运行: ./scripts/test full"
            exit 1
        fi
        # 追加并行参数
        cmd="$cmd --parallel 4"
        echo "执行: $cmd"
        eval "$cmd"
        ;;
    
    # ... 其余命令
esac
```

#### Step 3.4: 验收标准

```bash
# 1. 检查测试隔离性
python scripts/verification/check_test_isolation.py
# 预期：✓ 测试隔离性良好

# 2. 串行基准（记录时间）
time python scripts/verification/harness.py --suite contract
# 假设耗时 30 分钟

# 3. 并行执行
time python scripts/verification/harness.py --suite contract --parallel 4
# 预期：耗时 10-15 分钟（60-75% 节省）

# 4. 验证结果一致性
diff .harness/verification/runs/run-serial/harness-run-report.json \
     .harness/verification/runs/run-parallel/harness-run-report.json
# 预期：除时间戳外，测试结果完全一致
```

---

## 实施顺序与依赖关系

```mermaid
graph TD
    A[Phase 2.1: 设计缓存结构] --> B[Phase 2.2: 构建依赖图]
    B --> C[Phase 2.3: 计算源文件哈希]
    C --> D[Phase 2.4: 缓存管理器]
    D --> E[Phase 2.5: 集成到 harness]
    E --> F[Phase 2.6: 新增 suite 配置]
    F --> G[Phase 2.7: 验收测试]
    
    H[Phase 3.0: 测试隔离性检查] --> I{是否通过?}
    I -->|否| J[修复隔离性问题]
    J --> H
    I -->|是| K[Phase 3.1: Profile 级并行]
    K --> L[Phase 3.2: Pytest 内部并行]
    L --> M[Phase 3.3: 更新快捷脚本]
    M --> N[Phase 3.4: 验收测试]
    
    G -.可选依赖.-> H
```

**建议实施顺序**：
1. 先完成 Phase 2（增量测试），独立验收
2. 再完成 Phase 3（并行执行），独立验收
3. 两者可叠加使用（`--use-cache --parallel 4`）

---

## 风险与缓解

### 风险 1: 缓存失效导致漏测

**现象**：依赖分析不准确，遗漏间接依赖

**缓解措施**：
- 保守策略：有疑问时标记为 "未知依赖"，强制重跑
- 定期全量验证：每日 CI 跑一次无缓存的 release suite
- 监控缓存命中率：异常高（> 95%）或异常低（< 30%）都需要检查

### 风险 2: 并行竞争导致随机失败

**现象**：并行执行时偶尔失败，串行执行通过

**缓解措施**：
- 前置隔离性检查：Step 3.0 必须通过
- 失败重试：并行失败的 profile 自动串行重跑一次
- Fallback 机制：检测到竞争失败时自动降级为串行

### 风险 3: 依赖图构建耗时

**现象**：首次运行或依赖变更后构建依赖图很慢

**缓解措施**：
- 增量更新：只重新分析变更的测试文件
- 缓存依赖图：存储为 JSON，定期更新
- 后台构建：测试运行时异步构建下次的依赖图

---

## 验收标准总结

**Phase 2 验收**：
- [ ] 首次运行正常，建立缓存
- [ ] 无变更重跑，100% 命中缓存，耗时 < 5 秒
- [ ] 单文件变更，只运行相关测试
- [ ] 缓存数据库可查询，统计准确

**Phase 3 验收**：
- [ ] 隔离性检查通过
- [ ] 并行执行耗时为串行的 30-40%
- [ ] 并行与串行结果一致
- [ ] 失败快速传播（一个 profile 失败立即停止）

**联合验收**：
- [ ] `--use-cache --parallel 4` 同时工作
- [ ] 整体测试时间降至原先的 10-20%

---

## 后续优化方向（Phase 4）

### 更精细的依赖分析
- 使用 AST 分析函数级调用关系（而非文件级）
- 考虑动态依赖（如反射、动态 import）

### 分布式测试
- 跨机器并行（使用 pytest-xdist 的 remote 模式）
- 适用于 CI 环境有多台 runner 的场景

### 预测性缓存
- 基于历史数据预测测试失败概率
- 高风险测试优先执行

---

## 参考资料

- **pytest-xdist 文档**：https://pytest-xdist.readthedocs.io/
- **Bazel 增量构建**：https://bazel.build/basics/incremental-builds
- **Google Test Pyramid**：https://martinfowler.com/articles/practical-test-pyramid.html
- **测试隔离最佳实践**：https://docs.pytest.org/en/stable/how-to/fixtures.html#scope-sharing-fixtures-across-classes-modules-packages-or-session

---

## 附录：关键文件清单

**Phase 2 新增/修改文件**：
- `scripts/verification/analyze_dependencies.py` (新增)
- `scripts/verification/cache_manager.py` (新增)
- `scripts/verification/harness.py` (修改)
- `.harness/suites.json` (修改)
- `.harness/test-cache.db` (运行时生成)

**Phase 3 新增/修改文件**：
- `scripts/verification/check_test_isolation.py` (新增)
- `scripts/verification/harness.py` (修改)
- `backend/pyproject.toml` (修改)
- `backend/run_pytest.py` (修改)
- `scripts/test` (修改)

**预期代码量**：
- Phase 2: ~600 行 Python
- Phase 3: ~300 行 Python
- 总计: ~900 行 + 文档

---

## 实施检查清单

**开始前**：
- [ ] 阅读 `docs/TESTING.md` 了解 Phase 1 现状
- [ ] 运行 `./scripts/test quick` 确认基础功能正常
- [ ] 检查 Python 版本 >= 3.11

**Phase 2 实施中**：
- [ ] Step 2.1 完成后运行单元测试
- [ ] Step 2.4 完成后手动测试缓存增删改查
- [ ] Step 2.5 集成前在分支上验证
- [ ] 每个 step 提交一次 git commit

**Phase 2 完成后**：
- [ ] 执行 Step 2.7 的完整验收测试
- [ ] 更新 `docs/TESTING.md` 添加缓存使用说明
- [ ] 创建 PR，标题 "feat: 增量测试缓存"

**Phase 3 实施中**：
- [ ] Step 3.0 隔离性检查必须通过
- [ ] 如果检查不通过，先修复隔离性问题
- [ ] Step 3.1 完成后测试 `--parallel 2`，再逐步提升到 4
- [ ] 监控系统资源占用（CPU、内存）

**Phase 3 完成后**：
- [ ] 执行 Step 3.4 的完整验收测试
- [ ] 对比串行/并行的性能数据，记录到文档
- [ ] 更新 `docs/TESTING.md` 添加并行使用说明
- [ ] 创建 PR，标题 "feat: 并行测试执行"

**全部完成**：
- [ ] 更新 `docs/test-optimization-strategy.md` 标记完成状态
- [ ] 运行 `./scripts/test benchmark` 记录最终性能
- [ ] 团队分享会演示优化成果

---

**估计工时**：
- Phase 2: 2-3 个工作日（含测试）
- Phase 3: 1-2 个工作日（含测试）
- 文档更新: 0.5 个工作日
- **总计**: 4-6 个工作日

**联系方式**（如遇阻塞）：
- 检查 `docs/test-optimization-strategy.md` 的技术背景
- 参考 `docs/harness-playbook.md` 的失败诊断流程
- 查看 `.harness/profiles/*.json` 的 profile 配置示例
