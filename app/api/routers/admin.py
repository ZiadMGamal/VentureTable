"""Admin router - connector status."""
from fastapi import APIRouter, Depends
from typing import Sequence

from app.api.schemas import ConnectorInfoResponse
from app.infrastructure.connectors.registry import get_registry, ConnectorRegistry
from app.api.auth import get_current_user_id
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.api.auth import get_repo

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/connectors", response_model=list[ConnectorInfoResponse])
async def get_connectors(
    registry: ConnectorRegistry = Depends(get_registry),
    user_id: str = Depends(get_current_user_id),
    repo: SQLiteRepository = Depends(get_repo)
):
    """Get status of all data connectors."""
    # In a real app, you might want to restrict this to admin users
    # For demo, allow any authenticated user
    connector_infos = await registry.health_check_all()
    return [
        ConnectorInfoResponse(
            name=info.name,
            display_name=info.display_name,
            description=info.description,
            is_active=info.is_active,
            last_sync=info.last_sync,
            last_error=info.last_error
        )
        for info in connector_infos
    ]

