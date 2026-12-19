# Sluice v2

## 1. Decide before spending, prove after execution

Sluice sits between an AI application and its model providers. It decides whether to spend tokens, evaluates forbidden tool calls before dispatch, and records the decision in a tamper-evident ledger. The host must honor the guard verdict before running a tool.

**3-Vector GIF slot** — `docs/chaos3.gif` (capture pending): inject SQL writes, rate limits and duplicates → inspect five denials → verify the exported bundle.

## 2. Problem and solution

Repeated prompts waste budget, but approximate answer reuse can return the wrong user's result. Tool calls can change real state, and a provider log cannot explain which policy fired. Sluice restricts answer reuse to deterministic requests with an exact key, binds tool availability to contract state, and links verdicts to rule IDs, sequence numbers and trace IDs. Use synthetic data and a trusted ingress for this single-tenant review build.

## 3. Architecture and Canvas

`Pulse | Prove | Guard | Canvas` share one React console. **Pulse** separates illustrative Demo values from Ledger data. **Prove** streams simulated comparisons. **Guard** shows state transitions, decisions and evidence. **Canvas** renders the locked topology: **17 nodes, 22 edges**. [Registry](api/store/registry.py) declares route bindings, graph and canonical SHA-256. CI `arch:conformance` compares `GET /.well-known/architecture.json` with [the lock](architecture.lock.json).

Ingress → SluiceCore → Prompt IR (S0) → Router (S1) → Policy engine (S2) → Executor (S3) → Verifier (S4) → Ledger (S5). Managed PostgreSQL stores decisions; Redis holds ephemeral state; Blob holds evidence. Studio reads the graph; AI Hub handles inference; Cloud AI Operations can consume `/metrics` and structured service logs. A binding is not proof that an external integration is provisioned.

```sh
python -m scripts.arch_snapshot --live http://127.0.0.1:3000
```

Regenerate the lock with `--write` only after reviewing an intentional topology change. The production image uses Python 3.12, one asyncio/h11 worker and FastAPI StaticFiles over `web/dist`. Next.js is a preview bridge only: Drizzle checks PostgreSQL and registered requests stream through to a private Python worker on loopback port 18674. There is no duplicate policy engine in Next.

## 4. Research basis and boundaries

* Exact memoization combines typed segments, Merkle fingerprints, parameters, tenant context and a keyed digest of private slots. Only the current request vault can restore placeholders. MinHash can nominate routes, not answer hits.
* With positive denominator the two-tier test is `q̂₁ > c₁ / (c₂ − μ·ΔQ)`; otherwise skip the cheap tier. Multi-tier pruning is greedy. The synthetic heads, isotonic calibration and split-conformal helpers do not establish live quality. See [model card](models/cascade-v1/card.json), [offline notebook](scripts/train_colab.ipynb) and [synthetic generator](api/core/synth.py).
* RPNI-style merging compresses observed event prefixes into a bounded automaton. AgentSpec-style triggers, predicates and enforcement use a fixed registry. BLAKE2b links ledger rows; Merkle roots commit a snapshot; a separate HMAC key authenticates the manifest.
* Four deliberate exclusions: no runtime LLMLingua-2 encoder (memory/CPU); no semantic answer cache (false hits); no LLM causal attribution (use trace/sequence/rule and trajectory digests); no live natural-language policy compiler (use parameterized JSON, never arbitrary code).

## 5. Working app and curl walkthrough

Use Node 22, `uv`, Python 3.12 and a **private test PostgreSQL database**. Export `DATABASE_URL` with permission to create schemas. Keep provider keys unset. The application applies checksummed migrations at startup. The test scripts also require `redis-server` on PATH, not a managed instance.

```sh
uv sync --python 3.12 --frozen --no-install-project
. .venv/bin/activate
uv pip install pytest pytest-cov mypy ruff
npm ci
python -m scripts.gen_corpus
npx vite build web && python -m scripts.web_size
MALLOC_ARENA_MAX=2 python -m uvicorn api.main:app --loop asyncio --http h11 --workers 1 --no-access-log --timeout-graceful-shutdown 4 --port "${PORT:-3000}"
```

For the alternate preview, stop the above server and use `npm run dev` with the same environment. The bridge prefers `SLUICE_PYTHON`, then `.venv/bin/python`, then a locked uv environment. Without `REDIS_URL` or `BLOB_URL` the app uses a process-local cache and `BLOB_DIR` (default `/tmp/sluice-objects`).

```sh
base=http://127.0.0.1:3000
curl -fsS "$base/readyz"
curl -fsS "$base/v1/complete" -H 'Content-Type: application/json' -d '{"prompt":"Echo this ticket","schema":{"type":"string"},"temperature":0,"model_snapshot_id":"fake-v1"}'
curl -fsS "$base/v1/guard/check" -H 'Content-Type: application/json' -d '{"tool":"sql","sql":"DELETE FROM users WHERE id=1"}'
run=$(curl -fsS -X POST "$base/simulate/chaos3" | python -c 'import json,sys;print(json.load(sys.stdin)["id"])')
curl -fsSN "$base/simulate/runs/$run/stream"
bundle=$(curl -fsS "$base/api/ops/evidence" -H 'Content-Type: application/json' -d "{\"id\":\"$run\"}" | python -c 'import json,sys;print(json.load(sys.stdin)["id"])')
curl -fsS "$base/api/ops/evidence/$bundle/verify"
python -m scripts.verify_evidence "$bundle"
```

The verifier CLI needs the same database, object store and signing secret as the service. A shadow `stop` is a proposed verdict, not an enforced block. The SQL string is evaluated, never executed. `X-Sluice-Bypass-Cache: true` does not disable policy checks. Restrict `X-Sluice-Dry-Run` and administrative endpoints at ingress.

## 6. Deployment and local measurements

| Check | Result / deployment field |
|---|---|
| Native Python 3.12.16, isolated local PostgreSQL + Redis, one W1 run | `/healthz` 0.473 s; `/readyz` 0.719 s; SIGTERM drain 0.215 s |
| 5,000 short vectors with coverage enabled | decision p99 0.90 ms; peak test-process RSS 97.38 MiB, not steady-state server RSS |
| Vite files, gzip individually | 86,761 bytes, system fonts and SVG charts |
| Infriqa live HTTPS URL | **Pending:** `https://<service>.infriqa.ai` |
| Docker 512 MiB / 0.25 CPU | **Pending:** cgroup usage, RSS, cold-start distribution, drain |
| AI Hub / providers | **Pending:** 24-attempt live calibration, tier medians and ±15% test |
| Managed Redis / Blob | **Pending:** connectivity, retention, fault injection and spool replay |

The native timings include process launch and polling; they are not a cold-start p95. [Dockerfile](Dockerfile) and [Infriqa configuration](infriqa.yaml) target one scale-to-zero instance. Configure `DATABASE_URL`, `REDIS_URL`, `BLOB_URL` (HTTP GET/PUT base), `BLOB_TOKEN`, stable `SLUICE_SECRET` and `$PORT` at runtime. Use a protected ingress. For opt-in inference set `AIHUB_AUTOROUTE_URL` and `AIHUB_API_KEY` or provider-specific `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`. Leave triage off during calibration. Never embed secrets in client code or the image.

## 7. Experiments, evidence and falsifiers

```sh
python -m scripts.run_experiments --n 100000
python -m scripts.test_tamper
python -m scripts.audit_no_pii
```

Run from repository root. Each script creates a fresh `p3_*` schema, private Redis Unix socket, loopback h11 service and temporary object directory. Provider credentials are not passed to the server. The SQL runner defaults to 1,000 items for CI. `--n 100000` uses all W1 rows at ≤800 events/s. The runner supplies session-local holdout predictions and BLAKE2b digests for E3. Do not run E3 standalone without these inputs.

**E1 — [paired replay](scripts/sql/e1.sql).** W1, seed 42, 100,000 requests, [price deck E1](prices.json). Model uses 800 + 30 × skeleton ID input tokens, 90 output tokens, task-based tier selection and exact prompt repeats. These are modeled values, not a test of provider billing or learned routing quality.

| Metric | All T3 | Routed | Reduction |
|---|---:|---:|---:|
| Estimated tokens | 147,500,000 | 115,050,000 | 22.00% |
| LPE USD | 87.25 | 25.89405 | 70.32% |
| p50 ms | 1,594 | 508 | 68.13% |
| p95 ms | 4,184 | 2,514 | 39.91% |

T1 31,200 · T2 27,300 · T3 19,500 · memo 22,000. The independently priced all-frontier control differed by $0.00. Reject the savings claim if routed cost is not lower or the control diverges. This run **does not reproduce** the proposed $139 → $22.30, 84% cost or 42.5% token targets.

**E2 — [chaos](scripts/sql/e2.sql).** In the 25-event fault burst, five forbidden writes were blocked, ten modeled failovers and eleven coalesced events recorded. L1 → L2 → L0, zero simulator errors, 100/100 subsequent benign checks accepted. Fail on any missed injection, incomplete run or recovery under 99/100. This is not a live outage test.

**E3 — [policy and proof](scripts/sql/e3.sql).** Four true positives among six SQL fixtures; precision and recall 1.00. DFA false positives 0/2 benign traces. Five denials joined on tenant, trace, sequence, rule and verdict. Ten PII classes counted and 141 ledger rows checked. A missing link, nonmatching digest, precision below .95, recall below .90 or FPR ≥.02 fails this check. Fixtures are regression examples, not confidence bounds.

**E4 — integrity and privacy.** Changing row 1's verdict returned `row_hash_mismatch` at zero-based index 1; restoring it reproduced the original root. The HTTP audit exercised all ten classes and found zero raw canaries in application logs, metrics, local Redis keys/values, scratch PostgreSQL fields and six bundle files including decompressed Zstandard payloads. Both HTTP and CLI verified file digests, HMAC, row chain and Merkle root. A hit or missing audit surface fails the run. Successful canary checks are not a general proof of privacy.

## 8. Code and CI

[![CI](https://github.com/pmrinal2005/Sluice/actions/workflows/ci.yml/badge.svg)](https://github.com/pmrinal2005/Sluice/actions/workflows/ci.yml) [![Manual live](https://github.com/pmrinal2005/Sluice/actions/workflows/e2e_live.yml/badge.svg)](https://github.com/pmrinal2005/Sluice/actions/workflows/e2e_live.yml)

Based on upstream `0ed203a`. Badges refer to hosted branches, not this workspace. See [phase log](PHASES.md) for local results. [CI](.github/workflows/ci.yml) checks model and pack goldens, [OpenAPI snapshot](tests/golden/openapi.json), integrity scripts, preview, Vite and Docker. Review schema diffs rather than automatically refreshing snapshots.

```sh
ruff check api scripts tests
mypy --strict api/core api/store
python -m pytest -s --cov=api.core --cov-fail-under=85
python -m scripts.arch_snapshot
npx next typegen && npx tsc --noEmit && npm run build
```

Use `TEST_REDIS_URL` only for a disposable instance. With the Next production preview running, run `node tests/smoke.mjs http://127.0.0.1:3000`, `node tests/layout.mjs http://127.0.0.1:3000` and `node tests/console-flow.mjs http://127.0.0.1:3000` against a fresh demo tenant. Browser checks need Chromium system libraries. The scheduled HTTPS probe reads `SLUICE_URL`. Manual calibration also requires `SLUICE_TOKEN` at the protected ingress and submits one capped replay, not 24 retriable completions.

## 9. Demo video timestamp index

Recording slot: **pending**. Planned cuts: 00:00 Pulse demo vs ledger · 00:20 Prove replay · 00:45 chaos burst · 01:05 Guard denial and PII counts · 01:25 export and verify · 01:45 Canvas bindings · 02:05 scratch tamper test and limits.

## 10. Six policy packs

All [packs](policies/) ship in shadow mode. The console can switch them to enforce; changes are audited. Test first on disposable data.

| Pack | Example decision |
|---|---|
| `dpdp-pii-shield` | Redact recognized personal data; current-request rehydration only |
| `readonly-sql` | Stop forbidden verbs and dangerous SQL patterns |
| `loop-breaker` | Stop excessive repeated or unchanged steps |
| `strict-json` | Flag invalid structured output for verification |
| `tool-scope` | Restrict tools, amounts, hosts and payloads |
| `spend-cap` | Stop requests over configured token or LPE limits |

## 11. Cost model and India ladder

LPE USD = `(input × input_rate + output × output_rate) / 1,000,000`. [Pinned tiers](providers.json): T1 Llama 3.1 8B ($0.02/$0.05, cap 90), T2 Llama 3.3 70B ($0.08/$0.20, cap 160), T3 Gemini 2.5 Flash ($0.50/$2.00, cap 220) with OpenRouter fallback. Free quota could mean ₹0 billed; LPE is not a rupee invoice. The local run used no paid calls. For India-first handling, redact email, Indian phone, PAN, Aadhaar, IFSC, UPI, card, IPv4, DOB and API keys before inference. Review unsupported identifiers and ambiguous high-entropy values before enabling live traffic.

## 12. Limitations and honesty

One demo tenant; no built-in operator authentication. The verifier implements a JSON Schema subset. The routing prior is fixed; synthetic calibration is not provider validation. Logs and canary scans cover specific samples only. Evidence snapshots include at most 5,000 recent ledger rows; the console checks 500. A signed snapshot is not external notarization, proof against key compromise or proof that an entire history was retained. Local disk is not durable managed Blob. Hosted deployment, external credentials, managed failure behavior and production-grade privacy compliance have not been established here.

## 13. Production roadmap

Validate the constrained container, managed stores and provider slice before publishing a live URL or tagging a release. Then introduce authenticated tenant isolation, privileged-control authorization, independent anchor retention and key rotation. Expand multilingual adversarial and holdout sets, compare routing quality against measured provider outcomes, and publish reproducible deployment reports alongside the capture.
