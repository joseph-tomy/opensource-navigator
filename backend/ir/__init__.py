"""
Intermediate Representation (IR) package for Multi-Language Open Source Repository Navigator.
"""

from ir.converter import (
    convert_repo_to_ir,
    convert_to_ir,
)
from ir.models import (
    CallIR,
    ClassIR,
    CommentIR,
    FileIR,
    FunctionIR,
    ImportIR,
    InterfaceIR,
    MetadataIR,
    MethodIR,
    ParameterIR,
    RepositoryIR,
    SymbolIR,
    VariableIR,
    Visibility,
)
from ir.serializer import (
    ir_from_dict,
    ir_to_dict,
    ir_to_json,
)
from ir.validators import (
    InvalidTypeValidationError,
    IRValidationError,
    MissingFieldValidationError,
    validate_class_ir,
    validate_file_ir,
    validate_function_ir,
    validate_import_ir,
    validate_interface_ir,
    validate_method_ir,
    validate_repository_ir,
    validate_symbol_ir,
)

__all__ = [
    "Visibility",
    "MetadataIR",
    "SymbolIR",
    "ParameterIR",
    "VariableIR",
    "CallIR",
    "CommentIR",
    "ImportIR",
    "MethodIR",
    "FunctionIR",
    "InterfaceIR",
    "ClassIR",
    "FileIR",
    "RepositoryIR",
    "IRValidationError",
    "MissingFieldValidationError",
    "InvalidTypeValidationError",
    "validate_repository_ir",
    "validate_file_ir",
    "validate_class_ir",
    "validate_interface_ir",
    "validate_function_ir",
    "validate_method_ir",
    "validate_import_ir",
    "validate_symbol_ir",
    "ir_to_dict",
    "ir_to_json",
    "ir_from_dict",
    "convert_to_ir",
    "convert_repo_to_ir",
]
