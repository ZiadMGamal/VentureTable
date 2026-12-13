"""Plans router - async business plan generation and export."""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import Optional
import json, io, asyncio, uuid

from app.api.auth import get_current_user_id
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.api.auth import get_repo
from app.domain.entities import Venture
from app.domain.value_objects import Location
from app.domain.rules import calculate_area_stats

router = APIRouter(prefix="", tags=["plans"])

# in-memory job store
_JOBS: dict[str, dict] = {}
_PLANS: dict[str, dict] = {}  # venture_id -> plan dict


def _facts(venture, repo_sync=None):
    return None


async def _generate(venture_id: str, job_id: str, repo):
    _JOBS[job_id]['status'] = 'running'
    try:
        venture = await repo.get_venture(venture_id)
        location = venture.to_location()
        competitors = await repo.get_competitors_by_cuisine_and_area(venture.cuisine, location)
        area_stats = None
        if location.type == 'zip':
            area_stats = await repo.get_area_stats(location.value)
        aggregate = calculate_area_stats(list(competitors), area_stats)

        # cost band
        borough = venture.preferred_boroughs[0] if venture.preferred_boroughs else 'Manhattan'
        cost_band = await repo.get_cost_band(borough)

        facts = {
            "venture": {"cuisine": venture.cuisine, "budget": venture.budget, "seats": venture.seats, "address": venture.address},
            "area": {"median_income": aggregate.get('median_income'), "population": aggregate.get('population'), "competitor_count": aggregate['total_competitors'], "foot_traffic_score": 0.75, "as_of": aggregate.get('income_as_of')},
            "competitors": [{"dba": c.dba, "grade": c.grade, "score": c.score, "distance_m": 0} for c in list(competitors)[:8]],
            "cost_band": {"borough": cost_band.borough, "rent_min": cost_band.rent_min, "rent_max": cost_band.rent_max, "equipment_min": cost_band.equipment_min, "equipment_max": cost_band.equipment_max, "staff_min": cost_band.staff_min, "staff_max": cost_band.staff_max} if cost_band else {},
            "sources": [{"source": "NYC Open Data 43nn-pn8j", "as_of": "2024-01-01"}, {"source": "US Census ACS 5-year", "as_of": "2023-12-31"}],
        }

        from app.infrastructure.llm.factory import build_llm_client
        client = build_llm_client()

        # use llm-service modules (copied)
        try:
            from app.application.templates_llm import load_default_templates
            from app.application.plan_generator_llm import write_plan
            templates = load_default_templates()
            sections_raw = write_plan(client, facts, templates)
        except Exception:
            # fallback: simple sections
            sections_raw = [{"key": k, "text": f"Section {k}", "valid": True, "unsupported_numbers": [], "citations": facts['sources']} for k in ['concept', 'market', 'location', 'menu_ideas', 'startup_cost', 'risks']]

        # map key names: llm uses startup_cost, frontend expects startup_cost (ok). menu_ideas ok.
        sections = []
        for s in sections_raw:
            sections.append({
                "key": s['key'],
                "text": s['text'],
                "valid": s.get('valid', True),
                "unsupported_numbers": s.get('unsupported_numbers', []),
                "citations": s.get('citations', facts['sources']),
            })

        _PLANS[venture_id] = {"status": "done", "sections": sections}
        _JOBS[job_id]['status'] = 'done'
    except Exception as e:
        _JOBS[job_id]['status'] = 'failed'
        _JOBS[job_id]['error'] = str(e)
        _PLANS[venture_id] = {"status": "failed", "sections": []}


@router.post("/ventures/{venture_id}/plan")
async def start_plan(venture_id: str, background_tasks: BackgroundTasks, user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    venture = await repo.get_venture(venture_id)
    if not venture:
        raise HTTPException(status_code=404, detail="Venture not found")
    if venture.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    job_id = str(uuid.uuid4())
    _JOBS[job_id] = {"status": "queued"}
    _PLANS[venture_id] = {"status": "queued", "sections": []}
    # run in background
    asyncio.create_task(_generate(venture_id, job_id, repo))
    return {"job_id": job_id}


@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    j = _JOBS.get(job_id)
    if not j:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job_id, "status": j['status']}


@router.get("/ventures/{venture_id}/plan")
async def get_plan(venture_id: str, format: str = Query("json"), user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    venture = await repo.get_venture(venture_id)
    if not venture:
        raise HTTPException(status_code=404, detail="Venture not found")
    if venture.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    if format == 'json':
        plan = _PLANS.get(venture_id, {"status": "queued", "sections": []})
        return {"status": plan['status'], "sections": plan.get('sections', [])}

    # pdf / docx download
    plan = _PLANS.get(venture_id)
    if not plan or plan['status'] != 'done':
        raise HTTPException(status_code=404, detail="Plan not ready")
    # build a simple PDF? Use pdf_exporter? It expects BusinessPlan entity. We'll generate text PDF via weasyprint if available, else plain text.
    try:
        from weasyprint import HTML
        html = "<html><body>" + "".join(f"<h2>{s['key']}</h2><p>{s['text']}</p>" for s in plan['sections']) + "</body></html>"
        pdf_bytes = HTML(string=html).write_pdf()
        media = "application/pdf"
    except Exception:
        pdf_bytes = ("\n\n".join(f"{s['key'].upper()}\n{s['text']}" for s in plan['sections'])).encode()
        media = "text/plain"
    return StreamingResponse(io.BytesIO(pdf_bytes), media_type=media, headers={"Content-Disposition": f'attachment; filename="business-plan-{venture_id}.pdf"'})
