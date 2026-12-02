#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量为测试添加 pytest 标记的辅助脚本

使用方式：
1. 先运行一次全量测试，收集耗时：pytest --durations=0 > durations.log
2. 根据耗时自动分类：python mark-tests.py --auto durations.log
3. 或手动标记：python mark-tests.py --mark unit tests/test_foo.py

标记规则：
- unit: < 5s，无外部依赖
- integration: < 30s，依赖模块交互
- slow: > 30s，完整流程
- smoke: 核心路径（手动标记）
"""
import sys
import re
import io
from pathlib import Path

# 修复 Windows 控制台编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def add_mark_to_test(filepath: Path, mark: str):
    """在测试文件开头添加 pytestmark"""
    content = filepath.read_text(encoding='utf-8')

    # 检查是否已有 pytestmark
    if 'pytestmark' in content:
        print(f"⏭️  {filepath.name} 已有标记，跳过")
        return False

    lines = content.splitlines(keepends=True)

    # 1. 确保 import pytest 存在并找到其位置
    pytest_import_index = None
    has_pytest_import = False

    for i, line in enumerate(lines):
        if 'import pytest' in line and not line.strip().startswith('#'):
            has_pytest_import = True
            pytest_import_index = i
            break

    # 2. 找到所有 import 语句的结束位置
    last_import_index = 0
    in_docstring = False

    for i, line in enumerate(lines):
        stripped = line.strip()

        # 处理 docstring
        if '"""' in stripped or "'''" in stripped:
            in_docstring = not in_docstring
            continue

        if in_docstring or not stripped or stripped.startswith('#'):
            continue

        # 记录最后一个 import 位置
        if stripped.startswith('import ') or stripped.startswith('from '):
            last_import_index = i
        elif last_import_index > 0 and not (stripped.startswith('import ') or stripped.startswith('from ')):
            # 遇到第一个非 import 语句
            break

    # 3. 插入位置：最后一个 import 之后
    insert_pos = last_import_index + 1

    # 4. 构建插入内容
    mark_lines = []
    if not has_pytest_import:
        # 在所有 import 之后插入 import pytest
        mark_lines.append('\nimport pytest\n')
        insert_pos = last_import_index + 1

    mark_lines.append(f'\npytestmark = pytest.mark.{mark}\n')

    # 5. 插入
    for line in mark_lines:
        lines.insert(insert_pos, line)
        insert_pos += 1

    filepath.write_text(''.join(lines), encoding='utf-8')
    print(f"✅ {filepath.name} 标记为 @pytest.mark.{mark}")
    return True

def parse_durations(log_path: Path):
    """从 pytest --durations 日志解析耗时"""
    content = log_path.read_text(encoding='utf-8')
    # 匹配格式：0.01s setup/call/teardown tests/test_foo.py::test_bar
    pattern = r'([\d.]+)s\s+(?:setup|call|teardown)\s+tests/([^:]+)\.py'

    durations = {}
    for match in re.finditer(pattern, content):
        duration = float(match.group(1))
        filename = match.group(2)  # 不带 .py 后缀
        filepath = f"tests/{filename}.py"
        # 累加同一文件的所有阶段耗时
        durations[filepath] = durations.get(filepath, 0) + duration

    return durations

def auto_mark(log_path: Path):
    """根据耗时自动标记"""
    durations = parse_durations(log_path)

    if not durations:
        print("❌ 未找到耗时数据，请检查日志格式")
        return

    # 统计
    unit_count = integration_count = slow_count = 0

    for filepath, duration in sorted(durations.items(), key=lambda x: x[1], reverse=True):
        path = Path(filepath)
        if not path.exists():
            print(f"⚠️  {filepath} 不存在，跳过")
            continue

        if duration < 5:
            mark = 'unit'
            unit_count += 1
        elif duration < 30:
            mark = 'integration'
            integration_count += 1
        else:
            mark = 'slow'
            slow_count += 1

        add_mark_to_test(path, mark)

    print(f"\n📊 标记完成：unit={unit_count}, integration={integration_count}, slow={slow_count}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    if sys.argv[1] == '--auto':
        if len(sys.argv) < 3:
            print("用法: mark-tests.py --auto durations.log")
            sys.exit(1)
        auto_mark(Path(sys.argv[2]))

    elif sys.argv[1] == '--mark':
        if len(sys.argv) < 4:
            print("用法: mark-tests.py --mark <标记> <文件路径>")
            sys.exit(1)
        mark = sys.argv[2]
        filepath = Path(sys.argv[3])
        add_mark_to_test(filepath, mark)
