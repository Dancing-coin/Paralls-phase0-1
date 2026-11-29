# M3-3 A-owned replay current-tip audit

## Scope

- Checkout: `thread-a/ownership-bond-followup-20261121`
- Tip: `902e43e9b2ba72f4089db04a929fb48f45e47ea6`
- Python: `D:\Temp\paralls-g0-py312\Scripts\python.exe` 3.12.2
- Boundary: A-owned migrated paths only. Shared, B-owned, storage-core, and unassigned runtimes are recorded as handoff findings.

## Command and raw output

```powershell
rg -n "get_by_idempotency|get_idempotency_record|replay_duplicate" backend/app/gameplay -g '*.py'
```

Raw output: `F:\paralls-verification\thread-a\m3-3-current-tip-replay-scan-20261129.log`.

## Result

The current scan found no new A-owned write-replay path that bypasses the shared `replay_duplicate` receipt validation. The already audited A-owned paths include Credential, Ownership/Bond, LandRight, Holdings, Pool/Morale, Information, Place, Facility/Presence input, combat faction/threat/encounter, LifeState sources, and the audited Organization paths.

The scan still reports direct or custom idempotency reads in the following areas.

| Path | Classification | Action |
|---|---|---|
| `civilization_capability_runtime.py` | B/other-domain | Hand off to owning thread | 
| `contract_runtime.py` | B-owned | Existing finding H-A-194 | 
| `construction_production_runtime.py` | B/other-domain | Hand off to owning thread | 
| `econ1_economy_runtime.py`, `economy_runtime.py` | Common or unassigned | Boundary decision required | 
| `ecology_consumer_contract_adapter.py`, `ecology_runtime.py` | B/other-domain | Hand off to owning thread | 
| `equipment_runtime.py`, `inventory_runtime.py` | Common boundary | Do not modify in A | 
| `government_treasury_runtime.py` | Unassigned | Assign owner before code change | 
| `combat_durable_adapter.py` | Shared or unassigned combat path | Boundary decision required | 

This is a static audit. No runtime code was changed and no repository-wide completion claim is made.

## Verification status

- **已验证**: current-tip scan completed and raw output retained.
- **仅静态**: ownership classification and absence of new A-owned bypasses.
- **未核实**: listed non-A paths, production Gate values, deployment, live Unreal transport, and complete siege.
