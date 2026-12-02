"""Process lifecycle persisted by the Production Owner."""

from app.gameplay.event_schema_registry import EventSchemaRegistration, EventSchemaRegistry, EventSchemaRegistryError


PRODUCTION_PROCESS_EVENT_TYPES = {
    operation: f"gameplay.construction_production.process_{operation}@1"
    for operation in ("started", "step_done", "interrupted", "resumed", "completed", "failed", "cancelled")
}

PRODUCTION_PROCESS_EVENT_SCHEMAS = tuple(
    EventSchemaRegistration(event_type, 1, f"sha256:production:process-{operation}:v1")
    for operation, event_type in PRODUCTION_PROCESS_EVENT_TYPES.items()
)


def register_production_process_event_schemas(registry: EventSchemaRegistry) -> None:
    for registration in PRODUCTION_PROCESS_EVENT_SCHEMAS:
        try:
            registry.register(registration)
        except EventSchemaRegistryError:
            if registry.get(registration.event_type, registration.schema_version) != registration:
                raise
