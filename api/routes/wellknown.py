from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from api.store.registry import graph

router = APIRouter()
router.get("/.well-known/architecture.json")(graph)


@router.get("/api/artifacts/{name}")
def artifact(name: str):
    path = {
        "model.json": "models/cascade-v1/model.json",
        "w1.jsonl.zst": "corpora/w1.jsonl.zst",
    }.get(name)
    if not path:
        raise HTTPException(404)
    return FileResponse(path, filename=name)
