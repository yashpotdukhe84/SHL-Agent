# Assessment Advisor — SHL Agent

An independent, conversational assessment-catalog recommendation project. Describe a job role and the skills you want to assess, and the agent suggests relevant entries from the project's saved SHL catalog. It helps explore assessments, not evaluate or rank applicants.

## Live demo

**[Open Assessment Advisor](https://shl-assessment-agent-3wbn.onrender.com/)** · [API docs](https://shl-assessment-agent-3wbn.onrender.com/docs) · [Health check](https://shl-assessment-agent-3wbn.onrender.com/health)

Hosted on Render's Free web service plan. The first request after idle periods may take longer to load. The recommended default catalog mode is enabled and no Claude credentials are required.

## What works

- Browser chat with clarification, recommendations, follow-up constraints, comparison, and reset.
- **101 saved catalog entries** available by default, with official product-page URLs, descriptions and type codes.
- Deterministic, offline role/skill matching, shortlist ranking and filtering. No API key or database is needed in default mode.
- Optional Claude-assisted ordering of the locally selected catalog options, with strict validation and local fallback on provider failure.
- Searchable catalog with type and remote-testing filters, pagination and links.
- REST API, OpenAPI documentation, responsive interface, Dockerfile, Render configuration and automated local tests.

This is an independent portfolio project, not an official SHL tool. The bundled catalog is a historical snapshot: availability, descriptions, durations and suitability have **not** been independently verified against the current SHL website. Review current official product information and applicable assessment requirements before using any suggestion. Do not enter applicant information, protected characteristics, or confidential data.

## Run locally (Python 3.12 recommended)

```bash
git clone https://github.com/yashpotdukhe84/SHL-Agent.git
cd SHL-Agent
python -m venv .venv
```

Activate the virtual environment:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000** for the application or **http://localhost:8000/docs** for the interactive API docs. The app starts without making external network requests.

### Example conversation

1. `I need an assessment` → asks for role or skills.
2. `Hiring a mid-level Java developer with SQL and Spring Boot` → relevant catalog shortlist.
3. `Add personality tests and remove simulations` → refined shortlist.
4. `Only remote assessments, top 3` → updates constraints.
5. `Compare OPQ vs MQ` → catalog-based descriptions and links.

Start a new chat for a different role. Conversations are capped at eight user turns.

## Optional Claude-assisted reranking

The local engine is the default and remains usable if an optional provider is unavailable. For an existing authorized provider configuration, install `requirements-ai.txt` instead of `requirements.txt` and set the following environment variables on the server:

| Variable | Purpose |
| --- | --- |
| `ENABLE_CLAUDE` | `1` explicitly enables optional reranking |
| `ANTHROPIC_API_KEY` | Existing server-side provider credential |
| `ANTHROPIC_MODEL` | A model ID available to that configuration |

The optional provider receives only structured role/skill tags and the shortlisted assessment names/types/reasons; raw conversational messages and applicant details are not sent by this integration. It can reorder but cannot create, suppress or replace a catalog assessment. Invalid provider responses, missing dependencies, and provider errors fall back to local order. This path is unit-tested with mocks; live provider access has not been tested. Variables are read from the process environment (`.env.example` is a template, not an automatically loaded file). Never commit credentials.

## API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | Chat and catalog UI |
| GET | `/health` | Health, catalog count and provider configuration flag |
| GET | `/catalog/count` | Count of saved assessments |
| GET | `/catalog?q=java&test_type=K&remote=true&limit=12&offset=0` | Search, filter and paginate |
| POST | `/chat` | Stateless multi-turn recommendation |
| GET | `/docs` | Swagger UI |

```bash
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Hiring a mid-level Java developer with SQL"}]}'
```

Each chat response includes `reply`, `recommendations`, `end_of_conversation`, and `mode` (`catalog` or `claude`). Assessment objects retain the original `name`, `url`, `test_type` fields and include available descriptions, remote/adaptive flags, job levels and the matching reason. The backend recomputes context from user messages; assistant messages do not control ranking. Requests with invalid roles, blank/oversized messages or more than eight user turns are rejected.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m unittest -v test_local.py
python scraper.py
node --check assets/app.js
```

Tests cover the API, homepage and assets, catalog filtering, role-specific recommendations, clarifications, comparisons, refinement, limits, invalid input, exact catalog URLs, and simulated provider failures. They do not need credentials or external access. The optional live provider and current official product pages are not tested.

## Deployment

The repository includes `render.yaml` for a Python web service and `Dockerfile` for container deployment. The application is deployed on Render at https://shl-assessment-agent-3wbn.onrender.com/, using the default catalog mode.

For a Render web service using this repo:

- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`
- Environment: no keys required for local mode.

Docker:

```bash
docker build -t assessment-advisor .
docker run --rm -p 8000:8000 assessment-advisor
```

## Project structure

```text
main.py               FastAPI app, schemas, API and optional provider integration
recommender.py        Catalog validation, role/skill matching and refinement
catalog.json          Original saved catalog snapshot (101 entries)
index.html            Application UI
assets/styles.css     Responsive interface
assets/app.js         Conversation and catalog-browser interactions
scraper.py            Offline snapshot validator/merge utility
scrape_via_fetch.py   Legacy alias for the offline validator
requirements*.txt     Runtime, development and optional provider dependencies
test_local.py         Automated regression tests
render.yaml           Render deployment template
Dockerfile            Container build
APPROACH.md           Algorithm and design tradeoffs
```

### Updating the catalog

Use only catalog metadata you are authorized to use. The app no longer scrapes websites at startup. Validate the existing snapshot with `python scraper.py`, or merge a separately provided JSON list into a new output file with `python scraper.py --input additional.json --output merged_catalog.json`. Inspect the result before replacing `catalog.json`; existing nonempty metadata is preserved. The validator checks schema and URL format, not online product availability.
