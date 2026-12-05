# M2-2 Morale `GameplayReadAs` 接线证据

## 范围

本次只接入已登记的 Morale FactType `fact:unit:garrison-east:morale`。读取资格由 Organization `qualification_at(...)` 提供，Pool 历史投影由 `MoraleRefoldAuthority.projection_at(...)` 重建。未新增 Owner、生产命令或主入口协议。

## 基线与环境

- A 分支：`thread-a/ownership-bond-followup-20261121`
- 修改前基线：`df5291c3ec3beeadb965c503e484e60443f97554`
- Python：`3.12.2`，解释器为 `F:\\codex-temp\\paralls-g0-py312\\Scripts\\python.exe`
- `app.__file__`：`F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- integration/main：未修改

## 改动

- `backend/app/gameplay/read_as.py` 支持 Morale FactType、Organization historical qualification、authoritative clock 和 faction selector。
- `backend/app/gameplay/morale_refold_runtime.py` 增加带 event-time、receipt、input revision vector 校验的 `projection_at`。
- `backend/app/gameplay/m6_5_siege_runtime.py` 将已构造的 `morale` authority 注入生产 `GameplayReadAs`。
- `backend/tests/test_morale_read_as.py` 覆盖无资格零事实、时钟拒绝、无 event_time 隐藏、按历史 tick 重建。

## 已验证

命令如下，均设置 `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`。

```text
python -m pytest -q backend/tests/test_morale_read_as.py
4 passed, 2 warnings

python -m pytest -q backend/tests/test_morale_refold_runtime.py backend/tests/test_organization_qualification_runtime.py backend/tests/test_siege_information_runtime.py backend/tests/test_morale_read_as.py
72 passed, 2 warnings
```

## 仅静态检查

- `rg` 确认生产装配只有 `m6_5_siege_runtime.py` 的 `GameplayReadAs` 构造位置，已传入 `morale`。
- 读取方通过 `qualification_at` 校验 `granted/revoked/unknown` 映射为 allowed/denied/unknown，非 allowed 返回空事实且不写入。
- `projection_at` 拒绝缺失或乱序 `event_time`，并校验 Pool receipt、事件类型、authority-only 可见性、模型版本和输入 revision。

## 未覆盖

- B 侧跨角色、跨阵营、持久重开和 checkpoint + tail reader 选择集尚未在本次运行。
- 全量 backend、Harness all、生产 Gate 实跑、实时 Unreal transport 和完整 siege 未运行。
- 当前工作区仍有与本项无关的未跟踪目录及既有文档改动，未纳入本证据或提交。

结论等级：本项定向 Morale reader 接线已验证，M2-2/U7 与 Architecture v2 总体仍未完成。
