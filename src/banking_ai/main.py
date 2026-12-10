from fastapi import FastAPI

from banking_ai.core.config import get_settings

settings = get_settings()


def create_app() -> FastAPI:

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=("Agentic AI Banking and Quality Engineering Platform"),
    )

    @app.get("/")
    def root() -> dict[str, str]:

        return {
            "application": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
        }

    @app.get("/health")
    def health_check() -> dict[str, str]:

        return {
            "status": "healthy",
            "service": "banking-ai",
            "version": settings.app_version,
        }

    return app


app = create_app()
