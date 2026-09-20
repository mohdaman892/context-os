from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from contextos.domain.nodes import utcnow


class RelationshipType(str, Enum):
    CONTAINS = "contains"
    BELONGS_TO = "belongs_to"
    DISCUSSES = "discusses"
    MODIFIES = "modifies"
    ENCOUNTERS = "encounters"
    PRODUCES = "produces"
    APPLIES_TO = "applies_to"
    SUPERSEDES = "supersedes"
    REFERENCES = "references"


DEFAULT_WEIGHTS: dict[str, float] = {
    RelationshipType.CONTAINS.value: 0.4,
    RelationshipType.BELONGS_TO.value: 0.25,
    RelationshipType.DISCUSSES.value: 0.55,
    RelationshipType.MODIFIES.value: 0.85,
    RelationshipType.ENCOUNTERS.value: 0.8,
    RelationshipType.PRODUCES.value: 0.85,
    RelationshipType.APPLIES_TO.value: 0.85,
    RelationshipType.SUPERSEDES.value: 0.95,
    RelationshipType.REFERENCES.value: 0.95,
}


@dataclass
class Edge:
    id: str
    source_node_id: str
    target_node_id: str
    relationship_type: RelationshipType
    weight: float
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
