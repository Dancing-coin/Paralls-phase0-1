# M2-3 守城主体获知时间验收

基线 A `043c45da7f5f261ae0c7b05d676fe2b1984aabaf`。Morale 核对的是参与 H-A-448 联测的 B 本机提交 `e2e79a32b46fef5b5c1932be63a56ba4fec889c9`。联测记录已有历史资格和 11+3 事件恢复证据。本页补充传播输入合同与待执行向量，核对等级为仅静态。

正式依据为迁移计划 M2-3、迁移规格成功标准 4、Architecture v2「三本账与投影」§5 和「传播延迟与失真」§2。主体投影先验证可见性及历史资格，再要求可证明的 `known_time <= as_of_tick`。传播基于事实来源、主体和渠道，缺少必需输入时无可见事实。结果保留事件时间、获知时间、来源 revision 和 `freshness = as_of_tick - known_time`。

| FactType | 当前证据 | 待补的输入或验收 |
|---|---|---|
| `fact:information:siege:report` 和 `fact:information:siege:report_knowledge` | `information_runtime.py:342–403,438–503` 核验接收者、事件、送达关系及获知时间并计算 freshness。送达写方 `p5/social_delivery.py:139–165` 持久化接收者、来源 ID/stream/revision 及 `known_at_world_tick`。历史接收者结果见 `test_siege_information_runtime.py:554–555,688–693`。 | 作为接收方有据可查的参照。知识派生事件可能比送达晚落库，不能将派生提交时间当成收到报告的时间，也不能省去对派生事件存在性的检查。 |
| `fact:unit:garrison-east:morale` | `packs/county_siege_morale_presence_1_0_2/fact_types/morale.yaml` 声明 faction selector 和 `channel: report`。B 联测源 `read_as.py:148–179` 核对查询时点资格并选历史 Pool 决策，同时直接赋 `known_time=event_time`。 | 缺绑定 Morale 来源 revision 与接收主体的可信报告送达，或经登记的传播模型及其 revision 输入。当前联测值仅作为领域历史输入的验收；有资格尚不足以正向公开报告渠道的事实。 |
| `fact:place:gate-03:passability` | 守城包 `fact_types/gate_passability.yaml` 声明 faction 与 `channel: direct`。H-A-453 的 tick 700/701 验证 Facility/Place 源的事件发生和恢复。 | direct 的零延迟需要可证明的直接观察。在场与观察必须来自相应的事实依据，阵营资格与评估完成时间属于各自的输入。已核对的 Presence 交付向量未提供该主体的观察证据。 |

## 最小验收向量

以下 tick 为 B 测试用值。Morale 源复用 H-A-448 的 revision 1（tick 5，值 100）、revision 2（tick 42，值 75）、资格 tick 10 授予、tick 50 撤销。新增夹具在 tick 12 与 45 分别给同一主体送达这两条来源，记录精确的来源 ID 和 revision。向量只用于待实现渠道的验证。

| 查询 | 预期 |
|---|---|
| tick 11，已获资格但首条报告未送达 | 空结果 |
| tick 12，首条报告送达 | 100，`event_time=5`、`known_time=12`、`freshness=0` |
| tick 42 至 44，新值已提交 | 仍只可读已送达的 100，来源 revision 1 |
| tick 45 与 49，新值已经送达 | 75，`event_time=42`、`known_time=45`，freshness 为 0 与 4 |
| tick 50、其他主体或阵营、缺送达、来源 revision 不一致 | 对该主体不可见。外部结果遵守 M2-2 的统一拒绝合同 |
| SQLite 重开、检查点 + 包含第二次送达和撤销的非空尾部 | 与同一切点全量回放的事实、来源 revision、获知时间及拒绝结果相等。读取零写入 |
| Presence tick 701 只有 assessment，或获资格但没有直接观察 | 无可见通行性事实 |
| Presence 有直接观察证据 | 只有证据能证明观察与被披露事实同一时点时，采用 direct 零延迟。迟到观察按经登记的渠道解释后再开放 |

B 负责主体 reader 的可见时点筛选、最新可见 revision 选择和回放验收。A 负责核对真实传播来源及生产接线。现有送达接口不能直接接 Morale。Pool 以 `authority_only` 写事件（`pool_runtime.py:629`），`p5/social_delivery.py:139–145,365–379` 只接收可见源，另有 Gov 公告专用分支。已核对的生产调用方为 Information 报告与 Gov 公告。可复用现有 Information 接收方私有发布，但需要确定 Morale 报告派发触发、授权主体、来源绑定与收件人选择；保持 Pool 原事件受限。若使用规则包传播模型，须有已批准的输入与参数。Presence 的直接观察权威仍待提供，或由项目负责人确认其他渠道和相应事实合同。已执行的向量见下方证据。

## 已验证的发布路径

在 A `4f62ed8d84b9d75c8c6c5a33fb741a23a26c5c8a` 执行独立探针 `F:/pv/ta/morale-delivery01/probe.py`，Python 3.12.2、SQLite 3.43.1，app 从 A worktree 导入。使用严格 Stormnight EventSchema、真实 Morale Pool 初始化、现有签名 Information 发布和 SQLite 重开，使用测试签发方与测试时钟。

- 原始 Pool 事实直接送达返回 `social_delivery_visibility_revoked`，零写入。
- 签名发布将原始 Pool 的 event ID、stream 和 revision 1 绑定进接收者私有报告，送达指向该报告。原事件 tick 5，报告和送达 tick 12。
- SQLite 重开后，tick 11 无结果，tick 12 对目标主体可读，对另一个主体为空，读取零写入。原始输出 `F:/pv/ta/morale-delivery01/probe.log`，退出 0。

A 可复用现有签名发布入口。生产授权与收件人选择尚未接入 Morale，B 还需把该来源绑定用在 Morale 的主体历史读取。此探针只验证首条报告经正常 writer 发布及重开。表中的第二条延迟报告、资格撤销、尾放、Presence 直接观察及生产时钟仍待验证。

## 双送达与检查点恢复

代码提交 `35588b4d6ffdd8b318de467af8c6e6c0018daff1` 将独立 Morale 交付 `4cd88e52` 已包含的名单注册补到 A 主工作分支。变更前，现有守城调度用例改用严格 Stormnight factory 后，第一条名单写入即因 schema 校验失败。变更后 Organization bundle 和 Stormnight 的名单 schema 完全相同，联合注册成功，P-3 图域为 `organization`。原始 RED 与 P-3 输出分别在 `F:/pv/ta/morale-reg-red01/pytest.log` 与 `F:/pv/ta/morale-reg-green01/p3.log`。

使用 Python 3.12.2、SQLite 3.43.1，app 由隔离检出 `F:/pv/w/mr35/backend` 导入。定向运行守城调度、Organization schema、Morale、Information 和资格五个测试文件，得到 `110 passed, 6 warnings`，退出 0。原始输出与命令环境位于 `F:/pv/ta/mr35/`。

同一检出执行 `F:/pv/ta/mr35/probe.py`，退出 0。复用真实 Morale 更新、Organization 资格 writer 与签名 Information 发布。探针用两份已知报告作为验收输入，调用现有 Information reader 和 `qualification_at`，再按可见来源 revision 断言结果。tick 11 为空，tick 12 与 42–44 为 revision 1，tick 45 和 49 为 revision 2，tick 50 撤销后及对立阵营均为空。首份报告在来源头部前进后的精确重试零写入。SQLite 重开后，13 条检查点前缀加 5 条尾部事件与 18 条全量回放的状态、revision vector、事件 ID、末序号及投影 hash 一致，读取零写入。见 `F:/pv/ta/mr35/probe.log`。

B 的 reader 仍需解析交付报告来源并发现最新可见 revision。生产签发、派发、收件人选择与 Presence 直接观察待接线。代码提交的冻结选集、登记选集和后端全量按顺序执行，终端会话 25888，进度见 `F:/pv/ta/mr35/phase.log`。

## Morale 来源进入现有 HTTP 发布链

隔离检出 `35588b4d6ffdd8b318de467af8c6e6c0018daff1`。Python 3.12.2、SQLite 3.43.1。从检出根运行 `python -m pytest -q -p no:cacheprovider --basetemp F:/pv/ta/morale-http01/pt F:/pv/ta/morale-http01/test_morale_publication.py`，得到 `1 passed, 6 warnings`，退出 0。原始环境与输出在 `F:/pv/ta/morale-http01/`。

探针复用 `test_report_publication_http_commits_private_report_and_knowledge` 的现有断言，将 Facility 来源夹具替换为 Morale Pool writer 在 tick 5 提交的 revision 1。测试签发者和服务端测试时钟经原入口 `POST /api/v2/siege/information/report-publication-input` 发布。验证报告携带 Morale 来源 ID，收件人私有报告、送达、L5 派生 knowledge 与图事件按原合同提交，其他角色不收到私有报告。持久重开后同一签名回执返回原报告和送达事件，且只保留一条 knowledge。

签发侧接线可使用既有回执，携带已提交 Morale 的 event ID、stream 和 revision，以及明确的 recipient 与有效窗口。发布入口由服务端时钟确定获知时间，并检查来源仍为 stream head。过时来源的首次发布会被拒，已提交回执的重试继续恢复原结果。生产部署仍需签发方提供合法收件人、发布时机与签发配置。B 的主体读路径仍须依历史资格与实际送达来源选择 revision。这里使用内进程 HTTP 测试客户端、测试签发者及测试时钟。

HTTP 发布路径已加入长期回归，提交 `6786eb220d4e0faad53beac3f0c644a6b23eba62`。原 Facility 节点和新增 Morale 节点共用发布、接收者隔离、派生 knowledge 和重开断言，并核对来源事件 ID、stream、revision。定向 13 passed、6 warnings，发布登记选集 selected=26 problems=0 improvements=0。日志在 `F:/pv/ta/morale-http-reg01/` 和 `F:/pv/ta/morale-http-sel01/`。

## 从来源 revision 定位报告的探针

A `c7538000` 使用同一双报告向量。按 Morale 事实流逆序检查查询时点已发生的 revision，再由接收者与候选 `report_ref` 定位报告流，调用现有 Information reader 核对送达。匹配已提交报告的来源 ID、stream、revision 和时间后，返回第一个可见 revision。探针在读取时从事实流推导报告引用，验证了重开后的全部时点、阵营隔离、撤销和零写入，退出 0。脚本与原始输出在 `F:/pv/ta/morale-lookup01/`。

普通发布回执允许签发方自选 `report_ref`。该探针采用测试命名 `report:garrison-east:morale:<revision>`，生产要复用这一查找方式，须由发布与读取两端共用明确的来源到报告引用合同。现有 `InformationReportView.source_revision` 是报告流版本，原 Morale revision 取自经验证的报告来源绑定。当前探针扫描指定 Morale 流并按键读取报告候选，现有 Information reader 仍按事件类型检查撤销。生产发现入口、长历史的读取成本和任意签发引用的兼容性待验收。

## 来源前进后的首次补发与重试

在 A `a07639fb48ba9a00bc4fcb94df19ad07a84b227d` 复跑双报告探针，在 Morale revision 2 提交后以新回执首次发布 revision 1。tick 44 返回 `information_report_source_stale`，持久快照相同。revision 2 在 tick 45 正常发布。已发布的 revision 1 回执仍可在 tick 55 重试并恢复原发布与送达结果，零写入。SQLite 重开及 13+5 事件尾放通过，原始输出 `F:/pv/ta/morale-late01/probe.log`，退出 0。

现有合同因此支持已发布历史报告的读取和重试。首次补发已被替代的 revision 需要单独的发布合同。本轮保留 head 校验，生产签发可以依据该拒绝码选择重新签发当前事实。


## 2026-12-07 来源报告发现实施计划

A 按持续自主授权选择复用 InformationAuthority 的已验证报告 reader，新增 `read_report_for_source(recipient_ref, source_event_id, as_of_tick)`。来源事件由 EventStore 按 ID 读取，枚举已持久化报告，仅匹配相同来源 ID、stream、revision 和 causation。报告名称允许签发者自选。候选交给现有收件人 reader 校验事务、送达、窗口、撤销和可见性。多个可见报告选择最早 known_time，同 tick 按 report_ref 排序。缺来源或送达返回 None，非法输入沿用 information_report_read_input_invalid。来源时间缺失或晚于送达则不提供传播证据。

这里新增的是 A 所有的来源发现接口。Morale GameplayReadAs 的传播筛选、生产派发策略与 Presence 观察输入各自仍待实施。枚举报告会扫描该事件类型的历史，尚未建立长历史性能验收。既有按 report_ref 的 API、事件和存档合同继续由原测试保护。

实施顺序

- [x] 新增真实 Morale writer 来源的测试，RED 为 8 failed，均因来源发现接口缺失。
- [x] 实现来源匹配与已有 reader 的组合。新增 11 个节点，连同 Information 和 Morale 原测试为 39 passed、2 warnings。原始记录在 F:/paralls-verification/thread-a/m23-source-report-de3d67fe-20261207-01/。精确提交验证仍待执行。
- [ ] 登记选择集，运行聚焦、冻结五组与全部登记选集，按实际结果记录门禁深度。
- [ ] 提交并推 A，补准确 SHA、证据和 B 可用接口。

```mermaid
flowchart LR
  M[现有 Morale Owner 流] --> S[现有 EventStore]
  I[现有 Information 报告和送达] --> S
  S --> D[本轮新增 来源报告发现]
  D --> R[现有收件人 reader]
  R --> B[待接线 Morale read_as]
```

```mermaid
sequenceDiagram
  participant B as 待接线主体 reader
  participant A as 新增来源发现
  participant S as 现有 EventStore
  participant R as 现有报告 reader
  B->>A: recipient, source event ID, as_of
  A->>S: 读取来源与匹配报告
  A->>R: 校验每个候选的历史送达
  R-->>A: 可见报告或 None
  A-->>B: 最早可见获知时间或 None
```

```mermaid
flowchart TD
  E[来源 ID 和可信提交] --> P[来源 stream/revision/causation 精确匹配]
  P --> V[收件人及历史送达校验]
  V --> T[来源时间不晚于获知时间]
  T --> O[InformationReportView 或 None]
  O --> Q[待实施 领域资格与来源 revision 选择]
```
