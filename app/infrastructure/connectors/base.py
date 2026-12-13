from typing import Optional, Protocol, Sequence
from dataclasses import dataclass
from datetime import date

from app.domain.entities import Competitor, AreaStats
from app.domain.value_objects import Location


@dataclass
class ConnectorInfo:
    """Information about a data connector."""
    name: str
    display_name: str
    description: str
    is_active: bool
    last_sync: Optional[date] = None
    last_error: Optional[str] = None


class DataConnector(Protocol):
    """Protocol for data connectors. Each city/source implements this."""

    @property
    def name(self) -> str: ...
    @property
    def display_name(self) -> str: ...
    @property
    def description(self) -> str: ...

    async def fetch(self, location: Location, cuisine: Optional[str] = None) -> Sequence[Competitor]:
        """Fetch competitors for a cuisine in a location."""
        ...

    async def stats(self, location: Location) -> Optional[AreaStats]:
        """Fetch area statistics (income, population, etc.) for a location."""
        ...

    async def health_check(self) -> ConnectorInfo:
        """Return connector status."""
        ...

    async def sync(self) -> int:
        """Sync data from source. Returns number of records synced."""
        ...

