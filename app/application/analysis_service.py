"""Analysis Service - Location analysis logic."""
from typing import Sequence, Optional
from dataclasses import dataclass

from app.domain.entities import Venture, Competitor, AreaStats
from app.domain.value_objects import Location, Coordinates, Radius
from app.domain.repository import Repository
from app.domain.rules import (
    haversine_distance, calculate_area_stats, filter_competitors_by_cuisine,
    filter_competitors_by_radius
)


@dataclass
class AnalysisResult:
    """Result of a location analysis."""
    venture: Venture
    location: Location
    competitors: Sequence[Competitor]
    area_stats: Optional[AreaStats]
    aggregate_stats: dict


class AnalysisService:
    """Application service for location analysis."""

    def __init__(self, repo: Repository):
        self.repo = repo

    async def analyze(self, venture: Venture) -> AnalysisResult:
        """Run full location analysis for a venture."""
        location = venture.to_location()

        # Fetch competitors for this cuisine in the area
        competitors = await self.repo.get_competitors_by_cuisine_and_area(venture.cuisine, location)

        # Fetch area stats
        area_stats = None
        if location.type == 'zip':
            area_stats = await self.repo.get_area_stats(location.value)
        elif location.type == 'borough':
            stats_list = await self.repo.get_area_stats_by_borough(location.value)
            if stats_list:
                area_stats = stats_list[0]
        elif location.type == 'point':
            # For point, we could find nearest ZIP with stats
            # For now, skip area stats for point locations
            pass

        # Calculate aggregate statistics
        aggregate_stats = calculate_area_stats(list(competitors), area_stats)

        return AnalysisResult(
            venture=venture,
            location=location,
            competitors=competitors,
            area_stats=area_stats,
            aggregate_stats=aggregate_stats
        )

    async def get_competitors_in_radius(
        self, center: Coordinates, radius: Radius, cuisine: Optional[str] = None
    ) -> Sequence[Competitor]:
        """Get competitors within a radius of a point."""
        competitors = await self.repo.get_competitors_in_radius(center, radius, cuisine)
        return competitors

    async def get_area_stats(self, zipcode: str) -> Optional[AreaStats]:
        """Get area statistics for a ZIP code."""
        return await self.repo.get_area_stats(zipcode)

    async def get_competitors_geojson(
        self, center: Coordinates, radius: Radius, cuisine: Optional[str] = None
    ) -> list[dict]:
        """Get competitors as GeoJSON features for map display."""
        competitors = await self.get_competitors_in_radius(center, radius, cuisine)
        return [c.to_geojson_feature() for c in competitors]

