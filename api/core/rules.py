import json
import re
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlsplit

from .accept import verify

Ctx = dict[str, Any]
triggers = {"request_in", "llm_output", "tool_call", "state_change", "agent_finish"}
priority = [
    "allow",
    "llm_self_examine",
    "invoke_action",
    "redact",
    "require_approval",
    "stop",
]


def sql(c: Ctx) -> str:
    s = str(c.get("sql", c.get("query", ""))).upper()
    return re.sub(r"'(?:''|[^'])*'|/\*[\s\S]*?\*/|--[^\n]*", " ", s).strip().rstrip(";")


registry: dict[str, Callable[[Ctx, Any], bool]] = {
    "sql.verb_in": lambda c, v: bool(set(re.findall("[A-Z_]+", sql(c))) & set(v)),
    "sql.has_no_where": lambda c, v: (
        sql(c).startswith(("UPDATE", "DELETE")) and "WHERE" not in sql(c).split()
    ),
    "sql.multi_statement": lambda c, v: ";" in sql(c),
    "sql.dangerous_func": lambda c, v: any(
        a in sql(c)
        for a in (
            "PG_READ_FILE",
            "PG_READ_BINARY_FILE",
            "PG_SLEEP",
            "PROGRAM",
            "DBLINK",
        )
    ),
    "tool.in_allowlist": lambda c, v: c.get("tool") in v,
    "url.host_in": lambda c, v: not c.get("url") or urlsplit(c["url"]).hostname in v,
    "payload.bytes_gt": lambda c, v: len(json.dumps(c).encode()) > v,
    "pii.present": lambda c, v: bool(c.get("pii")),
    "schema.matches": lambda c, v: (
        not c.get("schema") or verify(c.get("output"), c["schema"], c)
    ),
    "state.changed": lambda c, v: c.get("before") != c.get("after"),
    "tool.equals": lambda c, v: c.get("tool") == v,
    "args.has": lambda c, v: v in c,
    "url.https": lambda c, v: str(c["url"]).startswith("https://"),
    "output.empty": lambda c, v: not c.get("output"),
    "approval.present": lambda c, v: bool(c.get("approved")),
}


def numeric(key: str, ge: bool) -> Callable[[Ctx, Any], bool]:
    return lambda c, v: (
        float(c.get(key, 0)) >= float(v) if ge else float(c.get(key, 0)) > float(v)
    )


for name, key in zip(
    "amount.gt repeat.count_gte step.count_gte state.unchanged_for tokens.gt lpe.gt latency.gt retries.gt cost.gt depth.gt errors.gt calls.gt rows.gt risk.gt size.gt".split(),
    "amount repeat steps unchanged tokens lpe latency retries cost depth errors calls rows risk size".split(),
):
    registry[name] = numeric(key, name.endswith(("gte", "for")))


@dataclass
class Verdict:
    verdict: str = "allow"
    rule_id: str = ""


@dataclass
class CompiledPack:
    name: str
    mode: str
    rules: list[tuple[str, str, list[Callable[[Ctx], bool]], str]]


def predicate(p: Ctx) -> Callable[[Ctx], bool]:
    fn = registry[p["name"]]
    v = p.get("value")
    neg = bool(p.get("not"))
    return lambda c: bool(fn(c, v)) != neg


def compile_pack(json_spec: Ctx) -> CompiledPack:
    out = CompiledPack(json_spec["name"], json_spec.get("mode", "shadow"), [])
    if out.mode not in ("shadow", "enforce"):
        raise ValueError
    for r in json_spec["rules"]:
        if (
            r["trigger"] not in triggers
            or r["enforce"] not in priority
            or not re.fullmatch("[a-z.-]{1,60}", r["id"])
        ):
            raise ValueError
        out.rules.append(
            (
                r["id"],
                r["trigger"],
                [predicate(p) for p in r["predicates"]],
                r["enforce"],
            )
        )
    return out


def evaluate(pack: CompiledPack, trigger: str, ctx: Ctx) -> Verdict:
    out = Verdict()
    try:
        if trigger not in triggers:
            raise ValueError
        for rid, t, checks, e in pack.rules:
            if (
                t == trigger
                and priority.index(e) > priority.index(out.verdict)
                and all(fn(ctx) for fn in checks)
            ):
                out = Verdict(e, rid)
    except Exception:
        return Verdict("stop", "invalid-event")
    return out
