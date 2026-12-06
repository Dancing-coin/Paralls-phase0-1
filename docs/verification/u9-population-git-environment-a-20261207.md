# U9 Population subprocess environment diagnosis

Date 2026-12-07. Investigation baseline `533c814a00d7da810404495036deef434abd0f3a`.

## Verified environment and reproduction

- Python 3.12.2 from `F:/codex-temp/paralls-g0-py312/Scripts/python.exe`, SQLite 3.43.1. `PYTHONPATH` and `app.__file__` resolve to this A worktree/backend. TMPDIR, TEMP and TMP point to existing F directories before Python starts.
- Focused reproduction at the baseline returned **2 failed, 2 warnings in 12.73s**, pytest exit 1. The recording runner exited 0 after saving the failed result.
- Command run from the worktree root with the environment above follows.

```powershell
& F:/codex-temp/paralls-g0-py312/Scripts/python.exe -m pytest backend/tests/test_population_cold_ready_gate.py::test_cold_ready backend/tests/test_population_recovery_measurement.py::test_recovery_owner_probe_measures_original_startup_before_full_oracle -q --tb=short -p no:cacheprovider --basetemp=F:/paralls-verification/thread-a/u9-population-git-env-533c814a-20261207-01/pytest-original
```

Raw reproduction `F:/paralls-verification/thread-a/u9-population-git-env-533c814a-20261207-01/` contains environment.json, command.json, original.log, original-exit.txt and successful git-child-before.log. Recorded config metadata contains presence/empty booleans only.

## Verified minimal mechanism

Raw minimal probe `F:/paralls-verification/thread-a/u9-population-env-minimal-533c814a-20261207-01/` contains minimal-probe.py and results.json. Each fresh probe child receives a synthetic isolated Git config consisting of COUNT=1, KEY_0=credential.helper, VALUE_0=empty. This synthetic configuration is confined to the mechanism probe. Production test configuration was inherited unchanged.

| Child operation | Git before | Git after, inherited native environment | Git after, explicit env=dict(os.environ) |
|---|---|---|---|
| baseline | 0 | 0 | 0 |
| os.environ.update(dict(os.environ)) | 0 | 128 | 0 |
| update only POPULATION_RUNTIME_PROFILE | 0 | 0 | 0 |

For all three variants Python still reports GIT_CONFIG_VALUE_0 present with an empty value. The middle inherited Git child prints `error: missing config value GIT_CONFIG_VALUE_0` and `fatal: unable to parse command-line config`. Probe assertions and runner exited 0. This establishes the empty-value mismatch across the Python mapping/native Windows environment boundary under the observed Python version.

## Static source trace and proposed bounded fix

`verify_population_long_session_recovery.py` defines child_environment at line 329 as a full inherited environment plus Population overrides. In _generate_fixture_with_policy, the first _source_identity call at line 620 succeeds. Line 626 updates os.environ with that full mapping, rewriting inherited empty values. The later _source_identity call at line 685 launches Git at line 747 without an explicit environment and fails. The cold-ready report then lacks resource_bounds because fixture generation failed earlier.

A proposed owner fix should update only the actual Population overrides at the in-process initialization boundary, or explicitly pass the complete validated environment at subprocess boundaries. Preserve inherited Git configuration, including empty entries and its COUNT/KEY/VALUE relationship. The changed-only minimal probe supports the former direction. No actual script patch or post-fix test run has been performed. An owner must choose and verify the real source change against both failing nodes and applicable harness gates.

## Scope and escalation

BOUNDARIES does not assign this Population verification script to A. AUTONOMY section two requires escalation for a failing file with unresolved ownership. H-A-558 registers the finding for the Population/harness owner or project lead to assign. This investigation changes evidence and coordination documents only. Architecture v2 work within A ownership can continue independently.

The five previously recorded full-suite failures at `2fc0e3bf6be4f668e09f1abd10acd1232d642ab3` remain **5 failed, 11181 passed, 2 skipped, 2 xfailed, 227 warnings**, exit 1. The other three failures concern tokenizers and Godot type resolution and were not investigated further here. Exact-parent runtime attribution has not been established. The unchanged failing paths relative to A initial base are static evidence only.

## Verification limits

- Verified this unit consists of the two-node failing reproduction and the three-variant mechanism probe.
- Static this unit consists of the source trace, proposed fix and ownership classification.
- Unverified items include the real source fix, post-fix focused tests, fresh full backend, Harness all beyond the previously blocked docs gate, U9 completion, deployment, live Unreal and full siege.
- H-A-552 shared spec-plan checker ownership remains unresolved independently.
- U1-U8 implementation work was not performed in this incident unit. U9 failure diagnosis is bounded. U10 evidence and coordination are recorded. U11 selection changes were not performed.
