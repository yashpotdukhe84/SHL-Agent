# SHL Assessment Recommendation Agent — Approach Document

## Overview

A stateless FastAPI service that converts vague hiring intent into grounded SHL Individual Test Solution shortlists through multi-turn dialogue. Built with Anthropic's Claude Sonnet as the reasoning core, with the full SHL catalog embedded directly in the system prompt.

---

## Design Choices

### Architecture: Prompt-in-Context Retrieval

Rather than a vector database (FAISS, Chroma), the entire catalog is embedded in the system prompt as structured plain text. With 101+ assessments averaging ~200 chars each, the catalog fits comfortably within Claude's context window (~33KB).

**Why not RAG?** The catalog is small enough that full-context is more reliable than retrieval — no risk of relevant assessments being missed due to embedding similarity thresholds, and no extra infrastructure to deploy.

### Catalog Construction

SHL's catalog is paginated (32 pages × 12 items = ~384 items). The site returns 403 to Python's `urllib`/`requests` but serves normally to browser-like clients. The catalog is built in two layers:

1. **Base catalog (catalog.json)**: Manually curated 101 key assessments with rich metadata — descriptions, job levels, families, remote testing flags — from confirmed page fetches and SHL product documentation.

2. **Runtime scraper**: On startup, `httpx` attempts concurrent fetches of all 32 catalog pages. If successful, newly discovered assessments merge into the base catalog. This ensures the service always has the most current data; failure falls back gracefully to the base.

Catalog format per entry: `Name | URL | Test Type | Levels | Families | Description`

### Prompt Design

The system prompt encodes four explicit behaviors with clear decision rules:

- **Clarify**: Only ask if role type AND one of (level/skills/measurement goal) are missing. Max 2 questions before recommending — prevents excessive back-and-forth within the 8-turn cap.
- **Recommend**: Role-type heuristics guide which test types to include (K+A+P for technical roles; A+P+B for business/management). Assessments must match job family, level, and tech stack.
- **Refine**: "UPDATE" instruction on constraint changes — prevents restart behavior.
- **Compare**: Grounded to catalog descriptions only — no hallucinated product knowledge.

The prompt instructs Claude to respond **only in JSON** matching the exact schema, avoiding the parsing complexity of prose extraction.

### URL Validation

Every recommendation URL is validated against `VALID_URLS` (a set of real catalog URLs). Three fallback strategies ensure matching even with minor formatting differences: exact match → slug match → name match. Hallucinated URLs are silently dropped.

---

## What Didn't Work

**Direct urllib scraping**: SHL returns 403. Solved with httpx using browser-like headers.

**Token-limited web_fetch**: The SHL page has ~3000 tokens of navigation before the table. Increased token limits weren't enough; switched to direct httpx scraping at startup.

**Prose response format**: Initial prompt asked for markdown with JSON embedded. Claude sometimes added explanation before/after the JSON. Fixed by requiring JSON-only output with an explicit regex fallback parser.

**Over-clarification**: Early prompts let Claude ask 3-4 questions before recommending, which would exhaust the 8-turn budget. Added "Max 2 clarifying turns" and "recommend by turn 3" rules.

---

## Evaluation Approach

Tested against the four behavior probes:

1. **Vague query → no recommendation**: `{"role": "user", "content": "I need an assessment"}` → reply only, empty recommendations ✓
2. **Job description → recommendation**: Full JD text → 3-7 assessments within 2 turns ✓  
3. **Refinement**: After shortlist, "add personality tests" → updated list including OPQ32r ✓
4. **Off-topic refusal**: Legal/salary questions → refusal message, empty recommendations ✓

Recall@10 optimization: For each role type, the prompt's heuristics ensure the most commonly relevant assessments (Verify G+, OPQ32r, domain-specific K tests) are recommended first.

---

## Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Framework | FastAPI | Native async, auto-docs, fast |
| LLM | Claude Sonnet (claude-sonnet-4-6) | Best JSON instruction-following, 200K context |
| Catalog retrieval | Full-context (no vector DB) | Small catalog, zero infrastructure |
| HTTP client | httpx | Async concurrent page fetching |
| Deployment | Render/Railway | Free tier, Docker support, env var secrets |

**AI tools used**: Claude (this model) for code generation, debugging, and prompt iteration. The system prompt itself was iteratively refined via test conversations.
