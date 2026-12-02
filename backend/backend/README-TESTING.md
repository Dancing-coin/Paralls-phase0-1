# 快速测试指南

## 🚀 立即可用

### 日常开发（< 2 分钟，推荐）
```bash
./test-quick.sh
```
只跑标记为 `unit` 或 `smoke` 的测试。需要先标记测试（见下文）。

### 提交前检查（10-15 分钟）
```bash
./test-pre-commit.sh
```
跳过标记为 `slow` 的测试。

### 完整测试（6-10 分钟，CI/发版前）
```bash
./test-full.sh
```
运行全部测试，使用并行加速。

## 📊 已完成的优化

✅ **清理缓存：** 删除 138MB 的 `__pycache__`  
✅ **并行测试：** 自动使用所有 CPU 核心（`-n auto`）  
✅ **测试标记：** 定义 unit/integration/slow/smoke 分类  
✅ **快捷脚本：** `test-quick.sh`、`test-pre-commit.sh`、`test-full.sh`

## 🏷️ 如何标记测试（可选，提升更多）

### 方式 1：自动标记（推荐）
```bash
# 1. 收集耗时数据（运行一次全量测试）
pytest --durations=0 > durations.log

# 2. 自动标记所有测试
python mark-tests.py --auto durations.log
```

### 方式 2：手动标记
在测试文件开头添加：

```python
import pytest
pytestmark = pytest.mark.unit  # 或 integration / slow / smoke

def test_foo():
    pass
```

## 📈 预期效果

| 测试套件 | 优化前 | 优化后 | 改进 |
|---------|--------|--------|------|
| 完整测试 | 30+ 分钟 | 6-10 分钟 | 70% ↓ |
| 日常开发（需标记） | 30+ 分钟 | < 2 分钟 | 93% ↓ |

## 🔧 高级用法

```bash
# 只跑某类测试
pytest -m unit
pytest -m "unit or smoke"
pytest -m "not slow"

# 组合过滤
pytest -m unit -k "test_action"       # 单元测试中名字包含 action
pytest -m "not slow" --maxfail=3      # 跳过慢速，失败 3 个即停

# 查看最慢的测试
pytest --durations=10

# 禁用并行（调试用）
pytest -n 0
```

## 📚 更多信息

详细文档见 [TEST_OPTIMIZATION.md](./TEST_OPTIMIZATION.md)
