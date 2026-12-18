"""ReferenceData event schemas and graph visibility declarations."""

from app.gameplay.event_schema_registry import EventSchemaRegistration, EventSchemaRegistry

REFERENCE_DATA_EVENT_TYPES = (
    "gameplay.reference_data.dataset_registered",
    "gameplay.reference_data.dataset_corrected",
    "gameplay.reference_data.dataset_revoked",
)

REFERENCE_DATA_EVENT_SCHEMAS = tuple(
    EventSchemaRegistration(event_type, 1, f"sha256:architecture-v2:reference-data:{event_type}:v1")
    for event_type in REFERENCE_DATA_EVENT_TYPES
)


def register_reference_data_event_schemas(registry: EventSchemaRegistry) -> None:
    for registration in REFERENCE_DATA_EVENT_SCHEMAS:
        registry.register(registration)
