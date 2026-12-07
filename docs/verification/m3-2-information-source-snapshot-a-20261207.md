# M3-2 Information source snapshot reuse

## Scope

This A-owned increment reuses the existing `StoreReadSnapshot` for Information
source discovery and visibility-revocation scans. The snapshot is keyed by the
store global head through the existing implementation. Report, delivery,
transaction, expiry and revocation validation remains unchanged.

No EventStore, schema, Owner, Gateway/L5 or B-owned reader files were changed.

## Implementation

- `InformationAuthority` owns one `StoreReadSnapshot` for its read lifetime.
- `read_report_for_source` scans the cached all-event tuple and filters report
  events locally.
- `read_report_for_recipient` scans the same tuple for revocations.
- A new committed event advances the store head and causes the next scan to
  refresh the tuple.

## Verification

Environment used `D:/python/python.exe` version 3.12.2, with
`PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend` and the
A-worktree import. The focused command was:

```text
D:/python/python.exe -m pytest -q backend/tests/test_information_source_report_read.py backend/tests/test_siege_information_runtime.py --basetemp=F:/paralls-verification/thread-a/m32-information-snapshot-20261207-01/pytest3
```

Result: `44 passed, 1 warning in 0.91s`, exit code 0.

The added regression counts one unfiltered event read across two source reads
at the same store head. After a new publication, the write path contributes
one read and the following source read contributes one refreshed snapshot read,
for a count of two. Existing source ordering, receipt validation, revocation,
expiry and snapshot-preservation tests passed in the same run.

## Status

- Focused runtime behavior: **已验证**.
- Registered and frozen Architecture selections: **未运行**.
- Full backend and Harness all: **未运行**.
- Production D6 budget, concurrent readers, 4096-event behavior, B session
  binding and complete M2-2/U7 remain open.
- This evidence does not establish Information cache correctness for a durable
  result cache. Only the existing all-event snapshot is reused.
