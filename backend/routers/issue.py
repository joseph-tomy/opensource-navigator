from dataclasses import asdict
from fastapi import APIRouter, HTTPException

from analyzers.issue_analyzer import analyze_issue
from schemas.request import IssueRequest
from services.analysis_service import (
    AnalysisPipelineError,
    get_cached_ir,
    run_repository_analysis,
)

router = APIRouter(
    prefix="/issue",
    tags=["Issue"]
)


@router.post("/analyze")
def analyze_issue_route(request: IssueRequest):
    """
    Analyze an issue description against a cached repository IR or local/remote path.
    """
    if not request.issue or not request.issue.strip():
        raise HTTPException(status_code=400, detail="Issue description must be non-empty.")

    try:
        repo_ir = get_cached_ir(request.repo_path)
        if repo_ir is not None:
            report = analyze_issue(repo_ir, request.issue)
            return report.to_dict() if hasattr(report, "to_dict") else asdict(report)

        result = run_repository_analysis(request.repo_path, issue_description=request.issue)
        return result.issue_analysis or {}

    except AnalysisPipelineError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))