"""Advisor Service - Grounded AI chat with three-tier grounding."""
from typing import AsyncGenerator, Optional
from dataclasses import dataclass
from datetime import date, datetime
import json
import re

from app.domain.entities import Venture, Competitor, AreaStats, CostBand
from app.domain.value_objects import Location
from app.domain.repository import Repository
from app.domain.rules import calculate_area_stats, filter_competitors_by_cuisine, estimate_startup_cost
from app.infrastructure.llm.client import LLMClient
from app.infrastructure.llm.mock import MockLLMClient


@dataclass
class ChatChunk:
    """A chunk of chat response."""
    content: str
    citations: list[dict] = None
    done: bool = False


@dataclass
class GroundedFacts:
    """Facts gathered for grounding the advisor response."""
    # Tier 1: Data questions
    competitors: list[Competitor] = None
    area_stats: AreaStats = None
    aggregate_stats: dict = None

    # Tier 2: Estimates
    cost_band: CostBand = None
    startup_estimate: dict = None

    # Metadata
    venture: Venture = None
    query_type: str = "unknown"  # "data", "estimate", "opinion", "missing"


class AdvisorService:
    """
    AI Advisor with three-tier grounding:

    1. DATA QUESTIONS: Query database first, pass facts to LLM, cite source+date
    2. ESTIMATES: Use cost_bands.csv, label as assumptions
    3. OPINION: General advice, state not backed by local data; "not enough data" for missing
    """

    DATA_KEYWORDS = [
        'how many', 'count', 'number of', 'competitor', 'competitors',
        'grade', 'inspection', 'score', 'income', 'population',
        'median', 'average', 'avg', 'statistics', 'stats', 'data'
    ]

    ESTIMATE_KEYWORDS = [
        'cost', 'rent', 'equipment', 'staff', 'startup', 'start-up',
        'budget', 'expense', 'price', 'financial', 'money', 'investment'
    ]

    OPINION_KEYWORDS = [
        'should i', 'will my', 'is it good', 'recommend', 'advice',
        'think', 'opinion', 'work', 'success', 'fail', 'viable'
    ]

    def __init__(self, repo: Repository):
        self.repo = repo
        self.llm = LLMClient()

    async def chat(
        self, venture: Venture, message: str, language: str = None
    ) -> AsyncGenerator[dict, None]:
        """Main chat method - yields response chunks."""
        # Detect language if not provided
        if not language:
            language = self._detect_language(message)

        # Classify query type
        query_type = self._classify_query(message)

        # Gather grounded facts based on query type
        facts = await self._gather_facts(venture, message, query_type)

        # Build prompt with facts
        prompt = self._build_prompt(venture, message, facts, language)

        # Stream response from LLM
        async for chunk in self.llm.stream_chat(prompt, language):
            # Add citations if this is a data/estimate response
            citations = self._build_citations(facts, query_type)
            if citations and chunk.get('done'):
                chunk['citations'] = citations
            yield chunk

    def _detect_language(self, text: str) -> str:
        """Simple language detection - returns 'ar' for Arabic, 'en' otherwise."""
        # Check for Arabic characters
        arabic_chars = sum(1 for c in text if '؀' <= c <= 'ۿ' or 'ݐ' <= c <= 'ݿ')
        if arabic_chars > len(text) * 0.3:
            return 'ar'
        return 'en'

    def _classify_query(self, message: str) -> str:
        """Classify query into data, estimate, opinion, or missing."""
        msg_lower = message.lower()

        # Check for data keywords
        if any(kw in msg_lower for kw in self.DATA_KEYWORDS):
            return "data"

        # Check for estimate keywords
        if any(kw in msg_lower for kw in self.ESTIMATE_KEYWORDS):
            return "estimate"

        # Check for opinion keywords
        if any(kw in msg_lower for kw in self.OPINION_KEYWORDS):
            return "opinion"

        return "unknown"

    async def _gather_facts(
        self, venture: Venture, message: str, query_type: str
    ) -> GroundedFacts:
        """Gather facts from database based on query type."""
        facts = GroundedFacts(venture=venture, query_type=query_type)
        location = venture.to_location()

        if query_type == "data":
            # Tier 1: Query database for actual data
            competitors = await self.repo.get_competitors_by_cuisine_and_area(
                venture.cuisine, location
            )
            facts.competitors = list(competitors)

            if location.type == 'zip':
                facts.area_stats = await self.repo.get_area_stats(location.value)
            elif location.type == 'borough':
                stats_list = await self.repo.get_area_stats_by_borough(location.value)
                if stats_list:
                    facts.area_stats = stats_list[0]

            # Always calculate aggregate stats, even when empty
            facts.aggregate_stats = calculate_area_stats(
                facts.competitors, facts.area_stats
            )
            # Check if we actually have data
            if facts.aggregate_stats['total_competitors'] == 0 and not facts.area_stats:
                facts.query_type = "missing"

        elif query_type == "estimate":
            # Tier 2: Use cost bands
            borough = location.value if location.type == 'borough' else venture.preferred_boroughs[0]
            facts.cost_band = await self.repo.get_cost_band(borough)
            if facts.cost_band:
                facts.startup_estimate = estimate_startup_cost(
                    facts.cost_band, venture.seats, borough
                )

        # For opinion/unknown, no special facts needed

        return facts

    def _build_prompt(
        self, venture: Venture, message: str, facts: GroundedFacts, language: str
    ) -> list[dict]:
        """Build the prompt for the LLM with grounded facts."""

        # System prompt
        system = self._get_system_prompt(language)

        # Build facts context
        facts_text = self._format_facts(facts, language)

        # User message with context
        user_content = f"""Venture Context:
- Name: {venture.name}
- Cuisine: {venture.cuisine}
- Budget: ${venture.budget:,}
- Seats: {venture.seats}
- Target Customers: {venture.target_customers}
- Location: {venture.location_type} - {venture.location_value}
- Preferred Boroughs: {', '.join(venture.preferred_boroughs)}

Available Data:
{facts_text}

User Question: {message}

Answer in {language}. Numbers, restaurant names, and cuisines MUST stay in English."""

        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user_content}
        ]

    def _get_system_prompt(self, language: str) -> str:
        """Get system prompt based on language."""
        if language == 'ar':
            return """أنت مستشار مطاعم مبني على البيانات. قواعد صارمة:
1. لا تخترع أرقاماً أبداً - استخدم فقط الأرقام المقدمة في السياق
2. إذا كان السؤال عن بيانات: أجب من الحقائق المقدمة وأشر للمصدر والتاريخ
3. إذا كان السؤال عن تقديرات (تكاليف، إيجار): استخدم نطاقات التكاليف المقدمة ووضح أنها افتراضات
4. إذا كان السؤال رأياً أو مفتوحاً: أجب بشكل عام لكن أوضح أنه ليس مدعوماً ببيانات محلية
5. إذا لم توجد بيانات كافية: قل "لا توجد بيانات كافية" بدلاً من التخمين
6. الأرقام وأسماء المطاعم وأنواع المطبخ تبقى بالإنجليزية داخل الرد العربي"""
        else:
            return """You are a data-grounded restaurant advisor. Strict rules:
1. NEVER invent numbers - only use numbers provided in the context
2. For DATA questions: answer from provided facts, cite source and date
3. For ESTIMATE questions (costs, rent): use provided cost bands, label as assumptions
4. For OPINION questions: give general advice but state it's not backed by local data
5. For MISSING data: say "not enough data" instead of guessing
6. Numbers, restaurant names, and cuisines MUST stay in English"""

    def _format_facts(self, facts: GroundedFacts, language: str) -> str:
        """Format gathered facts for the prompt."""
        lines = []

        if facts.query_type == "data" and facts.aggregate_stats:
            stats = facts.aggregate_stats
            lines.append(f"COMPETITORS ({facts.venture.cuisine} in area):")
            lines.append(f"  Total: {stats['total_competitors']}")
            lines.append(f"  By Grade: {stats['by_grade']}")
            if stats['avg_score']:
                lines.append(f"  Average Inspection Score: {stats['avg_score']} (lower is better)")
            lines.append(f"  Cuisines in area: {stats['cuisines']}")

            if stats['median_income']:
                lines.append(f"")
                lines.append(f"DEMOGRAPHICS:")
                lines.append(f"  Median Household Income: ${stats['median_income']:,}")
                lines.append(f"  Population: {stats['population']:,}")
                lines.append(f"  Income Data As Of: {stats['income_as_of']}")

            if facts.competitors:
                lines.append(f"")
                lines.append(f"TOP COMPETITORS (by grade):")
                for c in sorted(facts.competitors[:5], key=lambda x: (x.grade or 'Z', x.score or 999)):
                    lines.append(f"  - {c.dba} ({c.cuisine}) - Grade: {c.grade or 'N/A'}, Score: {c.score or 'N/A'}")

            lines.append(f"")
            lines.append(f"SOURCES:")
            lines.append(f"  - NYC DOHMH Restaurant Inspections (as of latest inspection dates)")
            if facts.area_stats:
                lines.append(f"  - US Census ACS 5-year (as of {facts.area_stats.as_of_date})")

        elif facts.query_type == "estimate" and facts.startup_estimate:
            est = facts.startup_estimate
            lines.append(f"COST ESTIMATES (ASSUMPTIONS - EDITABLE IN cost_bands.csv):")
            lines.append(f"  Source: {facts.cost_band.source}, As Of: {facts.cost_band.as_of_date}")
            lines.append(f"  Borough: {facts.cost_band.borough}")
            lines.append(f"")
            lines.append(f"  ONE-TIME COSTS:")
            for k, v in est['one_time_costs'].items():
                if k != 'total':
                    lines.append(f"    {k.replace('_', ' ').title()}: ${v:,}")
            lines.append(f"    TOTAL ONE-TIME: ${est['one_time_costs']['total']:,}")
            lines.append(f"")
            lines.append(f"  MONTHLY OPERATING COSTS:")
            for k, v in est['monthly_costs'].items():
                if k != 'total':
                    lines.append(f"    {k.replace('_', ' ').title()}: ${v:,}")
            lines.append(f"    TOTAL MONTHLY: ${est['monthly_costs']['total']:,}")
            lines.append(f"")
            lines.append(f"  NOTE: {est['assumptions']['note']}")

        elif facts.query_type == "missing":
            lines.append(f"NO DATA AVAILABLE for this query.")
            lines.append(f"Area has no recorded competitors or demographics in our dataset.")

        else:
            lines.append(f"NO SPECIFIC DATA AVAILABLE for this query type.")

        return "\n".join(lines)

    def _build_citations(self, facts: GroundedFacts, query_type: str) -> list[dict]:
        """Build citations for the response."""
        citations = []

        if query_type == "data" and facts.aggregate_stats:
            if facts.aggregate_stats['total_competitors'] > 0:
                citations.append({
                    "source": "NYC DOHMH Restaurant Inspections",
                    "as_of_date": "latest inspection dates vary by restaurant",
                    "section": "competitors"
                })
            if facts.area_stats:
                citations.append({
                    "source": "US Census ACS 5-year",
                    "as_of_date": facts.area_stats.as_of_date.isoformat(),
                    "section": "demographics"
                })

        elif query_type == "estimate" and facts.cost_band:
            citations.append({
                "source": f"Cost Bands ({facts.cost_band.source})",
                "as_of_date": facts.cost_band.as_of_date.isoformat(),
                "section": "costs"
            })

        return citations

