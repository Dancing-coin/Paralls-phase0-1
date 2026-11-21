from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass

from app.character_agent.models.attention import (
    AttentionLedgerSnapshot,
    AttentionReservation,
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
                 test_bootstrap_policy: AttentionTestBootstrapPolicy | None = None,
                 recovery_modifier_validator=None, recovery_tick_validator=None,
                 ambient_load_receipt_validator=None, work_receipt_validator=None):
        self.store = store
        self.registry = registry or CognitiveTaskCostRegistry.character_defaults()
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
        if self.test_bootstrap_policy is None:
            raise ValueError("attention_resource_values_unknown")
        if task_class not in self.test_bootstrap_policy.allowed_task_classes:
            raise ValueError("attention_test_task_class_not_allowed")
        if registration.base_cost is not None or registration.capacity_demand is not None:
            raise ValueError("attention_test_bootstrap_requires_unknown_cost")

        request = dict(actor_id=actor_id, job_id=job_id, source_ref=source_ref, task_class=task_class,
                       profile_revision=profile_revision, policy_revision=policy_revision,
                       priority=priority, effort=effort, expires_at=expires_at)
        operation_key = f"admit:{job_id}"
        with self.store.transaction():
            previous = self._read_operation(actor_id, operation_key)
            if previous is not None:
                if previous["request"] != request:
                    raise ValueError("attention_reservation_conflict")
                return previous["reservation"]
            if self._read_latest(actor_id, job_id) is not None:
                raise ValueError("attention_reservation_conflict")
            reservation = AttentionReservation(
                **request,
                receipt_id="attention:" + self._digest([actor_id, job_id]),
                revision=1,
                status="admitted_test_only",
                test_only=True,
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
            if now >= current["expires_at"] and not (operation == "release" and outcome == "expired"):
                raise ValueError("attention_reservation_expired")
            if operation == "release" and outcome == "expired" and now < current["expires_at"]:
                raise ValueError("attention_reservation_not_expired")
            status = outcome
            if operation == "release":
                status = outcome
            next_state = dict(current, revision=current["revision"] + 1, status=status,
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
        latest: dict[str, dict] = {}
        for value in self.store.list_receipts(actor_id, _RECEIPT_KIND).values():
            state = value.get("reservation")
            if not isinstance(state, dict):
                continue
            prior = latest.get(state["job_id"])
            if prior is None or state["revision"] > prior["revision"]:
                latest[state["job_id"]] = state
        active_count = sum(state["status"] in {"admitted_test_only", "partial"} for state in latest.values())
        reservations = self.store.list_receipts(actor_id, _RECEIPT_KIND)
        recovery_ticks = self.store.list_receipts(actor_id, "attention_recovery_tick")
        ambient_receipts = self.store.list_receipts(actor_id, _AMBIENT_LOAD_KIND)
        modifiers = self.store.list_receipts(actor_id, _RECOVERY_MODIFIER_KIND)
        revision = len(reservations) + len(recovery_ticks) + len(ambient_receipts) + len(modifiers)
        ambient = {}
        for value in self.store.list_receipts(actor_id, _AMBIENT_LOAD_KIND).values():
            previous = ambient.get(value["load_ref"])
            if previous is None or value["revision"] > previous["revision"]:
                ambient[value["load_ref"]] = value
        return AttentionLedgerSnapshot(actor_id=actor_id, revision=revision,
            recovery_revision=max((item["revision"] for item in recovery_ticks.values()), default=0),
            active_reservation_count=active_count,
            ambient_load_refs=tuple(sorted(ref for ref, value in ambient.items() if value["status"] == "active")),
        ).model_dump(mode="json")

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
        if (self._recovery_tick_validator is not None
                and not self._recovery_tick_validator(
                    actor_id, tick_id, source_kind, game_time_start, game_time_end)):
            raise ValueError("attention_recovery_source_unverified")
        modifiers = []
        for ref in modifier_refs:
            modifier = self.store.read_receipt(actor_id, kind=_RECOVERY_MODIFIER_KIND, key=ref)
            if (modifier is None or modifier["actor_id"] != actor_id
                    or game_time_start < modifier["effective_from"]
                    or (modifier["effective_until"] is not None
                        and game_time_end > modifier["effective_until"])):
                raise ValueError("attention_recovery_modifier_invalid")
            modifiers.append(modifier)
        if len(modifiers) > 1:
            raise ValueError("attention_recovery_modifier_combination_unknown")
        receipt = dict(actor_id=actor_id, tick_id=tick_id, source_kind=source_kind,
                       game_time_start=game_time_start, game_time_end=game_time_end,
                       expected_revision=expected_revision, revision=expected_revision + 1,
                       modifier_refs=list(modifier_refs),
                       effective_recovery_multiplier=modifiers[0]["multiplier"] if modifiers else None,
                       recovered_amount=None, energy_status="unknown", test_only=test_only)
        with self.store.transaction():
            previous = self.store.read_receipt(actor_id, kind="attention_recovery_tick", key=tick_id)
            if previous is not None:
                if previous != receipt:
                    raise ValueError("attention_recovery_tick_conflict")
                return previous
            recovery_receipts = self.store.list_receipts(actor_id, "attention_recovery_tick")
            latest_revision = max((item["revision"] for item in recovery_receipts.values()), default=0)
            if expected_revision != latest_revision:
                raise ValueError("attention_recovery_revision_conflict")
            latest_end = max((item["game_time_end"] for item in recovery_receipts.values()), default=None)
            if latest_end is not None and game_time_start < latest_end:
                raise ValueError("attention_recovery_tick_order_conflict")
            self.store.save_receipt(actor_id, kind="attention_recovery_tick", key=tick_id, receipt=receipt)
            return receipt

    def recover(self, *, actor_id, now):
        """Reopens durable state and expires reservations past their pinned deadline."""
        if isinstance(now, bool) or not math.isfinite(now):
            raise ValueError("attention_recovery_time_invalid")
        latest: dict[str, dict] = {}
        for value in self.store.list_receipts(actor_id, _RECEIPT_KIND).values():
            state = value.get("reservation")
            if not isinstance(state, dict):
                continue
            prior = latest.get(state["job_id"])
            if prior is None or state["revision"] > prior["revision"]:
                latest[state["job_id"]] = state
        for job_id, state in latest.items():
            if state["status"] in {"admitted_test_only", "partial"} and now >= state["expires_at"]:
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
