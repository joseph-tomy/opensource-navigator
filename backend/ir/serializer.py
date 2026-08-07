"""
serializer.py

Provides JSON serialization and deserialization utilities for the IR layer.
Converts dataclass IR structures (RepositoryIR, FileIR, etc.) into dicts and JSON strings,
properly handling Python Enums, nested lists, and optional fields.
"""

from dataclasses import asdict, is_dataclass
from enum import Enum
import json
from typing import Any, Dict, Union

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


def _custom_dict_factory(data: list) -> Dict[str, Any]:
    """
    Custom dictionary factory for `asdict` that converts Enums to string values.
    """
    result = {}
    for key, value in data:
        if isinstance(value, Enum):
            result[key] = value.value
        else:
            result[key] = value
    return result


def ir_to_dict(ir_object: Any) -> Dict[str, Any]:
    """
    Convert any IR dataclass instance into a JSON-serializable dictionary.

    Args:
        ir_object (Any): An IR dataclass instance (e.g., RepositoryIR, FileIR).

    Returns:
        Dict[str, Any]: A dictionary representation of the IR object.

    Raises:
        ValueError: If ir_object is not a dataclass instance.
    """
    if not is_dataclass(ir_object):
        raise ValueError(f"Expected a dataclass instance, got '{type(ir_object).__name__}'")

    return asdict(ir_object, dict_factory=_custom_dict_factory)


def ir_to_json(ir_object: Any, indent: int = 2) -> str:
    """
    Serialize any IR dataclass instance into a formatted JSON string.

    Args:
        ir_object (Any): An IR dataclass instance.
        indent (int): Indentation level for formatted JSON output. Default is 2.

    Returns:
        str: Validated JSON string.
    """
    dict_repr = ir_to_dict(ir_object)
    return json.dumps(dict_repr, indent=indent, ensure_ascii=False)


def ir_from_dict(data: Dict[str, Any]) -> RepositoryIR:
    """
    Deserialize a dictionary back into a RepositoryIR object.

    Args:
        data (Dict[str, Any]): Dictionary containing RepositoryIR fields.

    Returns:
        RepositoryIR: Reconstructed RepositoryIR object.
    """
    metadata = MetadataIR(**data["metadata"]) if data.get("metadata") else None

    symbols = [SymbolIR(**s) for s in data.get("symbols", [])]

    files = []
    for f_data in data.get("files", []):
        f_meta = MetadataIR(**f_data["metadata"]) if f_data.get("metadata") else None

        imports = [ImportIR(**i) for i in f_data.get("imports", [])]
        comments = [CommentIR(**c) for c in f_data.get("comments", [])]
        variables = [VariableIR(**v) for v in f_data.get("variables", [])]

        functions = []
        for fn in f_data.get("functions", []):
            params = [ParameterIR(**p) for p in fn.get("parameters", [])]
            calls = [CallIR(**c) for c in fn.get("calls", [])]
            vis = Visibility(fn.get("visibility", "public"))
            fn_copy = dict(fn)
            fn_copy["parameters"] = params
            fn_copy["calls"] = calls
            fn_copy["visibility"] = vis
            functions.append(FunctionIR(**fn_copy))

        classes = []
        for cls in f_data.get("classes", []):
            methods = []
            for m in cls.get("methods", []):
                params = [ParameterIR(**p) for p in m.get("parameters", [])]
                calls = [CallIR(**c) for c in m.get("calls", [])]
                vis = Visibility(m.get("visibility", "public"))
                m_copy = dict(m)
                m_copy["parameters"] = params
                m_copy["calls"] = calls
                m_copy["visibility"] = vis
                methods.append(MethodIR(**m_copy))

            cls_vars = [VariableIR(**v) for v in cls.get("variables", [])]
            cls_copy = dict(cls)
            cls_copy["methods"] = methods
            cls_copy["variables"] = cls_vars
            classes.append(ClassIR(**cls_copy))

        interfaces = []
        for iface in f_data.get("interfaces", []):
            methods = []
            for m in iface.get("methods", []):
                params = [ParameterIR(**p) for p in m.get("parameters", [])]
                calls = [CallIR(**c) for c in m.get("calls", [])]
                vis = Visibility(m.get("visibility", "public"))
                m_copy = dict(m)
                m_copy["parameters"] = params
                m_copy["calls"] = calls
                m_copy["visibility"] = vis
                methods.append(MethodIR(**m_copy))

            iface_copy = dict(iface)
            iface_copy["methods"] = methods
            interfaces.append(InterfaceIR(**iface_copy))

        f_copy = dict(f_data)
        f_copy["metadata"] = f_meta
        f_copy["imports"] = imports
        f_copy["comments"] = comments
        f_copy["variables"] = variables
        f_copy["functions"] = functions
        f_copy["classes"] = classes
        f_copy["interfaces"] = interfaces
        files.append(FileIR(**f_copy))

    return RepositoryIR(
        id=data.get("id", ""),
        repository_name=data.get("repository_name", ""),
        repository_path=data.get("repository_path", ""),
        language_summary=data.get("language_summary", {}),
        files=files,
        symbols=symbols,
        metadata=metadata,
    )
