# M0-1 H7 Economy authority-input source join

- Date: 2026-12-18
- Scope: five H7 Economy rows still marked `authority-input-required`
- Classification: current-A source and caller join. No runtime, schema, Pack or Owner contract changed.

## Source joins

| Event | Current writer | Source or input boundary | Stream and visibility | Current evidence gap |
|---|---|---|---|---|
| `government_recipe_accepted@1` | `EconomyPlatformAuthority.accept_ogs_government_enforcement` | Requires `gameplay.government.permit_inspection_case_recorded@1`, project visibility, exact source stream revision and current source head. Uses `recipe:government-enforcement-obligation@1`. | `gameplay:economy:recipe:recipe:government-enforcement-obligation@1`, `authority_only` | No governed contract, Stormnight EventSchema registration, Pack FactType, built-in Economy Owner declaration or application caller. |
| `organization_recipe_accepted@1` | `EconomyPlatformAuthority.accept_ogs_organization_commitment` | Requires `gameplay.organization.commitment_budget_proposed@1`, project visibility, exact source stream revision and current source head. Uses `recipe:organization-operating-commitment@1`. | `gameplay:economy:recipe:recipe:organization-operating-commitment@1`, `authority_only` | No governed contract, Stormnight EventSchema registration, Pack FactType, built-in Economy Owner declaration or application caller. |
| `hold_recorded@1` | `EconomyPlatformAuthority.record_hold` | Direct Economy command input validates hold, account, amount, purpose and expiry. No source Owner event is reread. | `gameplay:economy:account:{account_ref}`, `authority_only` | No governed contract, Pack FactType, built-in Owner declaration or application caller. Producer authority is the internal Economy platform principal only. |
| `population_aggregate_signal_recorded@1` | `EconomyMacroPlatformAuthority.append_population_aggregate_signal` | Reads a public Population aggregate event by exact event ID and expected source revision, derives the signal payload and rejects stale or private source evidence. | Regional Economy stream, `public` | No exact governed contract, EventSchema helper declaration, Stormnight registration, Pack FactType or application caller. Canonical cross-owner admission remains unruled. |
| `population_market_signal_recorded@1` | `EconomyPlatformAuthority.record_population_market_signal` | Accepts caller fields and a string `source_revision`, pins `{"population": expected_revision}`, but does not reread a Population source event in this method. | `gameplay:economy:{region_ref}`, `authority_only` | No governed contract, Pack FactType, built-in Owner declaration or application caller. The relationship between the caller-supplied population revision and a canonical Population source fact remains undefined. |

## Cross-owner implications

The two OGS rows have explicit source Owner and target Economy recipes. The macro aggregate row has a concrete source-event reread and public projection. The market-signal row has only caller-supplied source metadata at this boundary. The hold row is a direct Economy operation with no external source Owner.

These joins establish implementation paths and missing contract fields. They do not select canonical Owner, FactType, EventSchema identity, trusted producer capability or shared append-boundary enforcement. The unresolved rows therefore remain authority inputs under the current ledger rule.

## Verification

Focused tests cover Economy platform commit/replay, macro source revision admission and OGS recipe source validation. No source or test file changed during this audit.

## Decision input

The responsible owner must decide whether each row is a canonical Economy fact, a cross-owner derived fact, or a compatibility operation. C-A-003 remains the staged decision for capability enforcement at the shared append boundary.
