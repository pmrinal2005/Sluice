# Gate log — upstream 7686cb2
P0 approved by owner. Phase 3 not started.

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

This is a single demo-tenant review build. It is not a public multi-tenant service. Pulse demo series are illustrative; Ledger uses PostgreSQL. Replay timing, traffic mix, estimated token lengths and recovery are modeled, not evidence of live service reliability, rupee savings or the headline reduction targets. The 5k timing excludes storage and network I/O. The solver uses the synthetic P0 heads with fixed prior weights; rescue and conformal helpers are not evidence of live calibration. The verifier covers a subset of JSON Schema. Evidence exports are on-demand snapshots of up to 5,000 recent ledger rows; the console checks the recent 500. Recognition tests do not prove absence of PII for arbitrary free text. Leave live inference off until reviewed. No Phase 3 work or deployment signoff.

### Environment-blocked only

- [ ] Docker daemon: 512 MiB / 0.25 vCPU image boot, cgroup RSS, readiness and drain.
- [ ] Live Groq/Gemini/OpenRouter 24-call calibration and Infriqa AI Hub endpoint verification. No external provider calls made.
- [ ] Managed Redis and managed Blob connectivity, durability and fault injection. Local Redis and filesystem equivalents exercised.
