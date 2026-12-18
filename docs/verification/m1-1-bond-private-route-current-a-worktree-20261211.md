# Bond private-read WebSocket 当前 A 工作区复验

日期：2026-12-11  
A HEAD：`794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`  
验证层级：A 混合未提交工作区。  
Python：`3.12.2`；`PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`；`app.__file__` 指向当前 A worktree。

## 定向测试

从 A `backend/` 执行：

```powershell
python -m pytest -q tests/test_ownership_bond_read_as.py tests/test_websocket_connection_context.py tests/test_morale_production_websocket.py --basetemp F:\paralls-verification\thread-a\bond-private-route-current-a-worktree-20261211-01\pytest-temp
```

结果：`24 passed, 10 warnings in 48.10s`，退出码 `0`。原始日志和 basetemp 位于 `F:/paralls-verification/thread-a/bond-private-route-current-a-worktree-20261211-01/pytest.log` 与同目录 `pytest-temp/`。

测试覆盖 `GameplayReadAs` 的 Bond private 读取、历史时点、WebSocket actor/session binding，以及生产 loopback TCP 路径上的历史 durable reopen。警告为 Starlette/httpx、FastAPI `on_event`、websockets legacy API 和 Uvicorn WebSocket 实现弃用警告。

## 登记选择集

使用 `docs/verification/selection/m1-1-bond-private-read-route.json` 与冻结比较器，返回 `selected=5 problems=0 improvements=0`，退出码 `0`。原始输出位于 `F:/paralls-verification/thread-a/bond-private-route-current-a-worktree-20261211-02/`。

## 范围与未覆盖

这是当前 A 混合工作区的定向 route/read-as 验证，不绑定可独立 checkout 的提交。它不覆盖 M1-1 全部 U1–U11、全部历史 archive/checkpoint、P-3 完整 production graph dispatch、全量 backend、Harness all、integration 或 M8。此次没有修改 runtime、Pack、事件语义或 refs。
