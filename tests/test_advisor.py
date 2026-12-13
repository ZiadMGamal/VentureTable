"""Advisor service tests - grounding behavior."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date, datetime

from app.domain.entities import Venture, Competitor, AreaStats, CostBand
from app.domain.value_objects import Location
from app.application.advisor_service import AdvisorService


@pytest.fixture
def mock_repo():
    repo = AsyncMock()
    return repo


@pytest.fixture
def sample_venture():
    return Venture(
        id="venture-1",
        user_id="user-1",
        name="Luigi's Trattoria",
        cuisine="Italian",
        budget=250000,
        target_customers="Families and young professionals",
        seats=60,
        preferred_boroughs=["Manhattan"],
        location_type="zip",
        location_value="10001",
        radius_meters=1000,
        created_at=datetime.utcnow()
    )


@pytest.fixture
def sample_competitors():
    return [
        Competitor(
            camis="1", dba="Luigi's Trattoria", cuisine="Italian", borough="Manhattan",
            zipcode="10001", latitude=40.7505, longitude=-73.9934,
            grade="A", score=10, inspection_date=date(2024, 1, 15)
        ),
        Competitor(
            camis="2", dba="Little Italy Bistro", cuisine="Italian", borough="Manhattan",
            zipcode="10001", latitude=40.7510, longitude=-73.9930,
            grade="B", score=18, inspection_date=date(2024, 2, 20)
        ),
    ]


@pytest.fixture
def sample_area_stats():
    return AreaStats(
        zipcode="10001",
        median_income=85000,
        population=25000,
        borough="Manhattan",
        competitor_count_by_cuisine={"Italian": 5},
        as_of_date=date(2023, 12, 31)
    )


@pytest.fixture
def sample_cost_band():
    return CostBand(
        borough="Manhattan",
        rent_min=8000, rent_max=20000,
        equipment_min=50000, equipment_max=120000,
        staff_min=15000, staff_max=35000,
        source="assumption",
        as_of_date=date(2024, 1, 1)
    )


class TestAdvisorClassification:
    """Test query classification."""

    def test_classify_data_question(self, mock_repo):
        advisor = AdvisorService(mock_repo)
        assert advisor._classify_query("How many Italian places in this ZIP?") == "data"
        assert advisor._classify_query("What's the competitor count?") == "data"
        assert advisor._classify_query("Show me inspection grades") == "data"
        assert advisor._classify_query("Median income for this area") == "data"
        assert advisor._classify_query("Statistics for 10001") == "data"

    def test_classify_estimate_question(self, mock_repo):
        advisor = AdvisorService(mock_repo)
        assert advisor._classify_query("What's the rent cost?") == "estimate"
        assert advisor._classify_query("Startup costs for 50 seats") == "estimate"
        assert advisor._classify_query("Equipment budget needed") == "estimate"
        assert advisor._classify_query("Monthly staff expenses") == "estimate"
        assert advisor._classify_query("Financial requirements") == "estimate"

    def test_classify_opinion_question(self, mock_repo):
        advisor = AdvisorService(mock_repo)
        assert advisor._classify_query("Should I open here?") == "opinion"
        assert advisor._classify_query("Will my menu work?") == "opinion"
        assert advisor._classify_query("Recommend a cuisine") == "opinion"
        assert advisor._classify_query("Do you think it's viable?") == "opinion"

    def test_classify_unknown(self, mock_repo):
        advisor = AdvisorService(mock_repo)
        assert advisor._classify_query("Hello") == "unknown"
        assert advisor._classify_query("What time is it?") == "unknown"


class TestAdvisorGrounding:
    """Test three-tier grounding behavior."""

    @pytest.mark.asyncio
    async def test_data_question_gathers_competitors(self, mock_repo, sample_venture, sample_competitors, sample_area_stats):
        mock_repo.get_competitors_by_cuisine_and_area.return_value = sample_competitors
        mock_repo.get_area_stats.return_value = sample_area_stats

        advisor = AdvisorService(mock_repo)
        facts = await advisor._gather_facts(sample_venture, "How many Italian places?", "data")

        assert facts.query_type == "data"
        assert len(facts.competitors) == 2
        assert facts.area_stats is not None
        assert facts.aggregate_stats['total_competitors'] == 2

    @pytest.mark.asyncio
    async def test_data_question_missing_data(self, mock_repo, sample_venture):
        mock_repo.get_competitors_by_cuisine_and_area.return_value = []
        mock_repo.get_area_stats.return_value = None

        advisor = AdvisorService(mock_repo)
        facts = await advisor._gather_facts(sample_venture, "How many Italian places?", "data")

        assert facts.query_type == "missing"

    @pytest.mark.asyncio
    async def test_estimate_question_gathers_cost_band(self, mock_repo, sample_venture, sample_cost_band):
        mock_repo.get_cost_band.return_value = sample_cost_band

        advisor = AdvisorService(mock_repo)
        facts = await advisor._gather_facts(sample_venture, "What's the startup cost?", "estimate")

        assert facts.query_type == "estimate"
        assert facts.cost_band is not None
        assert facts.startup_estimate is not None
        assert facts.startup_estimate['one_time_costs']['total'] > 0

    @pytest.mark.asyncio
    async def test_opinion_question_no_special_facts(self, mock_repo, sample_venture):
        advisor = AdvisorService(mock_repo)
        facts = await advisor._gather_facts(sample_venture, "Will my menu work?", "opinion")

        assert facts.query_type == "opinion"
        assert facts.competitors is None
        assert facts.cost_band is None


class TestAdvisorCitations:
    """Test citation building."""

    def test_data_citations(self, mock_repo, sample_venture, sample_competitors, sample_area_stats):
        from app.domain.rules import calculate_area_stats
        aggregate_stats = calculate_area_stats(sample_competitors, sample_area_stats)

        from app.application.advisor_service import GroundedFacts
        facts = GroundedFacts(
            venture=sample_venture,
            query_type="data",
            competitors=sample_competitors,
            area_stats=sample_area_stats,
            aggregate_stats=aggregate_stats
        )

        advisor = AdvisorService(mock_repo)
        citations = advisor._build_citations(facts, "data")

        assert len(citations) >= 2  # Competitors + Demographics
        sources = [c['source'] for c in citations]
        assert any('NYC DOHMH' in s for s in sources)
        assert any('US Census' in s for s in sources)

    def test_estimate_citations(self, mock_repo, sample_venture, sample_cost_band):
        from app.application.advisor_service import GroundedFacts
        from app.domain.rules import estimate_startup_cost
        startup_est = estimate_startup_cost(sample_cost_band, 60, "Manhattan")

        facts = GroundedFacts(
            venture=sample_venture,
            query_type="estimate",
            cost_band=sample_cost_band,
            startup_estimate=startup_est
        )

        advisor = AdvisorService(mock_repo)
        citations = advisor._build_citations(facts, "estimate")

        assert len(citations) == 1
        assert 'Cost Bands' in citations[0]['source']
        assert citations[0]['as_of_date'] == '2024-01-01'

    def test_opinion_no_citations(self, mock_repo, sample_venture):
        from app.application.advisor_service import GroundedFacts
        facts = GroundedFacts(venture=sample_venture, query_type="opinion")

        advisor = AdvisorService(mock_repo)
        citations = advisor._build_citations(facts, "opinion")

        assert citations == []


class TestLanguageDetection:
    """Test language detection."""

    def test_detect_english(self, mock_repo):
        advisor = AdvisorService(mock_repo)
        assert advisor._detect_language("How many Italian places?") == "en"
        assert advisor._detect_language("What is the rent?") == "en"

    def test_detect_arabic(self, mock_repo):
        advisor = AdvisorService(mock_repo)
        assert advisor._detect_language("كم عدد المطاعم الإيطالية؟") == "ar"
        assert advisor._detect_language("ما هي التكلفة؟") == "ar"
        assert advisor._detect_language("أين أفضل مكان؟") == "ar"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])