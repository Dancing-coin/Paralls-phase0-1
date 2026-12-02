# 测试加速指南

## 问题
全量测试耗时 > 30 分钟，1089 个测试文件，严重影响开发效率。

## 解决方案

### 1. 并行测试（已启用）
`pyproject.toml` 已配置 `-n auto`，自动使用所有 CPU 核心并行运行测试。

**预期效果：** 在 8 核 CPU 上可降低到原耗时的 20-30%（6-10 分钟）

### 2. 分层测试套件

#### 快速运行（推荐日常使用）
```bash
./test-quick.sh          # 只跑 unit/smoke 测试
```

#### 提交前检查
```bash
./test-pre-commit.sh     # 跳过慢速测试
```

#### 完整测试
```bash
./test-full.sh           # 全量测试（CI/发版前）
```

### 3. 测试标记分类

| 标记 | 含义 | 耗时 | 使用场景 |
|------|------|------|----------|
| `@pytest.mark.unit` | 单元测试 | < 5s | 频繁运行，快速反馈 |
| `@pytest.mark.integration` | 集成测试 | < 30s | 模块交互验证 |
| `@pytest.mark.slow` | 慢速测试 | > 30s | CI/发版前完整验证 |
| `@pytest.mark.smoke` | 冒烟测试 | 任意 | 核心路径必跑 |

### 4. 如何标记测试

#### 自动标记（基于耗时）
```bash
# 1. 收集耗时数据
pytest --durations=0 > durations.log

# 2. 自动标记
python mark-tests.py --auto durations.log
```

#### 手动标记
```python
# 文件级标记（推荐）
import pytest
pytestmark = pytest.mark.unit

def test_foo():
    pass

# 或单个测试标记
@pytest.mark.smoke
def test_critical_path():
    pass
```

### 5. 高级用法

#### 只跑某类测试
```bash
pytest -m unit                    # 只跑单元测试
pytest -m "unit or smoke"         # 单元测试 + 冒烟测试
pytest -m "not slow"              # 跳过慢速测试
```

#### 组合过滤
```bash
pytest -m unit -k "test_action"   # 单元测试中名字包含 action 的
pytest -m "not slow" --maxfail=3  # 跳过慢速，失败 3 个即停止
```

#### 查看最慢的测试
```bash
pytest --durations=10             # 显示最慢的 10 个测试
```

## 清理操作（已完成）

✅ 清理了 138MB 的 `__pycache__`（从 151MB 降到 13MB）  
✅ `.gitignore` 已包含 `__pycache__/` 和 `*.pyc`  
✅ 配置并行测试 `-n auto`  
✅ 添加测试标记定义

## 下一步（可选）

1. **逐步标记测试：** 运行 `pytest --durations=0` 收集耗时，使用 `mark-tests.py` 批量标记
2. **识别慢速测试：** 对 `> 30s` 的测试优化或拆分
3. **CI 配置：** 在 CI 中使用 `test-pre-commit.sh`，定期跑 `test-full.sh`

## 预期改进

| 场景 | 优化前 | 优化后 | 改进 |
|------|--------|--------|------|
| 全量测试 | > 30 min | 6-10 min | 70% ↓ |
| 日常开发 | > 30 min | < 2 min | 93% ↓ |
| 提交前检查 | > 30 min | 10-15 min | 50% ↓ |

*实际效果取决于 CPU 核心数、测试分布和标记覆盖率*
