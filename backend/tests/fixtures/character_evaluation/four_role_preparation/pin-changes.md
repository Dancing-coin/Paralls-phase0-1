# Development evaluation source pin changes

These records authorize the subsequent pin update. Hashes use SHA-256 after CRLF is normalized to LF, except the explicitly identified old CRLF pin. The files themselves are not modified.

| Source | Old SHA-256 | New SHA-256 | Old source commit | New source commit | Basis |
|---|---|---|---|---|---|
| `assets/characters/profiles/char_a.yaml` | `8e8f3292519a7879f2f16eca2d64be7b90467010dc7641689a8e6b9821879463` | `9c41753ac79644e8a4a81779b2ff7a9e49f04e28439e5489c052b7fef166ef88` | `19551f49` | `8af22a6a` | Resource template addition |
| `assets/characters/profiles/char_b.yaml` | `98b4386dbcdb90d466c698426f14fc951e22cf244021ec5f1b7c6d7e488065bc` | `0b5e176730f74b5b233914339e3d2576bbc4bb692aed3c13c84f25fb9e3936a2` | `19551f49` | `8af22a6a` | Resource template addition |
| `assets/characters/profiles/char_c.yaml` | `e30497f952b6c2c3fa780271cbf4c8f07030bceb289ed5790d7e9166ae168ce7` | `d5fda2e6740121704d97223e3bbfedb87d197f5796e7e8b846a88bf584b645ca` | `19551f49` | `8af22a6a` | Resource template addition |
| `backend/tests/fixtures/character_evaluation/four_role_preparation/development.yaml` | `af58d14087e81641875bd281e31888321e17d999d715b4b7aff7fd89657b6157` | `65cb9f4fd81050935f7a0d1532fe4be904aa8365934582f9931f4f81baeaa9e8` | `666bbcdd` (CRLF bytes) | `666bbcdd` (LF) | Line endings only |

The diff from `19551f49` to `8af22a6a` adds only `resource_template` to each profile. The preparation projection admits an explicit set of character fact fields which excludes that template; existing personality, needs, temperament and other evaluated facts are unchanged. No later profile changes occur through baseline `4a0205cb`. The two unattributed inputs are documented in `pin-forensics.md`.
