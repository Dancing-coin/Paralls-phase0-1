# A current street-combat runtime diagnostic — 2026-12-14

## Scope

Reproduced the outstanding street-combat live WebSocket failure from the current A worktree at `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`. The Godot executable was `D:\godot\Godot_v4.6.3-stable_win64_console.exe`.

## Results

- `python -m pytest -q scripts/verification/tests/test_verify_obj_archive_door_physical_embodiment.py` returned `32 passed, 7 warnings`.
- `python -m pytest -q backend/tests/test_street_combat_transport.py` returned `18 passed, 5 warnings`. These tests cover rejection of unbound, wrong-actor, revoked, and stale-epoch controllers as well as the accepted bound path.
- Harness `street-combat` run `bd63d04d04894eeca04ea6ff793e51eb` reached Godot 4.6.3, loaded the staged environment, collision, navigation, three skeletons and HUD, then exited `1`. The runtime markers for player hit, agent hit, duplicate replay, stale rejection and recovery were false.
- A diagnostic-only print in `StreetCombatCoordinator.gd` captured the first authority response as `{"accepted":false,"error_code":"controller_binding_required"}`. That print was removed after the run, and the file has no remaining diff.
- The verifier starts a fresh backend with `PARALLS_STREET_PROBE=2` but supplies no `PARALLS_EMBODIED_CONTROLLER_ENROLLMENT_JSON`. The bridge sends `embodied_controller_bind` only when enrollment is supplied. The backend's current street-combat handler resolves the actor/controller binding before encounter and contact settlement.

## Evidence

Harness run `bd63d04d04894eeca04ea6ff793e51eb` exported its report and per-attempt logs to `F:/paralls-verification/thread-a/street-combat-current-a-20261214-02/`. The diagnostic run `44e7f5bab82e4ab2857990205212b2f1` exported the authority response and Godot log to `F:/paralls-verification/thread-a/street-combat-current-a-20261214-03/`. Both Harness runs completed cleanup. The initial auto-discovery attempt `dcd6c6eb0370444eb0b3aa39a4a353e9` had no Godot path and did not execute the profile.

## Disposition

The runtime failure is reproducible and now attributable to missing controller enrollment in the fresh-runtime verification setup. The existing backend rejection is covered by the transport contract tests. No backend authorization or Godot scene behavior was changed. The `street-combat` runtime gate remains failed until its verification setup can exercise the required trusted enrollment and actor binding contract.
