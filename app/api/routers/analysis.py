"""Analysis router - location analysis, competitors, area stats."""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import datetime

from app.api.schemas import AnalysisResponse, AreaStatsResponse
from app.api.auth import get_current_user_id
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.api.auth import get_repo
from app.domain.entities import Competitor, AreaStats, Venture
from app.domain.value_objects import Location, Coordinates, Radius
from app.domain.rules import haversine_distance, calculate_area_stats, filter_competitors_by_cuisine
from app.domain.repository import generate_id
import json

router = APIRouter(prefix="", tags=["analysis"])


def _hood_traffic(zipcode):
    return 0.75


@router.post("/ventures/{venture_id}/analysis")
async def run_analysis(venture_id: str, body: dict = None, user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    venture = await repo.get_venture(venture_id)
    if not venture:
        raise HTTPException(status_code=404, detail="Venture not found")
    if venture.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    body = body or {}
    radius_m = int(body.get('radius_m') or venture.radius_meters or 1000)
    lat = body.get('lat') if body.get('lat') is not None else venture.lat
    lon = body.get('lon') if body.get('lon') is not None else venture.lon
    if lat is None or lon is None:
        # geocode from address
        from app.api.routers.ventures import _geocode
        lat, lon = _geocode(body.get('address') or venture.address or '')

    center = Coordinates(float(lat), float(lon))
    radius_obj = Radius(radius_m)

    # competitors by cuisine in radius
    all_comps = await repo.get_competitors_in_radius(center, radius_obj, venture.cuisine)
    competitors = list(all_comps)
    # area stats by nearest zip
    area_stats = None
    # find zip from income_seed by nearest? Use first matching area stats by borough? We'll fetch all and pick nearest by haversine? Simpler: get by zipcode from venture location_value if zip.
    # Try to find area stats: look up any area stats whose zipcode nearest to center. We'll fetch all boroughs? Repo has get_area_stats_by_borough. Instead scan all zips via get_area_stats for common. We'll just try venture location_value if digits.
    if venture.location_type == 'zip':
        area_stats = await repo.get_area_stats(venture.location_value)
    # fallback: search all area stats
    if area_stats is None:
        # iterate boroughs
        for b in ['Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island']:
            stats = await repo.get_area_stats_by_borough(b)
            if stats:
                # pick first as representative (demo)
                area_stats = stats[0]
                break

    # build competitor list with distance
    comp_list = []
    for c in competitors:
        dist = haversine_distance(center, c.coordinates)
        comp_list.append({
            "camis": c.camis,
            "dba": c.dba,
            "cuisine": c.cuisine,
            "grade": c.grade,
            "score": c.score,
            "lat": c.latitude,
            "lon": c.longitude,
            "distance_m": round(dist, 1),
        })

    # foot traffic from area_stats? not in schema; use 0.75 default or from cost? We'll use 0.75
    foot_traffic = 0.75

    return {
        "center": {"lat": float(lat), "lon": float(lon)},
        "radius_m": radius_m,
        "area": {
            "zipcode": area_stats.zipcode if area_stats else (venture.location_value if venture.location_type == 'zip' else ''),
            "median_income": area_stats.median_income if area_stats else None,
            "population": area_stats.population if area_stats else None,
            "competitor_count": len(comp_list),
            "foot_traffic_score": foot_traffic,
            "as_of": (area_stats.as_of_date.isoformat() if hasattr(area_stats.as_of_date, 'isoformat') else str(area_stats.as_of_date)) if area_stats and area_stats.as_of_date else None,
        },
        "competitors": comp_list,
    }


@router.get("/competitors")
async def get_competitors_geojson(
    lat: float = Query(...), lon: float = Query(...), radius: int = Query(1000),
    cuisine: Optional[str] = Query(None), repo: SQLiteRepository = Depends(get_repo)
):
    center = Coordinates(lat, lon)
    radius_obj = Radius(radius)
    competitors = await repo.get_competitors_in_radius(center, radius_obj, cuisine)
    features = []
    for c in competitors:
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [c.longitude, c.latitude]},
            "properties": c.to_geojson_feature()["properties"] if hasattr(c, 'to_geojson_feature') else {}
        })
    return {"type": "FeatureCollection", "features": features}


@router.get("/areas/{zipcode}/stats")
async def get_area_stats(zipcode: str, repo: SQLiteRepository = Depends(get_repo)):
    area_stats = await repo.get_area_stats(zipcode)
    if not area_stats:
        raise HTTPException(status_code=404, detail="Area stats not found")
    # competitors in this zip
    comps = await repo.get_competitors_by_cuisine_and_area("", __import__('app.domain.value_objects', fromlist=['Location']).Location(type='zip', value=zipcode))
    return {
        "zipcode": area_stats.zipcode,
        "median_income": area_stats.median_income,
        "population": area_stats.population,
        "competitor_count": len(comps),
        "foot_traffic_score": 0.75,
        "as_of": area_stats.as_of_date.isoformat() if area_stats.as_of_date else None,
    }
