"""Venture Service - Business logic for ventures."""
from typing import Sequence, Optional
from datetime import datetime

from app.domain.entities import Venture, User
from app.domain.value_objects import Location
from app.domain.repository import Repository, generate_id
from app.domain.rules import validate_venture_intake


class VentureService:
    """Application service for venture operations."""

    def __init__(self, repo: Repository):
        self.repo = repo

    async def create_venture(
        self,
        user_id: str,
        name: str,
        cuisine: str,
        budget: int,
        target_customers: str,
        seats: int,
        preferred_boroughs: list[str],
        location: Location
    ) -> Venture:
        """Create a new venture after validation."""
        # Validate
        errors = validate_venture_intake(
            name=name, cuisine=cuisine, budget=budget,
            target_customers=target_customers, seats=seats,
            preferred_boroughs=preferred_boroughs, location=location
        )
        if errors:
            raise ValueError("; ".join(errors))

        # Verify user exists
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        venture = Venture(
            id=generate_id(),
            user_id=user_id,
            name=name,
            cuisine=cuisine,
            budget=budget,
            target_customers=target_customers,
            seats=seats,
            preferred_boroughs=preferred_boroughs,
            location_type=location.type,
            location_value=location.value,
            radius_meters=location.radius_meters,
            created_at=datetime.utcnow()
        )

        return await self.repo.create_venture(venture)

    async def get_venture(self, venture_id: str, user_id: str) -> Optional[Venture]:
        """Get venture by ID with ownership check."""
        venture = await self.repo.get_venture(venture_id)
        if not venture or venture.user_id != user_id:
            return None
        return venture

    async def list_ventures(self, user_id: str) -> Sequence[Venture]:
        """List all ventures for a user."""
        return await self.repo.get_ventures_by_user(user_id)

