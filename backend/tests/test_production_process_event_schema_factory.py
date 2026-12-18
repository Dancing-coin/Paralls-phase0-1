from app.gameplay.event_schema_registry import (
    create_stormnight_event_schema_registry,
    gameplay_schema_event_types,
)
from app.models.fact_type import FactTypeRegistry
from app.gameplay.production_process_event_schema import PRODUCTION_PROCESS_EVENT_SCHEMAS


def test_production_process_event_schemas_are_registered_in_the_main_factory() -> None:
    registry = create_stormnight_event_schema_registry()
    declared_event_types = set(gameplay_schema_event_types())
    fact_type_registry = FactTypeRegistry()

    for registration in PRODUCTION_PROCESS_EVENT_SCHEMAS:
        assert registry.get(registration.event_type, registration.schema_version) == registration
        assert registration.event_type in declared_event_types
        fact_type = fact_type_registry.from_event_type(registration.event_type)
        assert fact_type is not None
        assert fact_type_registry.domain_for(fact_type) == "construction_production"
