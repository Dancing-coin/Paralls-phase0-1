#!/usr/bin/env bash
# 提交前测试：跳过慢速测试
set -e
pytest -m "not slow" "$@"
