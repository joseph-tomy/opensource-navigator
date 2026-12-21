"""
import_analyzer.py

Provides language-agnostic import analysis for the OpenSource Navigator.
Consumes ONLY the RepositoryIR (or FileIR) Intermediate Representation,
extracting import statistics, detecting duplicates, and building top-module metrics.
"""

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ir.models import ImportIR, RepositoryIR, FileIR
from ir.validators import validate_repository_ir


class ImportAnalysisError(Exception):
    """Base exception for Import Analyzer errors."""

    pass


@dataclass
class FileImportSummary:
    """Summary of import metrics for a single source file."""

    file_id: str
    file_path: str
    language: str
    total_imports: int
    unique_imports: List[str]
    duplicate_imports: List[str]
    relative_imports_count: int
    external_imports_count: int


@dataclass
class ImportAnalysisReport:
    """Complete repository-wide import analysis report."""

    repository_id: str
    repository_name: str
    total_imports: int
    total_unique_modules: int
    total_duplicate_imports: int
    file_summaries: List[FileImportSummary] = field(default_factory=list)
    top_imported_modules: Dict[str, int] = field(default_factory=dict)
    language_import_counts: Dict[str, int] = field(default_factory=dict)
    all_imports: List[ImportIR] = field(default_factory=list)


def analyze_file_imports(file_ir: FileIR) -> FileImportSummary:
    """
    Analyze imports for a single FileIR object.

    Args:
        file_ir (FileIR): The file IR instance to analyze.

    Returns:
        FileImportSummary: Detailed import metrics for the file.
    """
    modules_seen: set[str] = set()
    duplicate_modules: set[str] = set()
    unique_modules_list: List[str] = []
    relative_count = 0
    external_count = 0

    for imp in file_ir.imports:
        mod = imp.module
        if imp.is_relative or mod.startswith("."):
            relative_count += 1
        else:
            external_count += 1

        if mod in modules_seen:
            duplicate_modules.add(mod)
        else:
            modules_seen.add(mod)
            unique_modules_list.append(mod)

    return FileImportSummary(
        file_id=file_ir.id,
        file_path=file_ir.relative_path,
        language=file_ir.language,
        total_imports=len(file_ir.imports),
        unique_imports=unique_modules_list,
        duplicate_imports=sorted(list(duplicate_modules)),
        relative_imports_count=relative_count,
        external_imports_count=external_count,
    )


def analyze(repo_ir: RepositoryIR, validate: bool = True) -> ImportAnalysisReport:
    """
    Analyze all imports across a RepositoryIR in a single pass.

    Args:
        repo_ir (RepositoryIR): The complete repository Intermediate Representation.
        validate (bool): Whether to validate repo_ir before analysis.

    Returns:
        ImportAnalysisReport: Language-agnostic import analysis metrics.

    Raises:
        ImportAnalysisError: If repo_ir is invalid or malformed.
    """
    if not isinstance(repo_ir, RepositoryIR):
        raise ImportAnalysisError(f"Expected RepositoryIR instance, got '{type(repo_ir).__name__}'")

    if validate:
        try:
            validate_repository_ir(repo_ir)
        except Exception as e:
            raise ImportAnalysisError(f"Invalid RepositoryIR provided to Import Analyzer: {e}") from e

    file_summaries: List[FileImportSummary] = []
    all_imports: List[ImportIR] = []
    module_counter: Counter = Counter()
    lang_counter: Counter = Counter()

    total_imports = 0
    total_duplicates = 0

    for file_ir in repo_ir.files:
        modules_seen: set[str] = set()
        duplicate_modules: set[str] = set()
        unique_modules_list: List[str] = []
        relative_count = 0
        external_count = 0

        for imp in file_ir.imports:
            mod = imp.module
            if imp.is_relative or mod.startswith("."):
                relative_count += 1
            else:
                external_count += 1

            if mod in modules_seen:
                duplicate_modules.add(mod)
            else:
                modules_seen.add(mod)
                unique_modules_list.append(mod)

            module_counter[mod] += 1
            all_imports.append(imp)

        imp_count = len(file_ir.imports)
        summary = FileImportSummary(
            file_id=file_ir.id,
            file_path=file_ir.relative_path,
            language=file_ir.language,
            total_imports=imp_count,
            unique_imports=unique_modules_list,
            duplicate_imports=sorted(list(duplicate_modules)),
            relative_imports_count=relative_count,
            external_imports_count=external_count,
        )
        file_summaries.append(summary)

        total_imports += imp_count
        total_duplicates += len(duplicate_modules)
        lang_counter[file_ir.language] += imp_count

    top_modules = dict(module_counter.most_common(10))

    return ImportAnalysisReport(
        repository_id=repo_ir.id,
        repository_name=repo_ir.repository_name,
        total_imports=total_imports,
        total_unique_modules=len(module_counter),
        total_duplicate_imports=total_duplicates,
        file_summaries=file_summaries,
        top_imported_modules=top_modules,
        language_import_counts=dict(lang_counter),
        all_imports=all_imports,
    )