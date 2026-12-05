"""Siming-owned persistent records, separate from the disposable hot cache.

Two gaps motivated this module.  First, ``FairnessStateSnapshot``,
``InterventionCandidate`` and ``InterventionDecision`` were emitted as outputs and
never written anywhere, so a cycle could not be inspected after the fact.  Second,
cache keys had no single definition, so any future cache would have invented its
own spelling.

The cache here is deliberately in-process.  The spec places hot keys in Redis and
states they are never a replay source; until Redis exists, keeping the same key
vocabulary in a process-local store preserves the contract without pretending a
durability guarantee we cannot make.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
from hashlib import sha256
from pathlib import Path
from threading import RLock
from typing import Any, Iterable

from app.contracts.owner_fact_query import FactTypeValue, OwnerFactQuery
from app.models.authority_event import AuthorityEvent
from app.models.fact_type import FactType
from app.models.recovery_strategy import RecoveryStrategy
from app.models.siming_influence_contract import InfluenceKind, InfluenceReceipt, InfluenceRequest, InfluenceVerdict
from app.models.siming_narrative import NarrativeRoomState, NarrativeStateSnapshot
from app.models.siming_runtime_state import StateTreeSnapshot
from app.models.state_tree_checkpoint import StateTreeCheckpoint
from app.services.json_snapshot_store import JsonSnapshotStore
from app.models.siming_event import (
    FairnessStateSnapshot,
    InterventionCandidate,
    InterventionDecision,
)
from app.services.siming_snapshot_store import SimingSnapshotStore
from app.services.siming_global_situation import SimingGlobalSituationSnapshot
from app.services.state_tree_checkpoint_store import StateTreeCheckpointStore

CACHE_KEY_PREFIX = "paralls:siming:"
logger = logging.getLogger(__name__)

# The six persistent tables the spec freezes.  Names are part of the contract.
TABLE_FAIRNESS_SNAPSHOTS = "siming_fairness_snapshots"
TABLE_INTERVENTION_CANDIDATES = "siming_intervention_candidates"
TABLE_INTERVENTION_DECISIONS = "siming_intervention_decisions"
TABLE_INTERVENTION_AUDITS = "siming_intervention_audits"
TABLE_CHECKPOINTS = "siming_checkpoints"
TABLE_NARRATIVE_READ_MODELS = "siming_narrative_read_models"

TABLE_NAMES: tuple[str, ...] = (
    TABLE_FAIRNESS_SNAPSHOTS,
    TABLE_INTERVENTION_CANDIDATES,
    TABLE_INTERVENTION_DECISIONS,
    TABLE_INTERVENTION_AUDITS,
    TABLE_CHECKPOINTS,
    TABLE_NARRATIVE_READ_MODELS,
)

# Every table is room-scoped: the spec makes room isolation a core principle, so
# the index leads with room_id on the query path (room + tick).
_SCHEMA: tuple[str, ...] = tuple(
    f"CREATE TABLE IF NOT EXISTS {table} ("
    "sequence INTEGER PRIMARY KEY, "
    "id TEXT NOT NULL, "
    "room_id TEXT NOT NULL, "
    "sim_tick_ts INTEGER NOT NULL, "
    "world_ts INTEGER NOT NULL, "
    "payload TEXT NOT NULL, "
    "UNIQUE(room_id, id))"
    for table in TABLE_NAMES
) + tuple(
    f"CREATE INDEX IF NOT EXISTS {table}_room_tick "
    f"ON {table}(room_id, sim_tick_ts DESC, world_ts DESC)"
    for table in TABLE_NAMES
) + (
    "CREATE TABLE IF NOT EXISTS siming_influence_receipts ("
    "sequence INTEGER PRIMARY KEY, request_id TEXT NOT NULL UNIQUE, "
    "kind TEXT NOT NULL, room_id TEXT NOT NULL, source_system TEXT NOT NULL, "
    "initiator_id TEXT NOT NULL, verdict TEXT NOT NULL, reason TEXT, "
    "issued_at INTEGER NOT NULL, executed_at INTEGER NOT NULL, "
    "target_refs TEXT NOT NULL, accepted_target_refs TEXT NOT NULL, "
    "rejected_target_refs TEXT NOT NULL, authority_claim TEXT, payload TEXT)",
    "CREATE INDEX IF NOT EXISTS siming_influence_receipts_room_time "
    "ON siming_influence_receipts(room_id, executed_at DESC)",
    "CREATE INDEX IF NOT EXISTS siming_influence_receipts_kind_verdict "
    "ON siming_influence_receipts(kind, verdict, executed_at DESC)",
)

# The five hot key families the spec freezes.
def fairness_latest_key(room_id: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:fairness:latest"


def fairness_snapshot_key(room_id: str, snapshot_id: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:fairness:snapshot:{snapshot_id}"


def cooldown_state_key(room_id: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:cooldown:state"


def readmodel_latest_key(room_id: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:readmodel:latest"


def decision_recent_key(room_id: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:decision:recent"


def auditor_latest_key(room_id: str, auditor_name: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:auditor:{auditor_name}:latest"


def orchestrator_working_set_key(room_id: str) -> str:
    return f"{CACHE_KEY_PREFIX}room:{room_id}:orchestrator:working_set"


class SimingDataLayer:
    """司命产出的持久事实层；不持有 Owner 世界真相，不等同于热缓存。

    See docs/reference/phase1-siming/siming-data-layer-role.md.
    """

    def __init__(
        self,
        path: str | Path,
        *,
        snapshot_store: SimingSnapshotStore | JsonSnapshotStore | None = None,
        owner_fact_query: OwnerFactQuery | None = None,
        checkpoint_store: StateTreeCheckpointStore | None = None,
        checkpoint_interval: int = 100,
    ) -> None:
        if type(checkpoint_interval) is not int or checkpoint_interval < 1:
            raise ValueError("checkpoint_interval_invalid")
        self._checkpoint_store = checkpoint_store
        self._checkpoint_interval = checkpoint_interval
        self._checkpoint_counts: dict[tuple[str, str, str], int] = {}
        self._checkpoint_revisions: dict[str, int] = {}
        self._snapshot_store = (
            snapshot_store if snapshot_store is not None else SimingSnapshotStore()
        )
        self._owner_fact_query = owner_fact_query
        self._influence_lock = RLock()
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, check_same_thread=False)
        try:
            with self._connection:
                self._connection.execute("PRAGMA journal_mode=WAL")
                self._connection.execute("PRAGMA synchronous=FULL")
                for statement in _SCHEMA:
                    self._connection.execute(statement)
        except BaseException:
            self._connection.close()
            raise

    def close(self) -> None:
        self._connection.close()

    def record_influence_receipt(self, request: InfluenceRequest, receipt: InfluenceReceipt) -> None:
        if request.request_id != receipt.request_id:
            raise ValueError("influence_receipt_request_id_mismatch")
        # 完整快照保留 expires_at、关联标识及未来可选字段，索引列只服务查询。
        payload = json.dumps({"request": request.model_dump(mode="json"), "receipt": receipt.model_dump(mode="json")})
        with self._influence_lock, self._connection:
            self._connection.execute(
                "INSERT OR IGNORE INTO siming_influence_receipts "
                "(request_id, kind, room_id, source_system, initiator_id, verdict, reason, "
                "issued_at, executed_at, target_refs, accepted_target_refs, rejected_target_refs, authority_claim, payload) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (request.request_id, request.kind.value, request.room_id, request.source_system, request.initiator_id,
                 receipt.verdict.value, receipt.reason, request.issued_at,
                 receipt.executed_at if receipt.executed_at is not None else request.issued_at,
                 json.dumps(request.target_refs), json.dumps(receipt.accepted_target_refs),
                 json.dumps(receipt.rejected_target_refs), request.authority_claim, payload),
            )

    def get_influence_receipt(self, request_id: str) -> InfluenceReceipt | None:
        with self._influence_lock:
            row = self._connection.execute(
                "SELECT payload FROM siming_influence_receipts WHERE request_id=?", (request_id,),
            ).fetchone()
        return InfluenceReceipt.model_validate(json.loads(row[0])["receipt"]) if row else None

    def query_influence_receipts(
        self, *, room_id: str | None = None, kind: InfluenceKind | None = None,
        verdict: InfluenceVerdict | None = None, after_ts: int | None = None,
        before_ts: int | None = None, limit: int = 100,
    ) -> list[tuple[InfluenceRequest, InfluenceReceipt]]:
        if type(limit) is not int or limit < 0:
            raise ValueError("influence_receipt_limit_invalid")
        conditions = []
        parameters = []
        for clause, value in (("room_id=?", room_id), ("kind=?", kind), ("verdict=?", verdict),
                              ("executed_at>=?", after_ts), ("executed_at<=?", before_ts)):
            if value is not None:
                conditions.append(clause)
                parameters.append(value)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with self._influence_lock:
            rows = self._connection.execute(
                "SELECT payload FROM siming_influence_receipts" + where +
                " ORDER BY executed_at DESC, sequence DESC LIMIT ?", (*parameters, limit),
            ).fetchall()
        result = []
        for row in rows:
            saved = json.loads(row[0])
            result.append((InfluenceRequest.model_validate(saved["request"]), InfluenceReceipt.model_validate(saved["receipt"])))
        return result

    def _put(
        self,
        table: str,
        *,
        identifier: str,
        room_id: str,
        sim_tick_ts: int,
        world_ts: int,
        payload: str,
    ) -> None:
        with self._connection:
            self._connection.execute(
                f"INSERT INTO {table}(id,room_id,sim_tick_ts,world_ts,payload) "
                "VALUES (?,?,?,?,?) ON CONFLICT(room_id,id) DO UPDATE SET "
                "sim_tick_ts=excluded.sim_tick_ts, world_ts=excluded.world_ts, "
                "payload=excluded.payload",
                (identifier, room_id, sim_tick_ts, world_ts, payload),
            )

    def save_snapshot(self, snapshot: FairnessStateSnapshot, *, sim_tick_ts: int, world_ts: int) -> None:
        self._put(
            TABLE_FAIRNESS_SNAPSHOTS,
            identifier=snapshot.snapshot_id,
            room_id=snapshot.room_id,
            sim_tick_ts=sim_tick_ts,
            world_ts=world_ts,
            payload=snapshot.model_dump_json(),
        )

    def save_candidate(
        self, candidate: InterventionCandidate, *, room_id: str, sim_tick_ts: int, world_ts: int
    ) -> None:
        self._put(
            TABLE_INTERVENTION_CANDIDATES,
            identifier=candidate.candidate_id,
            room_id=room_id,
            sim_tick_ts=sim_tick_ts,
            world_ts=world_ts,
            payload=candidate.model_dump_json(),
        )

    def save_decision(
        self, decision: InterventionDecision, *, room_id: str, sim_tick_ts: int, world_ts: int
    ) -> None:
        self._put(
            TABLE_INTERVENTION_DECISIONS,
            identifier=decision.decision_id,
            room_id=room_id,
            sim_tick_ts=sim_tick_ts,
            world_ts=world_ts,
            payload=decision.model_dump_json(),
        )

    def latest_snapshot(self, room_id: str) -> FairnessStateSnapshot | None:
        row = self._connection.execute(
            f"SELECT payload FROM {TABLE_FAIRNESS_SNAPSHOTS} "
            "WHERE room_id=? ORDER BY sim_tick_ts DESC, world_ts DESC, sequence DESC LIMIT 1",
            (room_id,),
        ).fetchone()
        return FairnessStateSnapshot.model_validate_json(row[0]) if row else None

    def load_state_tree_snapshot(self, room_id: str, up_to_tick: int) -> dict:
        return self._checkpoint_at_tick(room_id, up_to_tick).scoped_state

    def load_global_situation_snapshot(self, room_id: str, up_to_tick: int) -> dict:
        return self._checkpoint_at_tick(room_id, up_to_tick).public_situation

    def load_narrative_snapshot(self, room_id: str, up_to_tick: int) -> dict:
        return self._checkpoint_at_tick(room_id, up_to_tick).narrative_state

    def _checkpoint_at_tick(self, room_id: str, up_to_tick: int) -> StateTreeCheckpoint:
        if type(up_to_tick) is not int or up_to_tick < 0:
            raise ValueError("checkpoint_tick_invalid")
        if self._checkpoint_store is None:
            raise NotImplementedError("Phase 2: checkpoint_store not configured")
        for checkpoint in reversed(self._checkpoint_store.list_all()):
            tree = checkpoint.scoped_state
            tick = tree.get("sim_tick_ts")
            if tree.get("room_id") == room_id and type(tick) is int and tick <= up_to_tick:
                return checkpoint
        raise ValueError(f"checkpoint_not_found: room={room_id} tick={up_to_tick}")

    @staticmethod
    def _dump_projections(tree, situation, narrative, room_state) -> dict:
        return {
            "world_ts": tree.world_ts,
            "scoped_state": tree.model_dump(mode="json"),
            "public_situation": situation.model_dump(mode="json"),
            "narrative_state": {"snapshot": narrative.model_dump(mode="json"),
                                "room_state": room_state.model_dump(mode="json")},
        }

    def record_projection(
        self, tree: StateTreeSnapshot, situation: SimingGlobalSituationSnapshot,
        narrative: NarrativeStateSnapshot, room_state: NarrativeRoomState,
    ) -> None:
        if self._checkpoint_store is None:
            return
        if room_state.revision <= self._checkpoint_revisions.get(tree.room_id, 0):
            return
        actor_ref = tree.character.summary.get("target_actor_id")
        if actor_ref:
            scope = (tree.room_id, tree.scene_id, str(actor_ref))
            count = self._checkpoint_counts.get(scope, 0) + 1
            if count >= self._checkpoint_interval:
                identity = sha256(json.dumps((*scope, tree.source_event_id, room_state.revision)).encode()).hexdigest()
                self._checkpoint_store.save(StateTreeCheckpoint(
                    checkpoint_id=f"checkpoint:{identity}",
                    actor_ref=str(actor_ref), scene_id=tree.scene_id,
                    event_count_since_last=count, created_at=time.time_ns(),
                    **self._dump_projections(tree, situation, narrative, room_state),
                ))
                self._checkpoint_counts.pop(scope, None)
            else:
                self._checkpoint_counts[scope] = count
        self._checkpoint_revisions[tree.room_id] = room_state.revision

    def catch_up_from_checkpoint(
        self, actor_ref: str, scene_id: str, checkpoint_id: str | None = None,
        incremental_events: list[AuthorityEvent] | None = None,
    ) -> StateTreeCheckpoint:
        """重建检查点投影，增量事件依调用方提供的日志顺序处理。"""
        if self._checkpoint_store is None:
            raise ValueError("checkpoint_store not configured")
        checkpoint = (self._checkpoint_store.get(checkpoint_id) if checkpoint_id is not None
                      else self._checkpoint_store.get_latest(actor_ref, scene_id))
        if checkpoint is None:
            raise ValueError(f"checkpoint_not_found: actor={actor_ref} scene={scene_id}")
        if (checkpoint.actor_ref, checkpoint.scene_id) != (actor_ref, scene_id):
            raise ValueError("checkpoint_scope_mismatch")
        if not incremental_events:
            return checkpoint

        from app.services.siming_runtime import SimingRuntime

        replay = SimingRuntime()
        replay._install_checkpoint_projections(checkpoint)
        room_id = checkpoint.scoped_state["room_id"]
        world_ts = checkpoint.world_ts
        seen = {checkpoint.scoped_state["source_event_id"]}
        for event in incremental_events:
            if (event.room_id != room_id or event.scene_id != scene_id
                    or event.producer_ts < world_ts or event.event_id in seen):
                continue
            if event.payload.get("target_actor_id") != actor_ref:
                continue
            seen.add(event.event_id)
            projections = replay._replay_checkpoint_event(event)
            if projections is not None:
                checkpoint = checkpoint.model_copy(update=self._dump_projections(*projections))
        return checkpoint

    def decisions_for_room(self, room_id: str) -> list[InterventionDecision]:
        rows = self._connection.execute(
            f"SELECT payload FROM {TABLE_INTERVENTION_DECISIONS} "
            "WHERE room_id=? ORDER BY sim_tick_ts, world_ts, sequence",
            (room_id,),
        ).fetchall()
        return [InterventionDecision.model_validate_json(row[0]) for row in rows]

    def restore(
        self,
        actor_ref: str,
        strategy: RecoveryStrategy,
        *,
        from_revision: int | None = None,
        to_revision: int | None = None,
        snapshot_id: str | None = None,
        incremental_events: list[AuthorityEvent] | None = None,
        scene_id: str | None = None,
        checkpoint_id: str | None = None,
        fact_types: Iterable[FactTypeValue] | None = None,
    ) -> dict[str, Any]:
        """按指定策略恢复事实投影，不安装运行时状态。"""
        checkpoint_options = (scene_id, checkpoint_id, incremental_events)
        if strategy == RecoveryStrategy.replay:
            if from_revision is None or to_revision is None:
                raise ValueError("replay_requires_from_to_revision")
            if any(value is not None for value in (snapshot_id, *checkpoint_options)):
                raise ValueError("replay_unexpected_parameters")
            state = self.replay_from_events(actor_ref, from_revision, to_revision, fact_types)
        elif strategy == RecoveryStrategy.snapshot:
            if snapshot_id is None:
                raise ValueError("snapshot_requires_snapshot_id")
            if any(value is not None for value in (from_revision, to_revision, fact_types, *checkpoint_options)):
                raise ValueError("snapshot_unexpected_parameters")
            state = self.load_from_snapshot(actor_ref, snapshot_id)
        elif strategy != RecoveryStrategy.catch_up:
            raise ValueError(f"unknown_strategy:{strategy}")
        elif snapshot_id is not None:
            if to_revision is None:
                raise ValueError("catch_up_requires_to_revision")
            if any(value is not None for value in (from_revision, fact_types, *checkpoint_options)):
                raise ValueError("snapshot_catch_up_unexpected_parameters")
            state = self.catch_up_from_snapshot(actor_ref, snapshot_id, to_revision)
        else:
            if scene_id is None and checkpoint_id is None:
                raise ValueError("catch_up_requires_snapshot_id_or_checkpoint")
            if scene_id is None:
                raise ValueError("checkpoint_catch_up_requires_scene_id")
            if any(value is not None for value in (from_revision, to_revision, fact_types)):
                raise ValueError("checkpoint_catch_up_unexpected_parameters")
            checkpoint = self.catch_up_from_checkpoint(actor_ref, scene_id, checkpoint_id, incremental_events)
            state = checkpoint.scoped_state.get("fact_projections", {})

        valid, errors = self.validate_recovery(actor_ref, state)
        if not valid:
            logger.warning("siming_recovery_incomplete actor=%s strategy=%s errors=%s", actor_ref, strategy, errors)
        return state

    def validate_recovery(
        self,
        actor_ref: str,
        recovered_state: dict[str, Any],
        *,
        required_fact_types: list[FactTypeValue | str] | None = None,
    ) -> tuple[bool, list[str]]:
        """校验指定角色的恢复结果形状与必需事实类型。"""
        if not isinstance(recovered_state, dict):
            return False, ["recovered_state_not_dict"]
        errors = [] if recovered_state else ["recovered_state_empty"]
        keys = (fact if isinstance(fact, str) else fact.value for fact in required_fact_types or ())
        missing = [key for key in keys if key not in recovered_state]
        if missing:
            errors.append(f"missing_fact_types:{','.join(missing)}")
        return not errors, errors

    def replay_from_events(
        self,
        actor_ref: str,
        from_revision: int,
        to_revision: int,
        fact_types: Iterable[FactTypeValue] | None = None,
    ) -> dict[str, Any]:
        if (
            type(from_revision) is not int
            or type(to_revision) is not int
            or from_revision < 0
            or to_revision < 0
        ):
            raise ValueError("siming_replay_revision_invalid")
        if from_revision > to_revision:
            return {}
        if self._owner_fact_query is None:
            raise ValueError("siming_owner_fact_query_required")
        requested_types = tuple(fact_types) if fact_types is not None else tuple(FactType)
        projections = self._owner_fact_query.query_facts(
            requested_types,
            actor_refs=[actor_ref],
            at_revision=to_revision,
        )
        state: dict[str, Any] = {}
        for projection in projections:
            if from_revision <= projection.revision <= to_revision:
                state[projection.fact_type.value] = dict(projection.payload)
        return state

    def load_from_snapshot(self, actor_ref: str, snapshot_id: str) -> dict[str, Any]:
        snapshot = self._snapshot_store.get(snapshot_id)
        if snapshot is None:
            raise ValueError(f"siming_snapshot_not_found:{snapshot_id}")
        if snapshot.actor_ref != actor_ref:
            raise ValueError("siming_snapshot_actor_mismatch")
        return dict(snapshot.fact_projections)

    def catch_up_from_snapshot(
        self, actor_ref: str, snapshot_id: str, to_revision: int
    ) -> dict[str, Any]:
        if type(to_revision) is not int or to_revision < 0:
            raise ValueError("siming_replay_revision_invalid")
        snapshot = self._snapshot_store.get(snapshot_id)
        if snapshot is None:
            raise ValueError(f"siming_snapshot_not_found:{snapshot_id}")
        if snapshot.actor_ref != actor_ref:
            raise ValueError("siming_snapshot_actor_mismatch")
        if snapshot.revision > to_revision:
            raise ValueError("siming_snapshot_ahead_of_target")
        state = dict(snapshot.fact_projections)
        if snapshot.revision < to_revision:
            state.update(self.replay_from_events(actor_ref, snapshot.revision + 1, to_revision))
        return state


class SimingHotCache:
    """Process-local stand-in for the Redis hot keys.

    Explicitly **not** a replay source: entries expire and are never consulted to
    reconstruct history, only to serve the latest value cheaply.
    """

    def __init__(self, *, clock=time.monotonic) -> None:
        self._clock = clock
        self._entries: dict[str, tuple[str, float | None]] = {}

    def put(self, key: str, value: object, *, ttl_seconds: float | None = None) -> None:
        encoded = json.dumps(value, sort_keys=True, default=str)
        expires_at = None if ttl_seconds is None else self._clock() + ttl_seconds
        self._entries[key] = (encoded, expires_at)

    def get(self, key: str) -> object | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        encoded, expires_at = entry
        if expires_at is not None and self._clock() >= expires_at:
            self._entries.pop(key, None)
            return None
        return json.loads(encoded)

    def invalidate(self, key: str) -> None:
        self._entries.pop(key, None)

    def keys(self) -> Iterable[str]:
        return tuple(self._entries)
