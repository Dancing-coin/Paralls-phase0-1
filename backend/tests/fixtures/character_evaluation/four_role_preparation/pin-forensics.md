# Development evaluation pin forensics

The task author reports searching all branches, reflogs, stash-associated commits and 144 dangling blobs, testing original, LF and CRLF forms, with no match for either old hash. This search was not repeated for P0. The pins were introduced in `666bbcdd`; an uncommitted working-tree version is possible, but its provenance cannot be established. The task specification records the search and is at `D:/Users/User/Documents/Unreal Projects/Paralls-docs/docs/superpowers/plans/2026-11-11-character-agent-completion-p0-eval-fixture.md`; baseline results are under `D:/cl-laya-evidence/baseline-4a0205cb-newenv/`.

| Source | Old SHA-256 | New LF-normalized SHA-256 | Old origin | New baseline source commit |
|---|---|---|---|---|
| `docs/10月分析/角色/13-角色能力图谱、认知包络与动态算力设计.md` | `85da495a16e46ef1f1e5b750f555b1b7233f92eb18abbf5123902ba23fa44c54` | `ae6b97944750d77728636515adeb938720d4777326f5431750b8fe4b47fc6447` | Unknown; pin recorded in `666bbcdd` | `666bbcdd` |
| `backend/app/character_agent/gateway/laya_provider.py` | `34e11611c20f4794d16044ca7ec9ae9e5b5f950338e876c2dd126be33897bde7` | `c2bbab2229395085a757b12785345d114e2db11f7af5645deb1c7d3d79bbb8d9` | Unknown; pin recorded in `666bbcdd` | `b4a57414` |

The current files are accepted as a new baseline by the task owner's decision. **10 月那一轮评测的输入版本不可验证，引用其数字须带此说明。不得声称“当前文件就是当时的输入”。**
