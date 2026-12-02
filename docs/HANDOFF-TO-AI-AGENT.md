# 测试优化项目交付清单

> **交付日期**：2026-11-30  
> **交付人**：Kiro  
> **接收人**：另一个 AI Agent  
> **项目目标**：Phase 2 增量测试 + Phase 3 并行执行

---

## 📦 交付内容

### 核心实现计划文档

#### 1. **实现提示词**（你正在阅读这个）
📄 `docs/test-optimization-phase2-3-prompt.md`
- **用途**：交付给 AI Agent 的完整任务规范
- **内容**：
  - 背景与目标
  - 14 个具体 task 分解
  - 每个 task 的输出文件、任务详情、验收标准
  - 验收标准总结、问题处理指南
  - 实施进度追踪表
  - 最后检查清单

#### 2. **技术实现计划**
📄 `docs/test-optimization-implementation-plan.md`
- **用途**：技术细节参考
- **内容**：
  - Phase 2 (Step 2.1-2.7)：缓存设计、依赖分析、集成
  - Phase 3 (Step 3.0-3.4)：隔离性检查、并行化
  - 完整的伪代码和代码示例
  - 风险识别与缓解措施
  - 性能对比预期

### 现有文档（Phase 1）

#### 3. **测试使用指南**
📄 `docs/TESTING.md`
- **用途**：用户文档总览
- **内容**：Phase 1 分层测试、快捷命令、常见问题

#### 4. **快速开始指南**
📄 `docs/test-quick-start.md`
- **用途**：场景化使用说明
- **内容**：日常开发、维护任务、性能对比

#### 5. **优化策略总结**
📄 `docs/test-optimization-strategy.md`
- **用途**：长期规划和背景
- **内容**：Phase 1-4 的完整路线图

### 现有工具脚本（Phase 1）

#### 6. **快捷命令入口**
🔧 `scripts/test`
- 功能：`./scripts/test quick|smart|full|cleanup|benchmark`

#### 7. **智能测试选择**
🔧 `scripts/verification/select_tests_by_diff.py`
- 功能：基于 git diff 自动选择相关测试

#### 8. **历史数据清理**
🔧 `scripts/verification/cleanup_old_runs.py`
- 功能：清理旧的 harness 运行数据

#### 9. **性能基准分析**
🔧 `backend/scripts/benchmark_primitives.py`
- 功能：分析测试时间分布

---

## 🎯 任务分解（供 AI Agent 参考）

### Phase 2: 增量测试（7 个 tasks）

| Task ID | 任务 | 输出文件 | 时间 |
|---------|------|---------|------|
| 2.1 | 设计缓存 schema | `scripts/verification/init_cache_db.py` | 1h |
| 2.2 | 构建依赖图 | `scripts/verification/analyze_dependencies.py` | 2h |
| 2.3 | 哈希计算 | `cache_manager.py` 中的函数 | 1h |
| 2.4 | 缓存管理器 | `scripts/verification/cache_manager.py` | 2h |
| 2.5 | 集成 harness | `scripts/verification/harness.py` 修改 | 2h |
| 2.6 | Suite 配置 | `.harness/suites.json` 修改 | 0.5h |
| 2.7 | 完整验收 | 验收脚本 | 1h |
| **小计** | | | **9.5h** |

### Phase 3: 并行执行（5 个 tasks）

| Task ID | 任务 | 输出文件 | 时间 |
|---------|------|---------|------|
| 3.0 | 隔离性检查 | `scripts/verification/check_test_isolation.py` | 1h |
| 3.1 | Profile 并行 | `scripts/verification/harness.py` 修改 | 2h |
| 3.2 | Pytest 并行 | `backend/pyproject.toml` 等修改 | 1h |
| 3.3 | 脚本更新 | `scripts/test` 修改 | 0.5h |
| 3.4 | 完整验收 | 验收脚本 | 1h |
| **小计** | | | **5.5h** |

**总计**：~15 小时 ÷ 5 时间单位 = **3-4 个工作日**

---

## 📋 使用提示词的方式

### 方式 1：直接交付（推荐）

```
请阅读文件 docs/test-optimization-phase2-3-prompt.md 
并按照其中的任务分解实现 Phase 2 和 Phase 3。

参考技术细节：docs/test-optimization-implementation-plan.md

现有代码参考：
- scripts/verification/harness.py
- scripts/verification/select_tests_by_diff.py
```

### 方式 2：分阶段交付

**第一阶段（Phase 2）**：
```
请完成 docs/test-optimization-phase2-3-prompt.md 中的 Task Group 1（2.1-2.7）。
完成所有验收标准后通知我。
```

**第二阶段（Phase 3）**：
```
请完成 docs/test-optimization-phase2-3-prompt.md 中的 Task Group 2（3.0-3.4）。
注意：前置条件是 Phase 2 已经完成。
```

### 方式 3：单个 task 交付

```
请完成 docs/test-optimization-phase2-3-prompt.md 中的 Task 2.1
（设计并创建缓存数据库）。

具体要求见该提示词文档的 Task 2.1 部分。
```

---

## ✅ 验收清单（交付前检查）

### Phase 2 完成标准

运行验收脚本（见 Task 2.7）：

```bash
# 执行验收脚本
/tmp/test_phase2.sh

# 预期输出：✓ Phase 2 验收通过
# 且：
# - 缓存数据库创建成功
# - 首次运行正常，建立缓存
# - 二次运行全部命中缓存，耗时 < 5 秒
# - 修改源文件后正确判断需要运行的测试
```

### Phase 3 完成标准

```bash
# 隔离性检查通过
python scripts/verification/check_test_isolation.py
# exit code: 0

# 并行性能提升
time python scripts/verification/harness.py --suite contract --parallel 1
# baseline: N 秒

time python scripts/verification/harness.py --suite contract --parallel 4
# 预期: 30-40% 的基准时间（即 0.3-0.4 × N 秒）
```

### 最终验收

```bash
# 所有测试套件仍然通过
./scripts/test quick     # 快速验证
./scripts/test unit      # 单元测试
./scripts/test contract  # 契约测试

# 文档已更新
grep -l "增量测试\|并行" docs/TESTING.md
grep -l "缓存\|--parallel" docs/test-quick-start.md

# Git 历史清晰
git log --oneline | head -20
# 显示 Phase 2 和 Phase 3 的各个 commits
```

---

## 🔗 文件导航

### 对 AI Agent 最重要的文件（优先级）

1. **📌 THIS FILE**：`docs/test-optimization-phase2-3-prompt.md`
   - 👉 **必读**：这是完整的任务规范
   - 包含 14 个 task 的详细描述、验收标准、代码示例

2. **📄 参考文档**：`docs/test-optimization-implementation-plan.md`
   - 👉 **需要时查阅**：技术细节和伪代码
   - 分为 Phase 2 和 Phase 3 两部分

3. **💾 现有代码**：
   - `scripts/verification/harness.py` - 主运行器（需要修改）
   - `scripts/verification/select_tests_by_diff.py` - 参考实现
   - `.harness/suites.json` - 配置参考
   - `.harness/profiles/` - profile 配置示例

4. **📖 背景文档**：
   - `docs/TESTING.md` - Phase 1 总结
   - `docs/test-optimization-strategy.md` - 长期规划

### AI Agent 需要创建的文件

**Phase 2**：
- `scripts/verification/init_cache_db.py` ← Task 2.1
- `scripts/verification/analyze_dependencies.py` ← Task 2.2
- `scripts/verification/cache_manager.py` ← Task 2.4
- 修改 `scripts/verification/harness.py` ← Task 2.5
- 修改 `.harness/suites.json` ← Task 2.6

**Phase 3**：
- `scripts/verification/check_test_isolation.py` ← Task 3.0
- 修改 `scripts/verification/harness.py` ← Task 3.1
- 修改 `backend/pyproject.toml` ← Task 3.2
- 修改 `scripts/test` ← Task 3.3

---

## 🚀 快速开始（给 AI Agent）

### 第一步：理解现状

```bash
# 进入项目根目录
cd D:\Paralls-phase0-1

# 阅读 Phase 1 总结
cat docs/TESTING.md

# 运行 Phase 1 验证基础功能正常
./scripts/test quick
# 预期耗时 < 2 分钟

# 查看现有代码结构
ls -la scripts/verification/
# 应该看到 Phase 1 的脚本：select_tests_by_diff.py, cleanup_old_runs.py 等
```

### 第二步：阅读完整任务规范

```
打开并阅读（本文件）docs/test-optimization-phase2-3-prompt.md 全文
这是你完成 Phase 2 & 3 的完整指南
```

### 第三步：从 Task 2.1 开始

```
1. 理解 Task 2.1 要求：初始化缓存数据库
2. 参考 docs/test-optimization-implementation-plan.md Step 2.1 的 SQL schema
3. 创建 scripts/verification/init_cache_db.py
4. 运行验收测试确保通过
5. git commit 此 task
6. 继续 Task 2.2
```

---

## 💡 核心提示

### 关键设计原则

1. **缓存是可选的**：`--use-cache` 参数，向后兼容
2. **并行需要隔离**：Task 3.0 检查必须通过
3. **失败快速传播**：一个 profile 失败立即停止
4. **性能是首要目标**：60-80% 的性能提升

### 常见陷阱

❌ **不要**：修改测试文件本身  
❌ **不要**：删除现有 suite  
❌ **不要**：忽略 Task 3.0 的隔离性检查  
❌ **不要**：在 main 分支上开发

✅ **应该**：每个 task 单独 commit  
✅ **应该**：保留完整的验收过程日志  
✅ **应该**：先通过隔离性检查再做并行化

---

## 📞 问题反馈模板

如果遇到问题，按以下格式反馈：

```
遇到问题：
- Task ID: 2.5
- 问题描述：harness.py 集成时出现 AttributeError
- 错误信息：[完整 traceback]
- 已尝试：[列出尝试过的方案]
- 参考资料：[已查看的文档部分]

请求帮助：
- 建议的调试步骤
- 参考实现示例
```

---

## 📊 预期成果

### Phase 2 完成后
- ✅ 缓存系统正常工作
- ✅ 二次运行无变更时耗时 < 5 秒
- ✅ 增量测试功能验证通过

### Phase 3 完成后
- ✅ 并行执行耗时为串行的 30-40%
- ✅ 测试结果与串行一致
- ✅ 整体优化达到 10-20% 的总耗时

### 联合效果
```
原始耗时：4 小时（全量测试）
↓
Phase 1 后：15-30 分钟（90% 节省）
↓
Phase 1+2 后：5-10 分钟（95% 节省）
↓
Phase 1+2+3 后：2-5 分钟（97% 节省）
```

---

## 📝 更新 CLAUDE.md

建议在项目 `CLAUDE.md` 中添加：

```markdown
## 测试优化项目状态

**当前阶段**：Phase 2 & 3 实现中

**关键文档**：
- 实现提示词：docs/test-optimization-phase2-3-prompt.md
- 技术计划：docs/test-optimization-implementation-plan.md
- 使用指南：docs/TESTING.md

**已完成**：
- Phase 1：分层测试、智能选择

**进行中**：
- Phase 2：增量缓存测试
- Phase 3：并行执行

**下一步**：Phase 4 依赖分析（规划中）

**联系方式**：参考提示词文档的问题处理指南
```

---

**祝实现顺利！** 🎉

如有任何问题，回头查看本提示词对应的章节。每个 task 都有详细的验收标准，完全通过即表示 OK。
