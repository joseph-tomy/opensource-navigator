from fastapi import APIRouter

from ranking.ranking_engine import rank_repository
from schemas.request import IssueRequest

router = APIRouter(
    prefix="/ranking",
    tags=["Ranking"]
)


@router.post("/")
def ranking_route(request: IssueRequest):

    return rank_repository(
        request.repo_path,
        request.issue
    )