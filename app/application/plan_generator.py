"""Plan Generator - Async business plan generation with citations."""
import asyncio
import json
from datetime import date, datetime
from typing import Optional
from uuid import uuid4

from app.domain.entities import Venture, BusinessPlan, Citation, Competitor, AreaStats, CostBand
from app.domain.value_objects import Location
from app.domain.repository import Repository, generate_id
from app.domain.rules import calculate_area_stats, filter_competitors_by_cuisine, estimate_startup_cost
from app.infrastructure.llm.client import get_llm_client


class PlanGenerator:
    """Generates business plans as async background jobs."""

    def __init__(self, repo: Repository):
        self.repo = repo
        self.llm = get_llm_client()

    async def start_generation(self, venture_id: str, job_id: str) -> BusinessPlan:
        """Start async plan generation."""
        plan = BusinessPlan(
            id=generate_id(),
            venture_id=venture_id,
            status='running',
            job_id=job_id,
            created_at=datetime.utcnow()
        )
        await self.repo.create_business_plan(plan)

        # Run generation in background
        asyncio.create_task(self._generate_plan(plan.id, venture_id))

        return plan

    async def _generate_plan(self, plan_id: str, venture_id: str):
        """Background task to generate the plan."""
        try:
            venture = await self.repo.get_venture(venture_id)
            if not venture:
                await self._fail_plan(plan_id, "Venture not found")
                return

            # Gather all data
            location = venture.to_location()
            competitors = await self.repo.get_competitors_by_cuisine_and_area(venture.cuisine, location)

            area_stats = None
            if location.type == 'zip':
                area_stats = await self.repo.get_area_stats(location.value)
            elif location.type == 'borough':
                stats_list = await self.repo.get_area_stats_by_borough(location.value)
                if stats_list:
                    area_stats = stats_list[0]

            # Get cost band for preferred borough
            borough = venture.preferred_boroughs[0] if venture.preferred_boroughs else "Manhattan"
            cost_band = await self.repo.get_cost_band(borough)

            # Calculate stats
            aggregate_stats = calculate_area_stats(list(competitors), area_stats)
            startup_estimate = None
            if cost_band:
                startup_estimate = estimate_startup_cost(cost_band, venture.seats, borough)

            # Generate each section
            sections = {}
            citations = []

            # 1. Concept
            concept_content, concept_citations = await self._generate_concept(venture, aggregate_stats)
            sections['concept'] = {
                'title': 'Concept',
                'content': concept_content,
                'figures': {'cuisine': venture.cuisine, 'seats': venture.seats, 'budget': venture.budget}
            }
            citations.extend(concept_citations)

            # 2. Market
            market_content, market_citations = await self._generate_market(venture, aggregate_stats, area_stats)
            sections['market'] = {
                'title': 'Market Analysis',
                'content': market_content,
                'figures': {
                    'total_competitors': aggregate_stats['total_competitors'],
                    'by_grade': aggregate_stats['by_grade'],
                    'avg_score': aggregate_stats['avg_score'],
                    'cuisines': aggregate_stats['cuisines']
                }
            }
            citations.extend(market_citations)

            # 3. Location
            location_content, location_citations = await self._generate_location(venture, location, aggregate_stats, area_stats)
            sections['location'] = {
                'title': 'Location Analysis',
                'content': location_content,
                'figures': {
                    'location_type': location.type,
                    'location_value': location.value,
                    'radius_meters': location.radius_meters,
                    'median_income': aggregate_stats.get('median_income'),
                    'population': aggregate_stats.get('population')
                }
            }
            citations.extend(location_citations)

            # 4. Menu Ideas
            menu_content, menu_citations = await self._generate_menu(venture, competitors)
            sections['menu'] = {
                'title': 'Menu Ideas',
                'content': menu_content,
                'figures': {'competitor_cuisines': aggregate_stats.get('cuisines', {})}
            }
            citations.extend(menu_citations)

            # 5. Start-up Costs
            costs_content, costs_citations = await self._generate_costs(venture, cost_band, startup_estimate)
            sections['costs'] = {
                'title': 'Start-up Costs',
                'content': costs_content,
                'figures': startup_estimate if startup_estimate else {}
            }
            citations.extend(costs_citations)

            # 6. Risks
            risks_content, risks_citations = await self._generate_risks(venture, aggregate_stats, area_stats)
            sections['risks'] = {
                'title': 'Risks',
                'content': risks_content,
                'figures': {}
            }
            citations.extend(risks_citations)

            # Save plan
            plan = await self.repo.get_business_plan(plan_id)
            plan.set_sections(sections)
            plan.status = 'completed'
            plan.completed_at = datetime.utcnow()
            await self.repo.update_business_plan(plan)

            # Save citations
            citation_objects = []
            for cite in citations:
                citation_objects.append(Citation(
                    id=generate_id(),
                    plan_id=plan_id,
                    section=cite['section'],
                    source=cite['source'],
                    as_of_date=cite['as_of_date'],
                    url=cite.get('url')
                ))
            if citation_objects:
                await self.repo.bulk_create_citations(citation_objects)

        except Exception as e:
            await self._fail_plan(plan_id, str(e))

    async def _fail_plan(self, plan_id: str, error: str):
        """Mark plan as failed."""
        plan = await self.repo.get_business_plan(plan_id)
        if plan:
            plan.status = 'failed'
            await self.repo.update_business_plan(plan)

    # Section generators using LLM
    async def _generate_concept(self, venture: Venture, stats: dict) -> tuple[str, list[dict]]:
        prompt = f"""Write a concise restaurant concept section for a business plan.
Venture: {venture.name}
Cuisine: {venture.cuisine}
Seats: {venture.seats}
Budget: ${venture.budget:,}
Target Customers: {venture.target_customers}

Keep it professional, 2-3 paragraphs. No markdown."""
        content = await self._llm_complete(prompt)
        return content, []

    async def _generate_market(self, venture: Venture, stats: dict, area_stats: Optional[AreaStats]) -> tuple[str, list[dict]]:
        citations = []

        competitor_count = stats['total_competitors']
        by_grade = stats['by_grade']
        avg_score = stats['avg_score']
        cuisines = stats.get('cuisines', {})

        citations.append({
            'section': 'market',
            'source': 'NYC DOHMH Restaurant Inspections',
            'as_of_date': date.today(),
            'url': 'https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j'
        })

        if area_stats:
            citations.append({
                'section': 'market',
                'source': 'US Census ACS 5-year',
                'as_of_date': area_stats.as_of_date,
                'url': 'https://www.census.gov/programs-surveys/acs/'
            })

        facts = f"""
Market Analysis Facts:
- Target Cuisine: {venture.cuisine}
- Same-cuisine Competitors in Area: {competitor_count}
- Competitor Grade Distribution: {by_grade}
- Average Inspection Score: {avg_score or 'N/A'} (lower is better)
- Other Cuisines in Area: {cuisines}
"""
        if area_stats:
            facts += f"""
- Median Household Income: ${area_stats.median_income:,}
- Population: {area_stats.population:,}
- Income Data As Of: {area_stats.as_of_date}
"""

        prompt = f"""Write a market analysis section for a restaurant business plan based on these facts:
{facts}

The venture is {venture.name}, a {venture.cuisine} restaurant targeting {venture.target_customers}.
Write 2-3 professional paragraphs analyzing the competitive landscape and market opportunity.
Reference specific numbers from the facts. No markdown."""
        content = await self._llm_complete(prompt)
        return content, citations

    async def _generate_location(self, venture: Venture, location: Location, stats: dict, area_stats: Optional[AreaStats]) -> tuple[str, list[dict]]:
        citations = []

        citations.append({
            'section': 'location',
            'source': 'NYC DOHMH Restaurant Inspections',
            'as_of_date': date.today(),
            'url': 'https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j'
        })

        if area_stats:
            citations.append({
                'section': 'location',
                'source': 'US Census ACS 5-year',
                'as_of_date': area_stats.as_of_date,
                'url': 'https://www.census.gov/programs-surveys/acs/'
            })

        facts = f"""
Location Analysis Facts:
- Analysis Type: {location.type} ({location.value})
- Radius: {location.radius_meters or 'N/A'} meters
- Target Cuisine: {venture.cuisine}
- Competitors Found: {stats['total_competitors']}
- Grade Distribution: {stats['by_grade']}
"""
        if area_stats:
            facts += f"""
- Median Household Income: ${area_stats.median_income:,}
- Population: {area_stats.population:,}
- Income As Of: {area_stats.as_of_date}
"""

        prompt = f"""Write a location analysis section for a restaurant business plan based on these facts:
{facts}

The venture is {venture.name}, a {venture.cuisine} restaurant.
Write 2-3 professional paragraphs analyzing the location suitability.
Reference specific numbers. No markdown."""
        content = await self._llm_complete(prompt)
        return content, citations

    async def _generate_menu(self, venture: Venture, competitors: list[Competitor]) -> tuple[str, list[dict]]:
        citations = []

        if competitors:
            citations.append({
                'section': 'menu',
                'source': 'NYC DOHMH Restaurant Inspections (competitor cuisines)',
                'as_of_date': date.today(),
                'url': 'https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j'
            })

        competitor_cuisines = {}
        for c in competitors:
            competitor_cuisines[c.cuisine] = competitor_cuisines.get(c.cuisine, 0) + 1

        facts = f"""
Menu Ideas Facts:
- Venture Cuisine: {venture.cuisine}
- Target Customers: {venture.target_customers}
- Seats: {venture.seats}
- Competitor Cuisines in Area: {competitor_cuisines}
"""

        prompt = f"""Write a menu ideas section for a restaurant business plan based on these facts:
{facts}

The venture is {venture.name}, a {venture.cuisine} restaurant.
Suggest menu direction, signature dishes, and differentiation from competitors.
Write 2-3 professional paragraphs. No markdown."""
        content = await self._llm_complete(prompt)
        return content, citations

    async def _generate_costs(self, venture: Venture, cost_band: Optional[CostBand], estimate: Optional[dict]) -> tuple[str, list[dict]]:
        citations = []

        if cost_band:
            citations.append({
                'section': 'costs',
                'source': f'Cost Bands ({cost_band.source})',
                'as_of_date': cost_band.as_of_date,
                'url': None
            })

        if not estimate:
            facts = "No cost band data available for this borough."
        else:
            facts = f"""
Start-up Cost Estimates (ASSUMPTIONS):
- Borough: {cost_band.borough if cost_band else 'Unknown'}
- Source: {cost_band.source if cost_band else 'N/A'}
- As Of: {cost_band.as_of_date if cost_band else 'N/A'}

One-Time Costs:
"""
            for k, v in estimate['one_time_costs'].items():
                facts += f"  {k.replace('_', ' ').title()}: ${v:,}\n"

            facts += "\nMonthly Operating Costs:\n"
            for k, v in estimate['monthly_costs'].items():
                facts += f"  {k.replace('_', ' ').title()}: ${v:,}\n"

            facts += f"\nNOTE: {estimate['assumptions']['note']}"

        prompt = f"""Write a start-up costs section for a restaurant business plan based on these facts:
{facts}

The venture is {venture.name} with {venture.seats} seats and ${venture.budget:,} budget.
Write 2-3 professional paragraphs presenting the cost estimates.
Clearly label all figures as assumptions/estimates. No markdown."""
        content = await self._llm_complete(prompt)
        return content, citations

    async def _generate_risks(self, venture: Venture, stats: dict, area_stats: Optional[AreaStats]) -> tuple[str, list[dict]]:
        citations = []

        if area_stats:
            citations.append({
                'section': 'risks',
                'source': 'US Census ACS 5-year (demographics for risk assessment)',
                'as_of_date': area_stats.as_of_date,
                'url': 'https://www.census.gov/programs-surveys/acs/'
            })

        facts = f"""
Risk Assessment Facts:
- Venture: {venture.name} ({venture.cuisine})
- Budget: ${venture.budget:,}
- Seats: {venture.seats}
- Competitors in Area: {stats['total_competitors']}
- Competitor Grade Distribution: {stats['by_grade']}
"""
        if area_stats:
            facts += f"""
- Median Income: ${area_stats.median_income:,}
- Population: {area_stats.population:,}
"""

        prompt = f"""Write a risks section for a restaurant business plan based on these facts:
{facts}

Identify 3-5 key risks (competition, financial, location, operational, market).
Write 2-3 professional paragraphs. No markdown."""
        content = await self._llm_complete(prompt)
        return content, citations

    async def _llm_complete(self, prompt: str) -> str:
        """Get completion from LLM (non-streaming for plan generation)."""
        messages = [
            {"role": "system", "content": "You are a professional business plan writer for restaurants. Write clear, concise, data-driven sections. No markdown formatting."},
            {"role": "user", "content": prompt}
        ]

        # Use mock or live client
        full_response = ""
        async for chunk in self.llm.stream_chat(messages, "en"):
            if chunk.get('content'):
                full_response += chunk['content']
            if chunk.get('done'):
                break

        return full_response.strip()

    async def export_pdf(self, plan: BusinessPlan, venture: Venture) -> bytes:
        """Export plan as PDF using WeasyPrint."""
        from app.infrastructure.export.pdf_exporter import export_plan_to_pdf
        return await export_plan_to_pdf(plan, venture, self.repo)

