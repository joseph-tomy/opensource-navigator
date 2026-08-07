"""
node.py

Defines node types and dataclass representations for the Repository Knowledge Graph.

Nodes represent software entities (Repository, Package, Folder, File, Class, Interface,
Method, Function, Variable, Import, Comment) in a language-agnostic manner.
"""

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class NodeType(str, Enum):
    """Supported entity types for nodes in the Repository Knowledge Graph."""

    REPOSITORY = "Repository"
    PACKAGE = "Package"
    FOLDER = "Folder"
    FILE = "File"
    CLASS = "Class"
    INTERFACE = "Interface"
    METHOD = "Method"
    FUNCTION = "Function"
    VARIABLE = "Variable"
    IMPORT = "Import"
    COMMENT = "Comment"


@dataclass
class GraphNode:
    """
    Represents a discrete entity node in the Repository Knowledge Graph.

    Internal operations within the graph must always rely on `id` rather than `name`.
    """

    id: str
    name: str
    qualified_name: str
    node_type: NodeType
    language: str = "Unknown"
    relative_path: str = ""
    line_number: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert GraphNode to a dictionary representation."""
        res = asdict(self)
        if isinstance(self.node_type, Enum):
            res["node_type"] = self.node_type.value
        return res
