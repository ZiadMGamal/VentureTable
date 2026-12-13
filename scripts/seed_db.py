#!/usr/bin/env python3
"""
Seed database from CSV files.
Run this once after creating the database to load seed data.
"""
import csv
import json
import sys
from datetime import date, datetime
from pathlib import Path

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.domain.entities import Competitor, AreaStats, CostBand
from app.domain.value_objects import Coordinates


async def init_schema(engine):
    """Initialize database tables from schema.sql."""
    schema_path = Path(__file__).parent / "schema.sql"
    with open(schema_path) as f:
        schema = f.read()
    async with engine.begin() as conn:
        for statement in schema.split(";"):
            statement = statement.strip()
            if statement:
                await conn.execute(text(statement))


async def load_restaurants(session: AsyncSession, csv_path: Path):
    """Load restaurants from CSV, applying cleaning rules."""
    print(f"Loading restaurants from {csv_path}...")
    count = 0
    skipped = 0

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Clean and validate
            camis = row['camis'].strip()
            if not camis:
                skipped += 1
                continue

            # Parse coordinates
            try:
                lat = float(row['latitude'])
                lon = float(row['longitude'])
                Coordinates(lat, lon)  # validate
            except (ValueError, KeyError):
                skipped += 1
                continue

            # Parse inspection date
            inspection_date = None
            date_str = row.get('inspection_date', '').strip()
            if date_str and date_str != '1900-01-01':
                try:
                    inspection_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    pass

            # Parse score
            score = None
            score_str = row.get('score', '').strip()
            if score_str:
                try:
                    score = int(score_str)
                except ValueError:
                    pass

            # Grade
            grade = row.get('grade', '').strip().upper() or None

            # Zipcode
            zipcode = row.get('zipcode', '').strip() or None

            competitor = Competitor(
                camis=camis,
                dba=row['dba'].strip(),
                cuisine=row['cuisine'].strip(),
                borough=row['borough'].strip(),
                zipcode=zipcode,
                latitude=lat,
                longitude=lon,
                grade=grade,
                score=score,
                inspection_date=inspection_date,
                created_at=datetime.utcnow()
            )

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
            count += 1

    print(f"  Loaded {count} restaurants, skipped {skipped}")
    return count


async def load_income(session: AsyncSession, csv_path: Path):
    """Load ZIP-level income data from CSV."""
    print(f"Loading income data from {csv_path}...")
    count = 0

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            zipcode = row['zipcode'].strip()
            if not zipcode:
                continue

            # Build competitor count by cuisine JSON for this ZIP
            # We'll compute this after loading restaurants, for now use empty
            cuisine_json = "{}"

            stats = AreaStats(
                zipcode=zipcode,
                median_income=int(row['median_income']),
                population=int(row['population']),
                borough=row['borough'].strip(),
                competitor_count_by_cuisine={},
                as_of_date=datetime.strptime(row['as_of_date'], '%Y-%m-%d').date(),
                created_at=datetime.utcnow()
            )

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

    print(f"  Loaded {count} ZIP income records")
    return count


async def load_cost_bands(session: AsyncSession, csv_path: Path):
    """Load cost bands from CSV."""
    print(f"Loading cost bands from {csv_path}...")
    count = 0

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            borough = row['borough'].strip()
            if not borough:
                continue

            band = CostBand(
                borough=borough,
                rent_min=int(row['rent_min']),
                rent_max=int(row['rent_max']),
                equipment_min=int(row['equipment_min']),
                equipment_max=int(row['equipment_max']),
                staff_min=int(row['staff_min']),
                staff_max=int(row['staff_max']),
                source=row['source'].strip(),
                as_of_date=datetime.strptime(row['as_of_date'], '%Y-%m-%d').date(),
                created_at=datetime.utcnow()
            )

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
            count += 1

    print(f"  Loaded {count} cost bands")
    return count


async def update_competitor_counts(session: AsyncSession):
    """Update AreaStats with competitor counts by cuisine per ZIP."""
    print("Updating competitor counts by cuisine per ZIP...")

    result = await session.execute(text("""
        SELECT zipcode, cuisine, COUNT(*) as cnt
        FROM "Competitor"
        WHERE zipcode IS NOT NULL
        GROUP BY zipcode, cuisine
    """))

    zip_cuisine_counts = {}
    for row in result.fetchall():
        zipcode, cuisine, cnt = row
        if zipcode not in zip_cuisine_counts:
            zip_cuisine_counts[zipcode] = {}
        zip_cuisine_counts[zipcode][cuisine] = cnt

    updated = 0
    for zipcode, counts in zip_cuisine_counts.items():
        await session.execute(
            text("""UPDATE "AreaStats" SET competitor_count_by_cuisine = :counts WHERE zipcode = :zipcode"""),
            {"counts": json.dumps(counts), "zipcode": zipcode}
        )
        updated += 1

    print(f"  Updated {updated} ZIP records with cuisine counts")
    return updated


async def create_demo_user(session: AsyncSession):
    """Create the preloaded demo user."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from app.api.auth import get_password_hash

    demo_email = "demo@venturetable.app"
    demo_password = "demo123"

    result = await session.execute(
        text("SELECT id FROM \"User\" WHERE email = :email"),
        {"email": demo_email}
    )
    if result.fetchone():
        print("Demo user already exists")
        return

    password_hash = get_password_hash(demo_password)
    user_id = "1"

    await session.execute(
        text("""INSERT INTO "User" (id, email, password_hash, is_demo, created_at)
                VALUES (:id, :email, :password_hash, :is_demo, :created_at)"""),
        {"id": user_id, "email": demo_email, "password_hash": password_hash,
         "is_demo": True, "created_at": datetime.utcnow()}
    )
    print(f"Created demo user: {demo_email} / {demo_password}")


async def main():
    import os
    from app.domain.repository import generate_id

    db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///venturetable.db")
    engine = create_async_engine(db_url, echo=False)

    # Initialize schema
    await init_schema(engine)

    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    seed_dir = Path(__file__).parent.parent / "data" / "seed"

    async with async_session() as session:
        try:
            await create_demo_user(session)
            await load_restaurants(session, seed_dir / "restaurants_seed.csv")
            await load_income(session, seed_dir / "income_seed.csv")
            await load_cost_bands(session, seed_dir / "cost_bands.csv")
            await update_competitor_counts(session)
            await session.commit()
            print("\n✅ Seed data loaded successfully!")
        except Exception as e:
            await session.rollback()
            print(f"\n❌ Error: {e}")
            raise
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())