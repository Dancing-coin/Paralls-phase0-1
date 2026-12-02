#!/usr/bin/env bash
# 快速测试：只跑单元测试和冒烟测试
set -e
pytest -m "unit or smoke" --maxfail=5 "$@"
