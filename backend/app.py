from fastapi import FastAPI

from routers.repository import router as repository_router
from routers.issue import router as issue_router
from routers.ranking import router as ranking_router

app = FastAPI(
    title="OpenSource Navigator",
    version="1.0.0",
    description="AI-powered repository analysis platform."
)


@app.get("/")
def home():
    return {
        "message": "OpenSource Navigator API"
    }


app.include_router(repository_router)
app.include_router(issue_router)
app.include_router(ranking_router)