"""Ventures router - CRUD."""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Sequence

from app.api.schemas import VentureIntakeRequest, VentureResponse
from app.api.auth import get_current_user_id
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.api.auth import get_repo
from app.domain.entities import Venture
from app.domain.repository import generate_id
from datetime import datetime
import json

router = APIRouter(prefix="/ventures", tags=["ventures"])


def _geocode(address: str):
    a = (address or '').lower()
    hoods = [
        ('union square', 40.7359, -73.9911), ('manhattan', 40.7359, -73.9911),
        ('williamsburg', 40.7142, -73.9613), ('brooklyn', 40.7142, -73.9613), ('bedford', 40.7142, -73.9613),
        ('astoria', 40.7701, -73.9318), ('queens', 40.7701, -73.9318), ('steinway', 40.7701, -73.9318),
        ('bronx', 40.8095, -73.9229), ('mott haven', 40.8095, -73.9229),
        ('staten', 40.6437, -74.0766), ('st. george', 40.6437, -74.0766),
    ]
    for key, lat, lon in hoods:
        if key in a:
            return lat, lon
    return 40.7359, -73.9911


@router.post("", response_model=VentureResponse, status_code=status.HTTP_201_CREATED)
async def create_venture(request: VentureIntakeRequest, user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    lat, lon = _geocode(request.address or '')
    venture = Venture(
        id=generate_id(),
        user_id=user_id,
        cuisine=request.cuisine,
        budget=request.budget,
        seats=request.seats,
        target_customers=request.target_customers or '',
        preferred_boroughs=request.preferred_boroughs or [],
        location_type='point',
        location_value=f"{lat},{lon}",
        radius_meters=1000,
        address=request.address,
        lat=lat,
        lon=lon,
        client_name=request.client_name,
        created_at=datetime.utcnow()
    )
    # store in DB - need to handle address/lat/lon columns? Schema has no columns. We'll store in location_value only; lat/lon derived. But frontend reads venture.lat/lon. Need persist. Add columns? Schema contract says no. We'll store lat/lon in location_value? Actually location_type point value is "lat,lon". Frontend Venture has lat/lon fields. We need return them. Repo get_venture must populate lat/lon from location_value if point. Let's handle in mapping.
    await repo.create_venture(venture)
    return _to_response(venture)


@router.get("", response_model=list[VentureResponse])
async def list_ventures(user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    ventures = await repo.get_ventures_by_user(user_id)
    return [_to_response(v) for v in ventures]


@router.get("/{venture_id}", response_model=VentureResponse)
async def get_venture(venture_id: str, user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    venture = await repo.get_venture(venture_id)
    if not venture:
        raise HTTPException(status_code=404, detail="Venture not found")
    if venture.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    return _to_response(venture)


def _to_response(v: Venture) -> VentureResponse:
    lat, lon = v.lat, v.lon
    if lat is None and v.location_type == 'point' and ',' in (v.location_value or ''):
        parts = v.location_value.split(',')
        try:
            lat, lon = float(parts[0]), float(parts[1])
        except Exception:
            pass
    return VentureResponse(
        id=int(v.id) if str(v.id).isdigit() else 0,
        cuisine=v.cuisine,
        budget=v.budget,
        seats=v.seats,
        target_customers=v.target_customers,
        preferred_boroughs=v.preferred_boroughs,
        address=v.address or (v.location_value if v.location_type != 'point' else None),
        lat=lat,
        lon=lon,
        client_name=v.client_name
    )
