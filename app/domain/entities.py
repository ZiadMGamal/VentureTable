from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal, Optional
import json

from .value_objects import Coordinates, Radius, Cuisine, is_valid_grade, Location, LocationType


@dataclass
class User:
    id: str
    email: str
    password_hash: str
    is_demo: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Venture:
    id: str
    user_id: str = ''
    name: str = ''
    cuisine: str = ''
    budget: int = 0
    target_customers: str = ''
    seats: int = 0
    preferred_boroughs: list[str] = field(default_factory=list)
    location_type: LocationType = 'point'
    location_value: str = '40.75,-73.99'
    radius_meters: Optional[int] = 1000
    address: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    client_name: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_location(self) -> Location:
        if self.location_type == 'point' and self.lat is not None and self.lon is not None:
            return Location(type='point', value=f"{self.lat},{self.lon}", radius_meters=self.radius_meters or 1000)
        if self.location_type == 'zip' and self.location_value:
            return Location(type='zip', value=self.location_value, radius_meters=self.radius_meters)
        if self.location_type == 'borough' and self.location_value:
            return Location(type='borough', value=self.location_value, radius_meters=self.radius_meters)
        # default: treat address geocoded point
        if self.lat is not None and self.lon is not None:
            return Location(type='point', value=f"{self.lat},{self.lon}", radius_meters=self.radius_meters or 1000)
        return Location(type='point', value='40.75,-73.99', radius_meters=self.radius_meters or 1000)


@dataclass
class Competitor:
    camis: str
    dba: str
    cuisine: str
    borough: str
    zipcode: Optional[str]
    latitude: float
    longitude: float
    grade: Optional[str]
    score: Optional[int]
    inspection_date: Optional[date]
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        if self.grade and not is_valid_grade(self.grade):
            raise ValueError(f"Invalid grade: {self.grade}")
        if self.latitude is not None and self.longitude is not None:
            Coordinates(self.latitude, self.longitude)

    @property
    def coordinates(self) -> Coordinates:
        return Coordinates(self.latitude, self.longitude)

    def to_geojson_feature(self) -> dict:
        return {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [self.longitude, self.latitude]
            },
            "properties": {
                "camis": self.camis,
                "dba": self.dba,
                "cuisine": self.cuisine,
                "borough": self.borough,
                "zipcode": self.zipcode,
                "grade": self.grade,
                "score": self.score,
                "inspection_date": (self.inspection_date.isoformat() if hasattr(self.inspection_date, "isoformat") else self.inspection_date) if self.inspection_date else None
            }
        }


@dataclass
class AreaStats:
    zipcode: str
    median_income: int
    population: int
    borough: str
    competitor_count_by_cuisine: dict[str, int]
    as_of_date: date
    created_at: datetime = field(default_factory=datetime.utcnow)

    @classmethod
    def from_json(cls, zipcode: str, median_income: int, population: int, borough: str,
                  cuisine_json: str, as_of_date: date) -> 'AreaStats':
        return cls(
            zipcode=zipcode,
            median_income=median_income,
            population=population,
            borough=borough,
            competitor_count_by_cuisine=json.loads(cuisine_json) if cuisine_json else {},
            as_of_date=as_of_date
        )

    def to_json(self) -> str:
        return json.dumps(self.competitor_count_by_cuisine)


@dataclass
class CostBand:
    borough: str
    rent_min: int
    rent_max: int
    equipment_min: int
    equipment_max: int
    staff_min: int
    staff_max: int
    source: str = "assumption"
    as_of_date: date = field(default_factory=date.today)
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def rent_mid(self) -> int:
        return (self.rent_min + self.rent_max) // 2

    @property
    def equipment_mid(self) -> int:
        return (self.equipment_min + self.equipment_max) // 2

    @property
    def staff_mid(self) -> int:
        return (self.staff_min + self.staff_max) // 2


@dataclass
class Citation:
    id: str
    plan_id: str
    section: str
    source: str
    as_of_date: date
    url: Optional[str] = None


PlanSection = Literal['concept', 'market', 'location', 'menu', 'costs', 'risks']
PlanStatus = Literal['pending', 'running', 'completed', 'failed']


@dataclass
class BusinessPlan:
    id: str
    venture_id: str
    status: PlanStatus = 'pending'
    job_id: Optional[str] = None
    sections_json: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None

    def get_sections(self) -> dict:
        if not self.sections_json:
            return {}
        return json.loads(self.sections_json)

    def set_sections(self, sections: dict):
        self.sections_json = json.dumps(sections)

