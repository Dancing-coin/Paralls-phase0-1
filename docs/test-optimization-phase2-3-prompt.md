# 测试优化 Phase 2 & 3 实现提示词

> **用途**：交付给另一个 AI Agent 完成 Phase 2（增量测试）和 Phase 3（并行执行）的实现  
> **预期产出**：可在生产环境运行的代码 + 文档更新  
> **工时估算**：4-6 个工作日

---

## 背景与目标

### 现状
你正在接手一个已有 Phase 1 完成的测试优化项目：
- ✅ **Phase 1（已完成）**：分层测试（quick/unit-only/integration-only suites）+ 智能选择脚本
- 📊 **现状**：日常测试从数小时降至 2-15 分钟（90%+ 节省）
- 🎯 **你的任务**：再优化 70-80%，使测试时间进一步缩短

### 项目结构
```
D:\Paralls-phase0-1/
├── backend/                          # Python 后端，~9699 个测试
│   ├── app/                          # 应用代码
│   │   ├── character_agent/
│   │   ├── gameplay/
│   │   ├── siming/
│   │   └── models/
│   ├── tests/                        # pytest 测试目录
│   ├── scripts/
│   └── pyproject.toml
├── scripts/verification/             # 验证脚本
│   ├── harness.py                    # 主运行器（需修改）
│   ├── select_tests_by_diff.py       # 智能选择脚本（Phase 1）
│   ├── cleanup_old_runs.py           # 清理脚本（Phase 1）
│   └── [你的新脚本将在这里]
├── .harness/                         # 验证框架
│   ├── suites.json                   # Suite 配置
│   ├── profiles/                     # 各 profile 的配置
│   └── verification/runs/            # 运行历史数据
├── docs/
│   ├── TESTING.md                    # Phase 1 总结
│   ├── test-quick-start.md           # Phase 1 使用指南
│   ├── test-optimization-strategy.md # Phase 1 策略文档
│   ├── test-optimization-implementation-plan.md  # 👈 你需要实现的计划
│   └── [你的新文档将在这里]
└── scripts/test                      # 快捷脚本（Phase 1）
```

### 关键输入文件
- **参考实现计划**：`docs/test-optimization-implementation-plan.md`
- **现有代码**：`scripts/verification/harness.py`（Phase 1 baseline）
- **现有脚本**：`scripts/verification/select_tests_by_diff.py`
- **配置文件**：`.harness/suites.json`、`.harness/profiles/`

---

## 任务分解

### **Task Group 1: Phase 2 增量测试（Step 2.1 - 2.7）**

#### Task 2.1: 设计并创建缓存数据库
**目标**：创建 SQLite 缓存存储结构

**输出文件**：`scripts/verification/init_cache_db.py`

**任务详情**：
1. 创建脚本初始化 `.harness/test-cache.db`
2. Schema 包含字段：test_id, source_hash, last_result, dependencies, profile, last_run_time
3. 创建索引：idx_profile, idx_last_run
4. 包含初始化函数，可重复运行不报错
5. 添加数据库版本检查机制

**验收标准**：
```bash
python scripts/verification/init_cache_db.py
# 输出：Database initialized at .harness/test-cache.db
# 文件存在且可用 sqlite3 查询
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 2.1 的 SQL schema

---

#### Task 2.2: 实现依赖图分析
**目标**：构建 test_id → [源文件] 映射

**输出文件**：`scripts/verification/analyze_dependencies.py`

**任务详情**：
1. 解析 `backend/tests/test_*.py` 中的 import 语句（AST）
2. 递归解析依赖链（app.* 模块）
3. 生成 JSON 映射文件：`.harness/test-dependencies.json`
4. 映射格式：`{"test_file::test_function": ["/path/to/dep1.py", "/path/to/dep2.py"]}`
5. 添加 --force-rebuild 参数强制重新构建
6. 添加 --verify 参数验证依赖有效性

**验收标准**：
```bash
python scripts/verification/analyze_dependencies.py
# 输出：Analyzed 9699 tests, found XYZ dependencies
# 生成 .harness/test-dependencies.json（> 1 MB）

python scripts/verification/analyze_dependencies.py --verify
# 验证所有依赖路径存在
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 2.2 的伪代码

---

#### Task 2.3: 实现源文件哈希计算
**目标**：为源文件集合计算稳定的哈希

**输出文件**：`scripts/verification/cache_manager.py` 中的 `compute_source_hash()` 函数

**任务详情**：
1. 使用 `git hash-object` 计算文件哈希（忽略 mtime）
2. 对多文件取排序后的联合 SHA256 哈希
3. 文件不在 git 中时回退到内容哈希
4. 返回 16 字符的十六进制哈希
5. 添加缓存避免重复计算

**验收标准**：
```python
# 多次调用结果一致
hash1 = compute_source_hash([Path("backend/app/gameplay/resource.py")], repo_root)
hash2 = compute_source_hash([Path("backend/app/gameplay/resource.py")], repo_root)
assert hash1 == hash2

# 文件变更后哈希改变
# （git add 后重新计算）
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 2.3 的代码段

---

#### Task 2.4: 实现缓存管理器类
**目标**：管理缓存的 CRUD 操作

**输出文件**：`scripts/verification/cache_manager.py` 中的 `TestCacheManager` 类

**任务详情**：
1. 实现 `TestCacheManager` 类（连接 `.harness/test-cache.db`）
2. 核心方法：
   - `get_cached_result(test_id: str) -> CacheEntry | None`
   - `should_skip_test(test_id: str, current_hash: str) -> bool`
   - `update_cache(test_id, result, source_hash, dependencies, profile)`
   - `clear_old_entries(days: int)`
   - `get_cache_stats(profile: str)` 返回命中率等统计
3. 安全性：使用参数化查询防止 SQL 注入
4. 并发安全性：支持多进程访问（使用 sqlite3 超时）

**验收标准**：
```python
# 创建缓存管理器
mgr = TestCacheManager(Path(".harness/test-cache.db"))

# 更新缓存
mgr.update_cache(
    "tests/test_foo.py::test_bar",
    "passed",
    "abc123def456",
    [Path("backend/app/gameplay/resource.py")],
    "backend-contract"
)

# 查询
entry = mgr.get_cached_result("tests/test_foo.py::test_bar")
assert entry.last_result == "passed"

# 判断是否跳过
skip = mgr.should_skip_test("tests/test_foo.py::test_bar", "abc123def456")
assert skip == True

# 修改源文件后
skip = mgr.should_skip_test("tests/test_foo.py::test_bar", "different_hash")
assert skip == False
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 2.4 的 `TestCacheManager` 类

---

#### Task 2.5: 集成缓存到 harness.py
**目标**：修改主运行器支持增量测试

**修改文件**：`scripts/verification/harness.py`

**任务详情**：
1. 添加命令行参数：`--use-cache`, `--cache-db`
2. 添加函数 `_execute_profile_with_cache()` 包装原 `_execute_profile()`
3. 核心逻辑：
   - 收集该 profile 的所有测试用例（使用 pytest --collect-only）
   - 加载依赖图（从 `.harness/test-dependencies.json`）
   - 对每个测试，计算当前源文件哈希
   - 判断是否可以跳过（调用 `cache_manager.should_skip_test()`）
   - 只运行需要的测试（使用 pytest -k 过滤）
   - 更新缓存（成功时）
4. 修改 main() 函数处理缓存参数
5. 在运行报告中添加 `skipped_count` 和 `cache_hit_rate` 字段

**验收标准**：
```bash
# 首次运行（建立缓存）
python scripts/verification/harness.py --profile backend-contract --use-cache
# 输出：Profile backend-contract: 运行 9000/9000 测试 (缓存命中 0 个)

# 二次运行（无变更，全部命中）
python scripts/verification/harness.py --profile backend-contract --use-cache
# 输出：Profile backend-contract: 所有测试已缓存，跳过执行

# 修改单个源文件后
echo "# new" >> backend/app/gameplay/resource.py
python scripts/verification/harness.py --profile backend-contract --use-cache
# 输出：Profile backend-contract: 运行 50/9000 测试 (缓存命中 8950 个)

# 恢复文件
git checkout backend/app/gameplay/resource.py
python scripts/verification/harness.py --profile backend-contract --use-cache
# 输出：Profile backend-contract: 所有测试已缓存，跳过执行
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 2.5 的集成代码

---

#### Task 2.6: 更新 Suite 配置
**目标**：添加缓存启用的 suite

**修改文件**：`.harness/suites.json`

**任务详情**：
1. 在 suites 中添加 `quick-cached`, `contract-cached` 等变体
2. 在 suites.json 顶级添加 `cache_enabled_suites` 数组
3. 修改 harness.py 的 suite 加载逻辑：自动启用这些 suite 的缓存

**验收标准**：
```bash
# 使用缓存 suite
python scripts/verification/harness.py --suite quick-cached
# 自动启用 --use-cache

# 新增 suite 在 select_tests_by_diff.py 中有效
python scripts/verification/select_tests_by_diff.py --format list
# 可能输出包含 quick-cached 相关的 profiles
```

**参考**：`.harness/suites.json` 现有结构

---

#### Task 2.7: 完整验收测试
**目标**：确保增量测试功能完整可用

**任务详情**：
执行以下测试序列，每个都应通过：

```bash
# 1. 验收测试脚本
cat > /tmp/test_phase2.sh << 'EOF'
#!/bin/bash
set -e

cd D:\\Paralls-phase0-1

echo "=== Phase 2 增量测试验收 ==="

# Clean slate
rm -f .harness/test-cache.db .harness/test-dependencies.json

# 初始化缓存
echo "1. 初始化缓存数据库..."
python scripts/verification/init_cache_db.py
[ -f .harness/test-cache.db ] || exit 1

# 构建依赖图
echo "2. 构建依赖图..."
python scripts/verification/analyze_dependencies.py
[ -f .harness/test-dependencies.json ] || exit 1
grep -q "test_id" .harness/test-dependencies.json || exit 1

# 首次运行
echo "3. 首次运行（建立缓存）..."
python scripts/verification/harness.py --suite quick --use-cache 2>&1 | tee /tmp/run1.log
grep -q "运行.*个测试" /tmp/run1.log || exit 1

# 二次运行（应该全部命中缓存）
echo "4. 二次运行（全部命中）..."
python scripts/verification/harness.py --suite quick --use-cache 2>&1 | tee /tmp/run2.log
grep -q "所有测试已缓存" /tmp/run2.log || exit 1

# 修改源文件
echo "5. 修改源文件..."
cp backend/app/models/__init__.py backend/app/models/__init__.py.bak
echo "# modified" >> backend/app/models/__init__.py

# 再次运行
echo "6. 修改后运行（部分命中）..."
python scripts/verification/harness.py --suite quick --use-cache 2>&1 | tee /tmp/run3.log
grep -q "缓存命中" /tmp/run3.log || exit 1

# 恢复文件
echo "7. 恢复文件..."
mv backend/app/models/__init__.py.bak backend/app/models/__init__.py

echo "✓ Phase 2 验收通过"
EOF

chmod +x /tmp/test_phase2.sh
/tmp/test_phase2.sh
```

**验收标准**：
- 上述脚本执行无错误
- 缓存数据库可查询且数据正确
- 缓存命中率逻辑正确
- 二次运行耗时 < 5 秒

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 2.7

---

### **Task Group 2: Phase 3 并行执行（Step 3.0 - 3.4）**

#### Task 3.0: 测试隔离性检查
**目标**：验证测试可以安全并行

**输出文件**：`scripts/verification/check_test_isolation.py`

**任务详情**：
1. 检查 1：硬编码端口检查
   - grep 搜索 `localhost:\d{4,5}` 或 `127.0.0.1:\d{4,5}`
   - 排除误报（fixtures 中使用 unused_tcp_port 是合法的）
2. 检查 2：共享文件写入检查
   - grep 搜索 `open(.*"w"` 但排除 tmpdir/tmp_path fixtures
3. 检查 3：全局状态修改检查
   - grep 搜索 `globals()`, `os.environ[`, `sys.path.`
4. 生成报告，建议修复措施
5. 返回退出码 0 表示隔离性良好，非 0 表示有问题

**验收标准**：
```bash
python scripts/verification/check_test_isolation.py

# 输出示例（通过）：
✓ 未发现硬编码端口
✓ 文件写入已隔离
✓ 未发现全局状态修改

✓ 测试隔离性良好，可以启用并行执行
# exit code: 0

# 如果发现问题
⚠️ 发现硬编码端口（可能冲突）：
  tests/test_foo.py:123: localhost:5000
⚠️ 存在隔离性问题，需要先修复
# exit code: 1
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 3.0

---

#### Task 3.1: Profile 级并行执行
**目标**：并行运行独立的 profile

**修改文件**：`scripts/verification/harness.py`

**任务详情**：
1. 添加命令行参数：`--parallel N`（N=并行数）
2. 添加函数 `_execute_profiles_parallel()` 使用 `ProcessPoolExecutor`
3. 核心逻辑：
   - 分离需要 Godot 的 profile 和独立 profile
   - 并行执行独立 profiles（max_workers=N）
   - 其中一个失败立即取消其余
   - 串行执行 Godot profiles（如前面都通过）
4. 修改 main() 函数选择串行/并行执行路径
5. 在运行报告中添加 `parallel_workers` 和 `execution_mode` 字段

**验收标准**：
```bash
# 单线程（原有行为）
time python scripts/verification/harness.py --suite contract
# 耗时：30 分钟（基准）

# 并行 4 个 worker
time python scripts/verification/harness.py --suite contract --parallel 4
# 耗时：10-15 分钟（60-75% 节省）

# 验证结果一致性
python scripts/verification/harness.py --suite contract > /tmp/serial.txt
python scripts/verification/harness.py --suite contract --parallel 4 > /tmp/parallel.txt
# 除时间戳外，测试结果完全相同
```

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 3.1

---

#### Task 3.2: Pytest 内部并行
**目标**：单个 profile 内并行运行测试

**修改文件**：
- `backend/pyproject.toml`（添加 pytest-xdist 依赖）
- `backend/run_pytest.py` 或等效脚本（传递 pytest 参数）
- `scripts/verification/harness.py`（读取 profile 配置）

**任务详情**：
1. 在 `backend/pyproject.toml` 的 dev 依赖添加：`pytest-xdist>=3.5`
2. 在 `.harness/profiles/backend-contract.json` 等 profiles 中添加 `pytest_workers` 字段
3. 修改 pytest 执行脚本，读取 `PYTEST_WORKERS` 环境变量
4. 如果 pytest_workers 设置为 "auto"，pytest-xdist 自动使用 CPU 核心数
5. 修改 harness.py 的 `_profile_command()` 函数传递环境变量

**验收标准**：
```bash
# 配置单个 profile 使用并行
python scripts/verification/harness.py --profile backend-contract
# pytest 自动使用 4-8 个 worker（取决于 CPU）

# 查看 pytest-xdist 输出
pytest -n auto -v
# 输出包含 "created 8 workers"
```

**参考**：
- pytest-xdist 官方文档
- `.harness/profiles/backend-contract.json` 现有结构

---

#### Task 3.3: 更新快捷脚本
**目标**：让用户轻松使用并行功能

**修改文件**：`scripts/test`

**任务详情**：
1. 修改 `quick` 命令添加 `--parallel 4` 参数
2. 修改 `smart` 命令添加 `--parallel 4` 参数
3. 修改 `contract`、`full` 等命令支持 `--parallel`
4. 保持 `unit`、`integration` 等命令为串行（通常较快）
5. 添加注释说明何时启用并行

**验收标准**：
```bash
./scripts/test quick
# 自动使用 --parallel 4

./scripts/test full --parallel 8
# 覆盖默认的 4，使用 8 个 worker

./scripts/test unit
# 保持串行（无 --parallel）
```

**参考**：`scripts/test` 现有结构

---

#### Task 3.4: 完整验收测试
**目标**：确保并行执行功能正确

**任务详情**：
执行以下测试序列：

```bash
# 1. 隔离性检查（必须通过）
python scripts/verification/check_test_isolation.py
# exit code: 0

# 2. 获得串行基准
echo "获得串行基准..."
time python scripts/verification/harness.py --suite contract --parallel 1 2>&1 | tee /tmp/serial.log
SERIAL_TIME=$(grep -oP 'real.*' /tmp/serial.log | head -1)

# 3. 并行执行
echo "并行执行..."
time python scripts/verification/harness.py --suite contract --parallel 4 2>&1 | tee /tmp/parallel.log
PARALLEL_TIME=$(grep -oP 'real.*' /tmp/parallel.log | head -1)

# 4. 验证结果一致性
python scripts/verification/harness.py --suite contract --parallel 1 > /tmp/r1.json
python scripts/verification/harness.py --suite contract --parallel 4 > /tmp/r2.json
# 比较 test results 相同（排除时间戳）

echo "✓ Phase 3 验收通过"
echo "性能提升：从 $SERIAL_TIME 到 $PARALLEL_TIME"
```

**验收标准**：
- 隔离性检查通过
- 并行执行耗时为串行的 30-40%
- 测试结果完全一致
- 失败快速传播（一个 profile 失败立即停止）

**参考**：`docs/test-optimization-implementation-plan.md` 中 Step 3.4

---

## 交付物与文档更新

### 新增文件（待创建）

**Phase 2**：
- ✅ `scripts/verification/init_cache_db.py`
- ✅ `scripts/verification/analyze_dependencies.py`
- ✅ `scripts/verification/cache_manager.py`

**Phase 3**：
- ✅ `scripts/verification/check_test_isolation.py`

### 修改文件

**核心**：
- 📝 `scripts/verification/harness.py`（主要改动）
- 📝 `.harness/suites.json`（新增缓存 suite）
- 📝 `backend/pyproject.toml`（新增 pytest-xdist）
- 📝 `scripts/test`（新增 --parallel 参数）

**文档**：
- 📝 `docs/TESTING.md`（更新缓存和并行说明）
- 📝 `docs/test-quick-start.md`（新增使用示例）
- 📝 创建 `docs/test-phase2-3-implementation-notes.md`（实现笔记）

### Git 提交规范

每个 task 完成后提交一个 commit：

```bash
# Phase 2
git commit -m "feat(test): 2.1 initialize cache database schema"
git commit -m "feat(test): 2.2 build test dependency graph"
git commit -m "feat(test): 2.3 compute source file hashes"
git commit -m "feat(test): 2.4 implement cache manager class"
git commit -m "feat(test): 2.5 integrate cache into harness"
git commit -m "feat(test): 2.6 add cache-enabled suites"
git commit -m "docs(test): 2.7 update testing documentation"

# Phase 3
git commit -m "feat(test): 3.0 add test isolation check"
git commit -m "feat(test): 3.1 implement profile-level parallelism"
git commit -m "feat(test): 3.2 add pytest-xdist support"
git commit -m "feat(test): 3.3 update test shortcut script"
git commit -m "docs(test): 3.4 finalize parallelism documentation"
```

---

## 验收标准总结

### Phase 2 完成标准（ALL 必须通过）
- [ ] 执行 Task 2.7 验收脚本，全部通过
- [ ] 缓存数据库创建成功且可查询
- [ ] 首次运行正常，建立缓存
- [ ] 二次运行命中缓存，耗时 < 5 秒
- [ ] 单文件变更，只运行相关测试
- [ ] `--use-cache` 参数可用
- [ ] 文档已更新

### Phase 3 完成标准（ALL 必须通过）
- [ ] 隔离性检查通过
- [ ] 执行 Task 3.4 验收脚本，全部通过
- [ ] 并行执行耗时为串行的 30-40%
- [ ] 测试结果与串行执行一致
- [ ] `--parallel N` 参数可用
- [ ] 失败快速传播
- [ ] 文档已更新

### 联合标准（Phase 2 + 3）
- [ ] `./scripts/test quick` 自动使用缓存和并行，耗时 < 2 分钟
- [ ] `./scripts/test smart` 智能选择 + 缓存 + 并行，耗时 < 5 分钟
- [ ] 整体测试时间降至原先的 10-20%
- [ ] 所有测试套件仍然通过（功能完整性）

---

## 问题处理指南

### 如果缓存不命中

**症状**：即使源文件未变，仍然重跑所有测试

**诊断**：
1. 检查 `.harness/test-dependencies.json` 是否最新
2. 验证 git 提交历史是否正常
3. 查看缓存数据库数据

```bash
python scripts/verification/analyze_dependencies.py --verify
sqlite3 .harness/test-cache.db "SELECT COUNT(*) FROM test_cache"
```

**解决**：
- 重新构建依赖图：`python scripts/verification/analyze_dependencies.py --force-rebuild`
- 清空缓存重来：`rm .harness/test-cache.db`

---

### 如果并行执行失败

**症状**：`--parallel 4` 时某些测试随机失败，但 `--parallel 1` 通过

**诊断**：
1. 检查隔离性：`python scripts/verification/check_test_isolation.py`
2. 查看失败的 profile（通常涉及 Godot）
3. 检查系统资源（CPU、内存、磁盘 I/O）

```bash
# 获取系统信息
lscpu  # Linux
wmic cpu list  # Windows
```

**解决**：
- 降低并行度：`--parallel 2` 而非 `--parallel 4`
- 修复隔离性问题（见 check_test_isolation.py 输出）
- 确保 Godot profiles 不被并行执行

---

### 如果性能未改善

**症状**：加了 `--use-cache --parallel 4` 但耗时没有明显下降

**诊断**：
1. 检查缓存命中率

```bash
sqlite3 .harness/test-cache.db << EOF
SELECT profile, 
       COUNT(*) as total,
       SUM(CASE WHEN last_result='passed' THEN 1 ELSE 0 END) as passed
FROM test_cache
GROUP BY profile;
EOF
```

2. 检查 pytest-xdist 是否工作

```bash
pytest -n auto -v backend/tests/test_foo.py 2>&1 | grep "created.*workers"
```

**可能原因**：
- 缓存命中率低 < 30%：依赖分析不准确
- pytest-xdist 未工作：pytest 版本不兼容或 fixture 冲突
- 网络/IO 瓶颈：硬盘或网络速度限制

---

## 关键约束与规则

### 必须遵守
- 🛑 **不要修改测试代码本身**（除非为了修复隔离性问题）
- 🛑 **不要删除现有 suite**（backward compatibility）
- 🛑 **缓存必须是可选的**（`--use-cache` 参数）
- 🛑 **必须支持并行和串行混合**（某些 profile 只能串行）

### 强烈建议
- ✅ 每个 task 单独 git commit
- ✅ 在分支上开发，PR 前测试
- ✅ 更新 `CLAUDE.md` 记录设计决策
- ✅ 保持代码风格一致（使用 black、flake8）

### 性能目标
- 缓存命中时，profile 执行 < 5 秒
- 并行 4 个 worker 时，总耗时 ≤ 串行的 40%
- 增量测试整体耗时 ≤ 原先的 20%

---

## 参考资源

### 主要文档
1. **实现计划详解**：`docs/test-optimization-implementation-plan.md`
2. **Phase 1 总结**：`docs/TESTING.md`
3. **现有代码参考**：
   - `scripts/verification/harness.py`（Phase 1 baseline）
   - `scripts/verification/select_tests_by_diff.py`（依赖分析参考）
   - `.harness/profiles/backend-contract.json`（profile 配置示例）

### 外部参考
- **pytest-xdist**：https://pytest-xdist.readthedocs.io/
- **SQLite 文档**：https://www.sqlite.org/cli.html
- **Python AST**：https://docs.python.org/3/library/ast.html
- **ProcessPoolExecutor**：https://docs.python.org/3/library/concurrent.futures.html

---

## 实施进度追踪

创建一个 Markdown 文件 `docs/test-phase2-3-progress.md` 追踪进度：

```markdown
# Phase 2 & 3 实施进度

## Phase 2: 增量测试

- [ ] Task 2.1: 缓存 schema 设计
- [ ] Task 2.2: 依赖图分析
- [ ] Task 2.3: 哈希计算
- [ ] Task 2.4: 缓存管理器
- [ ] Task 2.5: harness 集成
- [ ] Task 2.6: Suite 配置
- [ ] Task 2.7: 验收测试

## Phase 3: 并行执行

- [ ] Task 3.0: 隔离性检查
- [ ] Task 3.1: Profile 并行
- [ ] Task 3.2: Pytest 并行
- [ ] Task 3.3: 脚本更新
- [ ] Task 3.4: 验收测试

## 完成状态
- 开始时间：YYYY-MM-DD
- 预计完成：YYYY-MM-DD
- 当前进度：0%
```

每完成一个 task 时更新此文件。

---

## 最后检查清单

**开始前**：
- [ ] 阅读本提示词全文
- [ ] 理解 Phase 1 现状（已完成的分层测试）
- [ ] 检查 `docs/test-optimization-implementation-plan.md` 中的伪代码
- [ ] 本地运行 `./scripts/test quick` 确认基础环境正常
- [ ] 创建新分支：`git checkout -b feat/test-optimization-phase2-3`

**Task 执行中**：
- [ ] 每个 task 完成后运行对应的验收测试
- [ ] 每个 task 完成后 git commit
- [ ] 保持代码风格一致
- [ ] 添加注释说明复杂逻辑

**交付前**：
- [ ] 所有验收标准通过
- [ ] `git log --oneline` 显示清晰的提交历史
- [ ] 文档已更新
- [ ] 本地完整测试一遍
- [ ] 创建 PR 等待 review

---

**现在你可以开始实现了。祝顺利！** 🚀

如遇到问题，参考本提示词的"问题处理指南"章节。有任何不清楚的地方，回头查看`docs/test-optimization-implementation-plan.md`的对应 step 获取更多细节。
