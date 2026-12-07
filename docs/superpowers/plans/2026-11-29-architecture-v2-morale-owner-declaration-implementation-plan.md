# Architecture v2 Morale Owner Declaration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Compile and validate the formal L3 Owner declaration for the native Morale subdomain.

**Architecture:** Keep immutable Owner declarations in the code-side registry beside registered Owner IDs. `FactTypeRegistry.compile` validates declaration shape, global declared-write overlaps, and package-local FactType, Resolver, and command agreement. Existing packages without declarations remain compatible.

**Tech Stack:** Python 3.12.2, dataclasses, MappingProxyType, pytest, existing YAML package loader.

**Spec:** `docs/superpowers/specs/2026-11-29-architecture-v2-morale-owner-declaration-design.md`, grounded in read-only formal Architecture v2 Owner and Resolver contracts.

## Global Constraints

- Keep changes within A-owned `fact_type_registry.py`, `rule_pack_validator.py`, Morale tests, M1-3 selection, evidence, and coordination files.
- Do not modify storage core, shared/forbidden runtimes, external documentation, `integration`, or user-owned `Godot/` data.
- Preserve Owner IDs without declarations, including legacy `Credential`, under the existing compatibility behavior.
- Do not alter persisted events, FactType IDs, Resolver calculation, command behavior, or Owner principal behavior.
- Use F-drive Python `3.12.2`, set `PYTHONPATH` to this A worktree's `backend`, and verify `app.__file__` before pytest.
- Write all run output under a new F-drive verification directory.

## Review Focus

- A malformed declaration must reject before `LoadedPack` is published. Test omitted fields, invalid kind/host, and mutable or duplicated entries.
- A native Owner without a Resolver and a stewarded Owner with a Resolver must reject. Test both classification directions.
- A write pattern that does not cover its Owner's FactType, or covers another Owner's FactType, must reject without accepting a partial registry.
- Declared write patterns that overlap across registered Owners must reject even when their packages load independently.
- Resolver ownership/write-set and command handler mismatches must reject through stable registration error codes.

---

### Task 1: Pin Owner declaration compilation behavior

**Files:**
- Create `backend/tests/test_owner_declaration_registry.py`.
- Modify `backend/tests/test_rule_pack_validator.py` only if a current package fixture needs a focused assertion.

**Interfaces:**
- Consume the existing `FactTypeRegistry.compile` API and current Morale package fixture.
- Expect a frozen `OwnerDeclaration` value accessible from the compiled registry and deterministic `RegistrationRejected` violations.

- [x] Add failing tests for compiling the Morale native declaration, invalid kind/resolver combinations, write-set mismatch, cross-declaration overlap, and command mismatch.
- [x] Run only the new tests and confirm failures are caused by missing Owner declaration behavior.

### Task 2: Add immutable Owner declaration types and validation

**Files:**
- Modify `backend/app/gameplay/fact_type_registry.py`.
- Test `backend/tests/test_owner_declaration_registry.py`.

**Interfaces:**
- Add a frozen `OwnerDeclaration` with all formal L3 fields.
- Add the code-side `REGISTERED_OWNER_DECLARATIONS` mapping with the Morale native subdomain declaration.
- Extend `FactTypeRegistry.compile` to accept declarations and the loaded command catalog, then expose compiled declarations through an immutable registry mapping.

- [x] Validate required field types, registered identity, native/stewarded Resolver rules, FactType pattern shape, invariant-reference nonemptiness, scope/host values, and unique field entries.
- [x] Match `*` only as a whole FactType pattern segment.
- [x] Reject write-pattern overlap between registered declarations and reject a declaration pattern that covers a FactType owned by another Owner.
- [x] For declared Owners present in the package, require all owned FactTypes and owned Models to agree with the declaration write and Resolver sets.
- [x] Verify the new focused tests pass.

### Task 3: Compile declarations against package commands

**Files:**
- Modify `backend/app/gameplay/rule_pack_validator.py`.
- Test `backend/tests/test_owner_declaration_registry.py` and `backend/tests/test_rule_pack_validator.py`.

**Interfaces:**
- Pass `REGISTERED_OWNER_DECLARATIONS` and `sections["command_catalog"]` into `FactTypeRegistry.compile`.
- Preserve `LoadedPack.registry` as the consumer entry point.

- [x] Require each command handled by a declared Owner in the loaded package to appear in its command declaration and match the same handler.
- [x] Reject a declared command that is missing from an active Owner's loaded package catalog.
- [x] Confirm the current Morale package compiles with its existing FactType, Resolver, and `morale.refold` command.
- [x] Confirm an existing package without a declaration retains current compilation behavior.
- [x] Run the Owner registry and RulePack validator focused tests.

### Task 4: Register migration acceptance and evidence

**Files:**
- Modify `docs/verification/selection/m1-3-pool.json`.
- Create `docs/verification/m1-3-morale-owner-declaration-20261129.md`.
- Modify `docs/v2-coordination/board.md`, `docs/v2-coordination/handoff.md`, and `docs/v2-coordination/daily/2026-11-29.md`.

- [x] Add every new Owner declaration regression node to the existing M1-3 selection.
- [x] Run the focused Owner/RulePack/Morale tests, the M1-3 selection, and the frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections serially.
- [x] Record Python/SQLite/import path, exact commands and outputs, changed paths, U1-U11 status, full-suite status, and all remaining Morale/Pool gaps.
- [x] Run `git diff --check` and the required P-1 scan before the explicitly authorized A-branch push.

## Implementation Notes

- Existing Owner IDs without declarations remain valid and are not promoted to L3-complete by this increment.
- Morale writes `fact:unit:*:morale`, denies the existing roster, LifeState, Place, and Facility fact neighborhoods, references `MORALE_D8_NARROW@1`, declares command `morale.refold`, Resolver `morale_refold@1`, reads `fact:organization:*:roster` and `fact:character:*:lifestate`, uses default scope `garrison`, and host `paralls`.
- The builder-check service returned 503. The design was checked manually against the formal Owner and Resolver documents and the current loader/compiler call graph.
