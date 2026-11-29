# 测试指南

## TL;DR - 快速开始

```bash
# 日常开发：快速验证（< 2 分钟）
./scripts/test quick

# 智能选择：自动判断需要跑的测试
./scripts/test smart

# 提交前：完整验证
./scripts/test full
```

---

## 目录

1. [测试分层策略](#测试分层策略)
2. [快速使用指南](./test-quick-start.md) ⭐
3. [优化策略与路线图](./test-optimization-strategy.md)
4. [常见问题](#常见问题)

---

## 测试分层策略

当前项目包含约 **9699 个测试用例**，全量执行耗时数小时。为提升开发效率，实施分层测试策略：

### Level 0: Smoke（冒烟测试）
- **目的**：确保基础功能未崩溃
- **时长**：< 1 分钟
- **用法**：`./scripts/test quick`
- **包含**：harness-smoke, boundaries

### Level 1: Quick（快速验证）
- **目的**：日常开发的快速反馈循环
- **时长**：< 5 分钟
- **用法**：`./scripts/test smart`
- **包含**：根据代码变更智能选择

### Level 2: Contract（契约测试）
- **目的**：验证模块间接口和后端逻辑
- **时长**：15-30 分钟
- **用法**：`python scripts/verification/harness.py --suite contract`
- **包含**：docs, boundaries, backend-contract, godot-project, harness-lifecycle

### Level 3: Integration（集成测试）
- **目的**：验证 Godot 运行时和完整流程
- **时长**：30-60 分钟
- **用法**：`./scripts/test int`
- **包含**：phase0, mainline-unified-runtime

### Level 4: Release（发布验证）
- **目的**：提交前或发布前的完整验证
- **时长**：数小时
- **用法**：`./scripts/test full`
- **包含**：所有 contract + integration 测试

---

## 智能测试选择

`./scripts/test smart` 会根据 git diff 自动判断需要运行的测试。映射规则：

| 变更区域 | 触发的测试 profiles |
|---------|-------------------|
| `app/character_agent/` | character-* 系列 |
| `app/gameplay/` | gameplay-* 系列 |
| `app/siming/` | siming-*, phase3-* 系列 |
| `app/embodied/` | embodied-* 系列 |
| `app/models/` | ⚠️ 全量测试（核心变更） |
| `scripts/verification/` | harness-lifecycle, harness-smoke |
| `docs/` | docs |

**特殊情况**：
- 无变更：只跑 smoke
- 未匹配规则：保守跑 contract suite
- 核心模型变更：要求全量

---

## 维护工具

### 清理历史数据
`.harness/verification/runs/` 下会积累大量历史运行数据：

```bash
# 查看将删除什么（不实际删除）
./scripts/test cleanup --dry-run

# 保留最近 20 次，删除其余
./scripts/test cleanup --keep 20
```

**建议**：每月清理一次，保留 10-20 次足够诊断问题。

---

### 性能基准分析

```bash
./scripts/test benchmark
```

**输出示例**：
```
=== 测试性能分析 ===
总测试数: 9699
总耗时: 1234.5s

Top 10% 测试占总时间: 45.2%

Top 20 最慢测试:
 1.   8.23s  tests/test_embodied_interaction_session.py::test_full_session_replay
 2.   6.14s  tests/test_phase0_scene_load.py::test_all_actors_initialized
...
```

用于识别性能瓶颈，指导优化方向。

---

## 常见问题

### Q: 我改了一行代码，为什么要跑这么多测试？
A: 使用 `./scripts/test smart` 而非 `./scripts/test full`。智能选择会根据变更范围缩小测试集。

---

### Q: 智能选择漏掉了关键测试怎么办？
A: 两种方式：
1. 手动补充：`python scripts/verification/harness.py --profile my-critical-test`
2. 更新映射规则：编辑 `scripts/verification/select_tests_by_diff.py` 中的 `TEST_SELECTION_MAP`

---

### Q: CI 上应该跑哪个级别？
A: 建议分层：
- **PR 检查**：`contract` suite（快速反馈）
- **Merge 到 main**：`release` suite（全量保障）
- **每日定时**：`release` suite（环境回归）

---

### Q: 可以并行执行吗？
A: 使用 `--parallel N` 并行运行标记为独立的验证配置。依赖 Godot（游戏引擎）或共用运行资源的配置串行执行。

---

## 性能优化路线图

### ✅ Phase 1: 分层测试（已完成）
- 新增 `quick`, `unit-only`, `integration-only` suites
- 智能测试选择脚本
- 历史数据清理工具

**成效**：日常开发测试时间从数小时降至 **< 5 分钟**（90%+ 节省）

---

### Phase 2 增量测试
- 基于源文件哈希缓存测试结果
- 跳过未变更部分的测试
- 保守策略：有疑问时重跑

**预期**：再节省 50-70% 时间

---

### Phase 3 并行执行
- Profile 级并行（4-8 workers）
- Pytest 内部并行（pytest-xdist）
- 需确保测试隔离

使用 `python scripts/verification/accept_test_phase3.py` 对比本机串行和并行耗时。

---

### 📋 Phase 4: 精细依赖分析（探索中）
- 静态分析构建测试-源文件依赖图
- 更精确的测试选择
- 类似 Bazel 的增量构建思想

---

## 相关文档

- **[快速使用指南](./test-quick-start.md)**：日常场景速查表 ⭐
- **[优化策略详解](./test-optimization-strategy.md)**：技术方案和实施计划
- **[Harness Playbook](./harness-playbook.md)**：失败诊断和清理指南

---

## 贡献指南

新增测试时注意：

1. **保持快速**：单个测试 < 0.1s 为目标
2. **fixture 复用**：耗时初始化使用 session 级 fixture
3. **标记慢测试**：> 1s 的测试用 `@pytest.mark.slow` 标记
4. **更新映射**：新模块记得更新 `select_tests_by_diff.py` 的选择规则

---

## 附录：Suite 定义

完整 suite 配置见 [`.harness/suites.json`](../.harness/suites.json)：

```json
{
  "smoke": ["harness-smoke"],
  "quick": ["harness-smoke", "boundaries"],
  "unit-only": ["backend-contract"],
  "integration-only": ["phase0", "mainline-unified-runtime"],
  "contract": ["docs", "boundaries", "backend-contract", "godot-project", "harness-lifecycle"],
  "release": ["docs", "boundaries", "backend-contract", "godot-project", "harness-lifecycle", "phase0", "mainline-unified-runtime"]
}
```
## 增量测试

```bash
python scripts/verification/harness.py --suite quick-cached
python scripts/verification/harness.py --profile backend-contract --use-cache
python scripts/verification/accept_test_phase2.py
```

快速套件复用已通过的离线冒烟测试。边界静态检查每次生成当轮报告。后端契约配置启用缓存时额外运行 pytest（Python 测试框架），按完整用例标识跳过输入未变且已通过的用例。报告的 `skipped_count` 和 `cache_hit_rate` 记录命中情况。
