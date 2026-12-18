# Owner event-literal scan — 2026-12-11

## Scope and baseline

This is a first-pass static inventory for target-two standards 1 and 2. It does not establish an Owner-to-FactType closure. It scans the current A mixed worktree at HEAD `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5` and does not modify runtime, tests, schemas, Packs, or refs.

The read-only Python AST pass covered `backend/app/**/*.py`. It recorded literal `gameplay.*` strings supplied to an `event_type` keyword and event-named string assignments. The first pass found 160 candidate occurrences, 127 distinct event names, and 58 source files. A second pass retained call context for `event_type` keyword arguments and found 88 uses, 79 distinct names, and 23 files. The call-context inventory includes persistence candidates, schema/model construction, and read filters. It is not a producer count.

Pack owner references were collected separately with `rg` across `packs/**/*.yaml`. References in impact profiles, reactions, and ordering constraints are retained in the raw output and are not counted as FactType declarations. The earlier declaration-only crosswalk remains the source for canonical Owner and FactType counts.

## Evidence and limits

Raw outputs are in `F:/paralls-verification/thread-a/a-owner-write-static-closure-20261211-01/`:

- `literal-event-write-candidates.tsv` records literal event-name candidates, source path, line, and source line.
- `event-type-call-context.tsv` adds the enclosing call target for keyword arguments.
- `event-type-call-function-context.tsv` also records the containing function for each keyword use.
- `ast-scan-summary.txt` lists unique event-name candidates.
- `call-context-summary.txt` gives call-target counts.
- `pack-facttype-owner-refs.txt` records Pack Owner and FactType references.
- `schema-and-event-literals.txt` is the supplemental literal search output.

The call-context refinement found 88 literal keyword uses, 79 distinct event names, and 23 files. Frequent targets include `self._commit` (23), `self._append_hazard_event` (6), `StateOwnerRow` (5), `self._settle` (5), `self._append` (5), and `self._build_batch` (3). These are syntactic call targets only. In particular, a helper name does not establish that the call reaches a durable store append; each helper body and its caller must be inspected.

The scan deliberately does not assign an Owner from the event namespace. Names such as `gameplay.machine.*`, `gameplay.pool.*`, and `gameplay.inventory.*` can represent shared primitives or domain-specific writes, while the current writer may use constants, helper builders, or dynamic event names. Readers also pass `event_type` filters. Exact writer classification therefore requires call-chain and payload/schema inspection per event family.

This inventory identifies follow-up work only. It does not prove all producers, readers, historical archives, EventSchema registration, Pack activation, production store enforcement, or replay closure. No tests were run for this static pass.

## Documentation profile verification

After the evidence, matrix, board, handoff, and daily entries were updated, the A `docs` profile passed with six checks proved, `overall_docs_passed=True`, and Harness cleanup passed. The verified environment used Python `3.12.2`, `app.__file__` under the A worktree, and TEMP/TMP/TMPDIR under F. Raw evidence is `F:/paralls-verification/thread-a/a-owner-closure-docs-profile-20261211-02/evidence/`, run ID `579f43b99e584b68b13602697e93c4bb`, revision `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5+dirty:b551bb6e4e85aa808a8155dc9e9de1faebf8ba64edd8a37f849b30d3614b44aa`.

An initial docs-profile attempt also passed, but Harness chose a D-drive system temporary directory. Its run report said cleanup passed, and a direct filesystem check confirmed that exact run directory was absent. The final recorded run used F-drive TEMP/TMP/TMPDIR. The first-run report is preserved at `F:/paralls-verification/thread-a/a-owner-closure-docs-profile-20261211-01/`.

## Next closure step

Continue from the observed source calls, grouping by the authority method that commits each event. For each candidate, verify the writer principal, stream identity and revision, event schema/version, FactType declaration, Pack Owner, visibility, direct and indirect readers, and replay/checkpoint participation. Keep unresolved cross-owner or historical contracts open rather than inferring ownership from a namespace.

## 2026-12-11 local helper call-chain refinement

A second AST pass consumed the 88 function-context rows and followed same-class `self.method(...)` calls from the containing method. It found 51 rows whose local helper closure contains a syntactic call to `append_batch`, `append_event_batch`, or `append_events`; 21 rows delegate to a same-class helper closure with no such local append found; 16 rows target a nonlocal symbol or appear in declarations/filters. The result is a candidate partition, not a producer count.

The pass does not follow base classes, imported/free functions, callbacks, dynamic dispatch, or calls through another object. It does not prove production reachability, transaction semantics, Owner identity, or that an append is reached on the event-producing branch. In particular, the `gameplay.machine.*` literals remain `MachineDecision` construction, not durable writes. Raw rows and counts are in `F:/paralls-verification/thread-a/a-owner-writer-attribution-20261211-01/event-call-persistence-attribution.tsv` and `summary.json`; the exact script is retained beside the output.

This narrows the next static pass. Inspect the 51 same-class candidates' append helpers, then map their principal, stream/revision, EventSchema, Pack FactType, visibility and readers. Keep the remaining 37 rows unresolved until their nonlocal/declaration paths are individually traced.

After this refinement and the H-A-734 ledger updates, the A `docs` profile returned six proved checks, `overall_docs_passed=True`, cleanup passed, exit code `0`. Python `3.12.2`, A-worktree import and F-rooted TEMP/TMP/TMPDIR were used. Run ID `06591933974d44c3adfb9f342a7aa028`; exported evidence `F:/paralls-verification/thread-a/a-owner-call-chain-docs-20261211-01/`; captured output `F:/paralls-verification/thread-a/a-owner-call-chain-docs-20261211-01-output.txt`. This checks documentation only.
