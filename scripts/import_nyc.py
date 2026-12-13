#!/usr/bin/env python3
"""
Import full NYC restaurant inspection dataset from Socrata.
Run this on your machine with internet to pull the full ~296k dataset.

Usage:
    pip install -r requirements.txt
    export SOCRATA_APP_TOKEN=your_token  # optional but recommended for higher rate limits
    python scripts/import_nyc.py

The script:
1. Pulls data from Socrata API (dataset 43nn-pn8j)
2. Applies cleaning rules:
   - Deduplicate by camis, keep latest inspection
   - Drop/flag placeholder date 1900-01-01
   - Skip/log rows without coordinates or grade
3. Stores in local SQLite database
"""
import os
import sys
import asyncio
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sodapy import Socrata
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


DATASET_ID = "43nn-pn8j"
DOMAIN = "data.cityofnewyork.us"
BATCH_SIZE = 50000
MAX_RECORDS = None  # Set to a number for testing, None for all


def get_client() -> Optional[Socrata]:
    """Create Socrata client with optional app token."""
    app_token = os.getenv("SOCRATA_APP_TOKEN")
    if app_token:
        logger.info("Using Socrata app token")
        return Socrata(DOMAIN, app_token)
    else:
        logger.warning("No SOCRATA_APP_TOKEN set - using anonymous access (lower rate limits)")
        return Socrata(DOMAIN, None)


def build_query(offset: int, limit: int, where_clause: str = "") -> str:
    """Build SoQL query for fetching data."""
    base = f"""
        SELECT camis, dba, cuisine_description, boro, zipcode,
               latitude, longitude, grade, score, inspection_date
        FROM {DATASET_ID}
    """
    if where_clause:
        base += f" WHERE {where_clause}"
    base += f" ORDER BY camis, inspection_date DESC LIMIT {limit} OFFSET {offset}"
    return base.strip()


async def import_nyc_data():
    """Main import function."""
    client = get_client()
    if not client:
        logger.error("Failed to create Socrata client")
        return

    # Database setup
    db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///venturetable.db")
    engine = create_async_engine(db_url, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Cleaning stats
    stats = {
        "total_fetched": 0,
        "inserted": 0,
        "updated": 0,
        "skipped_no_coords": 0,
        "skipped_placeholder_date": 0,
        "skipped_invalid_grade": 0,
        "skipped_other": 0,
    }

    # Where clause to filter out obviously bad rows at source
    where_clause = "latitude IS NOT NULL AND longitude IS NOT NULL"

    logger.info("Starting NYC data import...")
    logger.info(f"Database: {db_url}")

    offset = 0
    batch_num = 0

    while True:
        if MAX_RECORDS and stats["total_fetched"] >= MAX_RECORDS:
            break

        limit = min(BATCH_SIZE, MAX_RECORDS - stats["total_fetched"]) if MAX_RECORDS else BATCH_SIZE

        query = build_query(offset, limit, where_clause)
        logger.info(f"Fetching batch {batch_num + 1} (offset={offset}, limit={limit})...")

        try:
            results = client.get(DATASET_ID, query=query)
        except Exception as e:
            logger.error(f"Socrata query failed: {e}")
            break

        if not results:
            logger.info("No more results")
            break

        batch_num += 1
        stats["total_fetched"] += len(results)

        # Process batch
        async with async_session() as session:
            for row in results:
                # Clean and validate
                camis = row.get('camis', '').strip()
                if not camis:
                    stats["skipped_other"] += 1
                    continue

                # Parse coordinates
                try:
                    lat = float(row['latitude'])
                    lon = float(row['longitude'])
                    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                        stats["skipped_no_coords"] += 1
                        continue
                except (ValueError, KeyError, TypeError):
                    stats["skipped_no_coords"] += 1
                    continue

                # Parse inspection date
                inspection_date = None
                date_str = row.get('inspection_date', '').strip()
                if date_str:
                    if date_str == '1900-01-01':
                        stats["skipped_placeholder_date"] += 1
                        continue
                    try:
                        inspection_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    except ValueError:
                        stats["skipped_other"] += 1
                        continue

                # Parse score
                score = None
                score_str = row.get('score', '').strip()
                if score_str:
                    try:
                        score = int(score_str)
                    except ValueError:
                        pass

                # Grade validation
                grade = row.get('grade', '').strip().upper() or None
                valid_grades = {'A', 'B', 'C', 'P', 'Z'}
                if grade and grade not in valid_grades:
                    stats["skipped_invalid_grade"] += 1
                    continue

                # Zipcode
                zipcode = row.get('zipcode', '').strip() or None

                # Upsert competitor
                try:
                    result = await session.execute(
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
                            "camis": camis,
                            "dba": row.get('dba', '').strip(),
                            "cuisine": row.get('cuisine_description', '').strip(),
                            "borough": row.get('boro', '').strip(),
                            "zipcode": zipcode,
                            "latitude": lat,
                            "longitude": lon,
                            "grade": grade,
                            "score": score,
                            "inspection_date": inspection_date,
                            "created_at": datetime.utcnow()
                        }
                    )
                    # SQLite doesn't tell us if it was insert or update easily
                    # We'll count all as inserted for simplicity
                    stats["inserted"] += 1
                except Exception as e:
                    logger.warning(f"Failed to upsert {camis}: {e}")
                    stats["skipped_other"] += 1

            await session.commit()

        logger.info(f"  Batch {batch_num}: processed {len(results)} rows")

        if len(results) < limit:
            break

        offset += limit

        # Progress log every 10 batches
        if batch_num % 10 == 0:
            logger.info(f"Progress: {stats['total_fetched']} fetched, {stats['inserted']} inserted/updated")

    # Update competitor counts in AreaStats
    logger.info("Updating competitor counts by cuisine per ZIP...")
    async with async_session() as session:
        # We need to aggregate competitor counts by zipcode and cuisine
        result = await session.execute(text("""
            SELECT zipcode, cuisine, COUNT(*) as cnt
            FROM "Competitor"
            WHERE zipcode IS NOT NULL
            GROUP BY zipcode, cuisine
        """))

        import json
        zip_cuisine_counts = {}
        for row in result.fetchall():
            zipcode, cuisine, cnt = row
            if zipcode not in zip_cuisine_counts:
                zip_cuisine_counts[zipcode] = {}
            zip_cuisine_counts[zipcode][cuisine] = cnt

        for zipcode, counts in zip_cuisine_counts.items():
            await session.execute(
                text("""UPDATE "AreaStats" SET competitor_count_by_cuisine = :counts WHERE zipcode = :zipcode"""),
                {"counts": json.dumps(counts), "zipcode": zipcode}
            )

        await session.commit()
        logger.info(f"Updated {len(zip_cuisine_counts)} ZIP records with cuisine counts")

    await engine.dispose()

    # Final stats
    logger.info("=" * 50)
    logger.info("IMPORT COMPLETE")
    logger.info(f"Total fetched: {stats['total_fetched']}")
    logger.info(f"Inserted/Updated: {stats['inserted']}")
    logger.info(f"Skipped (no coords): {stats['skipped_no_coords']}")
    logger.info(f"Skipped (placeholder date): {stats['skipped_placeholder_date']}")
    logger.info(f"Skipped (invalid grade): {stats['skipped_invalid_grade']}")
    logger.info(f"Skipped (other): {stats['skipped_other']}")
    logger.info("=" * 50)


if __name__ == "__main__":
    asyncio.run(import_nyc_data())