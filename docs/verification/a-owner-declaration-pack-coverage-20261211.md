# Owner declaration and Pack FactType coverage baseline

Date: 2026-12-11
Scope: Architecture v2 target-two success standard 1, with FactType presence as a cross-reference. Static audit of the read-only formal Owner catalog and current A mixed worktree.

## Sources and method

- Formal Owner names and classifications: read-only `docs/architecture-v2/04-Owner/01-Owner定义.md`, native and stewarded tables.
- A code identity/declaration registries: `backend/app/gameplay/fact_type_registry.py`, `REGISTERED_OWNER_IDS`, `REGISTERED_OWNER_DECLARATIONS`, and `REGISTERED_OWNER_NATIVE_SUBDOMAINS`.
- Current Pack declarations: `rg -n 'owner_ref:' packs -g '*.yaml'`, grouping `fact_types/*.yaml` separately from Resolver model references.
- This audit counts canonical formal Owners, not legacy aliases, models, or package-version repetitions as additional Owners.

## Coverage counts

| Layer | Count | Evidence |
|---|---:|---|
| Canonical Owners in formal native + stewarded tables | 22 | 10 native + 12 stewarded rows |
| Code-registered canonical v2 Owner IDs | 22 | Exact name correspondence to the formal table |
| Additional code identity | 1 legacy alias | `Credential`, explicitly commented as not a v2 domain Owner |
| Top-level `OwnerDeclaration` entries in A registry | 3 | `Ownership`, `Morale`, `LifeState` |
| Registered native subdomain entries | 2 | `Ownership/credential_reference`, `Production/facility_impact` |
| Distinct canonical Owner refs in current Pack FactType YAML | 6 | `Ownership`, `Morale`, `LifeState`, `Production`, `Presence`, `Information` |

The two native subdomains do not count as top-level Owner declarations. Production's subdomain activation for M6-5 package 1.0.3 is bounded worktree evidence (H-A-724), not a Production declaration. Credential FactTypes remain under Ownership; the legacy Credential identity is not counted as a formal Owner.

## Formal Owner coverage table

| Canonical Owner | Formal class | Top-level declaration | Registered native subdomain | Current Pack FactType ref | Static status |
|---|---|---|---|---|---|
| Command | native | missing | none | absent | closure not established |
| Organization | native | missing | none | absent | qualification writer exists; canonical stream cutover and declaration absent |
| Government | native | missing | none | absent | closure not established |
| Information | native | missing | none | present | H-A-718 found resolver/model and declaration closure gaps |
| Economy | native | missing | none | absent | closure not established |
| Social | native | missing | none | absent | closure not established |
| Politics | native | missing | none | absent | closure not established |
| Territory | native | missing | none | absent | closure not established |
| Objective | native | missing | none | absent | closure not established |
| Campaign | native | missing | none | absent | closure not established |
| Body | stewarded | missing | none | absent | closure not established |
| Equipment | stewarded | missing | none | absent | closure not established |
| Status | stewarded | missing | none | absent | closure not established |
| LifeState | stewarded | present | none | present | H-A-726 bounded worktree classification; scope/read/migration gaps remain |
| Morale | stewarded in formal Owner table; project lead approved the D8 Morale Resolver subdomain as native, with Formation remaining stewarded | present as native | none | present | approved native subdomain decision is recorded in H-A-281 and `m1-3-morale-owner-declaration-20261129.md`; the formal table's parent classification remains distinct from this subdomain decision |
| Survival | stewarded | missing | none | absent | closure not established |
| Inventory | stewarded | missing | none | absent | Holdings primitive work does not establish Owner declaration or production FactType pack |
| Ownership | stewarded | present | `credential_reference` | present | bounded declaration/subdomain evidence; Bond closure remains open |
| Production | stewarded | missing | `facility_impact` | present | subdomain package activation verified for M6-5 1.0.3; top-level declaration/invariant closure absent |
| Population | stewarded | missing | none | absent | closure not established |
| Transport | stewarded | missing | none | absent | closure not established |
| Presence | stewarded | missing | none | present | authoritative invariant absent from inspected formal catalog; subdomain/declaration closure absent |

## Interpretation and limits

- The code identity allowlist covers the formal names, but registration is not an Owner declaration and does not prove implemented v2 ownership.
- Three of 22 canonical Owners have top-level declarations in the current mixed A worktree. The other 19 have no top-level declaration entry. This includes Parents with a registered subdomain.
- Six Owner refs appear in Pack FactType YAML; FactType presence does not prove complete writes, denies, invariants, commands, resolvers, reads, scope, host, or event/replay closure.
- The formal Owner table classifies Morale/Formation as stewarded. The project lead separately approved the D8 Morale Resolver subdomain as native while Formation remains stewarded. This is an explicit subdomain exception, not a new top-level Owner identity; see H-A-281 and `m1-3-morale-owner-declaration-20261129.md`.
- Owner closure for Production and Presence needs formal invariant contracts. Information native Owner needs its resolver/model and invariant/command closure. Organization needs canonical FactType stream migration and a complete declaration. Existing evidence is linked from board H-A-718/H-A-719/H-A-724/H-A-726 and their detailed audits.
- Static audit only. No code or Pack changed and no tests were run. Counts describe the A mixed worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`, not a clean commit or integration.
