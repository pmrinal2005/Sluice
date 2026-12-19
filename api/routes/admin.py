from fastapi import APIRouter, HTTPException

from api.core.policy import plan

router = APIRouter()


@router.post("/v1/routes/optimize")
async def optimize(p: dict):
    try:
        return {"tiers": plan(**p)}
    except (TypeError, ValueError, IndexError):
        raise HTTPException(422)
