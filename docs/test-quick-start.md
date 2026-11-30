# 测试快速使用指南

## 日常开发场景

### 1. 快速验证（< 2 分钟）
改了少量代码，只想快速确认没破坏基本功能：

```bash
python scripts/verification/harness.py --suite quick
```

**包含**：harness-smoke, boundaries

---

### 2. 智能选择（5-15 分钟）
让工具自动判断需要跑哪些测试：

```bash
# 分析相对于 HEAD 的变更
python scripts/verification/select_tests_by_diff.py --format command | bash

# 或相对于 main 分支
python scripts/verification/select_tests_by_diff.py --base origin/main --format command | bash
```

**示例输出**：
```
检测到变更:
  - app/gameplay/resource.py
  - app/gameplay/tests/test_resource.py

将运行以下 profiles:
  - harness-smoke
  - gameplay-foundation-contract
  - gameplay-resource-body
  - gameplay-inventory
```

---

### 3. 单元测试 only（10-30 分钟）
只关心后端契约，不跑集成测试：

```bash
python scripts/verification/harness.py --suite unit-only
```

**包含**：backend-contract

---

### 4. 集成测试 only
只跑 Godot 相关的运行时验证：

```bash
python scripts/verification/harness.py --suite integration-only
```

**包含**：phase0, mainline-unified-runtime

---

### 5. 完整验证（数小时）
提交 PR 前或重大重构后：

```bash
python scripts/verification/harness.py --suite release
```

**包含**：所有契约 + 运行时测试

---

## 维护任务

### 清理历史运行数据
`.harness/verification/runs/` 下会积累大量历史数据：

```bash
# 预览将删除什么
python scripts/verification/cleanup_old_runs.py --dry-run

# 实际清理（保留最近 20 次）
python scripts/verification/cleanup_old_runs.py --keep 20

# 只保留最近 5 次（更激进）
python scripts/verification/cleanup_old_runs.py --keep 5
```

**建议**：每月清理一次，保留 10-20 次即可。

---

### 性能基准分析
分析哪些测试最慢：

```bash
cd backend
python scripts/benchmark_primitives.py
```

**输出示例**：
```
=== 测试性能分析 ===
总测试数: 9699
总耗时: 1234.5s
平均耗时: 0.127s

慢速测试 (>1s): 42 个, 耗时 156.7s
中速测试 (0.1-1s): 823 个, 耗时 302.1s
快速测试 (<0.1s): 8834 个, 耗时 775.7s

Top 10% 测试占总时间: 45.2% (970 个测试, 557.9s)

Top 20 最慢测试:
 1.   8.23s  tests/test_embodied_interaction_session.py::test_full_session_replay
 2.   6.14s  tests/test_phase0_scene_load.py::test_all_actors_initialized
...
```

---

## 常见问题

### Q: 智能选择漏掉了我关心的测试怎么办？
A: 可以手动组合运行：
```bash
# 智能选择 + 额外指定
python scripts/verification/select_tests_by_diff.py --format list > /tmp/profiles.txt
python scripts/verification/harness.py --profile my-critical-profile --profile another-one
```

或者修改 `scripts/verification/select_tests_by_diff.py` 中的 `TEST_SELECTION_MAP`。

---

### Q: 为什么改了 app/models/ 下的文件要求全量测试？
A: 核心模型变更影响面广，很难准确预测依赖关系。为了安全，建议：
1. 本地先跑 `--suite contract` 快速验证
2. 提交前跑 `--suite release` 全量验证

---

### Q: 可以跳过某些慢测试吗？
A: 不建议在正常流程中跳过。如果某个测试确实太慢且频繁失败：
1. 先优化测试本身（fixture 复用、减少重复初始化）
2. 考虑将其标记为 `@pytest.mark.slow`，单独运行
3. 更新该 profile 的 `timeout_seconds` 配置

---

### Q: CI 上应该跑哪个 suite？
A: 建议分层：
- **PR 检查**：`--suite contract`（15-30 分钟）
- **Merge 到 main**：`--suite release`（全量）
- **每日定时**：`--suite release`（捕获环境相关问题）

---

## 性能对比

| 场景 | 传统方式 | 优化后 | 节省 |
|------|---------|--------|------|
| 修改单个文件 | 全量（数小时） | `quick`（< 2min） | 98% |
| 修改 gameplay 模块 | 全量 | 智能选择（15min） | 90% |
| 本地完整验证 | 串行全量（4h） | `contract`（30min） | 87% |
| 提交前检查 | 全量 | `release`（仍需全量） | 0% |

---

## 下一步优化方向

当前实现的是 **Phase 1: 分层测试**。后续优化计划：

- **Phase 2**：增量测试（基于缓存，跳过未变更部分）
- **Phase 3**：并行执行（Profile 级和 Pytest 级）
- **Phase 4**：依赖图分析（更精确的测试选择）

详见 [`test-optimization-strategy.md`](./test-optimization-strategy.md)。
## 使用增量缓存

```bash
python scripts/verification/harness.py --suite quick-cached
python scripts/verification/harness.py --suite quick --use-cache --cache-db path/to/cache.db
```

首次运行写入缓存，之后按源码内容复用已通过的结果。

## 并行验证

```bash
./scripts/test quick
./scripts/test smart
./scripts/test contract --parallel 4
./scripts/test full --parallel 8
python scripts/verification/harness.py --profile backend-contract
```

`quick` 和 `smart` 默认启用增量缓存并请求 4 个验证工作进程。`unit` 和 `integration` 保持串行。显式运行 `backend-contract` 执行静态契约检查及后端 pytest。开发环境需安装后端 `dev` 依赖，包含 pytest-xdist（pytest 并行插件）。可通过 `PYTEST_XDIST_AUTO_NUM_WORKERS` 调整自动工作进程数。
