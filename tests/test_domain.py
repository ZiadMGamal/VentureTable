"""Domain layer tests - target ≥70% coverage."""
import pytest
from datetime import date, datetime
from uuid import uuid4

from app.domain.entities import (
    User, Venture, Competitor, AreaStats, CostBand, BusinessPlan, Citation
)
from app.domain.value_objects import (
    Coordinates, Radius, Cuisine, Location, is_valid_grade
)
from app.domain.rules import (
    validate_venture_intake, haversine_distance, filter_competitors_by_radius,
    filter_competitors_by_cuisine, calculate_area_stats, deduplicate_competitors,
    validate_competitor_row, estimate_startup_cost
)
from app.domain.repository import generate_id


class TestValueObjects:
    def test_coordinates_valid(self):
        coord = Coordinates(40.7128, -74.0060)
        assert coord.latitude == 40.7128
        assert coord.longitude == -74.0060

    def test_coordinates_invalid_latitude(self):
        with pytest.raises(ValueError):
            Coordinates(91, -74.0060)

    def test_coordinates_invalid_longitude(self):
        with pytest.raises(ValueError):
            Coordinates(40.7128, -181)

    def test_radius_valid(self):
        radius = Radius(1000)
        assert radius.meters == 1000

    def test_radius_invalid(self):
        with pytest.raises(ValueError):
            Radius(-100)
        with pytest.raises(ValueError):
            Radius(60000)

    def test_cuisine_normalization(self):
        cuisine = Cuisine("  italian  ")
        assert cuisine.name == "Italian"

    def test_cuisine_empty(self):
        with pytest.raises(ValueError):
            Cuisine("")

    def test_is_valid_grade(self):
        assert is_valid_grade('A') is True
        assert is_valid_grade('B') is True
        assert is_valid_grade('C') is True
        assert is_valid_grade('P') is True
        assert is_valid_grade('Z') is True
        assert is_valid_grade('a') is True
        assert is_valid_grade('X') is False
        assert is_valid_grade(None) is True
        assert is_valid_grade('') is True

    def test_location_zip(self):
        loc = Location(type='zip', value='10001')
        assert loc.type == 'zip'
        assert loc.value == '10001'

    def test_location_point_requires_radius(self):
        with pytest.raises(ValueError):
            Location(type='point', value='40.7,-74.0')

    def test_location_point_valid(self):
        loc = Location(type='point', value='40.7,-74.0', radius_meters=1000)
        assert loc.radius_meters == 1000


class TestEntities:
    def test_user_creation(self):
        user = User(
            id=str(uuid4()),
            email="test@example.com",
            password_hash="hash",
            is_demo=False
        )
        assert user.email == "test@example.com"

    def test_venture_creation(self):
        venture = Venture(
            id=str(uuid4()),
            user_id=str(uuid4()),
            name="Test Restaurant",
            cuisine="Italian",
            budget=100000,
            target_customers="Families",
            seats=50,
            preferred_boroughs=["Manhattan"],
            location_type="zip",
            location_value="10001"
        )
        assert venture.name == "Test Restaurant"
        loc = venture.to_location()
        assert loc.type == "zip"

    def test_competitor_creation(self):
        comp = Competitor(
            camis="12345",
            dba="Test Restaurant",
            cuisine="Italian",
            borough="Manhattan",
            zipcode="10001",
            latitude=40.7128,
            longitude=-74.0060,
            grade="A",
            score=10,
            inspection_date=date(2024, 1, 15)
        )
        assert comp.grade == "A"
        assert comp.coordinates.latitude == 40.7128

    def test_competitor_invalid_grade(self):
        with pytest.raises(ValueError):
            Competitor(
                camis="12345", dba="Test", cuisine="Italian", borough="Manhattan",
                zipcode="10001", latitude=40.7128, longitude=-74.0060,
                grade="X", score=10, inspection_date=date(2024, 1, 15)
            )

    def test_areastats_from_json(self):
        stats = AreaStats.from_json(
            zipcode="10001",
            median_income=85000,
            population=25000,
            borough="Manhattan",
            cuisine_json='{"Italian": 5, "Chinese": 3}',
            as_of_date=date(2023, 12, 31)
        )
        assert stats.competitor_count_by_cuisine == {"Italian": 5, "Chinese": 3}

    def test_costband_midpoints(self):
        band = CostBand(
            borough="Manhattan",
            rent_min=8000, rent_max=20000,
            equipment_min=50000, equipment_max=120000,
            staff_min=15000, staff_max=35000
        )
        assert band.rent_mid == 14000
        assert band.equipment_mid == 85000
        assert band.staff_mid == 25000

    def test_businessplan_sections(self):
        plan = BusinessPlan(
            id=str(uuid4()),
            venture_id=str(uuid4())
        )
        assert plan.get_sections() == {}
        plan.set_sections({"concept": {"title": "Concept"}})
        assert plan.get_sections()["concept"]["title"] == "Concept"


class TestRules:
    def test_validate_venture_intake_valid(self):
        location = Location(type='zip', value='10001')
        errors = validate_venture_intake(
            name="Test", cuisine="Italian", budget=100000,
            target_customers="Families", seats=50,
            preferred_boroughs=["Manhattan"], location=location
        )
        assert errors == []

    def test_validate_venture_intake_invalid(self):
        location = Location(type='zip', value='10001')
        errors = validate_venture_intake(
            name="", cuisine="", budget=-100,
            target_customers="", seats=0,
            preferred_boroughs=[], location=location
        )
        assert len(errors) > 0

    def test_haversine_distance(self):
        nyc = Coordinates(40.7128, -74.0060)
        la = Coordinates(34.0522, -118.2437)
        dist = haversine_distance(nyc, la)
        # NYC to LA ~3940 km
        assert 3900000 < dist < 4000000

    def test_haversine_same_point(self):
        coord = Coordinates(40.7128, -74.0060)
        dist = haversine_distance(coord, coord)
        assert dist == 0

    def test_filter_competitors_by_radius(self):
        center = Coordinates(40.7128, -74.0060)
        radius = Radius(1000)
        competitors = [
            Competitor(camis="1", dba="A", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="A", score=10, inspection_date=date(2024,1,1)),
            Competitor(camis="2", dba="B", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=34.0522, longitude=-118.2437, grade="B", score=15, inspection_date=date(2024,1,1)),
        ]
        filtered = filter_competitors_by_radius(competitors, center, radius)
        assert len(filtered) == 1
        assert filtered[0].camis == "1"

    def test_filter_competitors_by_cuisine(self):
        competitors = [
            Competitor(camis="1", dba="A", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="A", score=10, inspection_date=date(2024,1,1)),
            Competitor(camis="2", dba="B", cuisine="Chinese", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="B", score=15, inspection_date=date(2024,1,1)),
        ]
        filtered = filter_competitors_by_cuisine(competitors, "Italian")
        assert len(filtered) == 1
        assert filtered[0].cuisine == "Italian"

        # Case insensitive
        filtered = filter_competitors_by_cuisine(competitors, "italian")
        assert len(filtered) == 1

    def test_calculate_area_stats_empty(self):
        stats = calculate_area_stats([], None)
        assert stats['total_competitors'] == 0
        assert stats['avg_score'] is None
        assert stats['median_income'] is None

    def test_calculate_area_stats_with_data(self):
        competitors = [
            Competitor(camis="1", dba="A", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="A", score=10, inspection_date=date(2024,1,1)),
            Competitor(camis="2", dba="B", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="B", score=20, inspection_date=date(2024,1,1)),
            Competitor(camis="3", dba="C", cuisine="Chinese", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="A", score=5, inspection_date=date(2024,1,1)),
        ]
        area_stats = AreaStats(
            zipcode="10001", median_income=85000, population=25000, borough="Manhattan",
            competitor_count_by_cuisine={}, as_of_date=date(2023,12,31)
        )
        stats = calculate_area_stats(competitors, area_stats)
        assert stats['total_competitors'] == 3
        assert stats['by_grade']['A'] == 2
        assert stats['by_grade']['B'] == 1
        assert stats['avg_score'] == 11.7  # round(11.666..., 1) = 11.7
        assert stats['cuisines']['Italian'] == 2
        assert stats['cuisines']['Chinese'] == 1
        assert stats['median_income'] == 85000

    def test_deduplicate_competitors(self):
        competitors = [
            Competitor(camis="1", dba="A", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="B", score=20, inspection_date=date(2024,1,1)),
            Competitor(camis="1", dba="A", cuisine="Italian", borough="Manhattan", zipcode="10001",
                       latitude=40.7128, longitude=-74.0060, grade="A", score=10, inspection_date=date(2024,2,1)),
        ]
        deduped = deduplicate_competitors(competitors)
        assert len(deduped) == 1
        assert deduped[0].grade == "A"  # Latest inspection
        assert deduped[0].inspection_date == date(2024, 2, 1)

    def test_validate_competitor_row_valid(self):
        row = {
            'camis': '12345', 'dba': 'Test', 'cuisine': 'Italian',
            'borough': 'Manhattan', 'latitude': '40.7128', 'longitude': '-74.0060',
            'grade': 'A', 'score': '10', 'inspection_date': '2024-01-15'
        }
        valid, error = validate_competitor_row(row)
        assert valid is True
        assert error is None

    def test_validate_competitor_row_missing_camis(self):
        row = {'dba': 'Test', 'cuisine': 'Italian', 'borough': 'Manhattan',
               'latitude': '40.7128', 'longitude': '-74.0060'}
        valid, error = validate_competitor_row(row)
        assert valid is False
        assert 'camis' in error

    def test_validate_competitor_row_placeholder_date(self):
        row = {'camis': '12345', 'dba': 'Test', 'cuisine': 'Italian',
               'borough': 'Manhattan', 'latitude': '40.7128', 'longitude': '-74.0060',
               'inspection_date': '1900-01-01'}
        valid, error = validate_competitor_row(row)
        assert valid is False
        assert 'Placeholder date' in error

    def test_validate_competitor_row_invalid_grade(self):
        row = {'camis': '12345', 'dba': 'Test', 'cuisine': 'Italian',
               'borough': 'Manhattan', 'latitude': '40.7128', 'longitude': '-74.0060',
               'grade': 'X'}
        valid, error = validate_competitor_row(row)
        assert valid is False
        assert 'Invalid grade' in error

    def test_estimate_startup_cost(self):
        band = CostBand(
            borough="Manhattan",
            rent_min=8000, rent_max=20000,
            equipment_min=50000, equipment_max=120000,
            staff_min=15000, staff_max=35000,
            as_of_date=date(2024, 1, 1)
        )
        estimate = estimate_startup_cost(band, 50, "Manhattan")
        assert 'one_time_costs' in estimate
        assert 'monthly_costs' in estimate
        assert 'assumptions' in estimate
        assert estimate['assumptions']['borough'] == "Manhattan"
        assert estimate['one_time_costs']['total'] > 0
        assert estimate['monthly_costs']['total'] > 0


class TestRepository:
    def test_generate_id(self):
        id1 = generate_id()
        id2 = generate_id()
        assert id1 != id2
        assert len(id1) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])