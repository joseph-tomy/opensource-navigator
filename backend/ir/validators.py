"""
validators.py

Provides validation logic for the Intermediate Representation (IR) layer.
Ensures every parser conversion produces structurally valid IR models with required fields,
raising descriptive exceptions when constraints are violated.
"""

from typing import Any

from ir.models import (
    CallIR,
    ClassIR,
    FileIR,
    FunctionIR,
    ImportIR,
    InterfaceIR,
    MethodIR,
    RepositoryIR,
    SymbolIR,
)


class IRValidationError(Exception):
    """Base exception raised when IR validation fails."""

    pass


class MissingFieldValidationError(IRValidationError):
    """Raised when a required field is missing or empty in an IR object."""

    def __init__(self, entity_name: str, field_name: str, entity_id: str = ""):
        id_str = f" (ID: '{entity_id}')" if entity_id else ""
        super().__init__(
            f"Validation failed for {entity_name}{id_str}: Required field '{field_name}' is missing or empty."
        )


class InvalidTypeValidationError(IRValidationError):
    """Raised when a field in an IR object is of an unexpected type."""

    def __init__(self, entity_name: str, field_name: str, expected_type: str, actual_type: str):
        super().__init__(
            f"Validation failed for {entity_name}: Field '{field_name}' must be of type '{expected_type}', got '{actual_type}'."
        )


def _assert_non_empty_str(entity_name: str, field_name: str, value: Any, entity_id: str = "") -> None:
    """Helper to check that a string field is non-null and non-empty."""
    if not isinstance(value, str):
        raise InvalidTypeValidationError(entity_name, field_name, "str", type(value).__name__)
    if not value.strip():
        raise MissingFieldValidationError(entity_name, field_name, entity_id)


def validate_import_ir(import_ir: ImportIR) -> None:
    """Validate an ImportIR instance."""
    _assert_non_empty_str("ImportIR", "id", import_ir.id)
    _assert_non_empty_str("ImportIR", "module", import_ir.module, import_ir.id)


def validate_call_ir(call_ir: CallIR) -> None:
    """Validate a CallIR instance."""
    _assert_non_empty_str("CallIR", "id", call_ir.id)
    _assert_non_empty_str("CallIR", "caller", call_ir.caller, call_ir.id)
    _assert_non_empty_str("CallIR", "callee", call_ir.callee, call_ir.id)


def validate_method_ir(method_ir: MethodIR) -> None:
    """Validate a MethodIR instance."""
    _assert_non_empty_str("MethodIR", "id", method_ir.id)
    _assert_non_empty_str("MethodIR", "name", method_ir.name, method_ir.id)
    _assert_non_empty_str("MethodIR", "qualified_name", method_ir.qualified_name, method_ir.id)
    _assert_non_empty_str("MethodIR", "parent_file", method_ir.parent_file, method_ir.id)
    _assert_non_empty_str("MethodIR", "parent_class", method_ir.parent_class, method_ir.id)
    for call in method_ir.calls:
        validate_call_ir(call)


def validate_function_ir(func_ir: FunctionIR) -> None:
    """Validate a FunctionIR instance."""
    _assert_non_empty_str("FunctionIR", "id", func_ir.id)
    _assert_non_empty_str("FunctionIR", "name", func_ir.name, func_ir.id)
    _assert_non_empty_str("FunctionIR", "qualified_name", func_ir.qualified_name, func_ir.id)
    _assert_non_empty_str("FunctionIR", "parent_file", func_ir.parent_file, func_ir.id)
    for call in func_ir.calls:
        validate_call_ir(call)


def validate_interface_ir(interface_ir: InterfaceIR) -> None:
    """Validate an InterfaceIR instance."""
    _assert_non_empty_str("InterfaceIR", "id", interface_ir.id)
    _assert_non_empty_str("InterfaceIR", "name", interface_ir.name, interface_ir.id)
    _assert_non_empty_str("InterfaceIR", "qualified_name", interface_ir.qualified_name, interface_ir.id)
    _assert_non_empty_str("InterfaceIR", "parent_file", interface_ir.parent_file, interface_ir.id)
    for method in interface_ir.methods:
        validate_method_ir(method)


def validate_class_ir(class_ir: ClassIR) -> None:
    """Validate a ClassIR instance."""
    _assert_non_empty_str("ClassIR", "id", class_ir.id)
    _assert_non_empty_str("ClassIR", "name", class_ir.name, class_ir.id)
    _assert_non_empty_str("ClassIR", "qualified_name", class_ir.qualified_name, class_ir.id)
    _assert_non_empty_str("ClassIR", "parent_file", class_ir.parent_file, class_ir.id)
    for method in class_ir.methods:
        validate_method_ir(method)


def validate_symbol_ir(symbol_ir: SymbolIR) -> None:
    """Validate a SymbolIR instance."""
    _assert_non_empty_str("SymbolIR", "id", symbol_ir.id)
    _assert_non_empty_str("SymbolIR", "name", symbol_ir.name, symbol_ir.id)
    _assert_non_empty_str("SymbolIR", "qualified_name", symbol_ir.qualified_name, symbol_ir.id)
    _assert_non_empty_str("SymbolIR", "symbol_type", symbol_ir.symbol_type, symbol_ir.id)
    _assert_non_empty_str("SymbolIR", "file", symbol_ir.file, symbol_ir.id)


def validate_file_ir(file_ir: FileIR) -> None:
    """Validate a FileIR instance."""
    _assert_non_empty_str("FileIR", "id", file_ir.id)
    _assert_non_empty_str("FileIR", "path", file_ir.path, file_ir.id)
    _assert_non_empty_str("FileIR", "name", file_ir.name, file_ir.id)
    _assert_non_empty_str("FileIR", "extension", file_ir.extension, file_ir.id)
    _assert_non_empty_str("FileIR", "language", file_ir.language, file_ir.id)

    for imp in file_ir.imports:
        validate_import_ir(imp)
    for cls in file_ir.classes:
        validate_class_ir(cls)
    for iface in file_ir.interfaces:
        validate_interface_ir(iface)
    for fn in file_ir.functions:
        validate_function_ir(fn)


def validate_repository_ir(repo_ir: RepositoryIR) -> None:
    """Validate a RepositoryIR instance."""
    _assert_non_empty_str("RepositoryIR", "id", repo_ir.id)
    _assert_non_empty_str("RepositoryIR", "repository_name", repo_ir.repository_name, repo_ir.id)
    _assert_non_empty_str("RepositoryIR", "repository_path", repo_ir.repository_path, repo_ir.id)

    for file_ir in repo_ir.files:
        validate_file_ir(file_ir)
    for symbol_ir in repo_ir.symbols:
        validate_symbol_ir(symbol_ir)
