# M2-2 `read_as` 合同当前 tip 复核

## 基线

- A 分支：`thread-a/ownership-bond-followup-20261121`
- HEAD：`2abfd11e4865246990945a2eabcab37312434fdd`
- Python：`3.12.2`，解释器为 `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite：`3.43.1`
- `app.__file__`：`F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- 原始输出：`F:/paralls-verification/thread-a/m2-2-contract-recheck-20261201-01/` 与 `F:/paralls-verification/thread-a/m2-2-contract-recheck-20261201-02/`

## 验证结果

按 `docs/verification/selection/m2-2-information-recipient-read-contract.json` 与 `m2-2-read-as-next-batch.json` 去重后运行 10 个 pytest 节点。

```text
10 passed, 6 warnings in 1.80s
exit 0
```

已验证 Information report/report_knowledge 的 recipient-private 读取、历史 delivery/knowledge、session binding、authoritative clock、撤销隐藏和 durable checkpoint + tail replay。Morale 与 Presence 选择集验证其当前 reader-unavailable、资格缺失时零写入的边界。

## 仅静态与未覆盖

- 合同中的 Owner、scope、visibility、selector、EventSchema 矩阵及生产者、读取方、回放参与者证据仍属于限定范围静态扫描。
- Morale 正向读取仍等待 Organization 的历史 faction/role qualification 事实流。Presence 正向读取仍等待 Facility/Production 的历史 breach/impact 时间、source revision、passability 和主体资格合同。
- 未运行冻结五组选集、全量 backend、Harness all、生产 Gate、部署、实时 Unreal transport 或完整 siege。
- 首次复核命令引用了不存在的测试文件，结果为 `no tests ran`。该输出保留在 `m2-2-contract-recheck-20261201-01`，不计入通过证据。修正为当前仓库实际测试节点后得到上述结果。

本证据不宣称 M2-2/U7 完成、Morale 或 Presence 已开放正向读取、全量回归通过或可以合并。
