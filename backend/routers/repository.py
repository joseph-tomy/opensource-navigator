from fastapi import APIRouter

from schemas.request import RepositoryRequest
from services.github_service import clone_repository
from services.repo_service import analyze_repository

router = APIRouter(
    prefix="/repository",
    tags=["Repository"]
)


@router.post("/analyze")
def analyze_repository_route(request: RepositoryRequest):

    path = clone_repository(request.repo_url)

    report = analyze_repository(path)

    return report