"""
models.py

Defines the generic, language-agnostic Intermediate Representation (IR) dataclasses
for the Multi-Language Open Source Repository Navigator.

These models represent language-independent concepts (Function, Class, Import, etc.)
and serve as the single source of truth for all downstream analyzers and RAG pipelines.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class Visibility(str, Enum):
    """Represents visibility/access level of functions, methods, and symbols."""

    PUBLIC = "public"
    PRIVATE = "private"
    PROTECTED = "protected"
    PACKAGE = "package"


@dataclass
class MetadataIR:
    """Represents metadata for files or repositories."""

    lines_of_code: int = 0
    hash: str = ""
    language: str = ""
    last_modified: Optional[str] = None
    size_bytes: int = 0
    encoding: str = "utf-8"
    parser_version: str = "1.0.0"
    generated_at: Optional[str] = None


@dataclass
class SymbolIR:
    """Represents a symbol table entry for fast lookup in graph and vector stores."""

    id: str
    name: str
    qualified_name: str
    symbol_type: str  # e.g., "class", "interface", "function", "method", "variable"
    file: str
    line: Optional[int] = None


@dataclass
class ParameterIR:
    """Represents a function or method parameter."""

    name: str
    type_annotation: Optional[str] = None
    default_value: Optional[str] = None


@dataclass
class VariableIR:
    """Represents a variable declaration or assignment."""

    id: str
    name: str
    type_annotation: Optional[str] = None
    value: Optional[str] = None
    scope: Optional[str] = None  # e.g., "global", "local", "class"


@dataclass
class CallIR:
    """Represents a function or method invocation."""

    id: str
    caller: str
    callee: str
    caller_id: Optional[str] = None
    callee_id: Optional[str] = None
    line_number: Optional[int] = None


@dataclass
class CommentIR:
    """Represents a code comment or docstring block."""

    content: str
    comment_type: Optional[str] = None  # "single_line", "multi_line", "docstring"
    line_number: Optional[int] = None


@dataclass
class ImportIR:
    """Represents a module or symbol import dependency."""

    id: str
    module: str
    symbol: Optional[str] = None
    alias: Optional[str] = None
    is_relative: bool = False


@dataclass
class MethodIR:
    """Represents a method defined within a class or interface."""

    id: str
    name: str
    qualified_name: str
    parent_file: str
    parent_class: str
    parameters: List[ParameterIR] = field(default_factory=list)
    return_type: Optional[str] = None
    calls: List[CallIR] = field(default_factory=list)
    decorators: List[str] = field(default_factory=list)
    visibility: Visibility = Visibility.PUBLIC
    docstring: Optional[str] = None
    source_code: Optional[str] = None
    complexity: Optional[int] = None
    is_static: bool = False
    is_abstract: bool = False
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    start_column: Optional[int] = None
    end_column: Optional[int] = None


@dataclass
class FunctionIR:
    """Represents a standalone or top-level function."""

    id: str
    name: str
    qualified_name: str
    parent_file: str
    parent_class: Optional[str] = None
    parameters: List[ParameterIR] = field(default_factory=list)
    return_type: Optional[str] = None
    calls: List[CallIR] = field(default_factory=list)
    decorators: List[str] = field(default_factory=list)
    visibility: Visibility = Visibility.PUBLIC
    docstring: Optional[str] = None
    source_code: Optional[str] = None
    complexity: Optional[int] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    start_column: Optional[int] = None
    end_column: Optional[int] = None


@dataclass
class InterfaceIR:
    """Represents an interface contract or abstract type definition."""

    id: str
    name: str
    qualified_name: str
    parent_file: str
    extended_interfaces: List[str] = field(default_factory=list)
    methods: List[MethodIR] = field(default_factory=list)
    docstring: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    start_column: Optional[int] = None
    end_column: Optional[int] = None


@dataclass
class ClassIR:
    """Represents a class definition."""

    id: str
    name: str
    qualified_name: str
    parent_file: str
    base_classes: List[str] = field(default_factory=list)
    implemented_interfaces: List[str] = field(default_factory=list)
    methods: List[MethodIR] = field(default_factory=list)
    variables: List[VariableIR] = field(default_factory=list)
    docstring: Optional[str] = None
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    start_column: Optional[int] = None
    end_column: Optional[int] = None


@dataclass
class FileIR:
    """Represents a single parsed source code file."""

    id: str
    path: str
    relative_path: str
    name: str
    extension: str
    language: str
    imports: List[ImportIR] = field(default_factory=list)
    classes: List[ClassIR] = field(default_factory=list)
    interfaces: List[InterfaceIR] = field(default_factory=list)
    functions: List[FunctionIR] = field(default_factory=list)
    variables: List[VariableIR] = field(default_factory=list)
    comments: List[CommentIR] = field(default_factory=list)
    metadata: Optional[MetadataIR] = None


@dataclass
class RepositoryIR:
    """Represents the complete parsed repository Intermediate Representation."""

    id: str
    repository_name: str
    repository_path: str
    language_summary: Dict[str, int] = field(default_factory=dict)
    files: List[FileIR] = field(default_factory=list)
    symbols: List[SymbolIR] = field(default_factory=list)
    metadata: Optional[MetadataIR] = None
