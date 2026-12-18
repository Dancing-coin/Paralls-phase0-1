from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from urllib.parse import unquote

from app.gameplay.fact_type_registry import FactTypeRegistry
from app.gameplay.information_runtime import (
    INFORMATION_KNOWLEDGE_FACT_TYPE,
    INFORMATION_KNOWLEDGE_EVENT_TYPE,
    INFORMATION_REPORT_EVENT,
    INFORMATION_REPORT_FACT_TYPE,
    InformationAuthority,
)
from app.gameplay.morale_refold_runtime import MoraleRefoldAuthority
from app.gameplay.organization_qualification_runtime import qualification_at
from app.gameplay.ownership_event_schema import OWNERSHIP_BOND_EVENT_TYPES
from app.gameplay.ownership_runtime import (
    OwnershipProjector,
    OwnershipRuntimeError,
    bond_fact_type_id,
)
from app.gameplay.pool_event_schema import POOL_EVENT_TYPES
from app.gameplay.place_passability_runtime import PlacePassabilityAuthority


_RECIPIENT_SELECTOR = "recipient_of(subject)"
_INFORMATION_READS = {
    INFORMATION_REPORT_FACT_TYPE: (INFORMATION_REPORT_EVENT, "report_ref"),
    INFORMATION_KNOWLEDGE_FACT_TYPE: (INFORMATION_KNOWLEDGE_EVENT_TYPE, "report_event_id"),
}
_MORALE_SELECTOR = "faction:zhaoling-garrison"
_PRESENCE_FACT_TYPE = "fact:place:gate-03:passability"
_PRESENCE_EVENT = "gameplay.presence.place_passability_changed"


class GameplayReadAsError(ValueError):
    pass


@dataclass(frozen=True)
class ScopedFact:
    fact_type_ref: str
    value: Mapping[str, object]
    source_owner_ref: str
    source_revision: int
    event_time: int
    known_time: int
    freshness: int
    confidence: str


@dataclass(frozen=True)
class ScopedProjection:
    principal_ref: str
    as_of_tick: int
    facts: tuple[ScopedFact, ...]


class GameplayReadAs:
    """Principal-facing gameplay reads for FactTypes with verified readers."""

    def __init__(
        self,
        *,
        authority: InformationAuthority,
        registry: FactTypeRegistry,
        morale: MoraleRefoldAuthority | None = None,
        presence: PlacePassabilityAuthority | None = None,
        ownership_store=None,
    ) -> None:
        self._authority = authority
        self._registry = registry
        self._morale = morale
        self._presence = presence
        self._ownership_store = ownership_store

    def read_as(
        self,
        *,
        principal: str,
        scope: Mapping[str, str],
        as_of_tick: int,
        fact_types: Sequence[str],
        authoritative_tick: int | None = None,
    ) -> ScopedProjection:
        if (not isinstance(principal, str) or not principal.startswith("character:")
                or len(principal) > 160 or type(as_of_tick) is not int or as_of_tick < 0
                or not isinstance(scope, Mapping)
                or not isinstance(fact_types, (list, tuple)) or not fact_types
                or any(not isinstance(fact_type, str) for fact_type in fact_types)
                or len(set(fact_types)) != len(fact_types)):
            raise GameplayReadAsError("read_as_input_invalid")

        required_scope = set()
        facts = []
        information_reads = set()
        morale_reads = set()
        presence_reads = set()
        ownership_bond_reads: dict[str, str] = {}
        for fact_type_ref in fact_types:
            declaration = self._registry.facts.get(fact_type_ref)
            bond_scope = _ownership_bond_scope(fact_type_ref)
            if declaration is None and bond_scope is not None:
                matching = {
                    instance.fact_type.fact_type_id: instance.fact_type
                    for event_type in OWNERSHIP_BOND_EVENT_TYPES
                    if (instance := self._registry.resolve_event_fact_type(
                        event_type=event_type,
                        schema_version=1,
                        stream_id=fact_type_ref,
                        payload={},
                    )) is not None
                }
                if len(matching) == 1:
                    declaration = next(iter(matching.values()))
            if declaration is None:
                if bond_scope is not None:
                    raise GameplayReadAsError("read_as_fact_type_mapping_invalid")
                raise GameplayReadAsError("read_as_fact_type_unknown")
            _require_supported_visibility_models(declaration.visibility)
            if bond_scope is not None:
                if (declaration.owner_ref != "Ownership"
                        or declaration.primitive != "bond"
                        or declaration.event_schema_ref != "ownership.bond@1"
                        or declaration.visibility.get("class") != "private"
                        or tuple(declaration.visibility.get("learnable_by", ())) != ("bond_party",)):
                    raise GameplayReadAsError("read_as_qualification_unavailable")
                if any(
                    declaration not in self._registry.fact_types_for_event(event_type, 1)
                    for event_type in OWNERSHIP_BOND_EVENT_TYPES
                ):
                    raise GameplayReadAsError("read_as_fact_type_mapping_invalid")
                ownership_bond_reads[fact_type_ref] = bond_scope
                continue
            if declaration.visibility.get("class") in {"secret", "debug_only"}:
                raise GameplayReadAsError("read_as_visibility_forbidden")
            information_read = _INFORMATION_READS.get(fact_type_ref)
            if information_read is not None:
                event_type, scope_key = information_read
                if (declaration.owner_ref != "Information"
                        or declaration.visibility.get("class") != "private"
                        or tuple(declaration.visibility.get("learnable_by", ())) != (_RECIPIENT_SELECTOR,)):
                    raise GameplayReadAsError("read_as_qualification_unavailable")
                if declaration not in self._registry.fact_types_for_event(event_type, 1):
                    raise GameplayReadAsError("read_as_fact_type_mapping_invalid")
                information_reads.add(fact_type_ref)
                required_scope.add(scope_key)
                continue

            if fact_type_ref == _PRESENCE_FACT_TYPE and self._presence is not None:
                if (declaration.owner_ref != "Presence"
                        or declaration.primitive != "place"
                        or declaration.event_schema_ref != "place@v1"
                        or declaration.visibility.get("class") != "faction"
                        or tuple(declaration.visibility.get("learnable_by", ())) != (_MORALE_SELECTOR,)):
                    raise GameplayReadAsError("read_as_qualification_unavailable")
                if declaration not in self._registry.fact_types_for_event(_PRESENCE_EVENT, 1):
                    raise GameplayReadAsError("read_as_fact_type_mapping_invalid")
                presence_reads.add(fact_type_ref)
                required_scope.update({"organization_ref", "place_ref"})
                continue

            if self._morale is None or declaration.owner_ref != "Morale":
                raise GameplayReadAsError("read_as_fact_type_reader_unavailable")
            if (declaration.primitive != "pool"
                    or declaration.event_schema_ref != "gameplay.pool@1"
                    or declaration.visibility.get("class") != "faction"
                    or tuple(declaration.visibility.get("learnable_by", ())) != (_MORALE_SELECTOR,)):
                raise GameplayReadAsError("read_as_qualification_unavailable")
            if any(
                declaration not in self._registry.fact_types_for_event(event_type, 1)
                for event_type in POOL_EVENT_TYPES
            ):
                raise GameplayReadAsError("read_as_fact_type_mapping_invalid")
            morale_reads.add(fact_type_ref)
            required_scope.update({"organization_ref", "role_ref"})

        if morale_reads or INFORMATION_KNOWLEDGE_FACT_TYPE in information_reads:
            report = self._registry.facts.get(INFORMATION_REPORT_FACT_TYPE)
            if report is None:
                raise GameplayReadAsError("read_as_fact_type_unknown")
            _require_supported_visibility_models(report.visibility)
            if (report.owner_ref != "Information"
                    or report.visibility.get("class") != "private"
                    or tuple(report.visibility.get("learnable_by", ())) != (_RECIPIENT_SELECTOR,)):
                raise GameplayReadAsError("read_as_qualification_unavailable")
            if report not in self._registry.fact_types_for_event(INFORMATION_REPORT_EVENT, 1):
                raise GameplayReadAsError("read_as_fact_type_mapping_invalid")

        if (set(scope) != required_scope
                or any(not isinstance(value, str) or not value for value in scope.values())):
            raise GameplayReadAsError("read_as_scope_invalid")
        if presence_reads and scope["place_ref"] != "gate-03":
            raise GameplayReadAsError("read_as_scope_invalid")
        if (morale_reads or presence_reads) and (
            type(authoritative_tick) is not int
            or authoritative_tick < 0
            or as_of_tick > authoritative_tick
        ):
            raise GameplayReadAsError("read_as_scope_invalid")
        if ownership_bond_reads and (
            self._ownership_store is None
            or type(authoritative_tick) is not int
            or authoritative_tick < 0
            or as_of_tick > authoritative_tick
        ):
            raise GameplayReadAsError("read_as_scope_invalid")

        all_events = self._ownership_store.read_events() if ownership_bond_reads else ()

        for fact_type_ref in fact_types:
            if fact_type_ref in ownership_bond_reads:
                scope_ref = ownership_bond_reads[fact_type_ref]
                legacy_scope_events = [
                    event for event in all_events
                    if event.stream_id == "gameplay:ownership"
                    and event.event_type in OWNERSHIP_BOND_EVENT_TYPES
                    and event.payload.get("scope") == scope_ref
                ]
                if any("world_tick" not in event.payload for event in legacy_scope_events):
                    continue
                historical_events = []
                for event in all_events:
                    if event.stream_id == "gameplay:ownership" and event.event_type in {
                        *OWNERSHIP_BOND_EVENT_TYPES,
                        "gameplay.ownership.right_granted",
                        "gameplay.ownership.right_transferred",
                    }:
                        if (event.event_type in OWNERSHIP_BOND_EVENT_TYPES
                                and event.payload.get("scope") == scope_ref
                                and event.payload["world_tick"] > as_of_tick):
                            continue
                        historical_events.append(event)
                    elif (event.stream_id == fact_type_ref
                          and event.event_type in OWNERSHIP_BOND_EVENT_TYPES):
                        event_tick = event.payload.get("world_tick")
                        if (type(event_tick) is not int or event_tick < 0):
                            raise GameplayReadAsError("read_as_fact_type_mapping_invalid")
                        if event_tick <= as_of_tick:
                            historical_events.append(event)
                projection = OwnershipProjector().rebuild(historical_events)
                for bond in projection.bonds.values():
                    if (bond.status != "active"
                            or bond.scope != scope_ref
                            or principal not in (bond.subject_ref, bond.target_ref)
                            or bond.term_expires_at is not None and bond.term_expires_at <= as_of_tick):
                        continue
                    source_event = self._ownership_store.get_event(bond.source_event_id)
                    event_time = source_event.payload.get("world_tick")
                    if type(event_time) is not int:
                        continue
                    facts.append(ScopedFact(
                        fact_type_ref=fact_type_ref,
                        value={
                            "bond_ref": bond.bond_ref,
                            "subject_ref": bond.subject_ref,
                            "target_ref": bond.target_ref,
                            "bond_type": bond.bond_type,
                            "scope": bond.scope,
                            "term_expires_at": bond.term_expires_at,
                            "attributes": dict(bond.attributes),
                            "status": bond.status,
                        },
                        source_owner_ref="Ownership",
                        source_revision=projection.source_revision_vector.get(fact_type_ref, 0),
                        event_time=event_time,
                        known_time=event_time,
                        freshness=max(0, as_of_tick - event_time),
                        confidence="full",
                    ))
                continue
            if fact_type_ref in information_reads and fact_type_ref == INFORMATION_REPORT_FACT_TYPE:
                view = self._authority.read_report_for_recipient(
                    recipient_ref=principal,
                    report_ref=scope["report_ref"],
                    as_of_tick=as_of_tick,
                )
            elif fact_type_ref in information_reads:
                view = self._authority.read_knowledge_for_recipient(
                    recipient_ref=principal,
                    report_event_id=scope["report_event_id"],
                    as_of_tick=as_of_tick,
                )
            elif fact_type_ref in morale_reads:
                if self._morale.fact_type_for_scope(scope["organization_ref"], scope["role_ref"]) != fact_type_ref:
                    continue
                qualification = qualification_at(
                    self._morale.store,
                    organization_ref=scope["organization_ref"],
                    subject_ref=principal,
                    selector=_MORALE_SELECTOR,
                    as_of_tick=as_of_tick,
                    authoritative_tick=authoritative_tick,
                )
                if qualification.status != "allowed":
                    continue
                for source_event in reversed(self._morale.store.read_stream(fact_type_ref)):
                    report = self._authority.read_report_for_source(
                        recipient_ref=principal,
                        source_event_id=source_event.event_id,
                        as_of_tick=as_of_tick,
                    )
                    if report is None:
                        continue
                    historical = self._morale.projection_at(
                        fact_type_ref,
                        organization_ref=scope["organization_ref"],
                        role_ref=scope["role_ref"],
                        as_of_tick=as_of_tick,
                        source_revision=source_event.stream_revision,
                    )
                    if historical is None:
                        continue
                    projection, event_time, source_revision_vector = historical
                    if (projection.source_revision != source_event.stream_revision
                            or event_time != source_event.event_time):
                        continue
                    value = {
                        "organization_ref": scope["organization_ref"],
                        "role_ref": scope["role_ref"],
                        "value": format(projection.value, "f"),
                        "source_revision_vector": source_revision_vector,
                    }
                    facts.append(ScopedFact(
                        fact_type_ref=fact_type_ref,
                        value=value,
                        source_owner_ref="Morale",
                        source_revision=projection.source_revision,
                        event_time=event_time,
                        known_time=report.known_time,
                        freshness=max(0, as_of_tick - report.known_time),
                        confidence="full",
                    ))
                    break
                continue
            elif fact_type_ref in presence_reads:
                qualification = qualification_at(
                    self._presence.store,
                    organization_ref=scope["organization_ref"],
                    subject_ref=principal,
                    selector=_MORALE_SELECTOR,
                    as_of_tick=as_of_tick,
                    authoritative_tick=authoritative_tick,
                )
                if qualification.status != "allowed":
                    continue
                historical = self._presence.state_at(scope["place_ref"], as_of_tick)
                if historical is None or historical[0] == "unknown" or historical[2] == 0:
                    continue
                state, event_time, source_revision = historical
                facts.append(ScopedFact(
                    fact_type_ref=fact_type_ref,
                    value={"place_ref": scope["place_ref"], "state": state},
                    source_owner_ref="Presence",
                    source_revision=source_revision,
                    event_time=event_time,
                    known_time=event_time,
                    freshness=max(0, as_of_tick - event_time),
                    confidence="full",
                ))
                continue
            if view is not None:
                facts.append(ScopedFact(
                    fact_type_ref=fact_type_ref,
                    value=asdict(view),
                    source_owner_ref=view.source_owner_ref,
                    source_revision=view.source_revision,
                    event_time=view.event_time,
                    known_time=view.known_time,
                    freshness=view.freshness,
                    confidence="full",
                ))

        return ScopedProjection(principal_ref=principal, as_of_tick=as_of_tick, facts=tuple(facts))


def _require_supported_visibility_models(visibility: Mapping[str, object]) -> None:
    if any(visibility.get(key) is not None for key in (
        "delay", "delay_model", "distortion", "distortion_model",
    )):
        raise GameplayReadAsError("read_as_visibility_model_unavailable")


def _ownership_bond_scope(fact_type_ref: str) -> str | None:
    prefix = "fact:ownership:s-"
    suffix = ":bonds"
    if not fact_type_ref.startswith(prefix) or not fact_type_ref.endswith(suffix):
        return None
    encoded_scope = fact_type_ref[len(prefix):-len(suffix)]
    try:
        scope = unquote(encoded_scope, errors="strict")
    except UnicodeDecodeError:
        raise GameplayReadAsError("read_as_scope_invalid") from None
    try:
        canonical_ref = bond_fact_type_id(scope)
    except OwnershipRuntimeError:
        raise GameplayReadAsError("read_as_scope_invalid") from None
    if canonical_ref != fact_type_ref:
        raise GameplayReadAsError("read_as_scope_invalid")
    return scope
