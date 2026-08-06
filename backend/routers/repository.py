from fastapi import APIRouter

from schemas.request import RepositoryRequest, IssueRequest
from services.github_service import clone_repository
from services.repo_service import analyze_repository
from graph import build_repository_graph

router = APIRouter(
    prefix="/repository",
    tags=["Repository"]
)


@router.post("/analyze")
def analyze_repository_route(request: RepositoryRequest):
    path = clone_repository(request.repo_url)
    report = analyze_repository(path)
    return report


@router.post("/graph")
def repository_graph_route(request: IssueRequest):
    graph = build_repository_graph(request.repo_path)
    return graph.to_dict()