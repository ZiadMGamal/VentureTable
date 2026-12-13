from datetime import date
from typing import Optional
from .entities import Venture, Competitor, AreaStats, CostBand, BusinessPlan
from .value_objects import Location, Cuisine, Radius, Coordinates


def validate_venture_intake(
    name: str,
    cuisine: str,
    budget: int,
    target_customers: str,
    seats: int,
    preferred_boroughs: list[str],
    location: Location
) -> list[str]:
    """Validate venture intake data. Returns list of error messages (empty if valid)."""
    errors = []

    if not name or not name.strip():
        errors.append("Venture name is required")

    if not cuisine or not cuisine.strip():
        errors.append("Cuisine is required")

    if budget <= 0:
        errors.append("Budget must be positive")

    if not target_customers or not target_customers.strip():
        errors.append("Target customers description is required")

    if seats <= 0:
        errors.append("Seats must be positive")

    if not preferred_boroughs:
        errors.append("At least one preferred borough is required")

    valid_boroughs = {'Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island'}
    for borough in preferred_boroughs:
        if borough not in valid_boroughs:
            errors.append(f"Invalid borough: {borough}")

    if location.type == 'zip':
        if not location.value.isdigit() or len(location.value) != 5:
            errors.append("ZIP code must be 5 digits")
    elif location.type == 'borough':
        if location.value not in valid_boroughs:
            errors.append(f"Invalid borough for location: {location.value}")
    elif location.type == 'point':
        if location.radius_meters is None or location.radius_meters <= 0:
            errors.append("Point location requires positive radius")

    return errors


def haversine_distance(coord1: Coordinates, coord2: Coordinates) -> float:
    """Calculate distance in meters between two coordinates using haversine formula."""
    from math import radians, sin, cos, sqrt, atan2

    R = 6371000  # Earth radius in meters

    lat1, lon1 = radians(coord1.latitude), radians(coord1.longitude)
    lat2, lon2 = radians(coord2.latitude), radians(coord2.longitude)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return R * c


def filter_competitors_by_radius(
    competitors: list[Competitor],
    center: Coordinates,
    radius: Radius
) -> list[Competitor]:
    """Filter competitors within radius of center point."""
    result = []
    for comp in competitors:
        dist = haversine_distance(center, comp.coordinates)
        if dist <= radius.meters:
            result.append(comp)
    return result


def filter_competitors_by_cuisine(
    competitors: list[Competitor],
    cuisine: str
) -> list[Competitor]:
    """Filter competitors by cuisine (case-insensitive partial match)."""
    cuisine_lower = cuisine.lower()
    return [c for c in competitors if cuisine_lower in c.cuisine.lower()]


def _format_date(d) -> Optional[str]:
    if not d:
        return None
    if isinstance(d, str):
        return d
    return d.isoformat()


def calculate_area_stats(
    competitors: list[Competitor],
    area_stats: Optional[AreaStats]
) -> dict:
    """Calculate aggregate statistics for an area."""
    income_as_of = _format_date(area_stats.as_of_date) if area_stats else None

    if not competitors:
        return {
            'total_competitors': 0,
            'by_grade': {'A': 0, 'B': 0, 'C': 0, 'P': 0, 'Z': 0, 'Unknown': 0},
            'avg_score': None,
            'cuisines': {},
            'median_income': area_stats.median_income if area_stats else None,
            'population': area_stats.population if area_stats else None,
            'income_as_of': income_as_of
        }

    by_grade = {'A': 0, 'B': 0, 'C': 0, 'P': 0, 'Z': 0, 'Unknown': 0}
    scores = []
    cuisines = {}

    for comp in competitors:
        grade = comp.grade or 'Unknown'
        if grade in by_grade:
            by_grade[grade] += 1
        else:
            by_grade['Unknown'] += 1

        if comp.score is not None:
            scores.append(comp.score)

        cuisine_key = comp.cuisine
        cuisines[cuisine_key] = cuisines.get(cuisine_key, 0) + 1

    return {
        'total_competitors': len(competitors),
        'by_grade': by_grade,
        'avg_score': round(sum(scores) / len(scores), 1) if scores else None,
        'cuisines': cuisines,
        'median_income': area_stats.median_income if area_stats else None,
        'population': area_stats.population if area_stats else None,
        'income_as_of': income_as_of
    }


def deduplicate_competitors(competitors: list[Competitor]) -> list[Competitor]:
    """Deduplicate by camis, keeping the latest inspection."""
    by_camis: dict[str, Competitor] = {}
    for comp in competitors:
        existing = by_camis.get(comp.camis)
        if existing is None or (comp.inspection_date and existing.inspection_date and comp.inspection_date > existing.inspection_date):
            by_camis[comp.camis] = comp
    return list(by_camis.values())


def validate_competitor_row(row: dict) -> tuple[bool, Optional[str]]:
    """Validate a raw competitor row from import. Returns (is_valid, error_message)."""
    required_fields = ['camis', 'dba', 'cuisine', 'borough', 'latitude', 'longitude']
    for field in required_fields:
        if not row.get(field):
            return False, f"Missing required field: {field}"

    try:
        lat = float(row['latitude'])
        lon = float(row['longitude'])
        Coordinates(lat, lon)
    except (ValueError, TypeError):
        return False, "Invalid coordinates"

    inspection_date_str = row.get('inspection_date')
    if inspection_date_str == '1900-01-01':
        return False, "Placeholder date 1900-01-01"

    grade = row.get('grade')
    if grade and grade.upper() not in {'A', 'B', 'C', 'P', 'Z', ''}:
        return False, f"Invalid grade: {grade}"

    return True, None


def estimate_startup_cost(
    cost_band: CostBand,
    seats: int,
    borough: str
) -> dict:
    """Estimate startup costs using cost bands."""
    # Scale rent by seats (rough heuristic)
    rent_factor = max(0.5, min(2.0, seats / 50))
    monthly_rent = int(cost_band.rent_mid * rent_factor)

    # Equipment scales with kitchen size
    equipment = cost_band.equipment_mid

    # Staff: assume 1 staff per 15 seats, 1.5x for kitchen
    staff_count = max(2, seats / 15 * 1.5)
    monthly_staff = int(cost_band.staff_mid * (staff_count / 10))

    # One-time costs
    one_time = equipment + int(monthly_rent * 3)  # 3 months deposit

    # Monthly operating
    monthly = monthly_rent + monthly_staff

    return {
        'one_time_costs': {
            'equipment': equipment,
            'rent_deposit': int(monthly_rent * 3),
            'licenses_permits': 5000,
            'initial_inventory': 8000,
            'marketing_launch': 10000,
            'total': one_time + 5000 + 8000 + 10000
        },
        'monthly_costs': {
            'rent': monthly_rent,
            'staff': monthly_staff,
            'utilities': int(monthly_rent * 0.1),
            'insurance': 500,
            'marketing': 2000,
            'total': monthly + int(monthly_rent * 0.1) + 500 + 2000
        },
        'assumptions': {
            'source': cost_band.source,
            'as_of': cost_band.as_of_date.isoformat(),
            'borough': borough,
            'note': 'All cost figures are rough assumptions based on borough averages. Edit cost_bands.csv to adjust.'
        }
    }

