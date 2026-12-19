# Sluice v2 — P2 review workspace

This checkout continues upstream `7686cb2`. See [PHASES.md](PHASES.md) for results and verification scope. No external provider results or production savings are claimed.

## Run locally

Use a private PostgreSQL database and export `DATABASE_URL`. Startup applies the checksummed SQL migrations. The service currently uses the **demo** tenant. Use a trusted network only: operator endpoints and dry-run controls are not an authenticated tenant boundary.

- Production stack: Python 3.12, `uv sync --frozen`, `npm ci`, `npx vite build web`, then `uv run uvicorn api.main:app --loop asyncio --http h11 --workers 1 --no-access-log --port 3000`. The multi-stage Dockerfile builds Vite and serves it with the same FastAPI application. No Next server runs in that image.
- Arena: `npm ci` then `npm run dev`. Next renders the shared console and checks PostgreSQL via Drizzle. Registered data routes launch a single loopback Python process on port 18674 via `scripts/preview.py` and forward streams. Python 3 and a prepared `.venv`, `SLUICE_PYTHON` or `uv` are needed. A clean sandbox can provision uv with pip and install the locked environment on first API access. The preview is not a second implementation of the policy engine.
- With no external credentials the service uses bounded process-local cache, local files under `BLOB_DIR` (default `/tmp/sluice-objects`) and deterministic fake inference. Pulse **Demo** shows illustrative metrics; **Ledger** queries persisted requests. Replay uses modeled timing and token assumptions, not billed provider usage. Changes to policy mode affect the demo tenant in both views.
- Optional integrations: `REDIS_URL`, `BLOB_URL` (HTTP GET/PUT base), `BLOB_TOKEN`, stable `SLUICE_SECRET` (required for remote storage), `AIHUB_AUTOROUTE_URL` (full OpenAI-compatible chat endpoint), `AIHUB_API_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`. Triage requires `ENABLE_TRIAGE=1`, `AIHUB_TRIAGE_URL`, and optionally `TRIAGE_MODEL`. Keep keys server-side. Use synthetic data until deployment-specific privacy review.
- Validation: install `ruff mypy pytest pytest-cov` alongside project dependencies, then `ruff check api scripts tests`, `mypy --strict api/core api/store`, `python -m scripts.arch_snapshot`, `pytest --cov=api.core --cov-fail-under=85`, `python tests/boot.py`. Tests isolate database objects in a temporary schema; only set `TEST_REDIS_URL` for a disposable local instance. `node tests/layout.mjs http://127.0.0.1:3000` and `node tests/console-flow.mjs http://127.0.0.1:3000` need Chromium system libraries. Use `python -m scripts.verify_evidence UUID` with the same storage and secret as the service.

## Offline reproduction

From the repository root, in an isolated Python environment install `ruff mypy pytest pytest-cov zstandard==0.26.0`. Run `python -m scripts.gen_corpus`, `python -m pytest --cov=api.core --cov-fail-under=85`, `ruff check api scripts tests`, `mypy --strict api/core api/store` and `python -m scripts.arch_snapshot`. Run `python -m scripts.arch_snapshot --live http://localhost:3000` against a running preview. Regenerate the lock only for intentional design changes with `python -m scripts.arch_snapshot --write`.

For offline training only, use the root as notebook working directory, with LightGBM 4.7.0, scikit-learn 1.9.1 and NumPy 2.4.6. Run `scripts/train_colab.ipynb`. Local validation used Python 3.11; CI targets 3.12. No ML training dependencies are installed in the preview image. The two heads train on 50,000 rows with five-fold out-of-fold isotonic fitting. The last 10,000 rows are held out. Harm labels are generated but not yet used for runtime routing.
