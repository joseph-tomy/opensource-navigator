from pydantic import BaseModel


class RepositoryRequest(BaseModel):
    repo_url: str


class IssueRequest(BaseModel):
    repo_path: str
    issue: str