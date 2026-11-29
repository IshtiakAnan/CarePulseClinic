from fastapi import Request

from app.services.container import ServiceContainer


def get_container(request: Request) -> ServiceContainer:
    """Resolve the application-scoped ServiceContainer from FastAPI app state."""
    return request.app.state.container
