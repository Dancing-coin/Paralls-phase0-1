"""Fact and pure-model registrations for the opt-in credential reference slice."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
import heapq
import re
from types import MappingProxyType
from typing import Any


REGISTERED_OWNER_IDS = frozenset({
    "Body",
    "Equipment",
    "Inventory",
    "Ownership",
    "Production",
    "Morale",
    "Presence",
    "LifeState",
    "Survival",
    "Status",
    "Transport",
    "Population",
    "Command",
    "Organization",
    "Government",
    "Information",
    "Economy",
    "Social",
    "Politics",
    "Territory",
    "Objective",
    "Campaign",
    "Credential",  # Legacy pack identifier; not a v2 domain Owner.
})
REGISTERED_FACT_TYPE_PRIMITIVES = frozenset({"pool", "machine", "holdings", "bond", "process", "place"})
_PURE_RESOLVER_CAPABILITIES = ("restricted_inputs", "versioned_params")


@dataclass(frozen=True)
class ResolverCapabilityRegistration:
    allowed_capabilities: tuple[str, ...]
    purity_reviewed: bool


REGISTERED_PURE_RESOLVERS = MappingProxyType({
    resolver_ref: ResolverCapabilityRegistration(_PURE_RESOLVER_CAPABILITIES, True)
    for resolver_ref in (
        "credential_command@1",
        "facility_gate_impact@1",
        "presence_assessment@1",
        "morale_refold@1",
        "information_report_publication@1",
        "information_knowledge_update@1",
        "information_dataset_lifecycle@1",
    )
})
BUILT_IN_FACT_TYPE_INVARIANTS = MappingProxyType({
    "pool": frozenset({"P1", "P2", "P3", "P4", "P5", "P6", "P7"}),
    "machine": frozenset({"M1", "M2", "M3", "M4", "M5"}),
    "holdings": frozenset({"H1", "H2", "H3", "H4", "H5"}),
    "bond": frozenset({"B1", "B2", "B3", "B4", "B5", "B6", "B7"}),
    "process": frozenset({"R1", "R2", "R3", "R4", "R5", "R6"}),
    "place": frozenset({"L1", "L2", "L3", "L4", "L5"}),
})
_FACT_TYPE_DOMAIN_PATTERN = re.compile(r"^[a-z_]{2,24}$")
_FACT_TYPE_NAME_PATTERN = re.compile(r"^[a-z0-9_-]{2,48}$")
_FACT_TYPE_FIELD_PRIMITIVES = {
    "aggregation": {"pool", "holdings"},
    "refold_model_ref": {"pool", "holdings"},
    "state_set_ref": {"machine"},
    "bond_types": {"bond"},
    "place_kind": {"place"},
}
_SELECTOR_REFERENCE_PATTERN = re.compile(r"^[^\s()]+$")
_FACT_TYPE_PATTERN_SEGMENT = re.compile(r"^[a-z0-9_-]{1,48}$")


def incompatible_fact_type_fields(spec: Mapping[str, Any]) -> set[str]:
    primitive = spec.get("primitive")
    return {
        field for field, allowed_primitives in _FACT_TYPE_FIELD_PRIMITIVES.items()
        if field in spec and primitive not in allowed_primitives
    }


@dataclass(frozen=True)
class OwnerDeclaration:
    owner_id: str
    kind: str
    domain: str
    writes: tuple[str, ...]
    denies: tuple[str, ...]
    invariants: tuple[str, ...]
    commands: tuple[str, ...]
    resolvers: tuple[str, ...]
    reads: tuple[str, ...]
    default_scope: str
    host: str


@dataclass(frozen=True)
class OwnerNativeSubdomain:
    owner_id: str
    domain: str
    writes: tuple[str, ...]
    resolvers: tuple[str, ...]


REGISTERED_OWNER_DECLARATIONS = MappingProxyType({
    "Ownership": OwnerDeclaration(
        owner_id="Ownership",
        kind="stewarded",
        domain="ownership",
        writes=("fact:ownership:*:bonds",),
        denies=(
            "fact:inventory:*:*",
            "fact:pool:*:*",
            "fact:machine:*:*",
            "fact:place:*:*",
        ),
        invariants=(
            "inv_transfer_needs_authority",
            "inv_distinct_rights_coexist",
        ),
        commands=(),
        resolvers=(),
        reads=("fact:organization:*:*", "fact:inventory:*:*"),
        default_scope="world",
        host="paralls",
    ),
    "Morale": OwnerDeclaration(
        owner_id="Morale",
        kind="native",
        domain="morale",
        writes=("fact:unit:*:morale",),
        denies=(
            "fact:organization:*:roster",
            "fact:character:*:lifestate",
            "fact:place:*:passability",
            "fact:facility:*:integrity",
        ),
        invariants=("MORALE_D8_NARROW@1",),
        commands=("morale.refold",),
        resolvers=("morale_refold@1",),
        reads=("fact:organization:*:roster", "fact:character:*:lifestate"),
        default_scope="garrison",
        host="paralls",
    ),
    "LifeState": OwnerDeclaration(
        owner_id="LifeState",
        kind="stewarded",
        domain="lifestate",
        writes=("fact:character:*:lifestate",),
        denies=("fact:character:*:health", "fact:presence:*:*"),
        invariants=("inv_death_requires_basis", "inv_health_zero_not_dead"),
        commands=(),
        resolvers=(),
        reads=("fact:character:*:health",),
        default_scope="character",
        host="paralls",
    ),
    "Information": OwnerDeclaration(
        owner_id="Information",
        kind="native",
        domain="information",
        writes=(
            "fact:information:siege:report",
            "fact:information:siege:report_knowledge",
            "fact:information:*:dataset_status",
        ),
        denies=("fact:social:*:delivery", "fact:place:*:passability"),
        invariants=(
            "information.report_source_pinned@1",
            "information.knowledge_after_delivery@1",
            "information.dataset_lifecycle@1",
        ),
        commands=(
            "information.publish_siege_report",
            "information.update_knowledge",
            "information.register_dataset",
            "information.correct_dataset",
            "information.revoke_dataset",
        ),
        resolvers=(
            "information_report_publication@1",
            "information_knowledge_update@1",
            "information_dataset_lifecycle@1",
        ),
        reads=("fact:social:*:delivery", "fact:information:*:*"),
        default_scope="authority",
        host="paralls",
    ),
})


REGISTERED_OWNER_NATIVE_SUBDOMAINS = MappingProxyType({
    ("Ownership", "credential_reference"): OwnerNativeSubdomain(
        owner_id="Ownership",
        domain="credential_reference",
        writes=("fact:credential:*:link",),
        resolvers=("credential_command@1",),
    ),
    ("Production", "facility_impact"): OwnerNativeSubdomain(
        owner_id="Production",
        domain="facility_impact",
        writes=("fact:facility:gate-03:*",),
        resolvers=("facility_gate_impact@1",),
    ),
})


def _principal_selector_error(selector: Any) -> str | None:
    if not isinstance(selector, str) or not selector or selector != selector.strip():
        return "facttype_selector_invalid"
    if selector in ("world", "self", "recipient_of(subject)", "bond_party"):
        return None
    for prefix in ("faction:", "role:"):
        if selector.startswith(prefix):
            reference = selector[len(prefix):]
            return None if _SELECTOR_REFERENCE_PATTERN.fullmatch(reference) else "facttype_selector_invalid"
    for function in ("owner_of", "holder_of"):
        prefix = f"{function}("
        if selector.startswith(prefix) and selector.endswith(")"):
            reference = selector[len(prefix):-1]
            return None if _SELECTOR_REFERENCE_PATTERN.fullmatch(reference) else "facttype_selector_invalid"
    if selector.startswith("group_of(") and selector.endswith(")"):
        nested = selector[len("group_of("):-1]
        if nested.startswith("group_of("):
            return "facttype_selector_nesting_invalid"
        return _principal_selector_error(nested) or None
    return "facttype_selector_invalid"


def principal_selector_violations(selectors: Any) -> Iterator[tuple[str, str]]:
    if not isinstance(selectors, (list, tuple)):
        yield "facttype_selector_invalid", "learnable_by must be a list of principal selectors"
        return
    for selector in selectors:
        code = _principal_selector_error(selector)
        if code is not None:
            yield code, "use a registered principal selector with at most one group_of layer"


@dataclass(frozen=True)
class Violation:
    code: str
    target: str
    file: str
    line: int
    hint: str
    suppressed: int = 0
    suppressed_codes: tuple[str, ...] = ()
    level: str = "error"
    phase: str | None = None
    column: int | None = None
    owner_ref: str | None = None
    doc_ref: str | None = None


class RegistrationRejected(ValueError):
    def __init__(self, violations: Sequence[Violation]):
        self.violations = tuple(violations)
        super().__init__(", ".join(v.code for v in violations))

    def report(self, *, pack_resolution: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
        """Return the stable structured rejection report defined by Architecture v2."""
        all_violations = tuple(self.violations)
        counts = {"error": 0, "warning": 0, "info": 0, "suppressed": 0}
        for violation in all_violations:
            level = violation.level if violation.level in ("error", "warning", "info") else "error"
            counts[level] += 1
            counts["suppressed"] += violation.suppressed

        def item(violation: Violation) -> dict[str, Any]:
            phase = violation.phase or _report_phase(violation.code)
            result: dict[str, Any] = {
                "code": violation.code,
                "level": violation.level,
                "phase": phase,
                "fact_type": violation.target if violation.target.startswith("fact:") else None,
                "owner_ref": violation.owner_ref,
                "file": violation.file,
                "line": violation.line,
                "column": violation.column,
                "hint": violation.hint,
                "suppressed": violation.suppressed,
                "doc_ref": violation.doc_ref,
            }
            if violation.suppressed_codes:
                result["suppressed_codes"] = list(violation.suppressed_codes)
            return result

        limit = 200
        return {
            "pack_resolution": [dict(entry) for entry in pack_resolution],
            "result": "rejected",
            "counts": counts,
            "truncated": len(all_violations) > limit,
            "violations": [item(violation) for violation in all_violations[:limit]],
        }


def _report_phase(code: str) -> str:
    if code in {"pack_content_missing", "pack_cycle_in_parents"}:
        return "parse"
    if code.startswith(("pack_yaml_", "pack_schema_", "pack_key_", "pack_scalar_", "pack_number_", "pack_float_", "pack_contains_logic")) or code in {
        "primitive_unknown", "primitive_missing", "facttype_schema_unknown",
    }:
        return "schema"
    if code.endswith("_unknown") or code.startswith("pack_parent_"):
        return "reference"
    if code.startswith("pack_") and code.endswith("_undeclared"):
        return "suggestion"
    if code.endswith("_missing"):
        return "semantic"
    return "schema"


class ResolverInputError(ValueError):
    pass


def freeze(value: Any) -> Any:
    """Copy a JSON-shaped input; reject capabilities and mutable objects."""
    if value is None or type(value) in (str, bool, int):
        return value
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise ResolverInputError("resolver_input_invalid")
        return MappingProxyType({key: freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(item) for item in value)
    raise ResolverInputError("resolver_input_invalid")


class RestrictedInputs(Mapping[str, Any]):
    """Only the declared input values survive construction."""
    def __init__(self, values: Mapping[str, Any], reads: Sequence[str]):
        self.__reads = frozenset(reads)
        self.__values = freeze({key: values[key] for key in reads if key in values})

    def __getitem__(self, key: str) -> Any:
        if key not in self.__reads:
            raise ResolverInputError("resolver_input_undeclared")
        if key not in self.__values:
            raise ResolverInputError("resolver_input_missing")
        return self.__values[key]

    def __iter__(self) -> Iterator[str]:
        return iter(sorted(self.__values))

    def __len__(self) -> int:
        return len(self.__values)


@dataclass(frozen=True)
class FactType:
    fact_type_id: str
    owner_ref: str
    primitive: str
    visibility: Mapping[str, Any]
    state_set_ref: str | None
    resolution_order: int
    event_schema_ref: str | None = None
    identity: str | None = None
    invariant_refs: tuple[str, ...] = ()
    refold_model_ref: str | None = None


@dataclass(frozen=True)
class FactTypeInstance:
    fact_type: FactType
    fact_type_ref: str


@dataclass(frozen=True)
class Model:
    model_ref: str
    owner_ref: str
    implementation: str
    reads: tuple[str, ...]
    writes_fact_types: tuple[str, ...]
    input_schema: str
    output_schema: str
    determinism_policy: Mapping[str, Any]
    params: Mapping[str, Any]
    handler: Callable[[RestrictedInputs, Mapping[str, Any]], Any]


def _valid_fact_type_pattern(pattern: Any) -> bool:
    if not isinstance(pattern, str):
        return False
    parts = pattern.split(":")
    return (
        len(parts) == 4
        and parts[0] == "fact"
        and _FACT_TYPE_DOMAIN_PATTERN.fullmatch(parts[1]) is not None
        and all(part == "*" or _FACT_TYPE_PATTERN_SEGMENT.fullmatch(part) for part in parts[2:])
    )


def _fact_type_pattern_matches(pattern: str, fact_type: str) -> bool:
    return all(expected == "*" or expected == actual for expected, actual in zip(pattern.split(":"), fact_type.split(":")))


def fact_type_patterns_overlap(left: str, right: str) -> bool:
    return all(
        left_part == "*" or right_part == "*" or left_part == right_part
        for left_part, right_part in zip(left.split(":"), right.split(":"))
    )


def _declaration_values(declaration: OwnerDeclaration, field_name: str) -> tuple[str, ...]:
    values = getattr(declaration, field_name)
    return values if isinstance(values, tuple) else ()


class FactTypeRegistry:
    def __init__(
        self, facts: Mapping[str, FactType], models: Mapping[str, Model],
        machines: Mapping[str, Any],
        owner_declarations: Mapping[str, OwnerDeclaration] | None = None,
        owner_native_subdomains: Mapping[tuple[str, str], OwnerNativeSubdomain] | None = None,
    ):
        self.facts = MappingProxyType(dict(facts))
        by_schema_ref: dict[str, list[FactType]] = {}
        by_event_schema_key: dict[tuple[str, int], list[FactType]] = {}
        if any(fact.event_schema_ref is not None for fact in self.facts.values()):
            from app.gameplay.event_schema_registry import resolve_event_schema_ref

        for fact in self.facts.values():
            if fact.event_schema_ref is not None:
                event_schema_keys = resolve_event_schema_ref(fact.event_schema_ref)
                by_schema_ref.setdefault(fact.event_schema_ref, []).append(fact)
                for event_schema_key in event_schema_keys:
                    by_event_schema_key.setdefault(event_schema_key, []).append(fact)
        self.facts_by_event_schema_ref = MappingProxyType({
            schema_ref: tuple(values)
            for schema_ref, values in by_schema_ref.items()
        })
        self.facts_by_event_schema_key = MappingProxyType({
            event_schema_key: tuple(sorted(values, key=lambda fact: fact.fact_type_id))
            for event_schema_key, values in by_event_schema_key.items()
        })
        # Code and data models use this same table and evaluation entry point.
        self.models = MappingProxyType(dict(models))
        self.machines = freeze(machines)
        self.owner_declarations = MappingProxyType(dict(owner_declarations or {}))
        self.owner_native_subdomains = MappingProxyType(dict(owner_native_subdomains or {}))

    @classmethod
    def compile(cls, *, facts: Mapping[str, Any], models: Mapping[str, Any],
                machines: Mapping[str, Any], owners: Sequence[str], resolve_order: Mapping[str, Any] | None,
                handlers: Mapping[str, Callable], locations: Mapping[str, tuple[str, int]] | None = None,
                pool_defs: Mapping[str, Any] | None = None,
                owner_declarations: Mapping[str, OwnerDeclaration] | None = None,
                active_owner_subdomains: Sequence[OwnerNativeSubdomain] = (),
                active_owner_ids: Sequence[str] = (),
                command_catalog: Mapping[str, Any] | None = None,
                fact_schema_versions: Mapping[str, int] | None = None,
                resolver_capabilities: Mapping[str, ResolverCapabilityRegistration] | None = None) -> FactTypeRegistry:
        issues: list[Violation] = []
        capability_registry = (
            REGISTERED_PURE_RESOLVERS if resolver_capabilities is None else resolver_capabilities
        )
        def reject(code: str, target: str, hint: str) -> None:
            file, line = (locations or {}).get(target, ("<declaration>", 1))
            issues.append(Violation(code, target, file, line, hint))

        declarations = REGISTERED_OWNER_DECLARATIONS if owner_declarations is None else owner_declarations
        command_specs = command_catalog or {}
        owner_invariant_owners = {
            invariant: owner_id
            for owner_id, declaration in declarations.items()
            if isinstance(declaration, OwnerDeclaration)
            and isinstance(declaration.invariants, tuple)
            for invariant in declaration.invariants
            if isinstance(invariant, str) and invariant
        }
        for owner_id, declaration in declarations.items():
            target = f"owner:{owner_id}"
            if not isinstance(declaration, OwnerDeclaration) or declaration.owner_id != owner_id:
                reject("owner_declaration_invalid", target, "register a declaration whose owner_id matches its key")
                continue
            if owner_id not in REGISTERED_OWNER_IDS:
                reject("owner_identity_unknown", target, "use a code-registered Owner ID")
            if declaration.kind not in ("native", "stewarded"):
                reject("owner_kind_invalid", target, "use native or stewarded")
            if declaration.kind == "native" and not declaration.resolvers:
                reject("owner_native_resolver_missing", target, "native Owners must register at least one Resolver")
            if declaration.kind == "stewarded" and declaration.resolvers:
                reject("owner_stewarded_resolver_invalid", target, "stewarded Owners cannot register a Resolver")
            if not isinstance(declaration.domain, str) or not _FACT_TYPE_DOMAIN_PATTERN.fullmatch(declaration.domain):
                reject("owner_domain_invalid", target, "use a registered short domain name")
            for field_name in ("writes", "denies", "invariants", "commands", "resolvers", "reads"):
                values = getattr(declaration, field_name)
                if not isinstance(values, tuple) or any(not isinstance(value, str) or not value for value in values):
                    reject("owner_declaration_field_invalid", f"{target}:{field_name}", "use an immutable tuple of nonempty strings")
                elif len(set(values)) != len(values):
                    reject("owner_declaration_field_duplicate", f"{target}:{field_name}", "remove duplicate entries")
            if isinstance(declaration.invariants, tuple) and not declaration.invariants:
                reject("owner_no_invariants", target, "declare at least one cross-fact invariant")
            if not declaration.writes:
                reject("owner_writes_missing", target, "declare at least one write pattern")
            if not declaration.denies:
                reject("owner_denies_missing", target, "declare the neighboring facts this Owner cannot write")
            for field_name in ("writes", "denies", "reads"):
                for pattern in _declaration_values(declaration, field_name):
                    if not _valid_fact_type_pattern(pattern):
                        reject("owner_fact_pattern_invalid", f"{target}:{field_name}:{pattern}", "use fact:domain:scope:name with whole-segment wildcards")
            if any(
                _valid_fact_type_pattern(write_pattern)
                and _valid_fact_type_pattern(denied_pattern)
                and fact_type_patterns_overlap(write_pattern, denied_pattern)
                for write_pattern in _declaration_values(declaration, "writes")
                for denied_pattern in _declaration_values(declaration, "denies")
            ):
                reject("owner_writes_denied", target, "declared write patterns must not overlap this Owner's denied patterns")
            if not isinstance(declaration.default_scope, str) or not declaration.default_scope.strip():
                reject("owner_default_scope_invalid", target, "declare a nonempty default authority scope")
            if declaration.host not in ("ue", "paralls", "either"):
                reject("owner_host_invalid", target, "use ue, paralls, or either")

        declared = [declaration for declaration in declarations.values() if isinstance(declaration, OwnerDeclaration)]
        for index, left in enumerate(declared):
            for right in declared[index + 1:]:
                if any(
                    fact_type_patterns_overlap(a, b)
                    for a in _declaration_values(left, "writes")
                    for b in _declaration_values(right, "writes")
                ):
                    reject("owner_overlaps_owner", f"owner:{left.owner_id}:{right.owner_id}", "declared write patterns must be disjoint")

        for owner_id, declaration in declarations.items():
            if not isinstance(declaration, OwnerDeclaration):
                continue
            writes = _declaration_values(declaration, "writes")
            resolvers = _declaration_values(declaration, "resolvers")
            commands = _declaration_values(declaration, "commands")
            if owner_id not in active_owner_ids:
                continue

            for pattern in writes:
                if not _valid_fact_type_pattern(pattern):
                    continue
                for fact_type, spec in facts.items():
                    if _fact_type_pattern_matches(pattern, fact_type) and spec.get("owner_ref") != owner_id:
                        reject("owner_fact_owner_mismatch", fact_type, "a declared write pattern must not cover another Owner's FactType")

            owned_facts = [fact_type for fact_type, spec in facts.items() if spec.get("owner_ref") == owner_id]
            for fact_type in owned_facts:
                if not any(_valid_fact_type_pattern(pattern) and _fact_type_pattern_matches(pattern, fact_type) for pattern in writes):
                    reject("owner_fact_write_missing", fact_type, "include each owned FactType in the Owner write set")

            owned_models = {model_ref: spec for model_ref, spec in models.items() if spec.get("owner_ref") == owner_id}
            if owner_id in owners:
                for model_ref in resolvers:
                    if model_ref not in owned_models:
                        reject("owner_resolver_missing", model_ref, "register each declared Resolver for this Owner in the loaded package")
            for model_ref, spec in owned_models.items():
                if model_ref not in resolvers:
                    reject("owner_resolver_undeclared", model_ref, "include each owned Resolver in the Owner declaration")
                for fact_type in spec.get("writes_fact_types", []):
                    if not any(_valid_fact_type_pattern(pattern) and _fact_type_pattern_matches(pattern, fact_type) for pattern in writes):
                        reject("owner_resolver_write_mismatch", model_ref, "Resolver outputs must be covered by the Owner write set")

            if owner_id in owners:
                for command_type, spec in command_specs.items():
                    if spec.get("handled_by") == owner_id and command_type not in commands:
                        reject("owner_command_undeclared", command_type, "include each handled command in the Owner declaration")
                for command_type in commands:
                    spec = command_specs.get(command_type)
                    if spec is None:
                        reject("owner_command_missing", command_type, "register each declared command in the loaded package")
                    elif spec.get("handled_by") != owner_id:
                        reject("owner_command_owner_mismatch", command_type, "declared commands must be handled by the declaring Owner")

        if any(owner not in REGISTERED_OWNER_IDS for owner in owners):
            reject("facttype_owner_unknown", "owners", "reference a code-registered Owner ID")

        for target, spec in facts.items():
            if not spec.get("visibility"):
                reject("facttype_visibility_missing", target, "visibility must be explicitly nonempty")
            visibility = spec.get("visibility")
            if isinstance(visibility, Mapping) and "learnable_by" in visibility:
                for code, hint in principal_selector_violations(visibility["learnable_by"]):
                    reject(code, target, hint)
            if spec.get("owner_ref") not in owners:
                reject("facttype_owner_unknown", target, "register the fact owner first")
            if spec.get("aggregation") == "distribution":
                refold_model_ref = spec.get("refold_model_ref")
                if not isinstance(refold_model_ref, str) or not refold_model_ref:
                    reject("facttype_refold_missing", target, "distribution FactTypes must reference a refold model")
                elif refold_model_ref not in models:
                    reject("facttype_refold_unknown", target, "reference a registered refold Resolver")
            primitive = spec.get("primitive")
            if "process_kind" in spec and (
                primitive != "process" or spec["process_kind"] not in ("temporal", "stepwise")
            ):
                reject("facttype_process_kind_invalid", target,
                       "use temporal or stepwise only for the process primitive")
            if incompatible_fact_type_fields(spec):
                reject("facttype_field_primitive_invalid", target,
                       "remove fields that are not supported by the FactType primitive")
            if primitive is None:
                reject("primitive_missing", target, "declare one of the registered FactType primitives")
            elif primitive not in REGISTERED_FACT_TYPE_PRIMITIVES:
                reject("facttype_primitive_unknown", target, "declare a registered FactType primitive")
            elif primitive == "machine":
                if spec.get("state_set_ref") not in machines:
                    reject("facttype_schema_unknown", target, "register the machine state set")
            elif primitive == "pool":
                if pool_defs is None or target not in pool_defs:
                    reject("facttype_schema_unknown", target, "register the Pool definition for this FactType")
            invariant_refs = spec.get("invariant_refs")
            if (fact_schema_versions or {}).get(target, 1) == 2:
                if not isinstance(invariant_refs, (list, tuple)) or any(
                    not isinstance(reference, str) or not reference
                    for reference in invariant_refs
                ):
                    reject("facttype_invariant_invalid", target, "declare a list of registered invariant IDs")
                    invariant_refs = ()
                built_ins = BUILT_IN_FACT_TYPE_INVARIANTS.get(primitive, frozenset())
                if not built_ins.issubset(invariant_refs):
                    reject("facttype_invariant_incomplete", target,
                           "include every built-in invariant for this FactType primitive")
                for reference in invariant_refs:
                    if reference in built_ins:
                        continue
                    invariant_owner = owner_invariant_owners.get(reference)
                    if invariant_owner is None:
                        reject("facttype_invariant_unknown", target,
                               "reference a built-in invariant or a registered Owner invariant")
                    elif invariant_owner != spec.get("owner_ref"):
                        reject("facttype_invariant_owner_mismatch", target,
                               "reference only invariants owned by this FactType Owner")
            parts = target.split(":")
            has_missing_scope = (
                (len(parts) == 3 and parts[0] == "fact" and all(parts[1:]))
                or (len(parts) == 4 and parts[0] == "fact" and parts[1] != ""
                    and parts[2] == "" and parts[3] != "")
            )
            if has_missing_scope:
                reject("facttype_scope_missing", target, "include a nonempty scope in fact:domain:scope:name")
            elif (
                len(parts) != 4
                or parts[0] != "fact"
                or not all(parts[1:])
                or len(target) > 128
                or not _FACT_TYPE_DOMAIN_PATTERN.fullmatch(parts[1])
                or not _FACT_TYPE_NAME_PATTERN.fullmatch(parts[3])
            ):
                reject("facttype_naming_invalid", target, "use fact:domain:scope:name")
            else:
                identity = spec.get("identity")
                scope = parts[2]
                if identity is None:
                    reject("facttype_identity_missing", target, "declare one of the registered FactType identities")
                elif identity not in ("singleton", "entity_ref", "collection_ref", "region_ref"):
                    reject("facttype_identity_invalid", target, "use a registered FactType identity")
                elif identity == "singleton" and scope != "global":
                    reject("facttype_identity_scope_mismatch", target, "singleton FactTypes must use the global scope")
                elif identity != "singleton" and scope == "global":
                    reject("facttype_identity_scope_mismatch", target, "only singleton FactTypes may use the global scope")

        for target, machine in machines.items():
            states = machine.get("states", [])
            terminals = machine.get("terminal_states", [])
            reentrant_terminals = machine.get("reentrant_terminal_states", [])
            transitions = machine.get("transitions", [])
            if (not isinstance(reentrant_terminals, list)
                    or len(reentrant_terminals) != len(set(reentrant_terminals))
                    or not set(reentrant_terminals) <= set(terminals)
                    or not states or len(set(states)) != len(states) or not set(terminals) <= set(states)
                    or any(len(edge) != 2 or edge[0] not in states or edge[1] not in states
                           or (edge[0] in terminals and edge[0] not in reentrant_terminals)
                           for edge in transitions)):
                reject("facttype_machine_invalid", target, "transitions must connect states and never leave a non-reentrant terminal")

        edges = [] if resolve_order is None else resolve_order.get("before", [])
        unrelated = [] if resolve_order is None else resolve_order.get("unrelated", [])
        if any(edges.count(edge) > 1 for edge in edges):
            reject("facttype_resolution_order_duplicate", "resolve_order", "remove duplicate order edges")
        if any(unrelated.count(fact) > 1 for fact in unrelated):
            reject("facttype_resolution_order_duplicate", "resolve_order", "remove duplicate unrelated facts")
        covered = set(unrelated)
        adjacency = {name: set() for name in facts}
        degrees = {name: 0 for name in facts}
        for edge in edges:
            if len(edge) != 2 or any(name not in facts for name in edge):
                reject("facttype_resolution_order_unknown", "resolve_order", "edges must name registered facts")
                continue
            left, right = edge
            covered.update(edge)
            if right not in adjacency[left]:
                adjacency[left].add(right)
                degrees[right] += 1
        for target in facts:
            if target not in covered:
                reject("facttype_resolution_order_missing", target, "declare a before edge or explicit unrelated membership")
        ready = [(facts[name]["owner_ref"], name) for name, degree in degrees.items() if degree == 0]
        heapq.heapify(ready)
        ordered = []
        while ready:
            _, name = heapq.heappop(ready)
            ordered.append(name)
            for next_name in sorted(adjacency[name]):
                degrees[next_name] -= 1
                if degrees[next_name] == 0:
                    heapq.heappush(ready, (facts[next_name]["owner_ref"], next_name))
        if len(ordered) != len(facts):
            reject("facttype_resolution_order_cycle", "resolve_order", "remove the dependency cycle")

        compiled_models = {}
        for target, spec in models.items():
            if "writes_fact_types" not in spec:
                reject("resolver_writes_undeclared", target, "declare writes_fact_types explicitly")
            writes = spec.get("writes_fact_types", [])
            layers = spec.get("layers", [])
            for layer in [spec, *layers]:
                for fact in layer.get("writes_fact_types", []):
                    if fact not in facts:
                        reject("resolver_writes_undeclared", target, "register every output fact")
                    elif facts[fact].get("owner_ref") in owners and layer.get("owner_ref") != facts[fact]["owner_ref"]:
                        reject("resolver_owner_mismatch", target, "each resolver layer must match the output fact owner")
                    if fact not in writes:
                        reject("resolver_writes_undeclared", target, "layer outputs must belong to the model write set")
            policy = spec.get("determinism_policy", {})
            random_policy = policy.get("random")
            seeded_source_valid = (
                random_policy != "seeded"
                or policy.get("seed_source") in ("world_tick", "command_id")
            )
            if (policy.get("iteration_order") != "resolution_order"
                    or random_policy not in ("none", "seeded")
                    or not seeded_source_valid
                    or policy.get("numeric_precision") not in ("fixed_point", "decimal", "float64")
                    or policy.get("rounding") not in ("half_up", "floor", "truncate")):
                reject("resolver_missing_determinism", target, "pin precision, rounding, iteration order and randomness")
            kind = spec.get("implementation")
            handler_ref = target if kind == "code" else spec.get("evaluator_ref")
            handler = handlers.get(handler_ref)
            if kind not in ("code", "data") or handler is None:
                reject("resolver_implementation_unknown", target, "provide a registered code or data evaluator")
                continue
            registration = capability_registry.get(handler_ref)
            effects = spec.get("effects", [])
            if (not registration or not registration.purity_reviewed
                    or registration.allowed_capabilities != _PURE_RESOLVER_CAPABILITIES
                    or effects):
                reject(
                    "resolver_not_pure", target,
                    "register a reviewed resolver limited to frozen inputs and versioned parameters",
                )
            if not spec.get("input_schema") or not spec.get("output_schema"):
                reject("resolver_schema_missing", target, "declare versioned input and output schemas")
            compiled_models[target] = Model(target, spec["owner_ref"], kind, tuple(spec.get("reads", [])),
                tuple(writes), spec.get("input_schema", ""), spec.get("output_schema", ""),
                freeze(policy), freeze(spec.get("params", {})), handler)
        active_subdomains: dict[tuple[str, str], OwnerNativeSubdomain] = {}
        for subdomain in active_owner_subdomains:
            if not isinstance(subdomain, OwnerNativeSubdomain):
                reject("owner_native_subdomain_invalid", "owner_native_subdomain", "use a registered native subdomain declaration")
                continue
            key = (subdomain.owner_id, subdomain.domain)
            target = f"owner:{subdomain.owner_id}:{subdomain.domain}"
            if key in active_subdomains:
                reject("owner_native_subdomain_duplicate", target, "activate each registered Owner subdomain once")
            active_subdomains[key] = subdomain
            if REGISTERED_OWNER_NATIVE_SUBDOMAINS.get(key) != subdomain:
                reject("owner_native_subdomain_unregistered", target, "activate a native subdomain registered in code")
            if subdomain.owner_id not in REGISTERED_OWNER_IDS or subdomain.owner_id == "Credential":
                reject("owner_native_subdomain_owner_unknown", target, "use a registered v2 Owner identity")
            if subdomain.owner_id not in owners:
                reject("owner_native_subdomain_owner_missing", target, "declare the parent Owner in the package")
            if not _FACT_TYPE_DOMAIN_PATTERN.fullmatch(subdomain.domain):
                reject("owner_native_subdomain_domain_invalid", target, "use a registered short subdomain name")
            for field_name in ("writes", "resolvers"):
                values = getattr(subdomain, field_name)
                if not isinstance(values, tuple) or any(not isinstance(value, str) or not value for value in values):
                    reject("owner_native_subdomain_field_invalid", f"{target}:{field_name}", "use a tuple of nonempty strings")
                    continue
                if len(set(values)) != len(values):
                    reject("owner_native_subdomain_field_duplicate", f"{target}:{field_name}", "remove duplicate entries")
            if not subdomain.resolvers:
                reject("owner_native_subdomain_resolver_missing", target, "declare at least one registered native Resolver")
            if not subdomain.writes:
                reject("owner_native_subdomain_writes_missing", target, "declare at least one FactType write pattern")
            for pattern in subdomain.writes:
                if not _valid_fact_type_pattern(pattern):
                    reject("owner_native_subdomain_pattern_invalid", f"{target}:{pattern}", "use fact:domain:scope:name with whole-segment wildcards")
            for fact_type, fact_spec in facts.items():
                if any(_valid_fact_type_pattern(pattern) and _fact_type_pattern_matches(pattern, fact_type)
                       for pattern in subdomain.writes):
                    if fact_spec.get("owner_ref") != subdomain.owner_id:
                        reject("owner_native_subdomain_fact_owner_mismatch", fact_type, "a native subdomain cannot cover another Owner's FactType")
                if fact_spec.get("owner_ref") == subdomain.owner_id and not any(
                    _valid_fact_type_pattern(pattern) and _fact_type_pattern_matches(pattern, fact_type)
                    for pattern in subdomain.writes
                ):
                    reject("owner_native_subdomain_fact_write_missing", fact_type, "include each package FactType in the active subdomain write set")
            declared_resolvers = set(subdomain.resolvers)
            for resolver_ref in subdomain.resolvers:
                model = models.get(resolver_ref)
                if model is None:
                    reject("owner_native_subdomain_resolver_missing", resolver_ref, "register each declared native Resolver in the loaded package")
                    continue
                if model.get("owner_ref") != subdomain.owner_id:
                    reject("owner_native_subdomain_resolver_owner_mismatch", resolver_ref, "the Resolver must retain the parent Owner identity")
                for fact_type in model.get("writes_fact_types", []):
                    if not any(_valid_fact_type_pattern(pattern) and _fact_type_pattern_matches(pattern, fact_type)
                               for pattern in subdomain.writes):
                        reject("owner_native_subdomain_resolver_write_mismatch", resolver_ref, "Resolver outputs must be covered by the native subdomain write set")
            for model_ref, model in models.items():
                if model.get("owner_ref") == subdomain.owner_id and model_ref not in declared_resolvers:
                    reject("owner_native_subdomain_resolver_undeclared", model_ref, "include each package Resolver for this Owner in the active subdomain")

        if issues:
            unique = {(v.code, v.target): v for v in issues}
            raise RegistrationRejected(sorted(unique.values(), key=lambda v: (v.file, v.line, v.code, v.target)))
        versions = fact_schema_versions or {}
        compiled = {name: FactType(name, facts[name]["owner_ref"], facts[name]["primitive"],
            freeze(facts[name]["visibility"]), facts[name].get("state_set_ref"), index + 10,
            facts[name].get("event_schema_ref"), facts[name]["identity"],
            tuple(facts[name].get("invariant_refs", ())) if versions.get(name, 1) == 2 else (),
            refold_model_ref=facts[name].get("refold_model_ref")
            if facts[name].get("aggregation") == "distribution" else None)
            for index, name in enumerate(ordered)}
        valid_declarations = {
            owner_id: declaration for owner_id, declaration in declarations.items()
            if isinstance(declaration, OwnerDeclaration)
        }
        return cls(compiled, compiled_models, machines, valid_declarations, active_subdomains)

    def evaluate(self, model_ref: str, values: Mapping[str, Any]) -> Any:
        model = self.models[model_ref]
        return model.handler(RestrictedInputs(values, model.reads), model.params)

    def fact_types_for_event(
        self, event_type: str, schema_version: int,
    ) -> tuple[FactType, ...]:
        return self.facts_by_event_schema_key.get((event_type, schema_version), ())

    def resolve_event_fact_type(
        self, *, event_type: str, schema_version: int, stream_id: str,
        payload: Mapping[str, Any],
    ) -> FactTypeInstance | None:
        candidates = self.fact_types_for_event(event_type, schema_version)
        matches = [
            fact for fact in candidates
            if _matches_fact_type_instance(fact, stream_id)
        ]
        if len(matches) != 1:
            return None

        if "fact_type" in payload and payload["fact_type"] != stream_id:
            return None
        return FactTypeInstance(matches[0], stream_id)


def _matches_fact_type_instance(fact: FactType, fact_type_ref: str) -> bool:
    declaration = fact.fact_type_id.split(":")
    instance = fact_type_ref.split(":")
    if len(declaration) != 4 or len(instance) != 4:
        return False
    if declaration[:2] != instance[:2] or declaration[3] != instance[3]:
        return False
    if declaration[2] not in ("*", instance[2]):
        return False
    if fact.identity == "singleton":
        return declaration[2] == "global" and instance[2] == "global"
    return instance[2] not in ("", "*", "global")
