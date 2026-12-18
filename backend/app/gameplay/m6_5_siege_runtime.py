"""Production dispatch wiring for M6-5 siege commands."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType
from typing import Callable

from app.gameplay.event_store import GameplayEventStore
from app.gameplay.facility_integrity_runtime import FacilityIntegrityAuthority
from app.gameplay.facility_gate_layered_runtime import FacilityGateLayeredAuthority
from app.gameplay.impact_gate_obligation import rebuild_impact_gate_obligations
from app.gameplay.fact_type_registry import FactTypeRegistry
from app.gameplay.l5_pipeline import Pipeline
from app.gameplay.information_runtime import (
    INFORMATION_KNOWLEDGE_FACT_TYPE,
    INFORMATION_REPORT_EVENT,
    INFORMATION_REPORT_FACT_TYPE,
    INFORMATION_REPORT_PRINCIPAL,
    InformationAuthority,
    InformationReportPublicationResult,
    SiegeReportPublicationReceipt,
)
from app.gameplay.information_resolver_runtime import INFORMATION_RESOLVER_HANDLERS
from app.gameplay.reference_data_runtime import ReferenceDataAuthority
from app.gameplay.owner_runtime_base import replay_duplicate
from app.gameplay.read_as import GameplayReadAs
from app.gameplay.l5_dispatch_runtime import (
    L5ReactionDispatcher,
    TriggeredGameplayCommand,
    TrustedGameplayCommandGateway,
)
from app.gameplay.models import AppendBatchResult, AtomicEventBatch, GameplayEvent
from app.gameplay.morale_refold_runtime import (
    MoraleRefoldAuthority,
    calculate_morale_percentage,
)
from app.gameplay.place_passability_runtime import (
    PlacePassabilityAssessment,
    PlacePassabilityAuthority,
)
from app.gameplay.pool_runtime import PoolDefinition, PoolThreshold
from app.config import FacilityGateProfileSettings
from app.gameplay.siege_physical_input_runtime import (
    GATE_IMPACT_INPUT_EVENT,
    GATE_IMPACT_INPUT_EVENT_V2,
    PRESENCE_ASSESSMENT_INPUT_EVENT,
    PRESENCE_ASSESSMENT_INPUT_EVENT_V2,
    GateImpactReceipt,
    GateImpactReceiptV2,
    PresenceAssessmentReceipt,
    PresenceAssessmentReceiptV2,
    SiegePhysicalInputAuthority,
)
from app.gameplay.rule_pack_validator import LoadedPack, load_pack
from app.gameplay.package_migration_runtime import PackageArchive, PackageRef


M6_5_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_morale_presence_1_0_5"
M6_5_LEGACY_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_morale_presence"
FACILITY_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_facility"
FACILITY_V1_0_1_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_facility_1_0_1"
FACILITY_V1_0_2_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_facility_1_0_2"
INFORMATION_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_information"
INFORMATION_OWNER_PACK = Path(__file__).resolve().parents[3] / "packs" / "county_siege_information_2_1_0"
REFERENCE_DATA_PACK = Path(__file__).resolve().parents[3] / "packs" / "reference_data_2_0_0"
OWNERSHIP_BOND_PACK = Path(__file__).resolve().parents[3] / "packs" / "ownership_bonds_2_0_0"
MORALE_OWNER_DOMAINS = {
    "Morale": "morale",
    "Presence": "presence",
}
M6_5_OWNER_DOMAINS = {
    **MORALE_OWNER_DOMAINS,
    "Production": "facility_impact",
}
INFORMATION_DELIVERY_EVENT_TYPE = "gameplay.social.delivery_recorded@2"
DEFAULT_MORALE_DEFINITIONS = MappingProxyType({
    ("organization:garrison:east@1", "role:garrison-defender@1"): PoolDefinition(
        fact_type="fact:unit:garrison-east:morale",
        lower=Decimal("0"),
        upper=Decimal("100"),
        initial=Decimal("100"),
        aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    ),
})
PlaceResolver = Callable[
    [str, GameplayEvent], PlacePassabilityAssessment | None
]


def _resolve_facility_gate_impact(inputs: Mapping[str, object], _params: Mapping[str, object]):
    fact_type = inputs["fact_type"]
    current_value = Decimal(str(inputs["current_value"]))
    lower_bound = Decimal(str(inputs["lower_bound"]))
    remaining_damage = Decimal(str(inputs["remaining_damage"]))
    applied = min(max(current_value - lower_bound, Decimal(0)), remaining_damage)
    return {
        "fact_type": fact_type,
        "applied": format(applied, "f"),
        "next_value": format(current_value - applied, "f"),
        "remaining_damage": format(remaining_damage - applied, "f"),
    }


def _resolve_presence_assessment(inputs: Mapping[str, object], _params: Mapping[str, object]):
    return {"state": inputs["state"], "source_event_ids": inputs["source_event_ids"]}


def _resolve_morale_refold(inputs: Mapping[str, object], params: Mapping[str, object]):
    value = calculate_morale_percentage(
        inputs["living_count"], inputs["member_count"], params["decimal_places"],
    )
    return {"value": format(value, f'.{params["decimal_places"]}f')}


M6_5_RESOLVER_HANDLERS = {
    "facility_gate_impact@1": _resolve_facility_gate_impact,
    "presence_assessment@1": _resolve_presence_assessment,
    "morale_refold@1": _resolve_morale_refold,
    **INFORMATION_RESOLVER_HANDLERS,
}


def load_information_owner_pack() -> LoadedPack:
    return load_pack(
        INFORMATION_OWNER_PACK,
        handlers=M6_5_RESOLVER_HANDLERS,
        parent_packs={("reference_data", "2.0.0"): REFERENCE_DATA_PACK},
        owner_domains={"Information": "information"},
        command_fact_outputs={
            "information.publish_siege_report": {INFORMATION_REPORT_FACT_TYPE},
            "information.update_knowledge": {INFORMATION_KNOWLEDGE_FACT_TYPE},
        },
    )


def morale_refold_fact_outputs(registry: FactTypeRegistry) -> set[str]:
    return {fact.fact_type_id for fact in registry.facts.values() if fact.owner_ref == "Morale"} or {
        definition.fact_type for definition in DEFAULT_MORALE_DEFINITIONS.values()
    }


def _morale_definitions_from_pack(
    pack: LoadedPack,
) -> Mapping[tuple[str, str], PoolDefinition]:
    morale_facts = [fact for fact in pack.registry.facts.values() if fact.owner_ref == "Morale"]
    if not morale_facts and pack.pack_id == "county_siege_morale_presence" and pack.version in ("1.0.0", "1.0.1"):
        return {}
    if len(morale_facts) != 1 or morale_facts[0].primitive != "pool":
        raise ValueError("m6_5_morale_fact_binding_invalid")

    fact = morale_facts[0]
    fact_type = fact.fact_type_id
    model = pack.registry.models.get(fact.refold_model_ref)
    owner = pack.registry.owner_declarations.get(fact.owner_ref)
    if (
        model is None
        or owner is None
        or model.model_ref not in owner.resolvers
        or model.owner_ref != fact.owner_ref
    ):
        raise ValueError("m6_5_morale_resolver_binding_invalid")
    if (
        model.writes_fact_types != (fact_type,)
        or model.output_schema != "morale_refold_output@1"
    ):
        raise ValueError("m6_5_morale_resolver_output_invalid")
    if model.input_schema != "morale_refold_input@1" or set(model.reads) != {"living_count", "member_count"}:
        raise ValueError("m6_5_morale_resolver_input_invalid")

    params = model.params
    pool = pack.pool_defs[fact_type]
    aggregations = [
        spec for spec in pack.aggregation_models.values()
        if spec.get("refold_model_ref") == model.model_ref
    ]
    if len(aggregations) != 1 or "casualty" not in aggregations[0].get("refold_triggers", ()):
        raise ValueError("m6_5_morale_aggregation_binding_invalid")
    aggregation = aggregations[0]
    thresholds = tuple(
        PoolThreshold(
            threshold["state"],
            Decimal(str(threshold["enter_below"])),
            Decimal(str(threshold["exit_above"])),
        )
        for threshold in pool["hysteresis"]
    )
    integration = pool["integration"]
    return {
        (params["organization_ref"], params["role_ref"]): PoolDefinition(
            fact_type=fact_type,
            lower=Decimal(str(pool["bound_lower"])),
            upper=Decimal(str(pool["bound_upper"])),
            initial=Decimal(str(pool["initial"])),
            rate_per_tick=Decimal(str(integration.get("rate_per_tick", "0"))),
            thresholds=thresholds,
            aggregation_mode=aggregation["mode"],
            refold_model_ref=aggregation["refold_model_ref"],
        ),
    }


def build_facility_integrity_authority(
    *,
    store: GameplayEventStore,
    profiles: tuple[FacilityGateProfileSettings, ...],
) -> FacilityIntegrityAuthority | None:
    if not profiles:
        return None
    return FacilityIntegrityAuthority(
        store=store,
        definitions={
            profile.gate_ref: PoolDefinition(
                fact_type=FacilityIntegrityAuthority.fact_type_for(profile.gate_ref),
                lower=profile.integrity_lower,
                upper=profile.integrity_upper,
                initial=profile.integrity_initial,
                thresholds=(PoolThreshold(
                    "breach",
                    profile.breach_threshold,
                    profile.breach_reset_threshold,
                ),),
            )
            for profile in profiles
        },
        impact_profiles={
            profile.gate_ref: profile.impact_deltas
            for profile in profiles
        },
    )


def facility_gate_profiles_from_pack(
    pack: LoadedPack,
) -> tuple[FacilityGateProfileSettings, ...]:
    profiles = []
    for gate_ref, declaration in pack.facility_gate_profiles.items():
        integrity = pack.pool_defs[declaration["integrity_fact_type"]]
        durability = pack.pool_defs[declaration["durability_fact_type"]]
        latch_durability = pack.pool_defs[declaration["latch_durability_fact_type"]]
        breach = next(
            threshold for threshold in integrity["hysteresis"]
            if threshold["state"] == "breach"
        )
        profiles.append(FacilityGateProfileSettings.model_validate({
            "gate_ref": gate_ref,
            "integrity_lower": integrity["bound_lower"],
            "integrity_upper": integrity["bound_upper"],
            "integrity_initial": integrity["initial"],
            "breach_threshold": breach["enter_below"],
            "breach_reset_threshold": breach["exit_above"],
            "impact_deltas": declaration["impact_deltas"],
            "durability_lower": durability["bound_lower"],
            "durability_upper": durability["bound_upper"],
            "durability_initial": durability["initial"],
            "latch_durability_lower": latch_durability["bound_lower"],
            "latch_durability_upper": latch_durability["bound_upper"],
            "latch_durability_initial": latch_durability["initial"],
        }))
    return tuple(profiles)


def load_m6_5_package(
    package_archive: PackageArchive | None = None,
    package_refs: Mapping[str, PackageRef] | None = None,
) -> LoadedPack:
    if (package_archive is None) != (package_refs is None):
        raise ValueError("m6_5_package_consumer_configuration_incomplete")
    if package_archive is None:
        return load_pack(
            M6_5_PACK,
            handlers=M6_5_RESOLVER_HANDLERS,
            parent_packs={
                ("county_siege_facility", "1.0.1"): FACILITY_V1_0_1_PACK,
                ("county_siege_facility", "1.0.2"): FACILITY_V1_0_2_PACK,
            },
            owner_domains=M6_5_OWNER_DOMAINS,
            command_fact_outputs={
                "morale.refold": morale_refold_fact_outputs,
                "presence.reevaluate": {"place:gate-03:passability"},
            },
        )
    assert package_refs is not None
    morale_ref = package_refs.get("morale_presence")
    if not isinstance(morale_ref, PackageRef):
        raise ValueError("m6_5_package_consumer_package_refs_missing")
    return package_archive.resolve(morale_ref)


def build_facility_gate_layered_authority(
    *,
    store: GameplayEventStore,
    profiles: tuple[FacilityGateProfileSettings, ...],
) -> FacilityGateLayeredAuthority | None:
    layered_profiles = tuple(
        profile for profile in profiles if profile.durability_lower is not None
    )
    if not layered_profiles:
        return None
    definitions: dict[str, dict[str, PoolDefinition]] = {}
    impact_magnitudes: dict[str, dict[str, Decimal]] = {}
    for profile in layered_profiles:
        definitions[profile.gate_ref] = {
            FacilityGateLayeredAuthority.fact_type_for(profile.gate_ref, "durability"):
                PoolDefinition(
                    fact_type=FacilityGateLayeredAuthority.fact_type_for(profile.gate_ref, "durability"),
                    lower=profile.durability_lower,
                    upper=profile.durability_upper,
                    initial=profile.durability_initial,
                ),
            FacilityGateLayeredAuthority.fact_type_for(profile.gate_ref, "latch-durability"):
                PoolDefinition(
                    fact_type=FacilityGateLayeredAuthority.fact_type_for(profile.gate_ref, "latch-durability"),
                    lower=profile.latch_durability_lower,
                    upper=profile.latch_durability_upper,
                    initial=profile.latch_durability_initial,
                ),
            FacilityGateLayeredAuthority.fact_type_for(profile.gate_ref, "integrity"):
                PoolDefinition(
                    fact_type=FacilityGateLayeredAuthority.fact_type_for(profile.gate_ref, "integrity"),
                    lower=profile.integrity_lower,
                    upper=profile.integrity_upper,
                    initial=profile.integrity_initial,
                    thresholds=(PoolThreshold(
                        "breach",
                        profile.breach_threshold,
                        profile.breach_reset_threshold,
                    ),),
                ),
        }
        impact_magnitudes[profile.gate_ref] = {
            impact_kind_ref: -delta
            for impact_kind_ref, delta in profile.impact_deltas.items()
        }
    return FacilityGateLayeredAuthority(
        store=store,
        definitions=definitions,
        impact_magnitudes=impact_magnitudes,
    )


@dataclass(frozen=True)
class M6_5SiegeRuntime:
    morale: MoraleRefoldAuthority
    presence: PlacePassabilityAuthority
    dispatcher: L5ReactionDispatcher
    physical_inputs: SiegePhysicalInputAuthority
    facility: FacilityIntegrityAuthority | None
    layered_facility: FacilityGateLayeredAuthority | None
    information: InformationAuthority
    reference_data: ReferenceDataAuthority
    read_as: GameplayReadAs
    impact_pipeline: Pipeline | None
    impact_registry: FactTypeRegistry
    world_ref: str | None = None
    world_tick_provider: Callable[[], int | None] | None = None

    def impact_gate_obligations(self):
        return rebuild_impact_gate_obligations(self.physical_inputs.store())

    def after_transaction_dispatched(
        self, transaction: AtomicEventBatch
    ) -> tuple[object, ...]:
        return self.dispatcher.after_transaction_dispatched(transaction)

    def publish_siege_report(
        self, receipt: SiegeReportPublicationReceipt,
    ) -> InformationReportPublicationResult:
        world_now = self.world_tick_provider() if self.world_tick_provider is not None else None
        return self.information.publish_siege_report(receipt=receipt, world_now=world_now)

    def record_gate_impact(self, receipt: GateImpactReceipt):
        prior_event = self.physical_inputs.gate_impact_event(
            authority_ref=receipt.authority_ref,
            receipt_id=receipt.receipt_id,
        )
        event_time = self._event_time_for_input(prior_event)
        evidence = self.physical_inputs.record_gate_impact(
            receipt, event_time=event_time,
        )
        if not evidence.committed or self.facility is None:
            return evidence, None
        result = self.facility.apply_signed_impact(
            input_authority=self.physical_inputs,
            authority_ref=receipt.authority_ref,
            receipt_id=receipt.receipt_id,
        )
        return evidence, result

    def record_gate_impact_v2(self, receipt: GateImpactReceiptV2):
        prior_event = self.physical_inputs.gate_impact_event_v2(
            authority_ref=receipt.authority_ref,
            receipt_id=receipt.receipt_id,
        )
        event_time = self._event_time_for_input(prior_event)
        evidence = self.physical_inputs.record_gate_impact_v2(
            receipt, event_time=event_time,
        )
        if not evidence.committed:
            return evidence, None, ()
        impact_event = self.physical_inputs.store().get_event(evidence.committed_event_ids[0])
        if self.impact_pipeline is not None:
            self._bind_impact_pipeline(impact_event)
        if self.layered_facility is None:
            return evidence, None, ()
        result = self.layered_facility.apply_signed_impact(
            input_authority=self.physical_inputs,
            authority_ref=receipt.authority_ref,
            receipt_id=receipt.receipt_id,
            resolver=(
                self._resolve_facility_layer
                if self.impact_pipeline is not None else None
            ),
        )
        transaction = self.physical_inputs.store().get_transaction(result.transaction_id)
        dispatch_results = (
            self.dispatcher.after_transaction_dispatched(transaction)
            if result.committed and transaction is not None
            else ()
        )
        return evidence, result, dispatch_results

    def _resolve_facility_layer(
        self, *, fact_type: str, current_value: Decimal, lower_bound: Decimal,
        remaining_damage: Decimal,
    ) -> Mapping[str, str]:
        step = next(
            step for step in self.impact_pipeline.steps
            if step.fact_type_pattern == fact_type
        )
        return self.impact_registry.evaluate(step.resolver, {
            "fact_type": fact_type,
            "current_value": format(current_value, "f"),
            "lower_bound": format(lower_bound, "f"),
            "remaining_damage": format(remaining_damage, "f"),
        })

    def _bind_impact_pipeline(self, impact_event: GameplayEvent) -> Mapping[str, int]:
        if self.impact_pipeline is None:
            raise ValueError("m6_5_impact_pipeline_missing")
        obligation = next(
            item for item in rebuild_impact_gate_obligations(self.physical_inputs.store())
            if item.obligation_id == f"impact_gate:{impact_event.event_id}"
        )
        revision_vector = dict(obligation.input_revision_vector)
        return self.impact_pipeline.bind_inputs(
            scopes=(obligation.gate_ref,) * len(self.impact_pipeline.steps),
            revision_vectors=(revision_vector,) * len(self.impact_pipeline.steps),
        )

    def record_presence_assessment(self, receipt: PresenceAssessmentReceipt | PresenceAssessmentReceiptV2):
        prior_event = self.physical_inputs.presence_assessment_event(
            authority_ref=receipt.authority_ref,
            receipt_id=receipt.receipt_id,
        )
        event_time = self._event_time_for_input(prior_event)
        evidence = self.physical_inputs.record_presence_assessment(
            receipt, event_time=event_time,
        )
        if not evidence.committed:
            return evidence, None
        resolver_plan = None
        if isinstance(receipt, PresenceAssessmentReceiptV2):
            input_event = self.physical_inputs.store().get_event(evidence.committed_event_ids[0])
            if self.impact_pipeline is None:
                resolver_plan = {
                    "state": receipt.state,
                    "source_event_ids": (receipt.impact_event_id, input_event.event_id),
                }
            else:
                impact_event = self.physical_inputs.store().get_event(receipt.impact_event_id)
                self._bind_impact_pipeline(impact_event)
                resolver_plan = self._resolve_presence_assessment(
                    receipt=receipt,
                    input_event=input_event,
                )
        committed = self.presence.commit_signed_assessment(
            input_authority=self.physical_inputs,
            authority_ref=receipt.authority_ref,
            receipt_id=receipt.receipt_id,
            resolver_plan=resolver_plan,
        )
        return evidence, committed

    def _event_time_for_input(self, prior_event: GameplayEvent | None) -> int | None:
        if prior_event is not None:
            return prior_event.event_time
        return self.world_tick_provider() if self.world_tick_provider is not None else None

    def _resolve_presence_assessment(
        self,
        *,
        receipt: PresenceAssessmentReceiptV2,
        input_event: GameplayEvent,
    ) -> Mapping[str, object]:
        fact_type = self.presence.stream_id(receipt.gate_ref).replace(
            "place:", "fact:place:", 1,
        )
        step = next(
            step for step in self.impact_pipeline.steps
            if step.fact_type_pattern == fact_type
        )
        return self.impact_registry.evaluate(step.resolver, {
            "state": receipt.state,
            "source_event_ids": [receipt.impact_event_id, input_event.event_id],
        })

    def recover_physical_input_obligations(
        self,
    ) -> tuple[tuple[str, AppendBatchResult], ...]:
        """Reconcile domain commits from durable signed inputs and owner receipts."""
        results: list[tuple[str, AppendBatchResult]] = []
        if self.facility is not None:
            for event in self.physical_inputs.store().read_events(
                event_type=GATE_IMPACT_INPUT_EVENT,
            ):
                receipt = GateImpactReceipt.model_validate(event.payload["receipt"])
                result = self.facility.apply_signed_impact(
                    input_authority=self.physical_inputs,
                    authority_ref=receipt.authority_ref,
                    receipt_id=receipt.receipt_id,
                )
                results.append((event.event_id, result))

        if self.layered_facility is not None:
            for event in self.physical_inputs.store().read_events(
                event_type=GATE_IMPACT_INPUT_EVENT_V2,
            ):
                receipt = GateImpactReceiptV2.model_validate(event.payload["receipt"])
                if self.impact_pipeline is not None:
                    self._bind_impact_pipeline(event)
                result = self.layered_facility.apply_signed_impact(
                    input_authority=self.physical_inputs,
                    authority_ref=receipt.authority_ref,
                    receipt_id=receipt.receipt_id,
                    resolver=(
                        self._resolve_facility_layer
                        if self.impact_pipeline is not None else None
                    ),
                )
                transaction = self.physical_inputs.store().get_transaction(result.transaction_id)
                if result.committed and transaction is not None:
                    self.dispatcher.after_transaction_dispatched(transaction)
                results.append((event.event_id, result))

        assessment_events = {
            PRESENCE_ASSESSMENT_INPUT_EVENT: PresenceAssessmentReceipt,
            PRESENCE_ASSESSMENT_INPUT_EVENT_V2: PresenceAssessmentReceiptV2,
        }
        assessment_input_events = (
            event
            for event_type in assessment_events
            for event in self.physical_inputs.store().read_events(event_type=event_type)
        )
        for event in sorted(assessment_input_events, key=lambda item: item.global_sequence):
            receipt_model = assessment_events.get(event.event_type)
            if receipt_model is None:
                continue
            receipt = receipt_model.model_validate(event.payload["receipt"])
            _, result = self.record_presence_assessment(receipt)
            results.append((event.event_id, result))
        return tuple(results)


def build_m6_5_siege_runtime(
    *,
    store: GameplayEventStore,
    morale_definitions: Mapping[tuple[str, str], PoolDefinition],
    presence_resolver: PlaceResolver | None = None,
    evidence_event_principals: Mapping[str, str] | None = None,
    physical_authority_secrets: Mapping[str, str] | None = None,
    facility: FacilityIntegrityAuthority | None = None,
    layered_facility: FacilityGateLayeredAuthority | None = None,
    information_report_authority_secrets: Mapping[str, str] | None = None,
    reference_data_authority_secrets: Mapping[str, str] | None = None,
    world_tick_provider: Callable[[], int | None] | None = None,
    package_archive: PackageArchive | None = None,
    package_refs: Mapping[str, PackageRef] | None = None,
    world_ref: str | None = None,
) -> M6_5SiegeRuntime:
    if (facility is not None and facility.store is not store) or (
        layered_facility is not None and layered_facility.store is not store
    ):
        raise ValueError("m6_5_siege_facility_store_mismatch")
    if world_ref is not None and (not isinstance(world_ref, str) or not world_ref.strip()):
        raise ValueError("m6_5_siege_world_ref_invalid")
    physical_inputs = SiegePhysicalInputAuthority(
        store=store,
        authority_secrets=physical_authority_secrets or {},
        evidence_event_principals={
            **(evidence_event_principals or {}),
            "gameplay.facility.gate_impact_input_received":
                "authority:siege:physical-input",
            GATE_IMPACT_INPUT_EVENT_V2: "authority:siege:physical-input",
        },
    )
    presence = PlacePassabilityAuthority(
        store=store,
        resolver=presence_resolver,
        evidence_event_principals=evidence_event_principals,
    )
    pack = load_m6_5_package(package_archive, package_refs)
    information_ref = None if package_refs is None else package_refs.get("information")
    if package_refs is not None and not isinstance(information_ref, PackageRef):
        raise ValueError("m6_5_package_consumer_package_refs_missing")
    package_morale_definitions = _morale_definitions_from_pack(pack)
    morale_resolver = calculate_morale_percentage
    if package_morale_definitions:
        morale_definitions = package_morale_definitions
        definition, = morale_definitions.values()
        model_ref = definition.refold_model_ref

        def resolve_declared_morale(living_count: int, member_count: int) -> Decimal:
            output = pack.registry.evaluate(
                model_ref, {"living_count": living_count, "member_count": member_count},
            )
            return Decimal(output["value"])

        morale_resolver = resolve_declared_morale
    morale = MoraleRefoldAuthority(
        store=store,
        definitions=morale_definitions,
        refold_resolver=morale_resolver,
    )
    command_outputs = {
        "morale.refold": {definition.fact_type for definition in morale_definitions.values()},
        "presence.reevaluate": {presence.stream_id("gate-03")},
    }
    impact_pipeline = pack.pipelines.get("impact_gate")
    information_outputs = {
        "information.update_knowledge": {INFORMATION_KNOWLEDGE_FACT_TYPE},
    }
    if package_archive is None:
        information_pack = load_information_owner_pack()
    else:
        information_pack = package_archive.resolve(information_ref)
    information = InformationAuthority(
        store=store,
        report_authority_secrets=information_report_authority_secrets,
        resolver_registry=information_pack.registry,
    )
    reference_data = ReferenceDataAuthority(
        store=store,
        authority_secrets=reference_data_authority_secrets,
    )
    if package_archive is None:
        ownership_bond_pack = load_pack(
            OWNERSHIP_BOND_PACK,
            handlers={},
            owner_domains={"Ownership": "ownership"},
        )
    else:
        ownership_bond_ref = package_refs.get("ownership_bonds")
        if not isinstance(ownership_bond_ref, PackageRef):
            raise ValueError("m6_5_package_consumer_package_refs_missing")
        ownership_bond_pack = package_archive.resolve(ownership_bond_ref)
    all_command_outputs = {**command_outputs, **information_outputs}
    gateway = TrustedGameplayCommandGateway(
        handlers={
            "morale.refold": lambda command: morale.refold_after_casualty(
                death_event_id=command.trigger_event.event_id,
            ),
            "presence.reevaluate": lambda command: presence.commit_assessment(
                gate_ref=str(command.target["scope"]),
                breach_event_id=command.trigger_event.event_id,
                expected_revision=store.get_stream_head(
                    presence.stream_id(str(command.target["scope"]))
                ),
                event_time=command.trigger_event.event_time,
            ),
            "information.update_knowledge": lambda command: information.update_from_delivery(
                delivery=command.trigger_event,
                world_now=_required_world_tick(world_tick_provider),
                command_id=command.command_id,
                idempotency_key=command.idempotency_key,
                correlation_id=command.correlation_id,
            ),
        },
        command_fact_outputs=all_command_outputs,
    )
    dispatcher = L5ReactionDispatcher(
        reactions=tuple(pack.reactions.values()) + tuple(information_pack.reactions.values()),
        gateway=gateway,
        fact_type_for=lambda event: _fact_type_for(event, store=store),
        conditions={"facility_breach@1": _is_breach_entry},
    )
    return M6_5SiegeRuntime(
        morale=morale,
        presence=presence,
        dispatcher=dispatcher,
        physical_inputs=physical_inputs,
        facility=facility,
        layered_facility=layered_facility,
        information=information,
        reference_data=reference_data,
        read_as=GameplayReadAs(
            authority=information,
            registry=FactTypeRegistry(
                facts={
                    **pack.registry.facts,
                    **information_pack.registry.facts,
                    **ownership_bond_pack.registry.facts,
                },
                models={
                    **pack.registry.models,
                    **information_pack.registry.models,
                    **ownership_bond_pack.registry.models,
                },
                machines={
                    **pack.registry.machines,
                    **information_pack.registry.machines,
                    **ownership_bond_pack.registry.machines,
                },
                owner_declarations={
                    **pack.registry.owner_declarations,
                    **information_pack.registry.owner_declarations,
                    **ownership_bond_pack.registry.owner_declarations,
                },
            ),
            morale=morale,
            presence=presence,
            ownership_store=store,
        ),
        impact_pipeline=impact_pipeline,
        impact_registry=pack.registry,
        world_ref=world_ref,
        world_tick_provider=world_tick_provider,
    )


def _fact_type_for(
    event: GameplayEvent,
    *,
    store: GameplayEventStore,
) -> str | None:
    if event.event_type == INFORMATION_DELIVERY_EVENT_TYPE:
        payload = event.payload
        source_event_id = payload.get("source_event_id")
        source_stream_id = payload.get("source_stream_id")
        source_revision = payload.get("source_revision")
        recipient_ref = payload.get("recipient_ref")
        try:
            source = store.get_event(source_event_id) if isinstance(source_event_id, str) else None
        except KeyError:
            source = None
        source_receipt_valid = False
        if source is not None:
            try:
                transaction = store.get_transaction(source.transaction_id)
                if (
                    transaction is not None
                    and transaction.idempotency_record.principal_ref
                    == INFORMATION_REPORT_PRINCIPAL
                ):
                    result = replay_duplicate(
                        store,
                        principal=INFORMATION_REPORT_PRINCIPAL,
                        idempotency_key=transaction.idempotency_record.idempotency_key,
                        payload_digest=transaction.idempotency_record.payload_digest,
                        error_factory=ValueError,
                        missing_result_code="report_replay_missing_result",
                        transaction_mismatch_code="report_replay_transaction_mismatch",
                        event_count_mismatch_code="report_replay_event_count_mismatch",
                        event_missing_code="report_replay_event_missing",
                        expected_event_types=(INFORMATION_REPORT_EVENT,),
                    )
                    source_receipt_valid = (
                        result is not None
                        and source.event_id in result.committed_event_ids
                    )
            except (KeyError, TypeError, ValueError):
                source_receipt_valid = False
        if (
            source is not None
            and source_receipt_valid
            and source.event_type == INFORMATION_REPORT_EVENT
            and source.schema_version == 1
            and source.stream_id == source_stream_id
            and source.stream_revision == source_revision
            and source.payload.get("fact_type") == INFORMATION_REPORT_FACT_TYPE
            and isinstance(recipient_ref, str)
            and source.payload.get("recipient_ref") == recipient_ref
            and source.visibility_policy == f"actor:{recipient_ref}"
        ):
            return INFORMATION_REPORT_FACT_TYPE
        return None
    fact_type = event.payload.get("fact_type")
    if isinstance(fact_type, str):
        return fact_type
    actor_ref = event.payload.get("actor_ref")
    if event.event_type == "gameplay.character.life_state_changed" and isinstance(actor_ref, str):
        return f"fact:character:{actor_ref}:lifestate"
    return None


def _required_world_tick(provider: Callable[[], int | None] | None) -> int:
    world_tick = provider() if provider is not None else None
    if type(world_tick) is not int or world_tick < 0:
        raise ValueError("information_world_clock_unavailable")
    return world_tick


def _is_breach_entry(event: GameplayEvent) -> bool:
    return (
        event.payload.get("threshold_ref") == "breach"
        and event.payload.get("direction") == "enter"
    )
