"""
edge.py

Defines relationship edge types, default edge weights, and dataclass representations
for the Repository Knowledge Graph.

Edges capture structural, dependency, and call relationships between nodes.
"""

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class EdgeType(str, Enum):
    """Relationship edge types in the Repository Knowledge Graph."""

    IMPORTS = "IMPORTS"
    CALLS = "CALLS"
    CONTAINS = "CONTAINS"
    DECLARES = "DECLARES"
    INHERITS = "INHERITS"
    IMPLEMENTS = "IMPLEMENTS"
    DEPENDS_ON = "DEPENDS_ON"
    USES = "USES"
    OVERRIDES = "OVERRIDES"
    REFERENCES = "REFERENCES"


DEFAULT_EDGE_WEIGHTS: Dict[EdgeType, float] = {
    EdgeType.CALLS: 1.0,
    EdgeType.INHERITS: 0.9,
    EdgeType.IMPLEMENTS: 0.8,
    EdgeType.DEPENDS_ON: 0.7,
    EdgeType.CONTAINS: 0.6,
    EdgeType.DECLARES: 0.6,
    EdgeType.IMPORTS: 0.5,
    EdgeType.OVERRIDES: 0.5,
    EdgeType.USES: 0.3,
    EdgeType.REFERENCES: 0.2,
}


@dataclass
class GraphEdge:
    """
    Represents a directed relationship edge between two nodes in the Repository Knowledge Graph.
    """

    id: str
    source: str  # source node ID
    target: str  # target node ID
    relationship_type: EdgeType
    weight: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # Assign default weight only when caller did not explicitly provide one
        if self.weight is None:
            if isinstance(self.relationship_type, EdgeType) and self.relationship_type in DEFAULT_EDGE_WEIGHTS:
                self.weight = DEFAULT_EDGE_WEIGHTS[self.relationship_type]
            else:
                self.weight = 1.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert GraphEdge to a dictionary representation."""
        res = asdict(self)
        if isinstance(self.relationship_type, Enum):
            res["relationship_type"] = self.relationship_type.value
        return res
