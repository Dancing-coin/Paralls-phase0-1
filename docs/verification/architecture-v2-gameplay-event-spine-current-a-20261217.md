# Gameplay event replay and event-spine current A-worktree verification

Date: 2026-12-17

- Worktree: `G:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Base HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`
- Shared dirty-tree fingerprint: `2ff27f530169fde3f5bc61f5a88dff1b5bd5f0123d6b13a6b3180cac1cae7203`
- Environment: Python 3.13.5 and SQLite 3.45.3

## Gameplay event replay

Harness command: `python scripts/verification/harness.py --profile gameplay-event-replay --export-evidence G:\paralls-verification\thread-a\architecture-v2-gameplay-event-replay-current-20261217-01`.

The profile passed with exit `0`, cleanup passed, and focused pytest returned `69 passed`. Run ID `d04ef77be2b14cc1b63b4707db5ae135`. Harness report SHA-256 `99EF546D8052A8DA6E793301E6F78191AE46BC172A246A28FD996EB6D35A02C3`; run-manifest SHA-256 `8A80E182E01F8A854C6427BE7B4D787B18B20366195DA4FBB442C7C2661E61AA`; profile report SHA-256 `D3DB59B8FA417CE798C474833F9EDD6BBFADBD55E674F209053390D6D7C10EFC`.

## Gameplay Foundation event spine

Harness command: `python scripts/verification/harness.py --profile gameplay-foundation-event-spine --export-evidence G:\paralls-verification\thread-a\architecture-v2-gameplay-foundation-event-spine-current-20261217-01`.

The profile passed with exit `0`, cleanup passed, focused pytest returned `30 passed`, and the dispatcher-only publish-scope check was proved. Run ID `cc7d71749cd64b39948cff8a9ef122c3`. Harness report SHA-256 `DCD0D28275C2623FB1DDEE2F63A1259B372D5B3A4459DCDF2758F24E70992B48`; run-manifest SHA-256 `727DF83D91CD98E5758DB0CDF5C62D7E4C79764BF0CDCA156E6F283422E315E0`; profile report SHA-256 `9BC21C9CE704B614855692737BBF33DB05E61525B4FB7A79F59270C279198BDB`.

Evidence is retained under the two G-backed directories named above. These are bounded Harness profile results on the current dirty A worktree. They do not establish full backend, Harness `all`, production Siming, clean-checkout, integration, or Architecture v2 completion.
