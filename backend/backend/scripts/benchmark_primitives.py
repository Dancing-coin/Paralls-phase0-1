#!/usr/bin/env python3
"""测试性能基准脚本 - 分析测试执行时间分布"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from collections import defaultdict


def collect_test_times(repo_root: Path) -> dict[str, float]:
    """收集所有测试的执行时间"""
    cmd = [sys.executable, "-m", "pytest", "--durations=0", "-q", "--tb=no"]
    result = subprocess.run(cmd, cwd=repo_root / "backend", capture_output=True, text=True)

    times = {}
    for line in result.stdout.splitlines():
        # 解析 pytest durations 输出: "0.50s call tests/test_foo.py::test_bar"
        if line.strip() and 's ' in line:
            parts = line.strip().split()
            if len(parts) >= 3 and parts[0].endswith('s'):
                duration = float(parts[0][:-1])  # 移除 's'
                test_name = parts[-1]
                times[test_name] = duration

    return times


def analyze_distribution(times: dict[str, float]) -> dict:
    """分析测试时间分布"""
    if not times:
        return {}

    sorted_times = sorted(times.items(), key=lambda x: x[1], reverse=True)
    total = sum(times.values())

    # 分层统计
    slow_tests = [(name, t) for name, t in sorted_times if t > 1.0]  # >1s
    medium_tests = [(name, t) for name, t in sorted_times if 0.1 < t <= 1.0]
    fast_tests = [(name, t) for name, t in sorted_times if t <= 0.1]

    # Top 10% 累计时间占比
    top_10_pct_count = max(1, len(times) // 10)
    top_10_pct_time = sum(t for _, t in sorted_times[:top_10_pct_count])

    return {
        "total_tests": len(times),
        "total_time": round(total, 2),
        "avg_time": round(total / len(times), 3),
        "slow_tests": {"count": len(slow_tests), "time": round(sum(t for _, t in slow_tests), 2)},
        "medium_tests": {"count": len(medium_tests), "time": round(sum(t for _, t in medium_tests), 2)},
        "fast_tests": {"count": len(fast_tests), "time": round(sum(t for _, t in fast_tests), 2)},
        "top_10_pct": {
            "count": top_10_pct_count,
            "time": round(top_10_pct_time, 2),
            "percentage": round(100 * top_10_pct_time / total, 1)
        },
        "top_20_slowest": sorted_times[:20]
    }


def main():
    repo_root = Path(__file__).resolve().parents[2]
    print("收集测试执行时间...")
    times = collect_test_times(repo_root)

    if not times:
        print("未能收集到测试时间数据", file=sys.stderr)
        return 1

    analysis = analyze_distribution(times)

    print(f"\n=== 测试性能分析 ===")
    print(f"总测试数: {analysis['total_tests']}")
    print(f"总耗时: {analysis['total_time']}s")
    print(f"平均耗时: {analysis['avg_time']}s\n")

    print(f"慢速测试 (>1s): {analysis['slow_tests']['count']} 个, 耗时 {analysis['slow_tests']['time']}s")
    print(f"中速测试 (0.1-1s): {analysis['medium_tests']['count']} 个, 耗时 {analysis['medium_tests']['time']}s")
    print(f"快速测试 (<0.1s): {analysis['fast_tests']['count']} 个, 耗时 {analysis['fast_tests']['time']}s\n")

    print(f"Top 10% 测试占总时间: {analysis['top_10_pct']['percentage']}% "
          f"({analysis['top_10_pct']['count']} 个测试, {analysis['top_10_pct']['time']}s)\n")

    print("Top 20 最慢测试:")
    for i, (name, duration) in enumerate(analysis['top_20_slowest'], 1):
        print(f"{i:2d}. {duration:6.2f}s  {name}")

    # 保存原始数据
    output = repo_root / "backend" / ".test-benchmark.json"
    with output.open("w", encoding="utf-8") as f:
        json.dump({"times": times, "analysis": analysis}, f, indent=2)
    print(f"\n详细数据已保存到: {output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
