"""
issue_analyzer.py

Provides language-agnostic GitHub issue & bug report matching for OpenSource Navigator.
Consumes ONLY the RepositoryIR Intermediate Representation, matching issue description terms
against symbols (functions, classes, interfaces, variables, docstrings, comments, file paths)
and returning structured match scores with human-readable explanations.
"""

from dataclasses import dataclass, field
import hashlib
import re
from typing import Dict, List, Optional, Set

from ir.models import RepositoryIR, FileIR
from ir.validators import validate_repository_ir


class IssueAnalysisError(Exception):
    """Base exception for Issue Analyzer errors."""

    pass


@dataclass
class SymbolMatch:
    """Represents a matched symbol with relevance score and explanation."""

    symbol_id: str
    symbol_name: str
    qualified_name: str
    symbol_type: str  # "function", "method", "class", "interface", "variable", "comment", "file"
    file_path: str
    match_score: float
    reason: str


@dataclass
class FileIssueMatch:
    """Aggregated issue match summary for a single file."""

    file_id: str
    file_path: str
    language: str
    total_score: float
    matched_symbols: List[SymbolMatch] = field(default_factory=list)


@dataclass
class IssueMatchReport:
    """Complete repository-wide issue matching report."""

    repository_id: str
    repository_name: str
    issue_description: str
    total_matches: int
    top_matched_files: List[FileIssueMatch] = field(default_factory=list)
    top_matched_symbols: List[SymbolMatch] = field(default_factory=list)


def _tokenize(text: str) -> Set[str]:
    """Tokenize text into lowercase alphanumeric keywords."""
    if not text:
        return set()
    return set(re.findall(r"[a-zA-Z0-9_]+", text.lower()))


def analyze(repo_ir: RepositoryIR, issue_description: str, validate: bool = True) -> IssueMatchReport:
    """
    Analyze an issue description against a RepositoryIR to locate relevant symbols and files.

    Args:
        repo_ir (RepositoryIR): The complete repository Intermediate Representation.
        issue_description (str): Natural language bug report, ticket title, or query.
        validate (bool): Whether to validate repo_ir before analysis.

    Returns:
        IssueMatchReport: Ranked symbols and files with match scores and explanations.

    Raises:
        IssueAnalysisError: If repo_ir is invalid or issue_description is empty.
    """
    if not isinstance(repo_ir, RepositoryIR):
        raise IssueAnalysisError(f"Expected RepositoryIR instance, got '{type(repo_ir).__name__}'")

    if not isinstance(issue_description, str) or not issue_description.strip():
        raise IssueAnalysisError("Issue description must be a non-empty string.")

    if validate:
        try:
            validate_repository_ir(repo_ir)
        except Exception as e:
            raise IssueAnalysisError(f"Invalid RepositoryIR provided to Issue Analyzer: {e}") from e

    issue_tokens = _tokenize(issue_description)
    if not issue_tokens:
        return IssueMatchReport(
            repository_id=repo_ir.id,
            repository_name=repo_ir.repository_name,
            issue_description=issue_description,
            total_matches=0,
        )

    all_symbol_matches: List[SymbolMatch] = []
    file_matches: List[FileIssueMatch] = []

    for file_ir in repo_ir.files:
        file_matched_symbols: List[SymbolMatch] = []
        file_score = 0.0

        # 1. Match File Path & Name
        file_path_tokens = _tokenize(file_ir.relative_path)
        path_intersection = issue_tokens.intersection(file_path_tokens)
        if path_intersection:
            score = len(path_intersection) * 4.0
            reason = f"File path '{file_ir.relative_path}' matches keywords: {', '.join(sorted(path_intersection))}"
            symbol_match = SymbolMatch(
                symbol_id=file_ir.id,
                symbol_name=file_ir.name,
                qualified_name=file_ir.relative_path,
                symbol_type="file",
                file_path=file_ir.relative_path,
                match_score=score,
                reason=reason,
            )
            file_matched_symbols.append(symbol_match)
            all_symbol_matches.append(symbol_match)
            file_score += score

        # 2. Match Standalone Functions
        for fn in file_ir.functions:
            fn_tokens = _tokenize(fn.name)
            fn_intersection = issue_tokens.intersection(fn_tokens)
            doc_tokens = _tokenize(fn.docstring or "")
            doc_intersection = issue_tokens.intersection(doc_tokens)

            score = (len(fn_intersection) * 10.0) + (len(doc_intersection) * 3.0)

            # Check parameter names
            param_names = [p.name for p in fn.parameters]
            param_tokens = _tokenize(" ".join(param_names))
            param_intersection = issue_tokens.intersection(param_tokens)
            score += len(param_intersection) * 2.0

            if score > 0:
                matched_kw = sorted(fn_intersection | doc_intersection | param_intersection)
                reason = f"Function '{fn.name}' matches keywords: {', '.join(matched_kw)}"
                symbol_match = SymbolMatch(
                    symbol_id=fn.id,
                    symbol_name=fn.name,
                    qualified_name=fn.qualified_name,
                    symbol_type="function",
                    file_path=file_ir.relative_path,
                    match_score=score,
                    reason=reason,
                )
                file_matched_symbols.append(symbol_match)
                all_symbol_matches.append(symbol_match)
                file_score += score

        # 3. Match Classes & Methods
        for cls in file_ir.classes:
            cls_tokens = _tokenize(cls.name)
            cls_intersection = issue_tokens.intersection(cls_tokens)
            cls_doc_tokens = _tokenize(cls.docstring or "")
            cls_doc_intersection = issue_tokens.intersection(cls_doc_tokens)

            score = (len(cls_intersection) * 10.0) + (len(cls_doc_intersection) * 3.0)
            if score > 0:
                matched_kw = sorted(cls_intersection | cls_doc_intersection)
                reason = f"Class '{cls.name}' matches keywords: {', '.join(matched_kw)}"
                symbol_match = SymbolMatch(
                    symbol_id=cls.id,
                    symbol_name=cls.name,
                    qualified_name=cls.qualified_name,
                    symbol_type="class",
                    file_path=file_ir.relative_path,
                    match_score=score,
                    reason=reason,
                )
                file_matched_symbols.append(symbol_match)
                all_symbol_matches.append(symbol_match)
                file_score += score

            # Match Methods within Class
            for m in cls.methods:
                m_tokens = _tokenize(m.name)
                m_intersection = issue_tokens.intersection(m_tokens)
                m_doc_tokens = _tokenize(m.docstring or "")
                m_doc_intersection = issue_tokens.intersection(m_doc_tokens)

                m_score = (len(m_intersection) * 8.0) + (len(m_doc_intersection) * 3.0)
                if m_score > 0:
                    matched_kw = sorted(m_intersection | m_doc_intersection)
                    reason = f"Method '{m.name}' in class '{cls.name}' matches keywords: {', '.join(matched_kw)}"
                    symbol_match = SymbolMatch(
                        symbol_id=m.id,
                        symbol_name=m.name,
                        qualified_name=m.qualified_name,
                        symbol_type="method",
                        file_path=file_ir.relative_path,
                        match_score=m_score,
                        reason=reason,
                    )
                    file_matched_symbols.append(symbol_match)
                    all_symbol_matches.append(symbol_match)
                    file_score += m_score

        # 4. Match Interfaces
        for iface in file_ir.interfaces:
            iface_tokens = _tokenize(iface.name)
            iface_intersection = issue_tokens.intersection(iface_tokens)
            score = len(iface_intersection) * 10.0
            if score > 0:
                reason = f"Interface '{iface.name}' matches keywords: {', '.join(sorted(iface_intersection))}"
                symbol_match = SymbolMatch(
                    symbol_id=iface.id,
                    symbol_name=iface.name,
                    qualified_name=iface.qualified_name,
                    symbol_type="interface",
                    file_path=file_ir.relative_path,
                    match_score=score,
                    reason=reason,
                )
                file_matched_symbols.append(symbol_match)
                all_symbol_matches.append(symbol_match)
                file_score += score

        # 5. Match Comments
        for cmt in file_ir.comments:
            cmt_tokens = _tokenize(cmt.content)
            cmt_intersection = issue_tokens.intersection(cmt_tokens)
            if cmt_intersection:
                score = len(cmt_intersection) * 2.0
                reason = f"Comment matches keywords: {', '.join(sorted(cmt_intersection))}"
                cmt_digest = hashlib.sha256(cmt.content.encode("utf-8")).hexdigest()[:12]
                symbol_match = SymbolMatch(
                    symbol_id=f"comment_{file_ir.id}_{cmt_digest}",
                    symbol_name="Comment",
                    qualified_name=f"{file_ir.relative_path}:comment",
                    symbol_type="comment",
                    file_path=file_ir.relative_path,
                    match_score=score,
                    reason=reason,
                )
                file_matched_symbols.append(symbol_match)
                all_symbol_matches.append(symbol_match)
                file_score += score

        if file_score > 0:
            file_matched_symbols.sort(key=lambda s: s.match_score, reverse=True)
            file_matches.append(
                FileIssueMatch(
                    file_id=file_ir.id,
                    file_path=file_ir.relative_path,
                    language=file_ir.language,
                    total_score=round(file_score, 2),
                    matched_symbols=file_matched_symbols,
                )
            )

    # Sort files and symbols descending by score
    file_matches.sort(key=lambda f: f.total_score, reverse=True)
    all_symbol_matches.sort(key=lambda s: s.match_score, reverse=True)

    return IssueMatchReport(
        repository_id=repo_ir.id,
        repository_name=repo_ir.repository_name,
        issue_description=issue_description,
        total_matches=len(all_symbol_matches),
        top_matched_files=file_matches,
        top_matched_symbols=all_symbol_matches[:20],
    )


# Alias for backwards compatibility
analyze_issue = analyze