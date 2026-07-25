from fastapi import APIRouter, HTTPException

from analyzers.issue_analyzer import analyze_issue
from schemas.request import IssueRequest

router = APIRouter(
    prefix="/issue",
    tags=["Issue"]
)


@router.post("/analyze")
def analyze_issue_route(request: IssueRequest):
    try:
        return analyze_issue(
            request.repo_path,
            request.issue
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )