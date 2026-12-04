# M2-2 `read_as` boundary audit

## Current A-owned implementation

`GameplayReadAs.read_as(principal, scope, as_of_tick, fact_types)` is implemented in `backend/app/gameplay/read_as.py`. Its only supported FactTypes are the two Information report/knowledge types in `_INFORMATION_READS`. It verifies the registry declaration, Information ownership, recipient-private visibility, `recipient_of(subject)` learnability, and the event-to-FactType mapping before calling the recipient-filtered Information readers.

The Information reader test is in `backend/tests/test_siege_information_runtime.py`. A's 2026-12-05 daily record reports `22 passed, 2 warnings`; this is a focused Information result, not general `read_as` acceptance.

## Static call-site findings

Commands and exact source locations:

```text
rg -n "class GameplayReadAs|def read_as|_INFORMATION_READS|declaration.owner_ref|learnable_by" backend/app/gameplay/read_as.py
rg -n "GameplayReadAs\(|read_as\(" backend/app backend/tests/test_siege_information_runtime.py
rg -n "def qualification_at|QUALIFICATION_EVENT" backend/app/gameplay/organization_qualification_runtime.py backend/app/gameplay/organization_qualification_event_schema.py
rg -n "fact:.*qualification|membership_qualification" packs backend/app/gameplay/fact_type_registry.py backend/app/models/fact_type.py
```

Observed results:

- `GameplayReadAs` production definition and its two direct calls to `InformationAuthority` are at `read_as.py:46-104`.
- All direct construction/calls of `GameplayReadAs` found by the second command are in `backend/tests/test_siege_information_runtime.py:674-804`. No production caller was found under `backend/app`.
- Organization's `qualification_at` exists at `organization_qualification_runtime.py:111`; its persisted event is `gameplay.organization.membership_qualification_recorded@1`, declared at `organization_qualification_event_schema.py:6-9` and registered through the event schema factory.
- No Organization qualification FactType or pack declaration matched the final search. The qualification API is an authoritative historical input contract for domain writers, not currently a player-facing `GameplayReadAs` FactType.

## Decision and remaining work

Do not route Organization qualification through the current Information-only `GameplayReadAs`, and do not infer a visibility or audience policy from the event's `project` visibility. Morale's owner writer can consume `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` as a trusted domain input once the required commits are on the shared baseline.

M2-2 remains **in progress**. The Information reader foundation exists and is focused-tested. General production `read_as` remains unverified because there is no migrated domain consumer wired to it, and the Organization qualification input has no corresponding FactType declaration. Adding a reader contract requires that domain's authoritative FactType and audience policy from its owner. No session-bound production route or authoritative-clock assembly for `GameplayReadAs` was found.

This audit is static except for the previously recorded Information focused test. It does not establish U7 or complete M2-2.
