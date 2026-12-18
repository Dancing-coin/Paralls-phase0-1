# ReferenceData production ingress decision

Date: 2026-12-11  
Status: pending project-owner ruling on authenticated ingress and shared `main.py` boundary

## Confirmed command contract

The Information Pack uses `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset` as canonical command names. Existing `ReferenceDataAuthority.register/correct/revoke` methods and `reference_data.*` inputs remain compatible. This decision is already reflected in the composed Pack and was exercised by the H-A-767/H-A-780 worktree verification.

## Current implementation evidence

- `backend/app/gameplay/reference_data_runtime.py` is the event-sourced writer. It accepts only envelopes whose `principal_ref` and `source_ref` are both `authority:reference_data`, writes authority-only events, and enforces dataset lifecycle and stream CAS.
- `backend/app/gameplay/m6_5_siege_runtime.py` loads the composed Information Pack, but its production dispatch wiring currently exposes `information.update_knowledge`; it does not expose dataset lifecycle commands through a production ingress.
- `backend/app/main.py` exposes a signed report-publication route and Information report/knowledge reads. It has no dataset mutation route. `docs/v2-coordination/BOUNDARIES.md` marks `main.py` as shared/unassigned.
- No ReferenceData authority credential configuration exists in `backend/app/config.py`. The existing world-admin credential verifier authenticates administrative requests but does not establish an Information Owner grant.
- Existing direct dataset consumers are authority-only (`ReferenceDataAuthority.view_for(reader_scope="authority")` and `FrozenReferenceDatasetInput.validate_against`). No actor-facing dataset `GameplayReadAs` path is established.

## Ingress options

1. **Dedicated signed authority ingress (recommended).** Add a dataset command receipt signed by credentials configured specifically for `authority:reference_data`, validate it in a dedicated `main.py` route, construct the canonical command envelope, and call the existing writer. Keep dataset reads authority-only. This keeps the Owner identity explicit and separates dataset authority from report publishers and world administrators. It requires permission to change the shared `main.py` and a decision on the credential setting/receipt contract.
2. **World-admin capability route.** Authenticate the existing world-admin credential and require an explicit dataset-management capability before mapping the request to the Information authority. This reuses authentication infrastructure but requires defining and registering a capability grant. No such grant currently exists.
3. **Internal deployment-only command adapter.** Expose dataset mutations only to a trusted in-process deployment caller, with no HTTP/API route. This avoids the shared boundary but leaves production command delivery from external authorities and its end-to-end validation incomplete.

Recommendation: option 1, using a dedicated signer identity and separate configured secret map. Do not reuse report-publisher secrets or map general world-admin identity to `authority:reference_data` implicitly.

## Requested ruling

Choose option 1, 2, or 3. If option 1 is selected, authorize the narrowly scoped `backend/app/main.py` route and confirm whether a dedicated `REFERENCE_DATA_AUTHORITY_SECRETS_JSON` map with the existing canonical receipt-signature pattern is acceptable. No code or route is added until this shared-boundary/authentication contract is settled.

## Verification class and remaining gaps

- **Worktree-verified:** composed Information Owner/Pack contract and canonical/legacy command naming, per H-A-767/H-A-780. Focused suite `294 passed, 6 warnings`; selections `28/0/0`, `16/0/0`, and `4/0/0`. Evidence: `docs/verification/a-information-owner-composed-pack-20261211.md`.
- **Static:** current ReferenceData principal enforcement, absence of dataset route/config, and authority-only read consumers, based on the paths listed above.
- **Unverified:** production dataset ingress, external authority authentication, dataset lifecycle via Gateway/L5, dataset checkpoint-backed reads, deployment secret configuration, clean checkout, integration, full backend, Harness all, and M8.

No commit, push, merge, integration change, or cleanup was performed.
