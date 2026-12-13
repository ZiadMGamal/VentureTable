"""
NYC Socrata Connector - Real connector for NYC DOHMH Restaurant Inspection Data.
Socrata dataset ID: 43nn-pn8j
"""
import os
from datetime import date, datetime
from typing import Sequence, Optional
from sodapy import Socrata

from app.domain.entities import Competitor, AreaStats
from app.domain.value_objects import Location
from app.infrastructure.connectors.base import DataConnector, ConnectorInfo


class NYCSocrataConnector:
    """Real NYC Open Data connector using Socrata API."""

    def __init__(self, app_token: Optional[str] = None):
        self.app_token = app_token or os.getenv("SOCRATA_APP_TOKEN")
        self.dataset_id = "43nn-pn8j"
        self.client = Socrata("data.cityofnewyork.us", self.app_token) if self.app_token else None

    @property
    def name(self) -> str:
        return "nyc_socrata"

    @property
    def display_name(self) -> str:
        return "NYC Restaurant Inspections (Socrata)"

    @property
    def description(self) -> str:
        return "NYC DOHMH Restaurant Inspection Results from NYC Open Data"

    async def fetch(self, location: Location, cuisine: Optional[str] = None) -> Sequence[Competitor]:
        """Fetch competitors from Socrata API."""
        if not self.client:
            return []

        # Build SoQL query
        where_clauses = []
        if cuisine:
            where_clauses.append(f"cuisine_description LIKE '%{cuisine}%'")

        if location.type == 'zip':
            where_clauses.append(f"zipcode = '{location.value}'")
        elif location.type == 'borough':
            where_clauses.append(f"boro = '{location.value.upper()}'")
        elif location.type == 'point':
            # For point queries, we'd need to fetch all and filter (or use $within_circle)
            # Using $within_circle: https://dev.socrata.com/docs/queries/within_circle.html
            lat, lon = map(float, location.value.split(','))
            radius_deg = (location.radius_meters or 1000) / 111000  # rough conversion
            where_clauses.append(f"within_circle(location, {lat}, {lon}, {radius_deg})")

        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"

        # Query with deduplication - get latest inspection per camis
        query = f"""
            SELECT camis, dba, cuisine_description, boro, zipcode,
                   latitude, longitude, grade, score, inspection_date
            FROM {self.dataset_id}
            WHERE {where_clause}
            AND latitude IS NOT NULL
            AND longitude IS NOT NULL
            AND inspection_date != '1900-01-01'
            ORDER BY camis, inspection_date DESC
        """

        try:
            results = self.client.get(self.dataset_id, query=query, limit=50000)
        except Exception as e:
            print(f"Socrata fetch error: {e}")
            return []

        # Deduplicate by camis (keep first = latest inspection)
        seen = set()
        competitors = []
        for row in results:
            camis = row.get('camis')
            if not camis or camis in seen:
                continue
            seen.add(camis)

            try:
                competitors.append(Competitor(
                    camis=camis,
                    dba=row.get('dba', ''),
                    cuisine=row.get('cuisine_description', ''),
                    borough=row.get('boro', ''),
                    zipcode=row.get('zipcode') or None,
                    latitude=float(row['latitude']),
                    longitude=float(row['longitude']),
                    grade=row.get('grade') or None,
                    score=int(row['score']) if row.get('score') else None,
                    inspection_date=datetime.strptime(row['inspection_date'], '%Y-%m-%d').date()
                    if row.get('inspection_date') else None,
                    created_at=datetime.utcnow()
                ))
            except (ValueError, KeyError):
                continue

        return competitors

    async def stats(self, location: Location) -> Optional[AreaStats]:
        """Fetch area stats - for NYC, this comes from our local AreaStats table (Census data)."""
        # This connector doesn't provide income data directly
        # Income data comes from the bundled Census CSV
        return None

    async def health_check(self) -> ConnectorInfo:
        if not self.client:
            return ConnectorInfo(
                name=self.name,
                display_name=self.display_name,
                description=self.description,
                is_active=False,
                last_error="No Socrata app token configured"
            )

        try:
            # Test connection with a simple query
            self.client.get(self.dataset_id, limit=1)
            return ConnectorInfo(
                name=self.name,
                display_name=self.display_name,
                description=self.description,
                is_active=True,
                last_sync=date.today()
            )
        except Exception as e:
            return ConnectorInfo(
                name=self.name,
                display_name=self.display_name,
                description=self.description,
                is_active=False,
                last_error=str(e)
            )

    async def sync(self) -> int:
        """Full sync would be done by scripts/import_nyc.py, not here."""
        return 0


# Convenience function for import script
def get_socrata_client(app_token: Optional[str] = None) -> Optional[Socrata]:
    token = app_token or os.getenv("SOCRATA_APP_TOKEN")
    if not token:
        return None
    return Socrata("data.cityofnewyork.us", token)

