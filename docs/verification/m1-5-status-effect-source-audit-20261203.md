# M1-5 Status temporal effect source audit

## Formal contract

The formal handoff map identifies `status_temporal_consumer.py` and `status_tags.py` as the Status tick-family candidate and says they should converge on `temporal_process` (`02-原语/03-承接映射.md`, lines 193–218). The formal Process primitive defines effects such as bleeding and burning as temporal processes. Each tick sends a settlement request to a Pool Owner and uses `process_id + scheduled_world_tick` for idempotency (`02-原语/02-六原语规格.md`, lines 345–371). The Owner table assigns effects to Status (`04-Owner/01-Owner定义.md`, line 45).

## Current implementation evidence

- `backend/app/gameplay/status_tags.py:43` defines `StatusTagDefinition` with stacking and modifier templates. It has no tick policy, exit condition, Pool fact reference, or tick quantity.
- `backend/app/gameplay/status_tags.py:450-506` derives and submits expiry work. It writes a single `gameplay.status_tag.expired` event after the due time. This is an expiry transition, with no per-tick Pool settlement.
- `backend/app/gameplay/status_temporal_consumer.py:105-135` selects committed expiration work, obtains the existing temporal authorization, and calls `submit_expiration_request`. It does not submit a Pool command or append shared Process lifecycle events.
- `backend/app/gameplay/rule_pack_validator.py:222-229, 679-727` loads a provisional `temporal_effects` declaration and checks referenced FactTypes plus non-empty tick/exit references. Its fixture at `backend/tests/test_rule_pack_validator.py:377-420` uses synthetic `bleeding` metadata. It does not define a resolver contract or execute ticks.
- `rg -l "temporal_effects:" packs --glob '*.yaml'` returns zero files. Current production packs therefore supply no Status effect policy or rate-bearing Pool target.

## Conclusion

Status is a formally named Process family, but the current package and runtime do not contain an executable periodic effect. Reusing the expiry event as a temporal Process tick would violate the formal Pool-settlement requirement. Creating a production `bleeding` or `burning` policy would require selecting an authoritative target Pool, quantity per tick, cadence/tick policy, and stop condition. No such values or deployment profile were found in the formal Architecture v2 materials or committed package content.

No Status runtime, event, package, or configuration was changed in this audit. **Verified** the focused `next_tick` Process slice. **Static only** the Status authority and package findings above. **Requires content/Owner input** before a production Status temporal effect can be authored. The next independently safe shared-runtime slice is complete; production Status adoption remains pending an authoritative effect definition.

## Change hygiene

- `git diff --cached --check` passed for the audit, board, handoff, and daily updates.
- P-1 scanned five credential-pattern families across 43 added lines and returned `credential-pattern-hits=0`. Raw output: `F:/paralls-verification/thread-a/m1-5-status-audit-p1-20261203-01/p1-additions.log`.
- No pytest was run because this change records static findings only.
