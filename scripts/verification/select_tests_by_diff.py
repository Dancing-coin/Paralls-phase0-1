#!/usr/bin/env python3
"""基于代码变更智能选择测试 profile"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from registry import load_profile_registry, select_profiles


# 文件路径模式 -> 相关 profile 的映射
TEST_SELECTION_MAP = {
    # Character Agent 相关
    "backend/app/character_agent/": [
        "character-agent-execution",
        "character-behavior-evaluation",
        "character-continuity-recovery",
        "character-memory-consistency",
        "character-model-live",
        "character-policy-calibration",
    ],

    # Gameplay 系统
    "backend/app/gameplay/": [
        "gameplay-foundation-contract",
        "gameplay-effective-stats",
        "gameplay-inventory",
        "gameplay-resource-body",
        "gameplay-status-tags",
        "gameplay-ability-affordance",
    ],

    # Siming 系统
    "backend/app/siming/": [
        "siming-led-population-seed-continuity",
        "siming-governed-three-actor-cohort-continuity-v1",
        "siming-generalized-population-decision",
    ],

    # Embodied 交互
    "backend/app/embodied/": [
        "embodied-action-controller",
        "embodied-interaction-foundation-all",
        "embodied-interaction-session",
        "embodied-bridge-attestation",
    ],

    # Economy 系统
    "backend/app/economy/": [
        "econ1-construction-production",
        "econ1-economy-period-settlement",
        "general-economy-platform",
    ],

    # 核心模型变更影响广
    "backend/app/models/": ["ALL"],  # 特殊标记，表示需要全量测试

    # 验证脚本自身
    "scripts/verification/": ["harness-lifecycle", "harness-smoke"],

    # 文档
    "docs/": ["docs"],
}


def get_changed_files(base_ref: str = "HEAD") -> set[str]:
    """获取相对于基准的变更文件列表"""
    try:
        # 已暂存和未暂存的变更
        result = subprocess.run(
            ["git", "diff", "--name-only", "-z", base_ref],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True
        )
        staged = set(filter(None, result.stdout.split("\0")))

        # 未追踪的文件
        result = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard", "-z"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True
        )
        untracked = set(filter(None, result.stdout.split("\0")))

        return staged | untracked

    except subprocess.CalledProcessError as e:
        print(f"Git 命令失败: {e}", file=sys.stderr)
        return set()


def select_profiles_by_changes(changed_files: set[str]) -> set[str]:
    """根据变更文件选择需要运行的 profiles"""
    if not changed_files:
        return {"harness-smoke"}  # 无变更时只跑 smoke

    selected = set()

    for file_path in changed_files:
        for pattern, profiles in TEST_SELECTION_MAP.items():
            if file_path.replace("\\", "/").startswith(pattern):
                if "ALL" in profiles:
                    # 核心模型变更，返回全量
                    return set()  # 空集表示全量
                selected.update(profiles)

    # 如果没有匹配到任何规则，保守策略：跑 contract suite
    if not selected:
        return {"docs", "boundaries", "backend-contract"}

    # 总是包含 smoke 作为基准
    selected.add("harness-smoke")
    return selected


def main():
    parser = argparse.ArgumentParser(description="智能选择测试 profiles")
    parser.add_argument(
        "--base",
        default="HEAD",
        help="diff 的基准（默认 HEAD，可用 origin/main）"
    )
    parser.add_argument(
        "--format",
        choices=["list", "suite", "command"],
        default="list",
        help="输出格式：list=逐行列出, suite=JSON 数组, command=可执行命令"
    )
    parser.add_argument("--suite", help="使用指定套件的配置")
    args = parser.parse_args()
    if args.suite is not None:
        root = Path(__file__).resolve().parents[2]
        try:
            profiles = select_profiles(load_profile_registry(root), suite=args.suite)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if args.format == "command":
            print(f"python scripts/verification/harness.py --suite {args.suite}")
        elif args.format == "suite":
            import json
            print(json.dumps(profiles))
        else:
            print(*profiles, sep="\n")
        return 0

    changed = get_changed_files(args.base)

    if not changed:
        print("未检测到代码变更，默认运行 smoke suite", file=sys.stderr)
        selected = {"harness-smoke"}
    else:
        selected = select_profiles_by_changes(changed)

        if not selected:  # 核心变更，需要全量
            print("检测到核心模型变更，建议运行全量测试 (--suite release)", file=sys.stderr)
            sys.exit(2)  # 特殊退出码表示需要全量

    # 输出
    profiles_list = sorted(selected)

    if args.format == "list":
        for profile in profiles_list:
            print(profile)

    elif args.format == "suite":
        import json
        print(json.dumps(profiles_list))

    elif args.format == "command":
        profiles_arg = " ".join(f"--profile {p}" for p in profiles_list)
        print(f"python scripts/verification/harness.py {profiles_arg}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
