import hashlib
import json
import re
import unicodedata
from typing import Any

Segment = tuple[str, str]


def parse_segments(payload: dict[str, Any]) -> list[Segment]:
    out = []
    for m in payload.get("messages", [{"content": payload.get("prompt", "")}]):
        kind = {"system": "SYSTEM", "tool": "CONTEXT", "assistant": "CONTEXT"}.get(
            m.get("role"), "INSTRUCTION"
        )
        for block in re.split(
            r"(```[\s\S]{0,65536}?```|\{\{[^}]{1,64}\}\})", m["content"]
        ):
            if block:
                out.append(
                    (
                        "CONTEXT"
                        if block.startswith("```")
                        else "VARIABLE"
                        if block.startswith("{{")
                        else kind,
                        block,
                    )
                )
    for key, kind in [("tools", "TOOL_SCHEMA"), ("schema", "OUTPUT_SCHEMA")]:
        if key in payload:
            out.append((kind, json.dumps(payload[key], sort_keys=True)))
    return out


def canonicalize(seg: Segment) -> str:
    s = (
        unicodedata.normalize("NFKC", seg[1])
        .replace("\r\n", "\n")
        .translate(str.maketrans("“”‘’—–", "\"\"''--"))
    )
    if s.lstrip().startswith(("{", "[")):
        try:
            return json.dumps(json.loads(s), sort_keys=True, separators=(",", ":"))
        except ValueError:
            pass
    return slots(" ".join(s.split()))[0]


def slots_hash(segs: list[Segment]) -> bytes:
    return hashlib.blake2b(
        b"\x03"
        + json.dumps([item for _, text in segs for item in slots(text)[1]]).encode(),
        digest_size=16,
    ).digest()


def memo_safe(p: dict[str, Any]) -> bool:
    return bool(
        p.get("temperature") == 0
        and p.get("schema")
        and p.get("model_snapshot_id")
        in (
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
            "gemini-2.5-flash",
            "fake-v1",
        )
        and not any(
            p.get(k)
            for k in (
                "tools",
                "tool",
                "tenant_state",
                "volatile",
                "tool_results",
                "args",
            )
        )
        and not re.search(
            r"\{\{(?:now|random|today|timestamp)\}\}", json.dumps(p), re.I
        )
        and not any(m.get("role") == "tool" for m in p.get("messages", []))
    )


LEXICON = tuple(
    "email phone pan aadhaar ifsc upi card ip dob api_key date time timestamp uuid request_id trace_id session_id order_id account_id invoice_id user_id ticket_id transaction_id customer_id merchant_id product_id batch_id amount price balance currency url host address city postcode quantity deadline location reference".split()
)
slot_rx = re.compile(
    r"\b("
    + "|".join(LEXICON)
    + r")\s{0,8}[:=]\s{0,8}([^\s,;]{1,256})|\b([0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})\b|\b(\d{4}-\d{2}-\d{2}T[\d:.+-]{5,24}Z?)",
    re.I,
)


def slots(value: str) -> tuple[str, list[tuple[str, str, str]]]:
    found = []

    def replace(m: re.Match[str]) -> str:
        name = (m[1] or ("uuid" if m[3] else "timestamp")).lower()
        tag = "inert" if name in ("request_id", "trace_id") else "semantic"
        found.append((name, tag, m[2] or m[0]))
        return "{{" + name + ":" + tag + "}}"

    return slot_rx.sub(replace, value), found
