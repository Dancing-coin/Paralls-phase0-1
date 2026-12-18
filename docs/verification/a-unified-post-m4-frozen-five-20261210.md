# M4 接入后 A 当前工作区冻结五组选集复验

- 测试对象为 A local HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` 与当前混合未提交工作区。Python `3.12.2`、SQLite `3.43.1`；`PYTHONPATH` 与 `app.__file__` 指向 A worktree。`TEMP`、`TMP`、`TMPDIR` 使用 F 盘短路径 `F:\pt\a12210bfrozen`。
- 比较器为 `F:\codex-temp\paralls-g0-py312\Scripts\python.exe -B docs/verification/absorb-main-3bf3418e/compare_selection.py --repo F:\codex-temp\paralls-v2-thread-a-bond-20261121 --selection <manifest> --output F:\paralls-verification\thread-a\a-unified-post-m4-frozen-five-20261210-01\<name>`。五组串行执行。
- Ownership `24/0/0`、Modifier `12/0/0`、Equipment `87/0/0`、Inventory `56/0/0`、shared-replay `990/0/0`，共 1,169 节点。五组均 `problems=0 improvements=0`，退出码 `0`。
- 原始 environment、逐组命令日志、批次结果与汇总 `summary.txt` 位于 `F:/paralls-verification/thread-a/a-unified-post-m4-frozen-five-20261210-01/`。
- 结果绑定当前混合未提交 A 工作区，不代表精确提交、干净检出或 integration。全量 backend 另见 [全量复验记录](a-unified-post-m4-full-20261210.md)，该全量存在两项父提交可复现失败。Harness all、integration、部署、实时 Unreal、完整 siege 未由本次冻结选择集验证。
