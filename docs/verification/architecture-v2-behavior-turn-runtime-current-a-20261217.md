# Behavior Turn Runtime current A-worktree verification

Date: 2026-12-17

- Worktree: `G:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Base HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`
- Harness revision: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5+dirty:588359ac880ac246e4303ebbe3639b9b8a0df56f0c1d5b3e6d7fcffa0bf8ba0b`

Ran `python scripts/verification/harness.py --profile behavior-turn-runtime --export-evidence G:\paralls-verification\thread-a\architecture-v2-behavior-turn-runtime-current-20261217-01` with Python 3.13.5 and SQLite 3.45.3. The profile returned `overall_behavior_turn_runtime_passed=True`, exit code `0`, and `8 passed, 6 warnings`. The Harness run also passed and cleanup completed.

The profile proves the focused recorder tests, complete eight-stage accepted and rejected turn chains, authority-linked committed settlement projection, retained rejected settlement, actor-private read isolation, and idempotent replay. It is scoped to the character behavior-turn vertical. It does not prove restart, Siming, six-domain Authority, online LLM, Godot, or Architecture v2 completion.

Evidence is retained at `G:/paralls-verification/thread-a/architecture-v2-behavior-turn-runtime-current-20261217-01/`. Run ID `342213cf90c6484faced0ad4bd1ecd25`. Harness report SHA-256 `F733F98AA1C602C27AEDF6417D06FC98A548CF1277EE99E368FCC27AB26F5C79`; run-manifest SHA-256 `08C02B8B9C71F0F1764673374A5BB15107C6C5D421DCB4EC683B6186E3BD728B`; profile report SHA-256 `74D0BD9B1312797787C2AC03F86AC64A9E4C2D879052E01A43B42376E9ED299A`; trace SHA-256 `A9BC8D461514908470F639B08F34F582EC7BECB993D8B70483722EEC07CCB857`; pytest log SHA-256 `D69AA352B01E2694866BA52D3D27E1F18087AA11767987E0A4A8707F3428D99C`.
