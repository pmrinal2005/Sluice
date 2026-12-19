# Sluice v2 — P0 reference workspace

This repository exposes the design registry, synthetic workload and offline calibration artifacts. The Next.js preview is an artifact explorer, **not** an admission proxy. No user prompts are forwarded or logged, and no live provider claims or headline savings are inferred from synthetic metrics.

## P0 checklist

- [ ] Exact deployment skeleton. Preview uses Next.js and Drizzle with PostgreSQL; Python is for offline calibration and registry generation. The Dockerfile packages the preview only. The Infriqa resource file is a draft, not a verified deployment.
- [x] SQL migrations and demo seed, tested twice in a scratch schema. All 19 enumerated tables are represented. Columns are inferred because no verbatim DDL was supplied. Use the SQL migrations in order, not schema push, to preserve partitions. Rerun the partition migration monthly. Retention comments document intent, not an active archive job.
- [x] Architecture registry and lock generation, 17 nodes and 22 edges. Bindings describe planned routes. The preview serves the snapshot at `/.well-known/architecture.json`.
- [x] Hash-pinned W1 corpus, 80 handwritten pairs, initial rule and DFA evaluation fixtures. The small adversarial fixtures are not statistically meaningful benchmarks.
- [x] Shared seeded synthetic generator, offline training notebook and export routine. Metrics in `models/cascade-v1/card.json` apply only to the synthetic holdout; coverage uses a 512-item split and discrete conformal scores.
- [x] Two 200-tree model heads, LR fallback and 100 raw-score golden vectors; model below 500 KB and JSON parsing below 100 ms locally.
- [ ] Full CI and container verification. Workflows include static checks, core coverage, graph conformance, corpus reproduction, preview Docker smoke, manual live probe and scheduled keepalive. No Docker daemon here. Dataplane OpenAPI and pack golden checks require the later-phase artifacts. Do not enable live probes on the preview.
- [x] Local P0 numerical and static checks: Ruff, strict mypy on core/store, graph snapshot, model load, generator reproducibility, goldens and metrics.
- [ ] Full phase signoff; P1–P3 have not started.

## Run the artifact preview

Set `DATABASE_URL` to a PostgreSQL connection string in `.env`, run `npm ci` and `npm run dev`. The database indicator reflects a server-side connectivity check on page load. `/api/health` tests connectivity. Browse Architecture, Corpus, Models and Providers. The graph is a design view; moving dots indicate direction, not measured traffic. The hash badge validates internal consistency of the snapshot, not authenticity. CI compares the live response to the Python registry.

## Offline reproduction

From the repository root, in an isolated Python environment install `ruff mypy pytest pytest-cov zstandard==0.26.0`. Run `python -m scripts.gen_corpus`, `python -m pytest --cov=api.core --cov-fail-under=85`, `ruff check api scripts tests`, `mypy --strict api/core api/store` and `python -m scripts.arch_snapshot`. Run `python -m scripts.arch_snapshot --live http://localhost:3000` against a running preview. Regenerate the lock only for intentional design changes with `python -m scripts.arch_snapshot --write`.

For offline training only, use the root as notebook working directory, with LightGBM 4.7.0, scikit-learn 1.9.1 and NumPy 2.4.6. Run `scripts/train_colab.ipynb`. Local validation used Python 3.11; CI targets 3.12. No ML training dependencies are installed in the preview image. The two heads train on 50,000 rows with five-fold out-of-fold isotonic fitting. The last 10,000 rows are held out. Harm labels are generated but not yet used for runtime routing.
