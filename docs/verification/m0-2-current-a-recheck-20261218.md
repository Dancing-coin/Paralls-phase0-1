# M0-2 当前 A worktree 共享机制采用复核

- 日期：2026-12-18（Asia/Shanghai）。A 分支 `thread-a/ownership-bond-followup-20261121`，HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`。扫描包含当前未提交的源文件。
- 范围复核当前 `backend/app/**/_runtime.py` 的 `owner_runtime_base` import/call、顶层或类内命名 `_digest` 定义、字面量 `visibility_policy` AST 项，以及后端中共享机制符号和 `pinned_revisions` 验证引用。静态扫描，不执行行为测试。

## 共享 Owner helper

`replay_duplicate` 当前由 29 个 runtime 模块导入并调用。`rejected_result` 由 8 个 runtime 模块导入并调用。与历史报告对比，新增 adoption 证据涉及 `civilization_capability_runtime`、`construction_production_runtime`、`ecology_runtime`、`economy_platform_runtime`、`facility_gate_layered_runtime`、`holdings_runtime`、`information_runtime`、`life_state_runtime`、`machine_runtime`、`morale_refold_runtime`、`organization_qualification_runtime`、`package_migration_runtime`、`place_passability_runtime`、`production_process_runtime`、`scripted_mystery_case_runtime`、`siege_physical_input_runtime` 等当前 runtime。该结论只指函数引用，不建立实现等价或错误语义一致性。

当前新增的 batch/read helper adoption 如下。

| Helper | Importing runtime modules | Observed use |
|---|---|---|
| `OwnerCommitBuilder` | Credential、Holdings、Ownership、Pool（4） | 5 个调用点，Ownership 有 2 个 |
| `StoreReadSnapshot` | Credential、Information、Land Right、Ownership（4） | 构造后用于 runtime 读取路径 |
| `ProjectionCheckpointer` | 未发现定义或引用 | 当前后端扫描无匹配 |

实现位于 `backend/app/gameplay/owner_runtime_base.py`。Builder 只组装字段映射，领域验证与提交仍由调用方负责。Snapshot 在缓存事件尾序号仍与 store 全局尾序号相同时复用快照。

## Digest、visibility 与 revision-pin 形状

- 在 60 个当前 `*_runtime.py` 文件中找到 18 个名为 `_digest` 的函数。5 个函数体写入 `sha256:` 前缀，1 个显式处理 `Decimal`，其他实现仍各自定义 JSON 序列化与对象回退方式。完整文件位置见本报告所列源码扫描基线。函数名之外的 `_canonical_digest`、行内散列和 class method 不在该枚举范围。
- runtime AST 找到 102 个字面量字典项 `visibility_policy`，分布于 21 个 runtime 文件，值为 `authority_only=43`、`project=57`、`organization:summary=2`。这些值统计不等于完整事件数或策略覆盖率。
- `pinned_revisions` 在 `models.py` 的两个输入模型上仅有非负整数形状校验。`event_store.py` 未找到它与当前 stream head 的通用相等校验。部分领域和 replay participant 有各自约束，例如 Resource/Body、Soul facts/effects，以及 `replay_participants.py` 对 read-stream 与 pinned vectors 的比较。不能由此推断统一存储层语义。

## 结论

相较历史记录，Owner helper 和 read/batch helper 的 adoption 已演进，visibility 字面量与 digest 集也变化。M0-2 仍待门禁，因为静态形状盘点不证明共享行为契约、调用者等价性、全量 mechanism coverage 或 `pinned_revisions` 的正式语义。没有提出 helper consolidation 或运行时行为变更。
