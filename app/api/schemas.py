"""Pydantic schemas for API requests and responses."""
from typing import Optional, Literal
from datetime import date, datetime
from pydantic import BaseModel, Field, EmailStr
from uuid import uuid4


# Auth schemas
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    role: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    token: str
    user: Optional['UserResponse'] = None


class UserResponse(BaseModel):
    id: int
    email: str
    role: str = 'OWNER'
    is_demo: bool = False
    created_at: Optional[datetime] = None


class AuthResult(BaseModel):
    token: str
    user: UserResponse


# Venture schemas
class VentureIntakeRequest(BaseModel):
    cuisine: str = Field(min_length=1, max_length=100)
    budget: int = Field(gt=0)
    seats: int = Field(gt=0)
    target_customers: str = ''
    preferred_boroughs: list[str] = Field(default_factory=list)
    address: Optional[str] = None
    client_name: Optional[str] = None


class VentureResponse(BaseModel):
    id: int
    cuisine: str
    budget: int
    seats: int
    target_customers: Optional[str] = None
    preferred_boroughs: Optional[list[str]] = None
    address: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    client_name: Optional[str] = None


# Analysis schemas
class CompetitorGeoJSON(BaseModel):
    type: Literal['FeatureCollection'] = 'FeatureCollection'
    features: list[dict] = []


class AreaStatsResponse(BaseModel):
    zipcode: str
    median_income: int
    population: int
    borough: str
    competitor_count_by_cuisine: dict[str, int]
    as_of_date: date
    total_competitors: int = 0
    by_grade: dict[str, int] = {}
    avg_score: Optional[float] = None
    cuisines: dict[str, int] = {}


class AnalysisResponse(BaseModel):
    venture_id: str
    location_type: str
    location_value: str
    radius_meters: Optional[int]
    cuisine: str
    competitors: list[dict]
    area_stats: Optional[AreaStatsResponse] = None
    generated_at: datetime


# Chat schemas
class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1)
    language: Optional[str] = None  # auto-detect if not provided


class ChatMessageResponse(BaseModel):
    role: Literal['assistant'] = 'assistant'
    content: str
    citations: list[dict] = []


class CitationSchema(BaseModel):
    source: str
    as_of_date: date
    url: Optional[str] = None


# Plan schemas
class PlanGenerateRequest(BaseModel):
    pass  # No additional params needed


class PlanGenerateResponse(BaseModel):
    job_id: str
    status: Literal['pending', 'running', 'completed', 'failed']
    message: str


class PlanStatusResponse(BaseModel):
    job_id: str
    status: Literal['pending', 'running', 'completed', 'failed']
    progress: int = 0  # 0-100
    plan_id: Optional[str] = None
    error: Optional[str] = None


class PlanSectionSchema(BaseModel):
    title: str
    content: str
    figures: dict = {}
    citations: list[CitationSchema] = []


class PlanResponse(BaseModel):
    id: str
    venture_id: str
    status: str
    sections: dict[str, PlanSectionSchema]
    created_at: datetime
    completed_at: Optional[datetime]


# Admin schemas
class ConnectorInfoResponse(BaseModel):
    name: str
    display_name: str
    description: str
    is_active: bool
    last_sync: Optional[date] = None
    last_error: Optional[str] = None


# Error schemas (RFC 9457 Problem Details)
class ProblemDetails(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: Optional[str] = None
    instance: Optional[str] = None

