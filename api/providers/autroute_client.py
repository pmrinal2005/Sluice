import json
import os

from api.core.redact import detect
from api.settings import MODELS

from . import aihub, fake

endpoints = {
    "GROQ": "https://api.groq.com/openai/v1/chat/completions",
    "GEMINI": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "OPENROUTER": "https://openrouter.ai/api/v1/chat/completions",
    "AIHUB": os.getenv("AIHUB_AUTOROUTE_URL"),
}


def live():
    return any(os.getenv(k + "_API_KEY") for k in endpoints)


async def complete(tier, prompt, schema, limit, tools, *, single_attempt=False):
    if not live():
        return await fake.complete(tier, prompt, schema, limit, tools)
    if detect(json.dumps([schema, tools], ensure_ascii=False)) or detect(prompt):
        raise aihub.Limited
    body = {
        "model": MODELS[tier]["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": limit,
    }
    if schema:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "result", "schema": schema, "strict": True},
        }
    if tools:
        body["tools"] = tools
    for provider in ["AIHUB"] + (
        ["GEMINI", "OPENROUTER"] if tier == "T3" else ["GROQ"]
    ):
        key = os.getenv(provider + "_API_KEY")
        url = endpoints[provider]
        if not key or not url:
            continue
        if provider == "OPENROUTER":
            body["model"] = "openrouter/free"
        try:
            return await aihub.call(provider, url, key, body)
        except aihub.Limited:
            if single_attempt:
                raise
            continue
    raise aihub.Limited
