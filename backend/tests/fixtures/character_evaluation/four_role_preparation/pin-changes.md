# Development evaluation source pin changes

These records authorize the subsequent pin update. Hashes use SHA-256 after CRLF is normalized to LF, except the explicitly identified old CRLF pin. The files themselves are not modified.

| Source | Old SHA-256 | New SHA-256 | Old source commit | New source commit | Basis |
|---|---|---|---|---|---|
| `assets/characters/profiles/char_a.yaml` | `8e8f3292519a7879f2f16eca2d64be7b90467010dc7641689a8e6b9821879463` | `9c41753ac79644e8a4a81779b2ff7a9e49f04e28439e5489c052b7fef166ef88` | `19551f49` | `8af22a6a` | Resource template addition |
| `assets/characters/profiles/char_b.yaml` | `98b4386dbcdb90d466c698426f14fc951e22cf244021ec5f1b7c6d7e488065bc` | `0b5e176730f74b5b233914339e3d2576bbc4bb692aed3c13c84f25fb9e3936a2` | `19551f49` | `8af22a6a` | Resource template addition |
| `assets/characters/profiles/char_c.yaml` | `e30497f952b6c2c3fa780271cbf4c8f07030bceb289ed5790d7e9166ae168ce7` | `d5fda2e6740121704d97223e3bbfedb87d197f5796e7e8b846a88bf584b645ca` | `19551f49` | `8af22a6a` | Resource template addition |
| `backend/tests/fixtures/character_evaluation/four_role_preparation/development.yaml` | `af58d14087e81641875bd281e31888321e17d999d715b4b7aff7fd89657b6157` | `65cb9f4fd81050935f7a0d1532fe4be904aa8365934582f9931f4f81baeaa9e8` | `666bbcdd` (CRLF bytes) | `666bbcdd` (LF) | Line endings only |

The diff from `19551f49` to `8af22a6a` adds only `resource_template` to each profile. The preparation projection admits an explicit set of character fact fields which excludes that template; existing personality, needs, temperament and other evaluated facts are unchanged. No later profile changes occur through baseline `4a0205cb`. The two unattributed inputs are documented in `pin-forensics.md`.

## P1 R6-4 cognitive capability admission
Old hashes are the P0 pins from source commit `8af22a6a` (updated in `a6b0d89f`). New hashes are the LF-normalized profile contents authored in the same R6-4 commit as this record. The added cognition layers change Laya inputs; other authored facts are unchanged.
| Profile | P0 SHA-256 | R6-4 SHA-256 |
|---|---|---|
| `char_a` | `9c41753ac79644e8a4a81779b2ff7a9e49f04e28439e5489c052b7fef166ef88` | `650af6f0ad1f020e06b4d21c2c79bfaaf87fdb8dcd9b20290986a1f699a8fba3` |
| `char_b` | `0b5e176730f74b5b233914339e3d2576bbc4bb692aed3c13c84f25fb9e3936a2` | `7a34b75f3cae7876bb0e1810e8dc3ed5e2d2d6b20b42277165574a7942b3186a` |
| `char_c` | `d5fda2e6740121704d97223e3bbfedb87d197f5796e7e8b846a88bf584b645ca` | `018347746a56a34d07fb15ee7f08e7de3f11c22cba2eb2776cd68c50698ede24` |

## Phase 1 development diagnostic sources

`four-role-development-v3-phase1-sources` pins the current sources for development-only preparation. The reviewed changes are:

| Source | Previous LF SHA-256 and source commit | New LF SHA-256 and source commit | Basis |
|---|---|---|---|
| `docs/10月分析/角色/13-角色能力图谱、认知包络与动态算力设计.md` | `ae6b97944750d77728636515adeb938720d4777326f5431750b8fe4b47fc6447` (`666bbcdd`) | `132528efbc097a4b3ea474eb4cc4e216b17cd74bd51733438cc499d1931a5a9d` (`c7e94dc9`) | Appended typed cognition implementation status. The referenced role sections and authored expectations are unchanged. |
| `backend/app/character_agent/gateway/laya_provider.py` | `c2bbab2229395085a757b12785345d114e2db11f7af5645deb1c7d3d79bbb8d9` (`b4a57414`) | `b8ccee88e4c9edbe462cd8415f905f2bd66d64e9fb7bffe5c34ce5dc0aec1706` (`25bc89b0`) | Frozen decision-context validation, state projection and measurement changed. Preparation constructs its wire through the current adapter and records its source hash for replay validation. |

The corpus, provisional grading, remote checkpoint identity and all seven other development pins retain their prior versions. This revision covers offline preparation and adapter contracts. Historical calibration and formal evaluation keep their original provenance and gate status.

### Choice response usage validation

The development runner pins `backend/app/character_agent/gateway/laya_provider.py` at `280390474b486dc27ed258449ed46b95600a8bce1636e8e437d22ef6b5b843aa` (formerly `b8ccee88e4c9edbe462cd8415f905f2bd66d64e9fb7bffe5c34ce5dc0aec1706`). It now requires the token and truncation fields from the pinned provider response and rejects truncated requests before returning a choice. Development wire generation and labels are unchanged. Locked evaluation policy, manifests, and reference evidence retain their original pins.

### Typed adapter source

The development fixture now pins `backend/app/character_agent/gateway/laya_provider.py` at `d7356e794a78b011aa550dfb061b4de0b3300880e3781da1d5b0bcfac3ad84cb` from `4334715f`. Commits `f1ce61eb` and `4334715f` added independent typed requests and reused the encoder budget check. The change leaves the choice wire shape consistent in the preparation and runtime serializer tests. Formal manifests and evidence retain their original provenance.

### S4 prior value on the score wire

The development-only adapter pin advances from `d7356e794a78b011aa550dfb061b4de0b3300880e3781da1d5b0bcfac3ad84cb` to `770084ab80f51193268fe4cdc7dbf749ae74d92dfebb505a5ad418240716f99f`. The typed score transport now places the owner-provided prior value in the state text before the existing budget check. Choice and noul retain their prior wire shape. Formal manifests and source pins retain their original provenance.

### S4 score distribution validation

The development-only adapter pin advances from `770084ab80f51193268fe4cdc7dbf749ae74d92dfebb505a5ad418240716f99f` to `1489867022888220a9606d1cfb844e56efaf8514d9a2b03f3d87e78bb9bd4cfb` for `cc0b5333`. It checks S4 response mass and expectation against the pinned decoder precision. The choice wire retains its prior shape. Formal manifests retain their original source provenance.
