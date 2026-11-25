from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass

from app.character_agent.models.attention import (
    AttentionLedgerSnapshot,
    AttentionReservation,
    AttentionResourcePolicy,
    RecoveryRateModifier,
)
from app.character_agent.services.cognitive_task_registry import CognitiveTaskCostRegistry


_RECEIPT_KIND = "attention_ledger"
_RECOVERY_MODIFIER_KIND = "attention_recovery_modifier"
_AMBIENT_LOAD_KIND = "attention_ambient_load"
_VALID_GAME_TICK_SOURCES = frozenset({"world_tick", "rest", "sleep", "low_load"})


@dataclass(frozen=True)
class AttentionTestBootstrapPolicy:
    allowed_task_classes: frozenset[str]

    def __post_init__(self) -> None:
        if not self.allowed_task_classes or any(not item.strip() for item in self.allowed_task_classes):
            raise ValueError("attention_test_policy_invalid")


class AttentionLedgerOwner:
    """唯一认知精力 reservation owner，状态只由追加式 session receipts 推导。"""

    def __init__(self, *, store, registry: CognitiveTaskCostRegistry | None = None,
                 resource_policy: AttentionResourcePolicy | dict | None = None,
                 test_bootstrap_policy: AttentionTestBootstrapPolicy | None = None,
                 recovery_modifier_validator=None, recovery_tick_validator=None,
                 ambient_load_receipt_validator=None, work_receipt_validator=None):
        self.store = store
        self.registry = registry or CognitiveTaskCostRegistry.character_defaults()
        self.resource_policy = (
            resource_policy if isinstance(resource_policy, AttentionResourcePolicy)
            else AttentionResourcePolicy.model_validate(resource_policy)
            if resource_policy is not None else None
        )
        self.test_bootstrap_policy = test_bootstrap_policy
        self._recovery_modifier_validator = recovery_modifier_validator
        self._recovery_tick_validator = recovery_tick_validator
        self._ambient_load_receipt_validator = ambient_load_receipt_validator
        self._work_receipt_validator = work_receipt_validator
        self.store.initialize_cognition_admissions()

    def admit(self, *, actor_id, job_id, source_ref, task_class, profile_revision,
              policy_revision, priority, effort, now, expires_at):
        registration = self.registry.get(task_class)
        if registration is None:
            raise ValueError("cognitive_task_class_unknown")
        self._validate_identity(actor_id, job_id, source_ref, profile_revision, policy_revision)
        self._validate_identity(priority, effort)
        self._validate_time(now, expires_at)
        test_only = self.test_bootstrap_policy is not None
        if test_only:
            if task_class not in self.test_bootstrap_policy.allowed_task_classes:
                raise ValueError("attention_test_task_class_not_allowed")
            cost = None
        elif self.resource_policy is None:
            raise ValueError("attention_resource_values_unknown")
        else:
            if policy_revision != self.resource_policy.policy_revision:
                raise ValueError("attention_policy_revision_stale")
            cost = registration.base_cost
            if cost is None:
                raise ValueError("attention_resource_cost_unknown")

        request = dict(actor_id=actor_id, job_id=job_id, source_ref=source_ref, task_class=task_class,
                       profile_revision=profile_revision, policy_revision=policy_revision,
                       priority=priority, effort=effort, expires_at=expires_at,
                       reserved_cost=cost)
        operation_key = f"admit:{job_id}"
        if not test_only:
            self.recover(actor_id=actor_id, now=now)
        with self.store.transaction():
            previous = self._read_operation(actor_id, operation_key)
            if previous is not None:
                if previous["request"] != request:
                    raise ValueError("attention_reservation_conflict")
                return previous["reservation"]
            if self._read_latest(actor_id, job_id) is not None:
                raise ValueError("attention_reservation_conflict")
            if not test_only:
                balance, reserved, active_count = self._production_resource_totals(actor_id)
                if active_count >= self.resource_policy.max_concurrent_tasks:
                    raise ValueError("attention_concurrent_task_limit")
                if cost > balance - reserved:
                    raise ValueError("attention_energy_insufficient")
            reservation = AttentionReservation(
                **{key: value for key, value in request.items() if key != "reserved_cost"},
                receipt_id="attention:" + self._digest([actor_id, job_id]),
                revision=1,
                status="admitted_test_only" if test_only else "admitted",
                test_only=test_only,
                cost_status="unknown" if test_only else "authored_policy",
                capacity_status="unknown" if test_only else "authored_policy",
                energy_status="unknown" if test_only else "authored_policy",
                reserved_cost=cost,
            ).model_dump(mode="json")
            self._write_operation(actor_id, operation_key, request, reservation, now)
            return reservation

    def settle(self, *, actor_id, job_id, expected_revision, outcome, work_receipt_ref, now):
        if outcome not in {"partial", "completed"} or not isinstance(work_receipt_ref, str) or not work_receipt_ref:
            raise ValueError("attention_settlement_invalid")
        current = self._read_latest(actor_id, job_id)
        if current is not None and outcome == "partial":
            registration = self.registry.get(current["task_class"])
            if registration is None or not registration.pausable:
                raise ValueError("attention_task_not_pausable")
        if self._work_receipt_validator is None:
            if self.test_bootstrap_policy is None:
                raise ValueError("attention_work_receipt_unverified")
        elif not self._work_receipt_validator(actor_id, job_id, work_receipt_ref):
            raise ValueError("attention_work_receipt_unverified")
        return self._transition(actor_id=actor_id, job_id=job_id, expected_revision=expected_revision,
                                operation="settle", outcome=outcome, work_ref=work_receipt_ref, now=now)

    def release(self, *, actor_id, job_id, expected_revision, reason, now):
        if reason not in {"cancelled", "expired", "failed", "stale"}:
            raise ValueError("attention_release_reason_invalid")
        return self._transition(actor_id=actor_id, job_id=job_id, expected_revision=expected_revision,
                                operation="release", outcome=reason, work_ref=None, now=now)

    def _transition(self, *, actor_id, job_id, expected_revision, operation, outcome, work_ref, now):
        self._validate_identity(actor_id, job_id)
        if type(expected_revision) is not int or expected_revision < 1 or not math.isfinite(now):
            raise ValueError("attention_reservation_revision_conflict")
        request = dict(actor_id=actor_id, job_id=job_id, expected_revision=expected_revision,
                       outcome=outcome, work_receipt_ref=work_ref)
        operation_key = f"{operation}:{self._digest(request)}"
        with self.store.transaction():
            previous_operation = self._read_operation(actor_id, operation_key)
            if previous_operation is not None:
                if previous_operation["request"] != request:
                    raise ValueError("attention_operation_conflict")
                return previous_operation["reservation"]
            if operation == "settle" and any(
                item.get("request", {}).get("work_receipt_ref") == work_ref
                for item in self.store.list_receipts(actor_id, _RECEIPT_KIND).values()
            ):
                raise ValueError("attention_work_receipt_reused")
            current = self._read_latest(actor_id, job_id)
            if current is None:
                raise ValueError("attention_reservation_missing")
            if current["revision"] != expected_revision:
                raise ValueError("attention_reservation_revision_conflict")
            if current["status"] in {"completed", "cancelled", "expired", "failed", "stale"}:
                raise ValueError("attention_reservation_terminal")
            if operation == "settle" and not current["test_only"]:
                if (self.resource_policy is None
                        or current["policy_revision"] != self.resource_policy.policy_revision):
                    raise ValueError("attention_policy_revision_stale")
            if now >= current["expires_at"] and not (operation == "release" and outcome == "expired"):
                raise ValueError("attention_reservation_expired")
            if operation == "release" and outcome == "expired" and now < current["expires_at"]:
                raise ValueError("attention_reservation_not_expired")
            status = outcome
            if operation == "release":
                status = outcome
            spent_cost = current.get("spent_cost")
            released_cost = current.get("released_cost")
            if not current.get("test_only") and operation == "settle":
                if outcome in {"partial", "completed"}:
                    # One authored task cost is charged when the first durable
                    # provider-work receipt arrives. Later rounds do not charge twice.
                    spent_cost = current["reserved_cost"]
            if not current.get("test_only") and operation == "release":
                released_cost = max(0.0, current["reserved_cost"] - (spent_cost or 0.0))
            next_state = dict(current, revision=current["revision"] + 1, status=status,
                              spent_cost=spent_cost, released_cost=released_cost,
                              work_receipt_ref=work_ref or current.get("work_receipt_ref"))
            if status != "partial":
                next_state["cancel_generation"] = current["cancel_generation"] + (1 if status in {"cancelled", "stale", "expired"} else 0)
            self._write_operation(actor_id, operation_key, request, next_state, now)
            return next_state

    def read_reservation(self, actor_id: str, job_id: str) -> dict | None:
        self._validate_identity(actor_id, job_id)
        return self._read_latest(actor_id, job_id)

    def snapshot(self, actor_id: str) -> dict:
        self._validate_identity(actor_id)
        with self.store.transaction():
            return self._snapshot(actor_id)

    def _snapshot(self, actor_id: str) -> dict:
        reservations = self.store.list_receipts(actor_id, _RECEIPT_KIND)
        latest: dict[str, dict] = {}
        for value in reservations.values():
            state = value.get("reservation")
            if not isinstance(state, dict):
                continue
            prior = latest.get(state["job_id"])
            if prior is None or state["revision"] > prior["revision"]:
                latest[state["job_id"]] = state
        active_count = sum(state["status"] in {"admitted", "admitted_test_only", "partial"} for state in latest.values())
        recovery_ticks = self.store.list_receipts(actor_id, "attention_recovery_tick")
        ambient_receipts = self.store.list_receipts(actor_id, _AMBIENT_LOAD_KIND)
        modifiers = self.store.list_receipts(actor_id, _RECOVERY_MODIFIER_KIND)
        revision = len(reservations) + len(recovery_ticks) + len(ambient_receipts) + len(modifiers)
        ambient = {}
        for value in ambient_receipts.values():
            previous = ambient.get(value["load_ref"])
            if previous is None or value["revision"] > previous["revision"]:
                ambient[value["load_ref"]] = value
        if self.resource_policy is None:
            energy = capacity = task_slots = None
            energy_status = capacity_status = "unknown"
        else:
            balance, reserved, active_count = self._production_resource_totals(actor_id, latest=latest)
            energy = max(0.0, balance - reserved)
            capacity = self.resource_policy.capacity
            task_slots = max(0, self.resource_policy.max_concurrent_tasks - active_count)
            energy_status = "available" if energy > 0 else "overloaded"
            capacity_status = "available" if active_count < self.resource_policy.max_concurrent_tasks else "overloaded"
        return AttentionLedgerSnapshot(actor_id=actor_id, revision=revision,
            recovery_revision=max((item["revision"] for item in recovery_ticks.values()), default=0),
            energy=energy, capacity=capacity,
            energy_status=energy_status, capacity_status=capacity_status,
            task_slots=task_slots,
            active_reservation_count=active_count,
            ambient_load_refs=tuple(sorted(ref for ref, value in ambient.items() if value["status"] == "active")),
        ).model_dump(mode="json")

    def _production_resource_totals(self, actor_id, *, latest=None):
        if self.resource_policy is None:
            raise ValueError("attention_resource_values_unknown")
        if latest is None:
            latest = {}
            for value in self.store.list_receipts(actor_id, _RECEIPT_KIND).values():
                state = value.get("reservation")
                if not isinstance(state, dict) or state.get("test_only"):
                    continue
                previous = latest.get(state["job_id"])
                if previous is None or state["revision"] > previous["revision"]:
                    latest[state["job_id"]] = state
        if any(
            not state.get("test_only")
            and state.get("policy_revision") != self.resource_policy.policy_revision
            for state in latest.values()
        ):
            raise ValueError("attention_policy_revision_stale")
        active = [state for state in latest.values()
                  if state["status"] in {"admitted", "admitted_test_only", "partial"}
                  and not state.get("test_only")]
        spent = sum(float(state.get("spent_cost") or 0.0) for state in latest.values())
        reserved = sum(max(0.0, float(state.get("reserved_cost") or 0.0)
                           - float(state.get("spent_cost") or 0.0)) for state in active)
        recovery_ticks = [
            item for item in self.store.list_receipts(actor_id, "attention_recovery_tick").values()
            if not item.get("test_only") and item.get("recovered_amount") is not None
        ]
        if any(item.get("policy_revision") != self.resource_policy.policy_revision for item in recovery_ticks):
            raise ValueError("attention_policy_revision_stale")
        recovered = sum(float(item["recovered_amount"]) for item in recovery_ticks)
        balance = min(self.resource_policy.capacity, self.resource_policy.capacity - spent + recovered)
        return balance, reserved, len(active)

    def register_recovery_modifier(self, modifier: RecoveryRateModifier | dict) -> dict:
        value = modifier if isinstance(modifier, RecoveryRateModifier) else RecoveryRateModifier.model_validate(modifier)
        payload = value.model_dump(mode="json")
        test_only = self._recovery_modifier_validator is None
        if test_only and self.test_bootstrap_policy is None:
            raise ValueError("attention_recovery_modifier_source_unverified")
        if self._recovery_modifier_validator is not None and not self._recovery_modifier_validator(value.actor_id, value):
            raise ValueError("attention_recovery_modifier_source_unverified")
        payload["test_only"] = test_only
        key = f"{value.effect_ref}:{value.revision}"
        with self.store.transaction():
            previous = self.store.read_receipt(value.actor_id, kind=_RECOVERY_MODIFIER_KIND, key=key)
            if previous is not None and previous != payload:
                raise ValueError("attention_recovery_modifier_conflict")
            self.store.save_receipt(value.actor_id, kind=_RECOVERY_MODIFIER_KIND, key=key, receipt=payload)
            return payload

    def apply_recovery_tick(self, *, actor_id, tick_id, source_kind, game_time_start, game_time_end,
                            modifier_refs=(), expected_revision=None):
        if source_kind not in _VALID_GAME_TICK_SOURCES or not isinstance(tick_id, str) or not tick_id:
            raise ValueError("attention_recovery_source_invalid")
        if (isinstance(game_time_start, bool) or isinstance(game_time_end, bool)
                or not math.isfinite(game_time_start) or not math.isfinite(game_time_end)
                or game_time_start >= game_time_end):
            raise ValueError("attention_recovery_game_time_invalid")
        if type(expected_revision) is not int or expected_revision < 0:
            raise ValueError("attention_recovery_revision_required")
        test_only = self._recovery_tick_validator is None
        if test_only and self.test_bootstrap_policy is None:
            raise ValueError("attention_recovery_source_unverified")
        modifiers = []
        for ref in modifier_refs:
            modifier = self.store.read_receipt(actor_id, kind=_RECOVERY_MODIFIER_KIND, key=ref)
            if (modifier is None or modifier["actor_id"] != actor_id
                    or game_time_start < modifier["effective_from"]
                    or (modifier["effective_until"] is not None
                        and game_time_end > modifier["effective_until"])):
                raise ValueError("attention_recovery_modifier_invalid")
            if not test_only and modifier.get("test_only") is not False:
                raise ValueError("attention_recovery_modifier_source_unverified")
            modifiers.append(modifier)
        if len(modifiers) > 1:
            raise ValueError("attention_recovery_modifier_combination_unknown")
        effective_multiplier = modifiers[0]["multiplier"] if modifiers else 1.0
        receipt = dict(actor_id=actor_id, tick_id=tick_id, source_kind=source_kind,
                       game_time_start=game_time_start, game_time_end=game_time_end,
                       expected_revision=expected_revision, revision=expected_revision + 1,
                       modifier_refs=list(modifier_refs),
                       effective_recovery_multiplier=effective_multiplier if modifiers else None,
                       recovered_amount=None, energy_status="unknown", test_only=test_only)
        if self.resource_policy is not None and not test_only:
            receipt["policy_revision"] = self.resource_policy.policy_revision
        with self.store.transaction():
            previous = self.store.read_receipt(actor_id, kind="attention_recovery_tick", key=tick_id)
            if previous is not None:
                if previous.get("policy_revision") != receipt.get("policy_revision"):
                    raise ValueError("attention_policy_revision_stale")
                if any(previous.get(field) != receipt[field] for field in (
                    "actor_id", "tick_id", "source_kind", "game_time_start", "game_time_end",
                    "expected_revision", "modifier_refs", "effective_recovery_multiplier", "test_only",
                )):
                    raise ValueError("attention_recovery_tick_conflict")
                return previous
            if (self._recovery_tick_validator is not None
                    and not self._recovery_tick_validator(
                        actor_id, tick_id, source_kind, game_time_start, game_time_end)):
                raise ValueError("attention_recovery_source_unverified")
            recovery_receipts = self.store.list_receipts(actor_id, "attention_recovery_tick")
            latest_revision = max((item["revision"] for item in recovery_receipts.values()), default=0)
            if expected_revision != latest_revision:
                raise ValueError("attention_recovery_revision_conflict")
            latest_end = max((item["game_time_end"] for item in recovery_receipts.values()), default=None)
            if latest_end is not None and game_time_start < latest_end:
                raise ValueError("attention_recovery_tick_order_conflict")
            if self.resource_policy is not None and not test_only:
                # Reserved energy has not been spent and must not create recovery credit.
                balance, reserved, _ = self._production_resource_totals(actor_id)
                elapsed_game_minutes = (game_time_end - game_time_start) / 60.0
                recovery_amount = (
                    elapsed_game_minutes * self.resource_policy.recovery_units_per_minute
                    * effective_multiplier
                )
                receipt["recovered_amount"] = min(
                    recovery_amount,
                    max(0.0, self.resource_policy.capacity - balance),
                )
                receipt["energy_status"] = (
                    "available" if balance + receipt["recovered_amount"] > reserved else "overloaded"
                )
            self.store.save_receipt(actor_id, kind="attention_recovery_tick", key=tick_id, receipt=receipt)
            return receipt

    def recover(self, *, actor_id, now):
        """Reopens durable state and expires reservations past their pinned deadline."""
        if isinstance(now, bool) or not math.isfinite(now):
            raise ValueError("attention_recovery_time_invalid")
        with self.store.transaction():
            latest: dict[str, dict] = {}
            for value in self.store.list_receipts(actor_id, _RECEIPT_KIND).values():
                state = value.get("reservation")
                if not isinstance(state, dict):
                    continue
                prior = latest.get(state["job_id"])
                if prior is None or state["revision"] > prior["revision"]:
                    latest[state["job_id"]] = state
            for job_id, state in latest.items():
                if state["status"] in {"admitted", "admitted_test_only", "partial"} and now >= state["expires_at"]:
                    self.release(actor_id=actor_id, job_id=job_id, expected_revision=state["revision"],
                                 reason="expired", now=now)
            return self.snapshot(actor_id)

    def record_ambient_load(self, *, actor_id, load_ref, source_owner, source_receipt_ref, revision):
        if any(type(value) is not str or not value for value in (actor_id, load_ref, source_owner, source_receipt_ref)):
            raise ValueError("attention_ambient_load_identity_invalid")
        if type(revision) is not int or revision < 1:
            raise ValueError("attention_ambient_load_revision_invalid")
        test_only = self._ambient_load_receipt_validator is None
        if test_only and self.test_bootstrap_policy is None:
            raise ValueError("attention_ambient_load_source_unverified")
        if (self._ambient_load_receipt_validator is not None
                and not self._ambient_load_receipt_validator(actor_id, source_owner, source_receipt_ref)):
            raise ValueError("attention_ambient_load_source_unverified")
        receipt = dict(actor_id=actor_id, load_ref=load_ref, source_owner=source_owner,
                       source_receipt_ref=source_receipt_ref, revision=revision,
                       status="active", load_amount=None, test_only=test_only)
        return self._write_ambient_receipt(receipt)

    def resolve_ambient_load(self, *, actor_id, load_ref, expected_revision, resolution_receipt_ref):
        if any(type(value) is not str or not value for value in (actor_id, load_ref, resolution_receipt_ref)):
            raise ValueError("attention_ambient_load_identity_invalid")
        if type(expected_revision) is not int or expected_revision < 1:
            raise ValueError("attention_ambient_load_revision_invalid")
        next_revision = expected_revision + 1
        previous = self.store.read_receipt(
            actor_id, kind=_AMBIENT_LOAD_KIND, key=f"{load_ref}:{next_revision}"
        )
        if previous is not None:
            if (previous.get("actor_id") == actor_id
                    and previous.get("load_ref") == load_ref
                    and previous.get("revision") == next_revision
                    and previous.get("status") == "resolved"
                    and previous.get("source_receipt_ref") == resolution_receipt_ref):
                return previous
            raise ValueError("attention_ambient_load_conflict")
        prior = self._read_ambient_load(actor_id, load_ref)
        if prior is None or prior["revision"] != expected_revision or prior["status"] != "active":
            raise ValueError("attention_ambient_load_revision_conflict")
        test_only = self._ambient_load_receipt_validator is None
        if test_only and self.test_bootstrap_policy is None:
            raise ValueError("attention_ambient_load_source_unverified")
        if (self._ambient_load_receipt_validator is not None
                and not self._ambient_load_receipt_validator(actor_id, prior["source_owner"], resolution_receipt_ref)):
            raise ValueError("attention_ambient_load_resolution_unverified")
        receipt = dict(actor_id=actor_id, load_ref=load_ref, source_owner=prior["source_owner"],
                       source_receipt_ref=resolution_receipt_ref, revision=next_revision,
                       status="resolved", load_amount=None, test_only=test_only)
        return self._write_ambient_receipt(receipt)

    def _write_ambient_receipt(self, receipt):
        key = f"{receipt['load_ref']}:{receipt['revision']}"
        with self.store.transaction():
            previous = self.store.read_receipt(receipt["actor_id"], kind=_AMBIENT_LOAD_KIND, key=key)
            if previous is not None and previous != receipt:
                raise ValueError("attention_ambient_load_conflict")
            if previous is not None:
                return previous
            current = self._read_ambient_load(receipt["actor_id"], receipt["load_ref"])
            if current is not None and current["revision"] + 1 != receipt["revision"]:
                raise ValueError("attention_ambient_load_revision_conflict")
            self.store.save_receipt(receipt["actor_id"], kind=_AMBIENT_LOAD_KIND, key=key, receipt=receipt)
            return receipt

    def _read_ambient_load(self, actor_id, load_ref):
        values = [value for value in self.store.list_receipts(actor_id, _AMBIENT_LOAD_KIND).values()
                  if value.get("load_ref") == load_ref]
        return max(values, key=lambda value: value["revision"], default=None)

    def _read_latest(self, actor_id, job_id):
        values = [item["reservation"] for item in self.store.list_receipts(actor_id, _RECEIPT_KIND).values()
                  if item.get("reservation", {}).get("job_id") == job_id]
        return max(values, key=lambda value: value["revision"], default=None)

    def _read_operation(self, actor_id, key):
        value = self.store.read_receipt(actor_id, kind=_RECEIPT_KIND, key=key)
        return value

    def _write_operation(self, actor_id, key, request, reservation, now):
        payload = dict(actor_id=actor_id, operation_key=key, request=request,
                       reservation=reservation, recorded_at=now)
        self.store.save_receipt(actor_id, kind=_RECEIPT_KIND, key=key, receipt=payload)

    @staticmethod
    def _validate_identity(actor_id, job_id=None, source_ref=None, profile_revision=None, policy_revision=None):
        values = (actor_id, job_id, source_ref, profile_revision, policy_revision)
        if any(value is not None and (type(value) is not str or not value) for value in values):
            raise ValueError("attention_identity_invalid")

    @staticmethod
    def _validate_time(now, expires_at):
        if (isinstance(now, bool) or isinstance(expires_at, bool)
                or not math.isfinite(now) or not math.isfinite(expires_at) or now >= expires_at):
            raise ValueError("attention_reservation_expired")

    @staticmethod
    def _digest(value):
        return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


__all__ = ["AttentionLedgerOwner", "AttentionTestBootstrapPolicy"]
