"""
complexity_analyzer.py

Provides language-agnostic code metrics and complexity analysis for OpenSource Navigator.
Consumes ONLY the RepositoryIR Intermediate Representation, calculating function/method/class
counts, line counts, parameter averages, and cyclomatic complexity scores.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ir.models import RepositoryIR, FileIR, FunctionIR, MethodIR
from ir.validators import validate_repository_ir


class ComplexityAnalysisError(Exception):
    """Base exception for Complexity Analyzer errors."""

    pass


@dataclass
class FileComplexitySummary:
    """Summary of complexity metrics for a single source file."""

    file_id: str
    file_path: str
    language: str
    lines_of_code: int
    class_count: int
    interface_count: int
    function_count: int
    method_count: int
    avg_function_length: float
    avg_method_length: float
    avg_parameters: float
    cyclomatic_complexity: int


@dataclass
class ComplexityReport:
    """Complete repository-wide complexity analysis report."""

    repository_id: str
    repository_name: str
    total_lines_of_code: int
    total_classes: int
    total_interfaces: int
    total_functions: int
    total_methods: int
    overall_avg_function_length: float
    overall_avg_method_length: float
    overall_avg_parameters: float
    overall_cyclomatic_complexity: int
    file_summaries: List[FileComplexitySummary] = field(default_factory=list)


def _compute_item_complexity(calls_count: int, start_line: Optional[int], end_line: Optional[int]) -> int:
    """Compute heuristic cyclomatic complexity based on IR attributes."""
    base_complexity = 1 + calls_count
    if start_line is not None and end_line is not None and end_line >= start_line:
        lines = end_line - start_line + 1
        base_complexity += lines // 15
    return max(1, base_complexity)


def analyze_file_complexity(file_ir: FileIR) -> FileComplexitySummary:
    """
    Analyze complexity metrics for a single FileIR object and mutate function/method IR complexity fields.

    Args:
        file_ir (FileIR): The file IR instance to analyze.

    Returns:
        FileComplexitySummary: Calculated complexity metrics.
    """
    loc = file_ir.metadata.lines_of_code if file_ir.metadata else 0
    cls_count = len(file_ir.classes)
    iface_count = len(file_ir.interfaces)
    func_count = len(file_ir.functions)

    methods: List[MethodIR] = []
    for cls in file_ir.classes:
        methods.extend(cls.methods)
    for iface in file_ir.interfaces:
        methods.extend(iface.methods)

    method_count = len(methods)

    # Function stats
    total_func_lines = 0
    total_func_params = 0
    file_func_complexity = 0

    for fn in file_ir.functions:
        params_cnt = len(fn.parameters)
        total_func_params += params_cnt

        lines = 0
        if fn.start_line is not None and fn.end_line is not None and fn.end_line >= fn.start_line:
            lines = fn.end_line - fn.start_line + 1
        total_func_lines += lines

        if fn.complexity is None:
            fn.complexity = _compute_item_complexity(len(fn.calls), fn.start_line, fn.end_line)
        file_func_complexity += fn.complexity

    # Method stats
    total_method_lines = 0
    total_method_params = 0
    file_method_complexity = 0

    for m in methods:
        params_cnt = len(m.parameters)
        total_method_params += params_cnt

        lines = 0
        if m.start_line is not None and m.end_line is not None and m.end_line >= m.start_line:
            lines = m.end_line - m.start_line + 1
        total_method_lines += lines

        if m.complexity is None:
            m.complexity = _compute_item_complexity(len(m.calls), m.start_line, m.end_line)
        file_method_complexity += m.complexity

    avg_func_len = (total_func_lines / func_count) if func_count > 0 else 0.0
    avg_method_len = (total_method_lines / method_count) if method_count > 0 else 0.0

    total_items = func_count + method_count
    avg_params = ((total_func_params + total_method_params) / total_items) if total_items > 0 else 0.0

    file_cyclomatic = file_func_complexity + file_method_complexity
    if file_cyclomatic == 0:
        file_cyclomatic = 1

    return FileComplexitySummary(
        file_id=file_ir.id,
        file_path=file_ir.relative_path,
        language=file_ir.language,
        lines_of_code=loc,
        class_count=cls_count,
        interface_count=iface_count,
        function_count=func_count,
        method_count=method_count,
        avg_function_length=round(avg_func_len, 2),
        avg_method_length=round(avg_method_len, 2),
        avg_parameters=round(avg_params, 2),
        cyclomatic_complexity=file_cyclomatic,
    )


def analyze(repo_ir: RepositoryIR, validate: bool = True) -> ComplexityReport:
    """
    Analyze complexity across an entire RepositoryIR.

    Args:
        repo_ir (RepositoryIR): The complete repository Intermediate Representation.
        validate (bool): Whether to validate repo_ir before analysis.

    Returns:
        ComplexityReport: Aggregate complexity metrics.

    Raises:
        ComplexityAnalysisError: If repo_ir is invalid or malformed.
    """
    if not isinstance(repo_ir, RepositoryIR):
        raise ComplexityAnalysisError(f"Expected RepositoryIR instance, got '{type(repo_ir).__name__}'")

    if validate:
        try:
            validate_repository_ir(repo_ir)
        except Exception as e:
            raise ComplexityAnalysisError(f"Invalid RepositoryIR provided to Complexity Analyzer: {e}") from e

    file_summaries: List[FileComplexitySummary] = []

    total_loc = 0
    total_cls = 0
    total_iface = 0
    total_funcs = 0
    total_methods = 0

    accumulated_func_len = 0.0
    accumulated_method_len = 0.0
    accumulated_params = 0.0
    total_cyclomatic = 0

    for file_ir in repo_ir.files:
        summary = analyze_file_complexity(file_ir)
        file_summaries.append(summary)

        total_loc += summary.lines_of_code
        total_cls += summary.class_count
        total_iface += summary.interface_count
        total_funcs += summary.function_count
        total_methods += summary.method_count

        accumulated_func_len += summary.avg_function_length * summary.function_count
        accumulated_method_len += summary.avg_method_length * summary.method_count
        accumulated_params += summary.avg_parameters * (summary.function_count + summary.method_count)
        total_cyclomatic += summary.cyclomatic_complexity

    avg_func_len = (accumulated_func_len / total_funcs) if total_funcs > 0 else 0.0
    avg_method_len = (accumulated_method_len / total_methods) if total_methods > 0 else 0.0

    total_callable = total_funcs + total_methods
    avg_params = (accumulated_params / total_callable) if total_callable > 0 else 0.0

    return ComplexityReport(
        repository_id=repo_ir.id,
        repository_name=repo_ir.repository_name,
        total_lines_of_code=total_loc,
        total_classes=total_cls,
        total_interfaces=total_iface,
        total_functions=total_funcs,
        total_methods=total_methods,
        overall_avg_function_length=round(avg_func_len, 2),
        overall_avg_method_length=round(avg_method_len, 2),
        overall_avg_parameters=round(avg_params, 2),
        overall_cyclomatic_complexity=total_cyclomatic,
        file_summaries=file_summaries,
    )


# Alias for backwards compatibility
analyze_complexity = analyze