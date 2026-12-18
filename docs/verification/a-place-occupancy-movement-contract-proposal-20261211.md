# Place Occupancy and Movement Contract Proposal

Date: 2026-12-11
Status: proposal, no runtime change

## Fact and submission semantics

Place facts are committed only at semantic points: `occupied`, `vacated`, `departed`, `arrived`, `blocked`, `rerouted` and `intercepted`. Per-frame movement is never persisted. Occupancy and movement use the Place Owner stream with expected revision and one receipt per command.

## Required source inputs

- `place_ref`, `holder_ref`, occupancy reference and current Place stream revision
- path reference and path revision for depart/arrive/reroute
- passability assessment FactType, source event ID and source revision
- authoritative world tick for movement commit
- evidence refs for blocked/intercepted outcomes

A missing, stale or conflicting passability/path revision yields `unknown` or a rejected command according to the approved domain route. It must not be interpreted as passable.

## Atomic transitions

`depart` pins the current occupancy and path revision. `arrive` pins the departure event and path revision and requires the destination occupancy revision. `reroute` supersedes the previous path at a semantic commit point. `occupied` and `vacated` enforce holder/occupancy identity and CAS. Stale or duplicate receipts produce zero writes or the original replayed receipt.

## Cross-domain boundaries

Presence/Facility supplies passability evidence and source revision. Organization or Movement supplies holder eligibility where required. Place does not write Presence, Facility or Holdings facts. In-transit quantity remains outside the first approved Holdings slice.

## Required decisions

Approve the canonical Place FactType/scope and Owner stream, passability FactType and unknown/reject behavior, path revision producer, authoritative tick namespace and session/read visibility. Until these are supplied, only existing Gate passability and Place output vectors can be verified.
