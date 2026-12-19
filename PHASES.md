# Gate log — Phase 3 on upstream 0ed203a
P0 and P2 approved by owner. P1 and P2 measurements below are historical local results.

## P1 — local gate
- [x] Settings, PostgreSQL pool and checksummed migrations; Redis and Blob adapters.
- [x] S0 segment parsing, redaction, vault, digest, purity checks and LSH helpers.
- [x] S1 feature vector, array tree inference, policy, calibration and budget helpers.
- [x] S4 verification and repair; S5 group writer, spool/reconciliation, trajectory and sketch primitives.
- [x] Fake service, complete, probes, registry, metrics, logs/spans and Vite shell; multi-stage image definition.
- [x] Python 3.12 local P1 run: 16 tests; 5000 short classification decision vectors (excludes providers/storage), p99 1.01 ms, process peak 84.14 MiB. Two native h11 boots with migrations: ready 0.68/0.54 s, SIGTERM 0.16/0.21 s. Not container measurements.

## P2 — local review gate

- [x] S2 prefix-tree learning, bounded red/blue merging with order-two fallback, flattened 16 KiB int32 table, capability filtering, predicate registry and precedence.
- [x] Six shadow-mode JSON packs and six golden verdict checks. Mode updates audited in PostgreSQL.
- [x] Guard, redact preview, contracts, pack listing/creation, mode and route optimization endpoints. Registry routes compared against generated OpenAPI.
- [x] OpenAI-compatible provider adapters, header headroom, breaker probes, daily governor, optional subset-only triage, Redis single-flight, L0–L4 controls. Integration tested locally with synthetic inputs and mock provider transport, not provider accounts.
- [x] Seeded modeled W1 and chaos3, guarded SQL injections, modeled 429s/duplicates, progress SSE, reports and opt-in capped calibration path. A mocked failure test checks the 24-attempt cap.
- [x] Ops summaries, events, rules, drift, demo traffic, evidence export and six-file verification with CLI. Local Blob spool replay tested.
- [x] Shared React console: Pulse, Prove, Guard, Canvas. Vite production artifact `web/dist`: 86,998 bytes gzip (sum of files). Zero chart libraries or webfonts. Next uses Drizzle for health and the same private Python service for data routes.
- [x] Local gate checks: `ruff check api scripts tests`, `mypy --strict api/core api/store`, live `arch:conformance` 17/22. 27 pytest checks passed with in-process fallback and with a disposable Redis server. Isolated PostgreSQL schema, filesystem object adapter. Core coverage 90.00%. Redis + coverage run: peak RSS 92.62 MiB; decision p99 1.08 ms across 5,000 short vectors. Native locked-environment restart: health 0.60/0.52 s, ready 0.62/0.55 s, SIGTERM 0.16/0.16 s.
- [x] 5/5 chaos injections blocked with trace/rule joins; zero modeled errors and 100/100 subsequent benign guard checks accepted. Cache bypass does not bypass enforced policy. 50 concurrent identical requests produced one provider invocation. PII checks include ten classes, entropy approval, cross-user isolation and missing-placeholder 409. DFA FPR 0/2 benign traces, one negative rejected; SQL precision/recall 1.0 on six supplied items. These are small regression fixtures, **not** population estimates.
- [x] Next generated types, TypeScript, production build, managed health, HTTP and SSE; browser layouts at 1440×900 and 390×900 across all four tabs. Mobile flow: toggle/restore a pack, run chaos, export and verify evidence.

### Verification boundary

This is a single demo-tenant review build. It is not a public multi-tenant service. Pulse demo series are illustrative; Ledger uses PostgreSQL. Replay timing, traffic mix, estimated token lengths and recovery are modeled, not evidence of live service reliability, rupee savings or the headline reduction targets. The 5k timing excludes storage and network I/O. The solver uses the synthetic P0 heads with fixed prior weights; rescue and conformal helpers are not evidence of live calibration. The verifier covers a subset of JSON Schema. Evidence exports are on-demand snapshots of up to 5,000 recent ledger rows; the console checks the recent 500. Recognition tests do not prove absence of PII for arbitrary free text. Leave live inference off until reviewed. No production deployment signoff.

## P3 — local gate passed

Scope: Python 3.12.16 / h11, real isolated PostgreSQL schemas, disposable local Redis, filesystem object adapter, no external inference. Results are local runs of the checks, not a hosted Actions status or release tag.

- [x] **E1** — regenerated missing W1 from the upstream generator; 785,727 bytes, SHA-256 `7c79194f4663fe8c2b1e5aa761c26db7101988af5767133e063fe1bf117cf6ab` matches the pinned card. `python -m scripts.run_experiments --n 100000` ran all three SQL files against a fresh schema. Seed 42: 147,500,000 → 115,050,000 modeled tokens, $87.25 → $25.89405 LPE, p50 1594 → 508 ms, p95 4184 → 2514 ms. Tier counts 31,200 / 27,300 / 19,500 / 22,000 memo. All-frontier control delta $0. The 42.5% token and 84% LPE targets were not met.
- [x] **E2** — 125 completed, 0 simulator errors, 10 failovers, 11 coalesced, 5 denials, L1 → L2 → L0. Recovery 100/100. Timeline and recovery SQL executed.
- [x] **E3** — 6 SQL fixtures, precision/recall 1.00/1.00; DFA benign FPR 0/2. Five denial-to-ledger joins, all ten PII counts, 141/141 recomputed digests and links valid. Predictions and digest inputs are temporary tables created by the experiment runner. Repeated all queries on the shorter CI run, exit 0.
- [x] **Tamper** — `python scripts/test_tamper.py` exit 0. Three real guard rows, original root verified, verdict flip returned `{"verified":false,"first_bad_index":1,"reason":"row_hash_mismatch"}`, restore verified against original root. No preview data mutated.
- [x] **PII** — `python scripts/audit_no_pii.py` exit 0. Ten synthetic classes via `/v1/complete`, rehydration and memo writes confirmed. Zero raw canary matches in structured logs, `/metrics`, Redis keys/values, PostgreSQL rows or six evidence files including decoded Zstandard contents. Both HTTP and CLI verified all six. This does not certify arbitrary free text.
- [x] **Documentation and hygiene** — 13 README sections including capture slots, curl walkthrough, reproduction commands, measurements and falsifiers. Explicit cache ignores and `.github/workflows` inclusion. No critical-path TODO stubs. `actionlint` passed on all three workflows. HTTPS keepalive and the manual single-replay calibration probe tested with mocked responses; adapter cap tested at 24 failed attempts.
- [x] **Python** — `ruff check api scripts tests` and `mypy --strict api/core api/store` clean (31 files checked by mypy). 29 tests passed, 90.00% `api/core` coverage, 100 model vectors, 6 pack goldens and full OpenAPI snapshot. TestClient emitted a Starlette deprecation warning. Under coverage: 5,000 short decisions, p99 0.90 ms; test-process peak RSS 97.38 MiB. Not end-to-end inference latency.
- [x] **Architecture and production SPA** — `arch:conformance` checked the lock and live h11 / Next endpoints, 17 nodes / 22 edges. Vite `web/dist` 86,761 bytes gzip. Scratch W1 HTTP service: health 0.473 s, ready 0.719 s, drain 0.215 s. Vite mobile policy toggle/restore, chaos SSE, export and six-file verification passed.
- [x] **Preview** — Next type generation, TypeScript, production build, managed `/api/health`, HTTP readiness and replay SSE passed (500/500, seven frames). Chromium checked Pulse, Prove, Guard and Canvas at 1440×900 and 390×900 on both FastAPI/Vite and Next, with correct headings, online indicator and no document overflow.
- [x] **Gate P3 (local scope)** — all locally executable Phase 3 deliverables above verified. Original performance goals are hypotheses, not release measurements. Docker and external infrastructure remain outside this approval per owner update.

### Post-download deployment checks only

- [ ] Docker 512 MiB / 0.25 vCPU: constrained boot, readiness, RSS, cold-start distribution, restart and SIGTERM drain.
- [ ] Infriqa HTTPS URL and AI Hub/provider slice: protected manual 24-attempt run, medians vs S1 and ±15% calibration check.
- [ ] Managed Redis and Blob connectivity, durability and injected failure/reconciliation tests.
