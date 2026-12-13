import json
import sqlite3
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import Optional, Sequence
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker

from app.domain.entities import User, Venture, Competitor, AreaStats, CostBand, BusinessPlan, Citation
from app.domain.repository import Repository, generate_id
from app.domain.value_objects import Location, Coordinates, Radius


def _parse_date(value) -> Optional[date]:
    """Convert a date string from SQLite to a Python date object."""
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    return value


class SQLiteRepository:
    """SQLite implementation of the Repository interface."""

    def __init__(self, database_url: str = "sqlite+aiosqlite:///venturetable.db"):
        self.engine = create_async_engine(database_url, echo=False)
        self.async_session = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def init_db(self):
        """Initialize database tables from schema.sql."""
        async with self.engine.begin() as conn:
            with open("scripts/schema.sql", "r") as f:
                schema = f.read()
            # Split by semicolon and execute each statement
            for statement in schema.split(";"):
                statement = statement.strip()
                if statement:
                    await conn.execute(text(statement))

    async def close(self):
        await self.engine.dispose()

    @asynccontextmanager
    async def session(self):
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    # User operations
    async def get_user_by_email(self, email: str) -> Optional[User]:
        async with self.session() as session:
            result = await session.execute(
                text("SELECT id, email, password_hash, is_demo, created_at FROM \"User\" WHERE email = :email"),
                {"email": email}
            )
            row = result.fetchone()
            if row:
                return User(id=row[0], email=row[1], password_hash=row[2], is_demo=row[3], created_at=row[4])
            return None

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        async with self.session() as session:
            result = await session.execute(
                text("SELECT id, email, password_hash, is_demo, created_at FROM \"User\" WHERE id = :id"),
                {"id": user_id}
            )
            row = result.fetchone()
            if row:
                return User(id=row[0], email=row[1], password_hash=row[2], is_demo=row[3], created_at=row[4])
            return None

    async def create_user(self, email: str, password_hash: str, is_demo: bool = False) -> User:
        user_id = generate_id()
        created_at = datetime.utcnow()
        async with self.session() as session:
            await session.execute(
                text("INSERT INTO \"User\" (id, email, password_hash, is_demo, created_at) VALUES (:id, :email, :password_hash, :is_demo, :created_at)"),
                {"id": user_id, "email": email, "password_hash": password_hash, "is_demo": is_demo, "created_at": created_at}
            )
        return User(id=user_id, email=email, password_hash=password_hash, is_demo=is_demo, created_at=created_at)

    # Venture operations
    async def create_venture(self, venture: Venture) -> Venture:
        async with self.session() as session:
            await session.execute(
                text("""INSERT INTO "Venture" (id, user_id, name, cuisine, budget, target_customers, seats,
                            preferred_boroughs, location_type, location_value, radius_meters, address, created_at)
                        VALUES (:id, :user_id, :name, :cuisine, :budget, :target_customers, :seats,
                                :preferred_boroughs, :location_type, :location_value, :radius_meters, :address, :created_at)"""),
                {
                    "id": venture.id, "user_id": venture.user_id, "name": venture.name,
                    "cuisine": venture.cuisine, "budget": venture.budget,
                    "target_customers": venture.target_customers, "seats": venture.seats,
                    "preferred_boroughs": json.dumps(venture.preferred_boroughs),
                    "location_type": venture.location_type, "location_value": venture.location_value,
                    "radius_meters": venture.radius_meters, "address": venture.address, "created_at": venture.created_at
                }
            )
        return venture

    async def get_venture(self, venture_id: str) -> Optional[Venture]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT id, user_id, name, cuisine, budget, target_customers, seats,
                            preferred_boroughs, location_type, location_value, radius_meters, address, created_at
                        FROM "Venture" WHERE id = :id"""),
                {"id": venture_id}
            )
            row = result.fetchone()
            if row:
                return Venture(
                    id=row[0], user_id=row[1], name=row[2], cuisine=row[3], budget=row[4],
                    target_customers=row[5], seats=row[6], preferred_boroughs=json.loads(row[7]),
                    location_type=row[8], location_value=row[9], radius_meters=row[10], address=row[11], created_at=row[12]
                )
            return None

    async def get_ventures_by_user(self, user_id: str) -> Sequence[Venture]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT id, user_id, name, cuisine, budget, target_customers, seats,
                            preferred_boroughs, location_type, location_value, radius_meters, address, created_at
                        FROM "Venture" WHERE user_id = :user_id ORDER BY created_at DESC"""),
                {"user_id": user_id}
            )
            ventures = []
            for row in result.fetchall():
                ventures.append(Venture(
                    id=row[0], user_id=row[1], name=row[2], cuisine=row[3], budget=row[4],
                    target_customers=row[5], seats=row[6], preferred_boroughs=json.loads(row[7]),
                    location_type=row[8], location_value=row[9], radius_meters=row[10], address=row[11], created_at=row[12]
                ))
            return ventures

    async def update_venture(self, venture: Venture) -> Venture:
        async with self.session() as session:
            await session.execute(
                text("""UPDATE "Venture" SET name = :name, cuisine = :cuisine, budget = :budget,
                            target_customers = :target_customers, seats = :seats,
                            preferred_boroughs = :preferred_boroughs, location_type = :location_type,
                            location_value = :location_value, radius_meters = :radius_meters
                        WHERE id = :id"""),
                {
                    "id": venture.id, "name": venture.name, "cuisine": venture.cuisine,
                    "budget": venture.budget, "target_customers": venture.target_customers,
                    "seats": venture.seats, "preferred_boroughs": json.dumps(venture.preferred_boroughs),
                    "location_type": venture.location_type, "location_value": venture.location_value,
                    "radius_meters": venture.radius_meters
                }
            )
        return venture

    # Competitor operations
    async def get_competitors_by_cuisine_and_area(
        self, cuisine: str, location: Location
    ) -> Sequence[Competitor]:
        async with self.session() as session:
            if location.type == 'zip':
                result = await session.execute(
                    text("""SELECT camis, dba, cuisine, borough, zipcode, latitude, longitude,
                                grade, score, inspection_date, created_at
                            FROM "Competitor" WHERE cuisine LIKE :cuisine AND zipcode = :zipcode"""),
                    {"cuisine": f"%{cuisine}%", "zipcode": location.value}
                )
            elif location.type == 'borough':
                result = await session.execute(
                    text("""SELECT camis, dba, cuisine, borough, zipcode, latitude, longitude,
                                grade, score, inspection_date, created_at
                            FROM "Competitor" WHERE cuisine LIKE :cuisine AND borough = :borough"""),
                    {"cuisine": f"%{cuisine}%", "borough": location.value}
                )
            else:  # point
                # For point, we'll fetch all matching cuisine and filter in memory (since SQLite doesn't have PostGIS)
                result = await session.execute(
                    text("""SELECT camis, dba, cuisine, borough, zipcode, latitude, longitude,
                                grade, score, inspection_date, created_at
                            FROM "Competitor" WHERE cuisine LIKE :cuisine"""),
                    {"cuisine": f"%{cuisine}%"}
                )
                competitors = []
                center = Coordinates(*map(float, location.value.split(',')))
                radius = Radius(location.radius_meters or 1000)
                for row in result.fetchall():
                    comp = self._row_to_competitor(row)
                    from app.domain.rules import haversine_distance
                    if haversine_distance(center, comp.coordinates) <= radius.meters:
                        competitors.append(comp)
                return competitors

            competitors = []
            for row in result.fetchall():
                competitors.append(self._row_to_competitor(row))
            return competitors

    async def get_competitors_in_radius(
        self, center: Coordinates, radius: Radius, cuisine: Optional[str] = None
    ) -> Sequence[Competitor]:
        async with self.session() as session:
            if cuisine:
                result = await session.execute(
                    text("""SELECT camis, dba, cuisine, borough, zipcode, latitude, longitude,
                                grade, score, inspection_date, created_at
                            FROM "Competitor" WHERE cuisine LIKE :cuisine"""),
                    {"cuisine": f"%{cuisine}%"}
                )
            else:
                result = await session.execute(
                    text("""SELECT camis, dba, cuisine, borough, zipcode, latitude, longitude,
                                grade, score, inspection_date, created_at
                            FROM "Competitor" """)
                )

            competitors = []
            from app.domain.rules import haversine_distance
            for row in result.fetchall():
                comp = self._row_to_competitor(row)
                if haversine_distance(center, comp.coordinates) <= radius.meters:
                    competitors.append(comp)
            return competitors

    async def get_competitor_by_camis(self, camis: str) -> Optional[Competitor]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT camis, dba, cuisine, borough, zipcode, latitude, longitude,
                            grade, score, inspection_date, created_at
                        FROM "Competitor" WHERE camis = :camis"""),
                {"camis": camis}
            )
            row = result.fetchone()
            if row:
                return self._row_to_competitor(row)
            return None

    async def upsert_competitor(self, competitor: Competitor) -> Competitor:
        async with self.session() as session:
            await session.execute(
                text("""INSERT INTO "Competitor" (camis, dba, cuisine, borough, zipcode, latitude, longitude,
                            grade, score, inspection_date, created_at)
                        VALUES (:camis, :dba, :cuisine, :borough, :zipcode, :latitude, :longitude,
                                :grade, :score, :inspection_date, :created_at)
                        ON CONFLICT(camis) DO UPDATE SET
                            dba = excluded.dba,
                            cuisine = excluded.cuisine,
                            borough = excluded.borough,
                            zipcode = excluded.zipcode,
                            latitude = excluded.latitude,
                            longitude = excluded.longitude,
                            grade = excluded.grade,
                            score = excluded.score,
                            inspection_date = excluded.inspection_date"""),
                {
                    "camis": competitor.camis, "dba": competitor.dba, "cuisine": competitor.cuisine,
                    "borough": competitor.borough, "zipcode": competitor.zipcode,
                    "latitude": competitor.latitude, "longitude": competitor.longitude,
                    "grade": competitor.grade, "score": competitor.score,
                    "inspection_date": competitor.inspection_date, "created_at": competitor.created_at
                }
            )
        return competitor

    async def bulk_upsert_competitors(self, competitors: Sequence[Competitor]) -> int:
        count = 0
        async with self.session() as session:
            for comp in competitors:
                await session.execute(
                    text("""INSERT INTO "Competitor" (camis, dba, cuisine, borough, zipcode, latitude, longitude,
                                grade, score, inspection_date, created_at)
                            VALUES (:camis, :dba, :cuisine, :borough, :zipcode, :latitude, :longitude,
                                    :grade, :score, :inspection_date, :created_at)
                            ON CONFLICT(camis) DO UPDATE SET
                                dba = excluded.dba,
                                cuisine = excluded.cuisine,
                                borough = excluded.borough,
                                zipcode = excluded.zipcode,
                                latitude = excluded.latitude,
                                longitude = excluded.longitude,
                                grade = excluded.grade,
                                score = excluded.score,
                                inspection_date = excluded.inspection_date"""),
                    {
                        "camis": comp.camis, "dba": comp.dba, "cuisine": comp.cuisine,
                        "borough": comp.borough, "zipcode": comp.zipcode,
                        "latitude": comp.latitude, "longitude": comp.longitude,
                        "grade": comp.grade, "score": comp.score,
                        "inspection_date": comp.inspection_date, "created_at": comp.created_at
                    }
                )
                count += 1
        return count

    # AreaStats operations
    async def get_area_stats(self, zipcode: str) -> Optional[AreaStats]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT zipcode, median_income, population, borough,
                            competitor_count_by_cuisine, as_of_date, created_at
                        FROM "AreaStats" WHERE zipcode = :zipcode"""),
                {"zipcode": zipcode}
            )
            row = result.fetchone()
            if row:
                return AreaStats.from_json(row[0], row[1], row[2], row[3], row[4], _parse_date(row[5]))
            return None

    async def get_area_stats_by_borough(self, borough: str) -> Sequence[AreaStats]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT zipcode, median_income, population, borough,
                            competitor_count_by_cuisine, as_of_date, created_at
                        FROM "AreaStats" WHERE borough = :borough"""),
                {"borough": borough}
            )
            stats = []
            for row in result.fetchall():
                stats.append(AreaStats.from_json(row[0], row[1], row[2], row[3], row[4], row[5]))
            return stats

    async def upsert_area_stats(self, stats: AreaStats) -> AreaStats:
        async with self.session() as session:
            await session.execute(
                text("""INSERT INTO "AreaStats" (zipcode, median_income, population, borough,
                            competitor_count_by_cuisine, as_of_date, created_at)
                        VALUES (:zipcode, :median_income, :population, :borough,
                                :competitor_count_by_cuisine, :as_of_date, :created_at)
                        ON CONFLICT(zipcode) DO UPDATE SET
                            median_income = excluded.median_income,
                            population = excluded.population,
                            borough = excluded.borough,
                            competitor_count_by_cuisine = excluded.competitor_count_by_cuisine,
                            as_of_date = excluded.as_of_date"""),
                {
                    "zipcode": stats.zipcode, "median_income": stats.median_income,
                    "population": stats.population, "borough": stats.borough,
                    "competitor_count_by_cuisine": stats.to_json(),
                    "as_of_date": stats.as_of_date, "created_at": stats.created_at
                }
            )
        return stats

    async def bulk_upsert_area_stats(self, stats_list: Sequence[AreaStats]) -> int:
        count = 0
        async with self.session() as session:
            for stats in stats_list:
                await session.execute(
                    text("""INSERT INTO "AreaStats" (zipcode, median_income, population, borough,
                                competitor_count_by_cuisine, as_of_date, created_at)
                            VALUES (:zipcode, :median_income, :population, :borough,
                                    :competitor_count_by_cuisine, :as_of_date, :created_at)
                            ON CONFLICT(zipcode) DO UPDATE SET
                                median_income = excluded.median_income,
                                population = excluded.population,
                                borough = excluded.borough,
                                competitor_count_by_cuisine = excluded.competitor_count_by_cuisine,
                                as_of_date = excluded.as_of_date"""),
                    {
                        "zipcode": stats.zipcode, "median_income": stats.median_income,
                        "population": stats.population, "borough": stats.borough,
                        "competitor_count_by_cuisine": stats.to_json(),
                        "as_of_date": stats.as_of_date, "created_at": stats.created_at
                    }
                )
                count += 1
        return count

    # CostBand operations
    async def get_cost_band(self, borough: str) -> Optional[CostBand]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT borough, rent_min, rent_max, equipment_min, equipment_max,
                            staff_min, staff_max, source, as_of_date, created_at
                        FROM "CostBand" WHERE borough = :borough"""),
                {"borough": borough}
            )
            row = result.fetchone()
            if row:
                return CostBand(
                    borough=row[0], rent_min=row[1], rent_max=row[2],
                    equipment_min=row[3], equipment_max=row[4],
                    staff_min=row[5], staff_max=row[6],
                    source=row[7], as_of_date=_parse_date(row[8]), created_at=row[9]
                )
            return None

    async def get_all_cost_bands(self) -> Sequence[CostBand]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT borough, rent_min, rent_max, equipment_min, equipment_max,
                            staff_min, staff_max, source, as_of_date, created_at
                        FROM "CostBand" """)
            )
            bands = []
            for row in result.fetchall():
                bands.append(CostBand(
                    borough=row[0], rent_min=row[1], rent_max=row[2],
                    equipment_min=row[3], equipment_max=row[4],
                    staff_min=row[5], staff_max=row[6],
                    source=row[7], as_of_date=_parse_date(row[8]), created_at=row[9]
                ))
            return bands

    async def upsert_cost_band(self, band: CostBand) -> CostBand:
        async with self.session() as session:
            await session.execute(
                text("""INSERT INTO "CostBand" (borough, rent_min, rent_max, equipment_min, equipment_max,
                            staff_min, staff_max, source, as_of_date, created_at)
                        VALUES (:borough, :rent_min, :rent_max, :equipment_min, :equipment_max,
                                :staff_min, :staff_max, :source, :as_of_date, :created_at)
                        ON CONFLICT(borough) DO UPDATE SET
                            rent_min = excluded.rent_min,
                            rent_max = excluded.rent_max,
                            equipment_min = excluded.equipment_min,
                            equipment_max = excluded.equipment_max,
                            staff_min = excluded.staff_min,
                            staff_max = excluded.staff_max,
                            source = excluded.source,
                            as_of_date = excluded.as_of_date"""),
                {
                    "borough": band.borough, "rent_min": band.rent_min, "rent_max": band.rent_max,
                    "equipment_min": band.equipment_min, "equipment_max": band.equipment_max,
                    "staff_min": band.staff_min, "staff_max": band.staff_max,
                    "source": band.source, "as_of_date": band.as_of_date, "created_at": band.created_at
                }
            )
        return band

    # BusinessPlan operations
    async def create_business_plan(self, plan: BusinessPlan) -> BusinessPlan:
        async with self.session() as session:
            await session.execute(
                text("""INSERT INTO "BusinessPlan" (id, venture_id, status, job_id, sections_json, created_at)
                        VALUES (:id, :venture_id, :status, :job_id, :sections_json, :created_at)"""),
                {
                    "id": plan.id, "venture_id": plan.venture_id, "status": plan.status,
                    "job_id": plan.job_id, "sections_json": plan.sections_json,
                    "created_at": plan.created_at
                }
            )
        return plan

    async def get_business_plan(self, plan_id: str) -> Optional[BusinessPlan]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT id, venture_id, status, job_id, sections_json, created_at, completed_at
                        FROM "BusinessPlan" WHERE id = :id"""),
                {"id": plan_id}
            )
            row = result.fetchone()
            if row:
                plan = BusinessPlan(
                    id=row[0], venture_id=row[1], status=row[2], job_id=row[3],
                    sections_json=row[4], created_at=row[5], completed_at=row[6]
                )
                return plan
            return None

    async def get_business_plan_by_venture(self, venture_id: str) -> Optional[BusinessPlan]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT id, venture_id, status, job_id, sections_json, created_at, completed_at
                        FROM "BusinessPlan" WHERE venture_id = :venture_id ORDER BY created_at DESC LIMIT 1"""),
                {"venture_id": venture_id}
            )
            row = result.fetchone()
            if row:
                return BusinessPlan(
                    id=row[0], venture_id=row[1], status=row[2], job_id=row[3],
                    sections_json=row[4], created_at=row[5], completed_at=row[6]
                )
            return None

    async def update_business_plan(self, plan: BusinessPlan) -> BusinessPlan:
        async with self.session() as session:
            await session.execute(
                text("""UPDATE "BusinessPlan" SET status = :status, job_id = :job_id,
                            sections_json = :sections_json, completed_at = :completed_at
                        WHERE id = :id"""),
                {
                    "id": plan.id, "status": plan.status, "job_id": plan.job_id,
                    "sections_json": plan.sections_json, "completed_at": plan.completed_at
                }
            )
        return plan

    # Citation operations
    async def create_citation(self, citation: Citation) -> Citation:
        async with self.session() as session:
            await session.execute(
                text("""INSERT INTO "Citation" (id, plan_id, section, source, as_of_date, url)
                        VALUES (:id, :plan_id, :section, :source, :as_of_date, :url)"""),
                {
                    "id": citation.id, "plan_id": citation.plan_id, "section": citation.section,
                    "source": citation.source, "as_of_date": citation.as_of_date, "url": citation.url
                }
            )
        return citation

    async def get_citations_by_plan(self, plan_id: str) -> Sequence[Citation]:
        async with self.session() as session:
            result = await session.execute(
                text("""SELECT id, plan_id, section, source, as_of_date, url
                        FROM "Citation" WHERE plan_id = :plan_id"""),
                {"plan_id": plan_id}
            )
            citations = []
            for row in result.fetchall():
                citations.append(Citation(
                    id=row[0], plan_id=row[1], section=row[2], source=row[3],
                    as_of_date=_parse_date(row[4]), url=row[5]
                ))
            return citations

    async def bulk_create_citations(self, citations: Sequence[Citation]) -> int:
        count = 0
        async with self.session() as session:
            for cite in citations:
                await session.execute(
                    text("""INSERT INTO "Citation" (id, plan_id, section, source, as_of_date, url)
                            VALUES (:id, :plan_id, :section, :source, :as_of_date, :url)"""),
                    {
                        "id": cite.id, "plan_id": cite.plan_id, "section": cite.section,
                        "source": cite.source, "as_of_date": cite.as_of_date, "url": cite.url
                    }
                )
                count += 1
        return count

    # Health/admin
    async def get_table_counts(self) -> dict[str, int]:
        async with self.session() as session:
            tables = ["User", "Venture", "Competitor", "AreaStats", "CostBand", "BusinessPlan", "Citation"]
            counts = {}
            for table in tables:
                result = await session.execute(text(f"SELECT COUNT(*) FROM \"{table}\""))
                counts[table] = result.scalar() or 0
            return counts

    def _row_to_competitor(self, row) -> Competitor:
        return Competitor(
            camis=row[0], dba=row[1], cuisine=row[2], borough=row[3],
            zipcode=row[4], latitude=row[5], longitude=row[6],
            grade=row[7], score=row[8], inspection_date=_parse_date(row[9]), created_at=row[10]
        )

