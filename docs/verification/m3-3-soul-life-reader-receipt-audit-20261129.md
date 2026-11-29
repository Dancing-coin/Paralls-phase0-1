# M3-3 Soul Life reader receipt audit

Date: 2026-11-29

## Finding

Static inspection of `backend/app/gameplay/soul_life_sources.py` found that `_validate_receipt` checks the result's committed event ID, resulting stream revisions, and global sequence range, but does not compare `receipt.command_id` with the transaction command ID. `_receipt_matches` has the same omission for linked source receipts.

An in-memory probe created a valid alive LifeState, changed only its persisted result `command_id` to `tampered-command`, then called `SoulLifeSourceReader.read`. The reader still returned `source_state=alive`. Raw output: `F:/paralls-verification/thread-a/m3-3-soul-life-command-id-probe-20261129-01/probe.log`.

The expected correction is to use `replay_duplicate` for these receipts or validate the same transaction/result identity contract. `BOUNDARIES.md` does not assign this module to A or B. No code or test file was changed. The owner must be identified before implementing the correction in this module.

## Verification

- Read-only probe used Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__`.
- The probe used an in-memory `GameplayEventStore`; it made no persistent file changes.
- P-1 scan of the documentation additions and complete staged/committed branch delta returned `patterns-scanned=5 credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/m3-3-soul-life-reader-p1-docs-branch-20261129-01/p1-docs-branch-scan.log`.
- This is static/runtime-probe evidence for the identified path only. No pytest selection or full backend run was performed for this audit.
