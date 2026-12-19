import json
import re
from typing import Any

from .accept import verify


def repair(output: str, schema: dict[str, Any]) -> tuple[Any, str | None, bool]:
    kind = None
    try:
        v = json.loads(output)
    except ValueError:
        parts = re.split(r'("(?:[^"\\]|\\.)*")', output)
        for i in range(0, len(parts), 2):
            parts[i] = re.sub(
                r"([,{]\s{0,64})(\w{1,64})(\s{0,64}:)",
                r'\1"\2"\3',
                re.sub(r",\s{0,64}([}\]])", r"\1", parts[i]),
            )
        try:
            v = json.loads("".join(parts))
            kind = "syntax"
        except ValueError:
            return None, None, False
    if isinstance(v, dict):
        for k, p in schema.get("properties", {}).items():
            keys = [a for a in v if a.lower() == k.lower()]
            if len(keys) == 1 and k not in v:
                v[k] = v.pop(keys[0])
                kind = "case"
            if k not in v and k not in schema.get("required", []) and "default" in p:
                v[k] = p["default"]
                kind = "default"
            if (
                p.get("type") == "integer"
                and isinstance(v.get(k), str)
                and re.fullmatch("-?(?:0|[1-9][0-9]{0,15})", v[k])
                and str(int(v[k])) == v[k]
            ):
                v[k] = int(v[k])
                kind = "integer"
    return v, kind, verify(v, schema, {})
