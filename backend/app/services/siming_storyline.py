from app.models.siming_runtime_state import (
    NarrativeObligation,
    NarrativeObligationLedgerSnapshot,
    StateTreeSnapshot,
    StorylineMarker,
    StorylineStateSnapshot,
)


class InMemoryStorylineState:
    def __init__(self) -> None:
        self._latest_snapshot: StorylineStateSnapshot | None = None
        self._phases: dict[str, str] = {}

    def update_from_state_tree(self, state_tree: StateTreeSnapshot) -> StorylineStateSnapshot:
        snapshot = self.plan_from_state_tree(state_tree)
        self.install_snapshot(snapshot)
        return snapshot

    def install_snapshot(self, snapshot: StorylineStateSnapshot) -> None:
        self._latest_snapshot = snapshot
        self._phases[snapshot.room_id] = snapshot.active_phase

    def plan_from_state_tree(self, state_tree: StateTreeSnapshot) -> StorylineStateSnapshot:
        markers: list[StorylineMarker] = []
        if self._has_complete_visibility_surface(state_tree):
            markers.append(
                StorylineMarker(
                    marker_id=f"marker:{state_tree.snapshot_id}:information_visibility",
                    marker_type="information_visibility",
                    status="active",
                    entity_refs=[state_tree.environment.node_id, state_tree.character.node_id],
                    reason="Established environment state has an eligible character visibility surface.",
                    established_fact_id=str(state_tree.environment.summary["established_fact_id"]),
                )
            )
        action = self._action_marker(state_tree)
        if action is not None:
            markers.append(action)
        storyline = StorylineStateSnapshot(
            snapshot_id=f"storyline:{state_tree.snapshot_id}",
            schema_version=1,
            producer_system="siming.storyline",
            room_id=state_tree.room_id,
            world_ts=state_tree.world_ts,
            sim_tick_ts=state_tree.sim_tick_ts,
            causation_id=state_tree.causation_id,
            correlation_id=state_tree.correlation_id,
            active_phase=self._compute_active_phase(state_tree),
            markers=markers,
        )
        return storyline

    @property
    def latest_snapshot(self) -> StorylineStateSnapshot | None:
        return self._latest_snapshot

    def _action_marker(self, tree: StateTreeSnapshot) -> StorylineMarker | None:
        if tree.environment.status != "fresh" or tree.character.status != "fresh":
            return None
        character = tree.character.summary
        actor = character.get("target_actor_id")
        if not actor or character.get("is_alive") is not True or character.get("can_act") is False:
            return None
        environment = tree.environment.summary
        if environment.get("hostile_unit_count", 0) > 0:
            if character.get("health", 1.0) <= 0.1:
                return None
            kind = "conflict"
            refs = environment.get("hostile_unit_refs", [])
            reason = "Detected rising conflict requiring character response."
        elif environment.get("interactive_objects"):
            kind = "opportunity"
            refs = environment.get("interactive_object_refs", [])
            reason = "Detected explorable opportunity for active character."
        else:
            return None
        return StorylineMarker(
            marker_id=f"marker:{tree.snapshot_id}:{kind}",
            marker_type=kind,
            status="active",
            entity_refs=[actor, *refs],
            reason=reason,
        )

    def _compute_active_phase(self, tree: StateTreeSnapshot) -> str:
        previous = self._phases.get(tree.room_id, "setup")
        environment = tree.environment.summary if tree.environment.status == "fresh" else {}
        character = tree.character.summary if tree.character.status == "fresh" else {}
        if previous == "epilogue" or character.get("is_alive") is False or environment.get("conflict_resolved"):
            return "epilogue"
        if previous == "resolution" or character.get("health", 1.0) <= 0.1 or environment.get("goal_near"):
            return "resolution"
        if previous == "rising" or environment.get("hostile_unit_count", 0) > 0 or environment.get("interactive_objects"):
            return "rising"
        if previous == "pressure" or str(environment.get("established_fact_id") or "").strip():
            return "pressure"
        return "setup"

    def _has_complete_visibility_surface(self, state_tree: StateTreeSnapshot) -> bool:
        established_fact_id = state_tree.environment.summary.get("established_fact_id")
        if established_fact_id is None:
            return False

        normalized_fact_id = str(established_fact_id).strip()
        return (
            state_tree.environment.status == "fresh"
            and state_tree.character.status == "fresh"
            and bool(normalized_fact_id)
        )


class InMemoryNarrativeObligationLedger:
    def __init__(self) -> None:
        self._latest_snapshot: NarrativeObligationLedgerSnapshot | None = None

    def update_from_storyline(
        self,
        storyline: StorylineStateSnapshot,
    ) -> NarrativeObligationLedgerSnapshot:
        snapshot = self.plan_from_storyline(storyline)
        self.install_snapshot(snapshot)
        return snapshot

    def install_snapshot(self, snapshot: NarrativeObligationLedgerSnapshot) -> None:
        self._latest_snapshot = snapshot

    def plan_from_storyline(
        self,
        storyline: StorylineStateSnapshot,
    ) -> NarrativeObligationLedgerSnapshot:
        obligations = []
        for marker in storyline.markers:
            if marker.status not in {"active", "stalled"}:
                continue
            actor_ref = None
            if marker.marker_type == "information_visibility":
                obligation_type = "unresolved_reveal"
            elif marker.marker_type in {"opportunity", "conflict"} and marker.entity_refs and marker.entity_refs[0]:
                obligation_type = "open_opportunity" if marker.marker_type == "opportunity" else "rising_conflict"
                actor_ref = marker.entity_refs[0]
            else:
                continue
            obligations.append(NarrativeObligation(
                obligation_id=f"obligation:{marker.marker_id}",
                source_ref=marker.marker_id,
                obligation_type=obligation_type,
                status="open",
                reason=marker.reason,
                established_fact_id=marker.established_fact_id,
                actor_ref=actor_ref,
            ))
        ledger = NarrativeObligationLedgerSnapshot(
            ledger_id=f"ledger:{storyline.snapshot_id}",
            schema_version=1,
            producer_system="siming.obligation",
            room_id=storyline.room_id,
            world_ts=storyline.world_ts,
            sim_tick_ts=storyline.sim_tick_ts,
            causation_id=storyline.causation_id,
            correlation_id=storyline.correlation_id,
            obligations=obligations,
        )
        return ledger

    @property
    def latest_snapshot(self) -> NarrativeObligationLedgerSnapshot | None:
        return self._latest_snapshot
