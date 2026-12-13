"""
Egypt Mock Connector - Tiny mock connector for Cairo to prove the plugin model works.
This demonstrates that adding a new city = one new connector, no core changes.
"""
from datetime import date, datetime
from typing import Optional, Sequence

from app.domain.entities import Competitor, AreaStats
from app.domain.value_objects import Location
from app.infrastructure.connectors.base import DataConnector, ConnectorInfo


# Hand-entered Cairo restaurants for demo
CAIRO_RESTAURANTS = [
    {
        "camis": "CAI001",
        "dba": "Khan El Khalili Kitchen",
        "cuisine": "Egyptian",
        "borough": "Cairo",
        "zipcode": "11511",
        "latitude": 30.0508,
        "longitude": 31.2335,
        "grade": "A",
        "score": 8,
        "inspection_date": date(2024, 1, 15)
    },
    {
        "camis": "CAI002",
        "dba": "Nile View Seafood",
        "cuisine": "Seafood",
        "borough": "Cairo",
        "zipcode": "11511",
        "latitude": 30.0492,
        "longitude": 31.2351,
        "grade": "A",
        "score": 10,
        "inspection_date": date(2024, 2, 20)
    },
    {
        "camis": "CAI003",
        "dba": "Zamalek Bistro",
        "cuisine": "Mediterranean",
        "borough": "Cairo",
        "zipcode": "11211",
        "latitude": 30.0623,
        "longitude": 31.2197,
        "grade": "B",
        "score": 18,
        "inspection_date": date(2024, 1, 10)
    },
    {
        "camis": "CAI004",
        "dba": "Downtown Falafel",
        "cuisine": "Egyptian",
        "borough": "Cairo",
        "zipcode": "11511",
        "latitude": 30.0475,
        "longitude": 31.2368,
        "grade": "A",
        "score": 7,
        "inspection_date": date(2024, 3, 5)
    },
    {
        "camis": "CAI005",
        "dba": "Maadi Italian",
        "cuisine": "Italian",
        "borough": "Cairo",
        "zipcode": "11431",
        "latitude": 29.9619,
        "longitude": 31.2564,
        "grade": "B",
        "score": 22,
        "inspection_date": date(2024, 2, 28)
    },
    {
        "camis": "CAI006",
        "dba": "Heliopolis Sushi",
        "cuisine": "Japanese",
        "borough": "Cairo",
        "zipcode": "11341",
        "latitude": 30.0945,
        "longitude": 31.3156,
        "grade": "A",
        "score": 9,
        "inspection_date": date(2024, 1, 22)
    },
    {
        "camis": "CAI007",
        "dba": "Giza Kebab House",
        "cuisine": "Egyptian",
        "borough": "Giza",
        "zipcode": "12511",
        "latitude": 30.0131,
        "longitude": 31.2089,
        "grade": "C",
        "score": 30,
        "inspection_date": date(2024, 3, 10)
    },
    {
        "camis": "CAI008",
        "dba": "Sheikh Zayed Burger",
        "cuisine": "American",
        "borough": "Giza",
        "zipcode": "12588",
        "latitude": 30.0456,
        "longitude": 30.9523,
        "grade": "B",
        "score": 15,
        "inspection_date": date(2024, 1, 30)
    },
    {
        "camis": "CAI009",
        "dba": "New Cairo Thai",
        "cuisine": "Thai",
        "borough": "Cairo",
        "zipcode": "11835",
        "latitude": 30.0187,
        "longitude": 31.4912,
        "grade": "A",
        "score": 11,
        "inspection_date": date(2024, 3, 12)
    },
    {
        "camis": "CAI010",
        "dba": "Alexandria Fish Market",
        "cuisine": "Seafood",
        "borough": "Alexandria",
        "zipcode": "21511",
        "latitude": 31.2001,
        "longitude": 29.9187,
        "grade": "A",
        "score": 12,
        "inspection_date": date(2024, 2, 14)
    },
]


class EgyptMockConnector:
    """Mock connector for Cairo/Egypt - proves the plugin model."""

    def __init__(self):
        pass

    @property
    def name(self) -> str:
        return "egypt_mock"

    @property
    def display_name(self) -> str:
        return "Egypt Mock Data (Cairo)"

    @property
    def description(self) -> str:
        return "Tiny mock connector with hand-entered Cairo restaurants to demonstrate plugin model"

    async def fetch(self, location: Location, cuisine: Optional[str] = None) -> Sequence[Competitor]:
        """Return mock competitors filtered by location and cuisine."""
        results = []

        for r in CAIRO_RESTAURANTS:
            # Filter by location
            if location.type == 'zip':
                if r['zipcode'] != location.value:
                    continue
            elif location.type == 'borough':
                if r['borough'].lower() != location.value.lower():
                    continue
            elif location.type == 'point':
                # Simple distance check
                from app.domain.rules import haversine_distance, Coordinates, Radius
                center = Coordinates(*map(float, location.value.split(',')))
                comp_coord = Coordinates(r['latitude'], r['longitude'])
                if haversine_distance(center, comp_coord) > (location.radius_meters or 1000):
                    continue

            # Filter by cuisine
            if cuisine and cuisine.lower() not in r['cuisine'].lower():
                continue

            results.append(Competitor(
                camis=r['camis'],
                dba=r['dba'],
                cuisine=r['cuisine'],
                borough=r['borough'],
                zipcode=r['zipcode'],
                latitude=r['latitude'],
                longitude=r['longitude'],
                grade=r['grade'],
                score=r['score'],
                inspection_date=r['inspection_date'],
                created_at=datetime.utcnow()
            ))

        return results

    async def stats(self, location: Location) -> Optional[AreaStats]:
        """Return mock area stats for Cairo ZIP codes."""
        # Mock income data for Cairo areas
        mock_income = {
            "11511": {"median_income": 120000, "population": 45000, "borough": "Cairo"},  # Downtown
            "11211": {"median_income": 180000, "population": 32000, "borough": "Cairo"},  # Zamalek
            "11431": {"median_income": 200000, "population": 28000, "borough": "Cairo"},  # Maadi
            "11341": {"median_income": 150000, "population": 35000, "borough": "Cairo"},  # Heliopolis
            "12511": {"median_income": 90000, "population": 40000, "borough": "Giza"},     # Giza
            "12588": {"median_income": 250000, "population": 15000, "borough": "Giza"},    # Sheikh Zayed
            "11835": {"median_income": 220000, "population": 20000, "borough": "Cairo"},   # New Cairo
            "21511": {"median_income": 100000, "population": 50000, "borough": "Alexandria"}, # Alexandria
        }

        zipcode = None
        if location.type == 'zip':
            zipcode = location.value
        elif location.type == 'borough':
            # Return first matching ZIP for the borough
            for z, data in mock_income.items():
                if data['borough'].lower() == location.value.lower():
                    zipcode = z
                    break

        if zipcode and zipcode in mock_income:
            data = mock_income[zipcode]
            # Count competitors in this area
            comps = await self.fetch(location)
            cuisine_counts = {}
            for c in comps:
                cuisine_counts[c.cuisine] = cuisine_counts.get(c.cuisine, 0) + 1

            return AreaStats(
                zipcode=zipcode,
                median_income=data['median_income'],
                population=data['population'],
                borough=data['borough'],
                competitor_count_by_cuisine=cuisine_counts,
                as_of_date=date(2024, 1, 1),
                created_at=datetime.utcnow()
            )

        return None

    async def health_check(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            display_name=self.display_name,
            description=self.description,
            is_active=True,
            last_sync=date.today()
        )

    async def sync(self) -> int:
        """Mock sync - returns number of mock records."""
        return len(CAIRO_RESTAURANTS)

