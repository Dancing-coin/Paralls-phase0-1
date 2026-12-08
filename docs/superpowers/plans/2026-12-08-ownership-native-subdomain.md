# Ownership Native Subdomain Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Explicitly register and validate the existing Credential Resolver as a native subdomain of the stewarded Ownership Owner.

**Architecture:** Keep top-level Owner classification unchanged. Add an immutable subdomain registry keyed by Owner and domain, activate it through `load_pack`'s existing `owner_domains` input, and validate its Resolver declarations against loaded package models and FactTypes.

**Tech Stack:** Python 3.12.2, pytest, existing FactTypeRegistry and rule-pack loader.

**Spec:** `docs/superpowers/specs/2026-12-08-ownership-native-subdomain-design.md`

## Global Constraints

- Change only A-owned registry/validator, Credential reference entry point, and their tests.
- Preserve the legacy `Credential` Owner compatibility path.
- Do not change persisted event names, payloads, or schema versions.
- Keep verification outputs and Python temporary files on F:.

## Review Focus

- Missing or misspelled registered Resolver: package loading rejects it.
- Resolver declared under another Owner: package loading rejects it.
- Resolver writes outside its subdomain's declared patterns: package loading rejects it.
- Existing direct package loads without subdomain activation: remain loadable.

## Files

- `backend/app/gameplay/fact_type_registry.py` defines immutable subdomain records and registered entries.
- `backend/app/gameplay/rule_pack_validator.py` activates and validates registered subdomain declarations.
- `backend/app/gameplay/credential_reference_chain.py` activates the registered Ownership domain through `load_credential_pack`.
- `backend/tests/test_owner_declaration_registry.py` covers activation and rejection behavior.

## Tasks

### Task 1: Registry activation and Resolver contract

- [ ] Add tests for normal Credential package activation, missing registered Resolver, Owner mismatch, and undeclared writes.
- [ ] Run the new tests and confirm they fail for the missing subdomain contract.
- [ ] Add `OwnerNativeSubdomain` and `REGISTERED_OWNER_NATIVE_SUBDOMAINS` with the existing Ownership credential Resolver and `fact:credential:*:link` output.
- [ ] Extend `FactTypeRegistry.compile` to validate an explicitly active subdomain's Owner, Resolver membership, Owner identity, and write-pattern coverage; expose the active immutable declarations on the compiled registry.
- [ ] Make `load_pack` activate a subdomain only when its Owner/domain pair is explicitly supplied and the package declares the Owner.
- [ ] Pass `Ownership: credential_reference` from `load_credential_pack`.
- [ ] Run `test_owner_declaration_registry.py`, Credential reference-chain tests, and rule-pack validator tests.

### Task 2: Focused slice evidence and handoff

- [ ] Run frozen Ownership and shared-replay selections from the source A tip using the current verification suite.
- [ ] Record raw command output, Python/SQLite/import path, exact result counts, and static-only limitations under `docs/verification/`.
- [ ] Update A's board, handoff, and daily with the bounded result and the remaining Bond FactType/visibility work.
- [ ] Run P-1 scan and `git diff --check`, commit only the scoped files, and push only the A branch.

## Verification

Use Python 3.12.2, `PYTHONPATH` set to this worktree's `backend`, and `TEMP`, `TMP`, `TMPDIR`, pytest basetemp, and raw logs under a new F-drive run directory. Confirm `app.__file__` resolves inside this worktree. The Ownership and shared-replay frozen selections are recorded separately from focused pytest results.
