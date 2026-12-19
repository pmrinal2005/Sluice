import hashlib
import json
from typing import Any

NODES = [
    "Ingress(HTTPS)",
    "SluiceCore",
    "PromptIR(S0)",
    "Router(S1)",
    "PolicyEngine(S2)",
    "Executor(S3)",
    "Verifier(S4)",
    "Ledger(S5)",
    "ReplaySimulator",
    "ManagedPostgres",
    "ManagedRedis",
    "ManagedBlob",
    "AIHub_AutoRoute",
    "AIHub_Models",
    "AIHub_TriageAgent",
    "CloudAIOperations",
    "StudioCanvas",
]
EDGES = [
    (1, 2),
    (2, 3),
    (3, 4),
    (4, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (3, 11),
    (4, 11),
    (5, 11),
    (8, 11),
    (4, 10),
    (5, 10),
    (8, 10),
    (8, 12),
    (6, 13),
    (13, 14),
    (5, 15),
    (9, 2),
    (9, 8),
    (8, 16),
    (17, 1),
]
LABELS = {
    (5, 15): "hard cases only, capped 0.1 percent",
    (17, 1): "reads architecture.json",
}
BINDINGS = {
    "GET /healthz": [],
    "GET /readyz": [10, 11],
    "GET /metrics": [],
    "GET /.well-known/architecture.json": [],
    "POST /v1/complete": [10, 11, 12, 13, 15],
    "POST /v1/guard/check": [10, 11, 12, 15],
    "POST /v1/redact/preview": [],
    **{
        r: [10, 11]
        for r in [
            "POST /v1/policies/packs",
            "GET /v1/policies/packs",
            "POST /v1/policies/{pack}/mode",
            "POST /v1/contracts",
            "GET /v1/contracts/{id}",
            "POST /v1/routes/optimize",
            "GET /api/demo/traffic",
        ]
    },
    **{"POST /simulate/" + r: [10, 11, 12, 13] for r in ["replay", "chaos3"]},
    **{"GET /simulate/runs/{id}" + r: [10, 11] for r in ["", "/stream", "/report"]},
    **{"GET /api/ops/" + r: [10, 11] for r in ["summary", "events", "drift", "rules"]},
    "POST /api/ops/evidence": [10, 12],
    "GET /api/ops/evidence/{id}/verify": [10, 12],
}


def graph() -> dict[str, Any]:
    data: dict[str, Any] = {
        "nodes": NODES,
        "edges": [
            {
                "source": NODES[a - 1],
                "target": NODES[b - 1],
                "label": LABELS.get((a, b), ""),
            }
            for a, b in EDGES
        ],
        "bindings": {r: [NODES[i - 1] for i in ids] for r, ids in BINDINGS.items()},
    }
    data["arch_hash"] = hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return data
