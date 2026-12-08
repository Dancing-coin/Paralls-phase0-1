"""Ownership event types declared for graph visibility discovery."""

from app.gameplay.event_schema_registry import (
    EventSchemaRegistration,
    EventSchemaRegistry,
    EventSchemaRegistryError,
)

OWNERSHIP_EVENT_TYPES = (
    "gameplay.ownership.right_granted",
    "gameplay.ownership.right_transferred",
    "gameplay.ownership.bond_granted",
    "gameplay.ownership.bond_revoked",
    "gameplay.ownership.bond_transferred",
    "gameplay.ownership.bond_expired",
    "gameplay.ownership.bond_superseded",
)

OWNERSHIP_BOND_EVENT_TYPES = (
    "gameplay.ownership.bond_granted",
    "gameplay.ownership.bond_revoked",
    "gameplay.ownership.bond_transferred",
    "gameplay.ownership.bond_expired",
    "gameplay.ownership.bond_superseded",
)

OWNERSHIP_EVENT_SCHEMAS = tuple(
    EventSchemaRegistration(
        event_type=event_type,
        schema_version=1,
        schema_digest=f"sha256:ownership:{event_type.removeprefix('gameplay.ownership.').replace('_', '-')}:v1",
    )
    for event_type in OWNERSHIP_EVENT_TYPES
)


def register_ownership_event_schemas(registry: EventSchemaRegistry) -> None:
    """Install the existing Ownership event types into a production schema registry."""

    for registration in OWNERSHIP_EVENT_SCHEMAS:
        try:
            registry.register(registration)
        except EventSchemaRegistryError as exc:
            existing = registry.get(registration.event_type, registration.schema_version)
            if existing != registration:
                raise exc
