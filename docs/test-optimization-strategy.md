# 测试性能优化策略

## 现状分析

当前项目包含约 **9699 个测试**，全量测试执行非常耗时。通过分析 `.harness/` 目录下的运行历史，发现以下问题：

1. **测试规模大**：近万个测试用例，单次全量运行可能需要数小时
2. **串行执行**：harness.py 当前按 profile 串行执行，无并行优化
3. **重复验证**：即使只改了少量文件，也需要重跑所有测试
4. **临时文件堆积**：`.harness/verification/runs/` 下已有上千个运行目录

## 优化方案

### 1. 分层测试策略（短期，立即可用）

#### 1.1 智能测试选择
根据代码变更自动选择相关测试：

```python
# scripts/verification/select_tests_by_diff.py
def select_tests_by_changed_files(changed_files: set[str]) -> set[str]:
    """基于变更文件选择相关测试"""
    test_map = {
        "app/character_agent/": ["character-agent-execution", "character-*"],
        "app/gameplay/": ["gameplay-*"],
        "app/siming/": ["siming-*", "phase3-*"],
        "app/models/": ["*"],  # 模型变更影响广
    }
    
    selected = set()
    for file in changed_files:
        for pattern, profiles in test_map.items():
            if pattern in file:
                selected.update(profiles)
    
    return selected if selected else {"harness-smoke"}  # 默认只跑 smoke
```

#### 1.2 快速反馈循环
新增 suite 配置：

```json
// .harness/suites.json 新增
{
  "quick": ["harness-smoke", "boundaries"],
  "unit-only": ["backend-contract"],
  "integration-only": ["phase0", "mainline-unified-runtime"],
  "changed": []  // 动态填充
}
```

使用方式：
```bash
# 快速验证（< 2 分钟）
python scripts/verification/harness.py --suite quick

# 只跑单元测试
python scripts/verification/harness.py --suite unit-only

# 智能选择
python scripts/verification/changed_only.py  # 自动分析 git diff
```

### 2. 并行执行（中期，需要调整 harness）

#### 2.1 Profile 级并行
修改 `scripts/verification/harness.py` 支持并行执行独立 profile：

```python
from concurrent.futures import ProcessPoolExecutor, as_completed

def _execute_profiles_parallel(project_root, run, profiles, 
                                python_exe, godot_exe, revision,
                                max_workers=4):
    """并行执行独立 profiles"""
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_execute_profile, project_root, run, 
                           profile, config, python_exe, godot_exe, revision): profile
            for profile, config in profiles.items()
        }
        
        results = []
        for future in as_completed(futures):
            profile = futures[future]
            try:
                result = future.result()
                results.append(result)
                if result["status"] != "passed":
                    # 快速失败：取消剩余任务
                    for f in futures:
                        f.cancel()
                    break
            except Exception as exc:
                print(f"Profile {profile} 失败: {exc}")
        
        return results
```

**预期提升**：
- 4 核并行可减少 60-70% 的总时间（假设测试间无资源竞争）
- 对于 8-16 个独立 profile 的 suite，提升更明显

#### 2.2 Pytest 内部并行
```python
# 在每个 profile 的 command 中添加 pytest-xdist
command = [python_exe, "-m", "pytest", "-n", "auto", ...]
```

**注意**：需要确保测试无共享状态（文件、数据库、端口等）。

### 3. 增量测试（中期）

#### 3.1 测试结果缓存
基于代码哈希缓存通过的测试结果：

```python
# .harness/test-cache.json
{
  "schema_version": 1,
  "cache": {
    "test_foo.py::test_bar": {
      "source_hash": "abc123...",  # 相关源文件的 git tree hash
      "last_passed": "2026-06-09T12:00:00",
      "result": "passed"
    }
  }
}
```

**跳过条件**：
- 测试文件未变更 AND
- 测试依赖的源文件未变更 AND
- 上次运行通过

**实现要点**：
- 使用 `git diff --name-only <commit>` 检测变更
- 为每个测试维护依赖图（静态分析 import）
- 保守策略：有疑问时重跑

### 4. 资源优化（短期）

#### 4.1 清理历史运行数据
```python
# scripts/verification/cleanup_old_runs.py
def cleanup_old_runs(keep_recent=20):
    """只保留最近 N 次运行的数据"""
    runs_dir = Path(".harness/verification/runs")
    all_runs = sorted(runs_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    
    for old_run in all_runs[keep_recent:]:
        if old_run.is_dir():
            shutil.rmtree(old_run)
            print(f"已清理: {old_run.name}")
```

#### 4.2 Fixture 复用
对于耗时的初始化（如启动 Godot、加载大型数据文件），使用 session 级 fixture：

```python
@pytest.fixture(scope="session")
def godot_project():
    """session 级别，整个测试会话只初始化一次"""
    project = load_godot_project()
    yield project
    project.cleanup()
```

### 5. 监控与度量（长期）

#### 5.1 性能基准
定期运行 `scripts/benchmark_primitives.py`，追踪：
- Top 10% 慢测试占总时间的比例
- 新增测试的平均耗时
- Profile 级别的时间趋势

#### 5.2 CI 分层
```yaml
# .github/workflows/test.yml
on: [push, pull_request]

jobs:
  quick:
    runs-on: ubuntu-latest
    steps:
      - run: python scripts/verification/harness.py --suite quick
  
  full:
    if: github.ref == 'refs/heads/main'  # 只在 main 分支跑全量
    runs-on: ubuntu-latest
    steps:
      - run: python scripts/verification/harness.py --suite release
```

## 优先级建议

### Phase 1（本周）：快速缓解
1. ✅ 创建 `quick` 和 `unit-only` suite
2. ✅ 实现 `cleanup_old_runs.py` 脚本
3. ✅ 文档化分层测试使用方法

### Phase 2（下周）：智能选择
1. 实现 `select_tests_by_diff.py`
2. 集成到 `harness.py --suite changed`
3. 验证覆盖率未降低

### Phase 3（双周）：并行化
1. Profile 级并行（需要测试隔离验证）
2. 评估 pytest-xdist 可行性
3. CI 配置调整

### Phase 4（月度）：增量化
1. 测试依赖图构建
2. 结果缓存实现
3. 长期监控建立

## 预期收益

| 优化项 | 时间节省 | 实施难度 |
|--------|---------|---------|
| 快速 suite（quick） | 90%+ | 低 |
| 智能选择（changed） | 70-90% | 中 |
| Profile 并行 | 60-70% | 中 |
| Pytest 并行 | 30-50% | 高（需保证隔离） |
| 增量测试 | 50-80% | 高 |

**综合预期**：通过 Phase 1-3，日常开发的测试时间可从 **数小时降至 5-15 分钟**。

## 注意事项

1. **测试隔离**：并行化前必须确保测试间无共享状态
2. **覆盖率保证**：智能选择不能漏掉关键回归测试
3. **失败快速定位**：优化后需保留足够的诊断信息
4. **增量风险**：缓存可能导致遗漏真实问题，需要定期全量验证

## 参考资料

- pytest-xdist: https://github.com/pytest-dev/pytest-xdist
- 测试分层策略: Google Test Pyramid
- 增量测试: Bazel 增量构建思想
