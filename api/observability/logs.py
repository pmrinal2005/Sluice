import json
import logging


def event(kind, **counts):
    logging.getLogger("uvicorn.error").info(json.dumps(dict(kind=kind, **counts)))
