# M1-6 Machine checkpoint/tail 当前 A 工作区验证

日期：2026-12-11  
验证范围：A 分支未提交的混合工作区  
A HEAD：`794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
Python：`3.12.2`，SQLite：`3.43.1`  
`PYTHONPATH` 指向 `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`，导入的 `app` 位于该 A worktree。

## 实现范围

`backend/app/gameplay/machine_runtime.py` 中的 `MachineStateProjector` 使用显式调用方输入的 Machine definitions、权威初始状态及 FactType-to-stream 映射，将 Machine 事件状态折叠到 `ProjectionCheckpoint`。checkpoint 保存 projector identity/version、输入定义摘要、各 Machine 状态、source revision vector、global sequence 和已应用事件 ID。tail replay 从 checkpoint 后续事件继续验证，要求 stream revisions 连续且 Machine 状态链合法。无效或不兼容 checkpoint 返回失败，不能部分应用 tail，也不会静默 full-replay fallback。Facility transitioned@1 仍由 Facility 域 reader 负责，generic projector 不解释该历史事件。

此实现沿用现有 `ProjectionCheckpoint` 数据结构，没有修改 `models.py`、`replay.py` 或 EventStore。领域映射仍由调用者提供，尚未证明所有 Owner 的 Machine producer 均接入该 projector。

## 验证结果

| 验证 | 结果 | 原始证据 |
|---|---|---|
| Machine、checkpoint/tail、规则包、EventSchema、Facility、共享 durable registry focused suite | `236 passed, 6 warnings`，exit `0` | `F:/paralls-verification/thread-a/a-machine-checkpoint-focused-20261211-04/pytest.log` 与 `pytest.exit-code` |
| M1-6 Machine selection | `selected=43 problems=0 improvements=0`，exit `0` | `F:/paralls-verification/thread-a/a-machine-checkpoint-selection-20261211-01/compare.log`、`m1-6-machine/batch-0000.log` 与 `batch-0001.log` |
| 冻结 shared-replay selection | `selected=990 problems=0 improvements=0`，exit `0` | `F:/paralls-verification/thread-a/a-machine-shared-replay-20261211-01/compare.log`、`compare.exit-code`、`shared-replay/batch-0000` 至 `batch-0024` |
| 工作区空白与冲突标记检查 | `git diff --check` exit `0` | 命令在 A worktree 根目录运行 |

所有结果针对同一混合 A 工作区；不是独立提交验证、clean checkout 验证或 integration 验证。focused warnings 为现有测试依赖弃用提示，未作为测试失败。

## M1-6 / 目标二状态

- **当前工作区验证**：通用 Machine state checkpoint、checkpoint + tail、重开后 checkpoint 读取和错误 checkpoint/revision-gap fail-closed 用例通过。
- **静态核对**：Facility v1 保持域 reader 解释，Machine projector 不重写历史语义。不同 Owner 的 Machine 初始态权威来源、stream 映射、生产消费者覆盖尚未被统一注册或证明。
- **未验证**：独立提交、干净 checkout、integration、完整后端、Harness all、生产部署及 M8 综合验收。目标二成功标准 3 仍需完整领域接线与 M8 验收，不能仅以本选择集关闭。

本单元不创建提交，不推送，不合并，不移动任何 ref。

原始 `pytest.log` 保存了 pytest 输出和最终数量，但没有保存完整 argv；因此此证据不声称能够从原始日志独立还原 focused 命令行。M1-6 与 shared-replay compare 日志及每批原始输出仍可重放其选择集。
