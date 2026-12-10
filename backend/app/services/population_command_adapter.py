from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.population_continuity.batch import PopulationOwnerBoundIntent, PopulationPlanner
from app.population_continuity.siming_contracts import (
    PopulationCadenceInput,
    PopulationProjection,
    PopulationReadSet,
)


class PopulationCommandAdapter:
    """Convert selected population requests into commands for domain authorities."""

    def convert_activation_to_command(
        self, candidate: PopulationProjection, cadence: PopulationCadenceInput
    ) -> GameplayCommandEnvelope:
        actor_ref = str(candidate.payload.get("actor_ref") or candidate.payload.get("profile_ref") or candidate.ref)
        return self._command(
            "population.activate_character", actor_ref, cadence, candidate.revision_vector,
            f"activation:{actor_ref}:{cadence.cadence_id}",
            {
                "candidate_ref": candidate.ref,
                "reason": candidate.payload.get("activation_reason") or candidate.payload.get("candidate_kind"),
                "scope": candidate.scope,
            },
        )

    def convert_owner_intent_to_command(
        self, intent: PopulationOwnerBoundIntent, cadence: PopulationCadenceInput
    ) -> GameplayCommandEnvelope:
        return self._command(
            "population.schedule_intent", intent.actor_ref, cadence, intent.source_revision_vector,
            f"intent:{cadence.cadence_id}:{intent.candidate_ref}",
            {
                "candidate_ref": intent.candidate_ref,
                "intent_kind": intent.intent_kind,
                "intent_payload": dict(intent.payload),
                "cadence": cadence.model_dump(mode="json"),
                "scope": intent.scope,
                "temporal_pins": dict(intent.temporal_pins),
            },
        )

    def convert_batch_plan_to_commands(self, read_set: PopulationReadSet) -> tuple[GameplayCommandEnvelope, ...]:
        report = PopulationPlanner().plan_population_cycle(read_set)
        projections = {projection.ref: projection for projection in read_set.projections}
        unique_commands = {}
        for candidate_ref in report.activation_candidates:
            command = self.convert_activation_to_command(projections[candidate_ref], read_set.cadence)
            unique_commands.setdefault(command.idempotency_key, command)
        for intent in report.owner_bound_intents:
            command = self.convert_owner_intent_to_command(intent, read_set.cadence)
            unique_commands[command.idempotency_key] = command
        return tuple(unique_commands.values())

    @staticmethod
    def _command(
        command_type: str,
        actor_ref: str,
        cadence: PopulationCadenceInput,
        revisions: dict[str, int],
        key: str,
        payload: dict[str, object],
    ) -> GameplayCommandEnvelope:
        return GameplayCommandEnvelope(
            command_id=key,
            command_type=command_type,
            command_version=1,
            principal_ref="world_runtime.cadence",
            actor_ref=actor_ref,
            project_ref=cadence.world_ref,
            idempotency_key=key,
            expected_revisions=dict(revisions),
            causation_id=f"event:population-cadence:{cadence.cadence_id}",
            correlation_id=cadence.cadence_id,
            source_ref=cadence.cadence_source_ref,
            submitted_at=str(cadence.window_end),
            payload={"batch_ref": cadence.cadence_id, **payload},
        )
