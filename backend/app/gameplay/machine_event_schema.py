"""Event schemas for shared Machine decisions."""

from app.gameplay.event_schema_registry import EventSchemaRegistration, EventSchemaRegistry


MACHINE_EVENT_SCHEMAS = (
    EventSchemaRegistration(
        "gameplay.machine.transitioned",
        2,
        "sha256:machine:transitioned:v2-state-fields",
    ),
    EventSchemaRegistration("gameplay.machine.pending", 1, "sha256:machine:pending:v1"),
    EventSchemaRegistration("gameplay.machine.locked", 1, "sha256:machine:locked:v1"),
)


def register_machine_event_schemas(registry: EventSchemaRegistry) -> None:
    for registration in MACHINE_EVENT_SCHEMAS:
        try:
            registry.register(registration)
        except ValueError:
            if registry.get(registration.event_type, registration.schema_version) != registration:
                raise
