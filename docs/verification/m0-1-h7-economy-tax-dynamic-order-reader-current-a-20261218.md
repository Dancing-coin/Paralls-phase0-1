# M0-1 H7 Economy dynamic-order and tax-due writer/reader attribution

Date: 2026-12-18  
Scope: trace the two dynamic-list Economy events already identified by H-A-1680 from append producer through current projection, domain consumers, and replay/checkpoint selection.  
Classification: current-A source inspection plus focused runtime tests. No runtime, test, schema, Pack, Owner declaration, or EventStore policy source changed.

## Source identity

| Source | SHA-256 |
| --- | --- |
| `backend/app/gameplay/economy_runtime.py` | `B3B5F7166296D65FEBE715921F9BE64092A0FB5A80889FD337CDDFD86A5D1A18` |
| `backend/app/gameplay/phase4_commerce.py` | `13F24903A953B7DC25921A738B587F65F01AEB47C3F7DCE38114F135668FD961` |
| `backend/app/gameplay/economy_temporal_consumer.py` | `19CA8EC43B7BF73E5F78C7CAAE12034AF117F098CD7BC5EE4A68F3404E09752A` |
| `backend/app/gameplay/economy_due_calendar.py` | `26FDDC0C2E1D7EAFDD88467728129FD16ACAED9C74C629B9F3A228A76B208AAE` |
| `backend/app/world_runtime/obligations.py` | `B322ACEA692270274075C37C52A78D9668465FD4A28A95A7BF19FB66D8F41962` |
| `backend/app/world_runtime/replay_participants.py` | `7C1829D1E138F0DF4294DA01230F32728C812A21A7CB0B69DF0C934425B960CF` |
| `backend/app/main.py` | `E9EA86FF2920B44CD7BD6151196647931F27349F277E8FA855A21C0823549059` |
| `backend/tests/test_phase4_dynamic_quote_clearing.py` | `1716AFC079868E00881CA54129B16C771AA7DFFFCBDFAD2EDCB8D81E9737BC89` |
| `backend/tests/test_economy_temporal_consumer.py` | `1235E1D3404A3B051509CC1B141561A115C08D20A8A3007DC6916F3676F53300` |
| `backend/tests/test_infra_economy_tax_obligation.py` | `F79FAFEC259FE3A54104FC97821DE8602E3C3039D0EDDA0DF263A7D14DD37302` |
| `backend/tests/test_phase4_government_credit.py` | `73C8CCF9D8E5D8B619573818218911CDC19412E9132BAE1CEBE6FB6A64B039F0` |

## `gameplay.economy.dynamic_order_submitted`

- Producer: `EconomyAuthorityService.submit_dynamic_order` at `economy_runtime.py:4903–4908` selects this event and sends it to the legacy `_append` sink. H-A-1680 resolves the two visible caller families to the Phase 4 `CommercialEcosystemScenario.run` orders; H-A-1684 records no direct application-boundary route for the writer.
- Projection: `EconomyProjector.rebuild` at `economy_runtime.py:290–295` reads the event payload's `order`, rejects duplicate `order_ref` values, and stores the order in `EconomyProjection.dynamic_orders`.
- Domain consumption: `DynamicCommerceAuthority._resolve_current_owner_facts` at `phase4_commerce.py:1460–1463` rebuilds the current Economy projection from stored events and resolves the candidate's `order_ref` from `dynamic_orders`. This is an owner-fact read used for clearing revalidation. The read does not append a second order event.
- Replay/read classification: this event is consumed by the Economy state projector and the Phase 4 clearing authority. It is not included in the Economy temporal obligation replay participant.

## `gameplay.economy.tax_due_recorded`

- Producer: `EconomyAuthorityService.record_tax_due` at `economy_runtime.py:4909–4921` selects this event and forwards it through `_append`. The bounded Phase 4 caller at `phase4_commerce.py:716–722` supplies a fixed mapping to this event. H-A-1684 finds no direct application route for the writer method.
- Projection: `EconomyProjector.rebuild` at `economy_runtime.py:248–266` constructs the current `TaxDue` projection keyed by organization and period, retaining the source event identity. This is state reconstruction, not another producer.
- Temporal consumer: `EconomyTemporalConsumer.advance` at `economy_temporal_consumer.py:48–69` scans `gameplay:economy`, finds tax-due events without a corresponding opened obligation, and passes their IDs to `PopulationEconomyTaxCaller.open`. `main.py:878` assembles the consumer. The tax caller at `economy_due_calendar.py:151–185` verifies the source stream and event type, resolves the authored due calendar, then calls `open_tax_obligation` with the current revision fence. This caller emits the separate `tax_obligation_opened` event.
- Obligation projection and replay: the `policy:economy_tax_due@1` registration in `world_runtime/obligations.py:161–179` admits `tax_due_recorded` as the lifecycle source. `_economy_temporal_events` and `_economy_temporal_participant` in `world_runtime/replay_participants.py:156–209` select the source and its lifecycle transaction events for the bounded temporal checkpoint. This is checkpoint/replay selection, not a second write path.
- Payment validation: the tax settlement path at `economy_runtime.py:2309–2315` uses the recorded event ID, type, revision, jurisdiction, and currency as source evidence for a later payment transaction. It does not produce `tax_due_recorded`.

## Verification and limits

Command:

```text
python -m pytest backend/tests/test_phase4_dynamic_quote_clearing.py backend/tests/test_economy_temporal_consumer.py backend/tests/test_infra_economy_tax_obligation.py backend/tests/test_phase4_government_credit.py -q --tb=short
```

Result: `35 passed` in `1.70s`, exit `0`. Pytest log SHA-256 `43D8073D35AF9C906EEFF09FB2D881E57DB58F4DB5A16ADF6643BF1EA145C8FE`; JUnit SHA-256 `3563937E7CFE4AC10F4FA824BC73E3ACEE756A7FEB9029EE3C968EF91BFC4875`. Evidence is under `G:/paralls-verification/thread-a/m0-1-h7-economy-tax-dynamic-order-reader-current-a-20261218-01/`.

This closes only the two event reader/replay slices above. It does not establish deployment activation for the Phase 4 order/tax writers, canonical Owner/FactType or Pack mapping, the five outstanding H7 authority inputs, the two semantic rulings, C-A-003, or complete M0-1 writer/reader attribution. No runtime or test source changed.
