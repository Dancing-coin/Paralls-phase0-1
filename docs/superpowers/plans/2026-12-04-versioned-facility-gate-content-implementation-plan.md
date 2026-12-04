# Versioned Facility Gate Content Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Load the approved `gate-03` values from a versioned Facility package and use them to construct production Facility authorities.

**Architecture:** Add a strict `facility_gate_profiles` package section. Compose its impact deltas with existing same-gate Pool definitions into the validated runtime profile. Resolve the pinned package before authority construction.

**Tech Stack:** Python 3.12.2, Pydantic, PyYAML, pytest, existing rule-pack and package archive runtimes.

**Spec:** `docs/superpowers/specs/2026-12-04-versioned-facility-gate-content-design.md`

## Global Constraints

- Preserve old package versions and their content hashes.
- Do not change persisted event types, payloads, FactTypes, or `impact_profile` routing semantics.
- Keep `economy_runtime.py`, `inventory_runtime.py`, `event_store.py`, and `models.py` untouched.
- Keep verification output and temp/cache data on F:.
- Do not change `integration`, `main`, or the external docs repository.

## Review Focus

- Wrong or absent Pool references must fail package loading before runtime authority construction.
- Non-finite, zero, or positive impact deltas must fail validation rather than fall back.
- Old archive pins must keep resolving identically after new versions are added.
- Runtime startup must use resolved package content and not silently ignore deployment pins.
- Gate initialization and signed impacts must retain existing event/replay behavior.

---

### Task 1: Versioned Facility Gate package declaration

**Files:**
- Modify: `backend/app/gameplay/rule_pack_validator.py`
- Modify: `backend/tests/test_rule_pack_validator.py`
- Create: `packs/county_siege_facility_1_0_1/` from additive package content based on `county_siege_facility@1.0.0`
- Create: `packs/county_siege_morale_presence_1_0_3/` with parent Facility `1.0.1`

**Interfaces:**
- Produces `LoadedPack.facility_gate_profiles`, keyed by gate ref.
- Each declaration names integrity, door durability, and latch durability Pool FactTypes plus finite negative impact deltas.

- [x] Add tests for valid inheritance and rejection of unknown fields, missing Pool references, wrong-gate Pool references, and invalid impact deltas.
- [x] Run focused tests and confirm failure comes from absent section support.
- [x] Implement strict parsing, reference validation, and the loaded package field.
- [x] Verify Facility `1.0.0` and combined `1.0.2` hashes remain stable while the new versions resolve with the required Pool definitions and values.

### Task 2: Runtime package-driven composition

**Files:**
- Modify: `backend/app/gameplay/m6_5_siege_runtime.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/config.py`
- Modify: `.env.example`
- Modify: `backend/tests/test_m6_5_siege_runtime.py`

**Interfaces:**
- `facility_gate_profiles_from_pack(pack: LoadedPack) -> tuple[FacilityGateProfileSettings, ...]`
- Package archive and selected `morale_presence` package are resolved before Gate authority construction.

- [x] Add tests proving the new package composes bounds, initial values, hysteresis, layer durability, and `-20` impact value.
- [x] Add a startup wiring test proving a selected package supplies the profiles and an absent/invalid declaration does not silently fall back.
- [x] Run tests and confirm the startup test fails while main still reads the environment profile.
- [x] Implement the composer and reorder startup package resolution before authority construction.
- [x] Remove the environment-backed Gate-profile setting and example, while retaining the internal typed profile validator.
- [x] Run focused Facility, package migration, rule-pack, and startup tests.

### Task 3: Evidence and handoff

**Files:**
- Create: `docs/verification/m6-5-versioned-gate-content-20261204.md`
- Modify: `docs/v2-coordination/board.md`
- Modify: `docs/v2-coordination/handoff.md`
- Modify: `docs/v2-coordination/daily/2026-12-04.md`

- [x] Run the applicable registered M6-5 selections and frozen five-group comparisons using unique F: output paths.
- [x] Record exact commands, raw outputs, environment, hashes, package versions, and all unrun validation.
- [x] Update the board and handoff without claiming deployment, full siege, full backend, Harness `all`, or Architecture v2 completion.
- [x] Commit only the scoped paths and push only the A branch (`9a97a7282d80e94099009fafa14315900f92d444`).

### Verification status

- Backend full-suite returned `5 failed, 11131 passed, 2 skipped, 2 xfailed`, exit 1. Four failures remained after an isolated retry of the fifth recovery-node `PermissionError` passed. Harness `all` stopped at the `docs` profile because `superpowers_specs_have_plans=missing`. The M6-5 plan now matches the checker naming convention; direct evaluation shows six other unmatched specs remain. Production deployment, live Unreal transport, and a complete siege remain unverified.
