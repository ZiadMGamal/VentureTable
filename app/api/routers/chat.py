"""Chat router - SSE streaming."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator
import json

from app.api.auth import get_current_user_id
from app.infrastructure.repositories.sqlite_repo import SQLiteRepository
from app.api.auth import get_repo
from app.domain.entities import Venture

router = APIRouter(prefix="/ventures", tags=["chat"])


@router.post("/{venture_id}/chat")
async def chat(venture_id: str, request: dict, user_id: str = Depends(get_current_user_id), repo: SQLiteRepository = Depends(get_repo)):
    venture = await repo.get_venture(venture_id)
    if not venture:
        raise HTTPException(status_code=404, detail="Venture not found")
    if venture.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    question = request.get('question', '')
    history = request.get('history', [])

    # Gather facts for context
    from app.domain.value_objects import Location
    from app.domain.rules import calculate_area_stats
    location = venture.to_location()
    competitors = await repo.get_competitors_by_cuisine_and_area(venture.cuisine, location)
    area_stats = None
    if location.type == 'zip':
        area_stats = await repo.get_area_stats(location.value)
    aggregate = calculate_area_stats(list(competitors), area_stats)

    context = {
        "venture": {"cuisine": venture.cuisine, "budget": venture.budget, "seats": venture.seats, "address": venture.address},
        "competitors": [{"dba": c.dba, "grade": c.grade, "score": c.score} for c in list(competitors)[:10]],
        "competitor_count": aggregate['total_competitors'],
        "by_grade": aggregate['by_grade'],
        "median_income": aggregate.get('median_income'),
        "population": aggregate.get('population'),
    }

    # Use LLM
    from app.infrastructure.llm.factory import build_llm_client
    client = build_llm_client()

    def gen():
        try:
            prompt = f"CONTEXT (JSON):\n{json.dumps(context, ensure_ascii=False)}\n\nQUESTION: {question}"
            # stream
            if hasattr(client, 'stream'):
                for chunk in client.stream(prompt, system="You are a restaurant launch advisor. Answer using only the venture data provided."):
                    yield f"data: {json.dumps(chunk)}\n\n"
            else:
                # mock fallback
                reply = f"Based on the data, there are {aggregate['total_competitors']} {venture.cuisine} competitors in the area."
                for w in reply.split():
                    yield f"data: {json.dumps(w + ' ')}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {str(e)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"})
