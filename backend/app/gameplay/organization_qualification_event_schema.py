"""Organization-owned historical selector qualification events."""

from app.gameplay.event_schema_registry import EventSchemaRegistration, EventSchemaRegistry


QUALIFICATION_EVENT = "gameplay.organization.membership_qualification_recorded@1"
ORGANIZATION_QUALIFICATION_EVENT_SCHEMAS = (
    EventSchemaRegistration(QUALIFICATION_EVENT, 1, "sha256:organization:membership-qualification:v1"),
)


def register_organization_qualification_event_schemas(registry: EventSchemaRegistry) -> None:
    for registration in ORGANIZATION_QUALIFICATION_EVENT_SCHEMAS:
        registry.register(registration)
