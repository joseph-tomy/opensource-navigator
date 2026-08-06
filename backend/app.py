from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers.repository import router as repository_router
from routers.issue import router as issue_router
from routers.ranking import router as ranking_router

app = FastAPI(
    title="OpenSource Navigator",
    version="1.0.0",
    description="AI-powered repository analysis platform."
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "OpenSource Navigator API",
        "version": "1.0.0"
    }


app.include_router(repository_router)
app.include_router(issue_router)
app.include_router(ranking_router)