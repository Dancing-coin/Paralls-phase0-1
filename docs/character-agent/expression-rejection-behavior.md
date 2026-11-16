# 表达拒绝后的行为（E6）

依据：2026-11-16 expression-exit-guard 交接 D3、exit-guard-closeout 交接 D-B；动作底座 C3 与 B 第八章。源码查证原文见 `D:\cl-laya-evidence\expression-exit-guard-20261116\G5-action-path-inspection.md`。

**[证实] 收口决定 D-B：拒绝行为为静默 + 原因码。动作底座恢复单独立项，本任务和 P3 均不接默认动作。** 下述方案 B 是后续动作线的选择，不是 P3 开工前置。

**[证实] 本轮实现明确的“本回合无发声”，不发送替代动作。** 共用出口检查拒绝时记录 `speech_status=no_speech`、`reason_code`、actor，抛出 `UtteranceRejected`，不记录被拒正文。同步玩家/执行入口复用既有拒绝 `ack`（`accepted=false`、`error_code`、含 `no_speech` 的错误信息）；异步 worker 返回内部 `{no_speech:true, reason}`，owner 释放 activation，返回 `DialogueAdvance('failed', reason='no_speech:…')`，由现有 `dialogue_stream_end` 发送。拒绝不调用 TTS，不返回 `DialogueResponse`，不重新生成台词；已显示的 streaming delta 不因此撤回。

**[证实] 当前动作通路与缺口：** Godot 的 `BackendBridge` → `CharacterActor` → 本地动作仲裁能接收既有语义执行；legacy 命令仅 look_at/go_to/approach/observe/interact/speak，没有 idle 命令。C3 的 idle/walk_forward/run_forward/jump_start/jump_land 是能力目录，不能据此推导出“语音拒绝恢复”API。未找到 `dialogue_stream_ended` 的角色恢复订阅或拒绝原因到默认动作的绑定。空 `DialogueResponse` 会令 Godot 进入说话姿态，因此不使用它表示沉默。原身体状态仍由既有动作层管理；是否看起来自然、是否僵住 **[未核实]**。UE C++ 搜索未找到可直接调用的拒绝恢复发送接口；蓝图、插件和实际连接 **[未核实]**。

```mermaid
flowchart LR
  B[后端出口检查] --> R[既有 ack / stream_end]
  R --> G[Godot 接收层]
  G -. 待动作线接线 .-> A[本地动作仲裁]
  A --> P[身体表现]
  U[UE 实际桥接 未核实]
```

```mermaid
sequenceDiagram
  participant C as 同步调用者或 worker
  participant S as 共用出口检查
  participant O as 路由或 continuation owner
  participant T as 既有传输
  C->>S: 即将发声的正文
  S-->>C: 拒绝原因；无 TTS
  C->>O: UtteranceRejected / 内部 no_speech
  O->>O: 异步释放 activation；不写对白
  O->>T: 拒绝 ack 或 failed stream_end
```

```mermaid
flowchart LR
  I[模型自由文本 / 模板文本] --> Q[强标记检查 / 模板另加弱词]
  Q -->|允许| T[TTS spy 或既有提供方]
  Q -->|拒绝| N[原因码 + no_speech]
  N --> E[日志与既有拒绝结果]
  E -. 策略与接口待定 .-> A[动作层恢复提案]
```

可选方案：

1. **A：本轮推荐并实现。** 明确拒绝、保留原因、正常清理资源，继续由原合法身体行为驱动表现。不会把拒绝伪装成成功，也不承诺已经自动恢复 idle。
2. **B：后续动作线。** 动作仲裁者消费明确拒绝后，显式提出有资格的 idle/return_idle/继续关注动作；原拒绝与恢复分别保留原因、lineage 和结果。先确认既有 proposal 通路与资格、claim、租约、优先级是否足够；不足时另行评审公开接缝。本任务不新增 `/ws` 消息或动作合同。

**后续动作专项需要决定：** 哪一层消费拒绝、默认保持原动作还是恢复到具体语义动作、是否可打断行走/战斗、资产资格与原因 lineage、UE 的真实发送与观测入口。B 规格要求拒绝不得静默成功或静默回退，因此不能悄悄把 speak 换成 idle。真实 TTS/音频、Godot/UE 动作自然性均 **[未核实]**；P3 未启动。
