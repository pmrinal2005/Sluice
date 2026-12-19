from array import array
from math import log1p as log
from typing import Any

from .prompt_ir import parse_segments


def extract(prompt_ir: dict[str, Any]) -> array[float]:
    p = prompt_ir
    segs = parse_segments(p)
    s = " ".join(v for _, v in segs)
    n = max(len(s), 1)
    w = s.lower().split()
    turn = len(p.get("messages", [1]))
    hi = any("\u0900" <= c <= "\u097f" for c in s)
    code = s.split("```")[1::2]
    return array(
        "f",
        [
            log(n / 4),
            log(sum(len(v) for k, v in segs if k != "VARIABLE") / 4),
            len(segs),
            len(p.get("tools", [])),
            int(bool(p.get("schema"))),
            len(p.get("schema", {}).get("properties", {})),
            sum(i in {"must", "only", "never", "exactly", "required"} for i in w)
            / max(1, len(w)),
            sum(i in {"what", "when", "who", "why", "how", "where"} for i in w),
            int(bool(code)),
            log(sum(len(c.splitlines()) for c in code)),
            sum(c.isdigit() for c in s) / n,
            sum(s.count(c) for c in "+-*/"),
            sum(len(v) for k, v in segs if k == "CONTEXT") / n,
            int(hi) + int(hi and any("a" <= c <= "z" for c in s)),
            int(turn > 1),
            log(turn),
            log(len(str(p.get("tool_results", "")).encode())),
            s.count("⟦"),
            1 - len(set(w)) / max(len(w), 1),
            p.get("accept_rate", 0.5),
            log(p.get("bucket_n", 0)),
            p.get("escalation_rate", 0),
            p.get("p95", 950),
            log(p.get("deadline_ms", 12000)),
        ],
    )
