from fastapi import FastAPI

from daep_platform.config import get_settings
from services.api.routes.workflows import router as workflows_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
)

app.include_router(workflows_router)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "healthy"}