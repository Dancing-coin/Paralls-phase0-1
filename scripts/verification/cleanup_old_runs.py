#!/usr/bin/env python3
"""清理历史运行数据，只保留最近 N 次"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def cleanup_old_runs(runs_dir: Path, keep_recent: int = 20, dry_run: bool = False) -> tuple[int, int]:
    """
    清理旧的运行目录

    Returns:
        (已删除数量, 释放空间 MB)
    """
    if not runs_dir.exists():
        print(f"目录不存在: {runs_dir}")
        return 0, 0

    all_runs = sorted(
        [p for p in runs_dir.iterdir() if p.is_dir()],
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    if len(all_runs) <= keep_recent:
        print(f"当前只有 {len(all_runs)} 个运行目录，无需清理")
        return 0, 0

    to_delete = all_runs[keep_recent:]
    deleted_count = 0
    freed_bytes = 0

    for old_run in to_delete:
        # 计算目录大小
        size = sum(f.stat().st_size for f in old_run.rglob('*') if f.is_file())
        freed_bytes += size

        if dry_run:
            print(f"[DRY-RUN] 将删除: {old_run.name} ({size / 1024 / 1024:.1f} MB)")
        else:
            try:
                shutil.rmtree(old_run)
                deleted_count += 1
                print(f"已删除: {old_run.name} ({size / 1024 / 1024:.1f} MB)")
            except OSError as e:
                print(f"删除失败 {old_run.name}: {e}")

    freed_mb = freed_bytes / 1024 / 1024
    return deleted_count, int(freed_mb)


def main():
    parser = argparse.ArgumentParser(description="清理历史 harness 运行数据")
    parser.add_argument("--keep", type=int, default=20, help="保留最近 N 次运行（默认 20）")
    parser.add_argument("--dry-run", action="store_true", help="仅显示将删除的内容，不实际删除")
    args = parser.parse_args()

    # 假设脚本在 scripts/verification/ 下
    repo_root = Path(__file__).resolve().parents[2]
    runs_dir = repo_root / ".harness" / "verification" / "runs"

    print(f"扫描目录: {runs_dir}")
    print(f"保留最近 {args.keep} 次运行")

    if args.dry_run:
        print("\n=== DRY-RUN 模式 ===")

    deleted, freed_mb = cleanup_old_runs(runs_dir, args.keep, args.dry_run)

    if deleted > 0:
        print(f"\n✓ 已删除 {deleted} 个旧运行目录，释放约 {freed_mb} MB 空间")
    elif not args.dry_run:
        print("\n无需清理")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
