# A-owned plan naming repair execution plan

## Goal and scope

Resolve H-A-552 by moving six existing A-owned implementation plans to the canonical filenames already accepted by scripts/verification/check_docs.py. Preserve each plan byte-for-byte and repair repository path references. The approved designs and existing execution plans supply the scope. This documentation maintenance changes no runtime, checker rule, acceptance threshold, Owner, event or test assertion.

## Approach

Use canonical plan filenames instead of editing the unassigned shared checker. Record an explicit old-to-new map and content hashes. Existing evidence tables describing historical filenames stay historical. Current path references are updated and the current handoff explains the renames. External documentation remains read-only. External links using old checkout paths need the new map.

## Tasks

- [x] Reproduce the existing docs check failure with the unchanged checker and pytest assertions at parent 679645a8.
- [x] Enumerate six plan references, record old bytes and SHA-256, rename each to <spec-slug>-implementation-plan.md, and repair current path references.
- [x] Verify content hash identity, canonical discovery and repository references. Run existing docs-check tests and Harness docs with fresh F-drive export.
- [x] Review staged paths, P-1 patterns, and .harness tracked status and actual contents. Commit only these documentation changes.
- [x] Repeat bounded tests and Harness docs at the committed tracked source with the Harness dirty identity explicitly recorded. Run Harness all once and record its environment stop, U1-U11 applicability and remaining broad failures in evidence, board, handoff and daily.
- [ ] Publish A branch and verify remote equality and protected refs in external delivery.json.

## Verification boundaries

No runtime source changes are planned. Full backend is not rerun for this documentation naming unit. After the exact-commit docs result, run Harness all once to identify the next actual profile result now that the docs prerequisite can execute. Their previous failures remain tied to their recorded commits. Resolving the docs profile permits a later independently scoped broad run, whose subsequent profiles remain unverified until executed.
