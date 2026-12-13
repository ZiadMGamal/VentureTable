from dataclasses import dataclass
from typing import Literal, Optional


@dataclass(frozen=True)
class Coordinates:
    latitude: float
    longitude: float

    def __post_init__(self):
        if not -90 <= self.latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90")
        if not -180 <= self.longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180")


@dataclass(frozen=True)
class Radius:
    meters: int

    def __post_init__(self):
        if self.meters <= 0:
            raise ValueError("Radius must be positive")
        if self.meters > 50000:
            raise ValueError("Radius cannot exceed 50km")


@dataclass(frozen=True)
class Cuisine:
    name: str

    def __post_init__(self):
        if not self.name or not self.name.strip():
            raise ValueError("Cuisine name cannot be empty")
        object.__setattr__(self, 'name', self.name.strip().title())


Grade = Literal['A', 'B', 'C', 'P', 'Z']
VALID_GRADES = {'A', 'B', 'C', 'P', 'Z'}

def is_valid_grade(grade: Optional[str]) -> bool:
    if grade is None or grade == '':
        return True
    return grade.upper() in VALID_GRADES


LocationType = Literal['zip', 'borough', 'point']

@dataclass(frozen=True)
class Location:
    type: LocationType
    value: str
    radius_meters: Optional[int] = None

    def __post_init__(self):
        if self.type == 'point':
            if self.radius_meters is None:
                raise ValueError("Point location requires radius_meters")
            if ',' not in self.value:
                raise ValueError("Point value must be 'lat,lon'")
            lat_str, lon_str = self.value.split(',', 1)
            try:
                lat = float(lat_str.strip())
                lon = float(lon_str.strip())
                Coordinates(lat, lon)
            except ValueError:
                raise ValueError("Invalid coordinates in point value")

