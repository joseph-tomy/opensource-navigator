from typing import Optional
from pydantic import BaseModel


class RepositoryRequest(BaseModel):
    repo_url: Optional[str] = None
    repo_path: Optional[str] = None
    issue: Optional[str] = None


class IssueRequest(BaseModel):
    repo_path: str
    issue: str


class SearchRequest(BaseModel):
    query: Optional[str] = None
    q: Optional[str] = None
    top_k: Optional[int] = None