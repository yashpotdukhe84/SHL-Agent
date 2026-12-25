# Assessment Advisor — Implementation Approach

## Objective

Help someone explore relevant assessment catalog products from job requirements using a conversational interface. This is a catalog discovery prototype, not a system that scores, filters, or makes decisions about actual candidates.

## Architecture

1. FastAPI loads and validates the bundled JSON catalog once. The original 101-entry snapshot remains unchanged. The app does not perform live scraping or need network access to start.
2. The browser sends a bounded conversation to `/chat`. The server reconstructs context from user messages only, identifying role families, skill names, seniority, explicit test types, exclusions, remote requirements and maximum shortlist length.
3. The deterministic engine ranks existing catalog entries using exact named matches, skill matches, role/family metadata, test types, general reasoning options and job-level compatibility. It diversifies the shortlist across explicitly requested skills and assessment types. No model can invent a product or URL.
4. If the user asks a vague question, the agent asks for relevant context. It supports adding/removing types or exact assessments, remote-only constraints, a maximum number of options and named product comparisons. Unknown metadata, such as assessment duration, is explicitly acknowledged.
5. Optional Claude ordering uses only derived role tags and the existing product names, types and match reasons. The response must be a permutation of the exact locally selected names; validation failure or provider unavailability leaves the deterministic order intact. The optional integration does not send raw user conversation history.
6. The frontend renders replies as plain text and builds assessment links from validated HTTPS catalog URLs. It includes a separate searchable catalog, explicit connection status, retryable errors, reset, keyboard controls and reduced-motion support.

## Rationale

The original app depended on a provider key for every answer, looked for a nonexistent `static/index.html`, and tried parsing Markdown-shaped links from HTML pages during startup. The updated version serves the actual frontend, avoids external scraping as a runtime dependency, and provides a working default without a paid API. A keyword engine is simpler and reproducible, but it does not have full language understanding; uncommon roles and nuanced restrictions can require a more explicit query. Optional Claude reranking retains a narrowly scoped AI integration without making it a requirement.

## Validation and limitations

- Deterministic outputs use only the saved catalog. URL-format checks do not establish that pages are currently available or their metadata is accurate.
- No empirical recommendation recall, selection validity or hiring-outcome accuracy has been established. The engine is a discovery aid, not a validated psychometric decision system.
- Actual applicant data is not needed. The application does not persist chats in a database; public deployments should still consider hosting access logs and privacy practices.
- Local regression tests cover API schema, exact links, role examples, clarification, comparisons, refinement, constraints, conversation caps and mocked optional-provider failures. Live provider calls, current catalog availability, and a public deployment are unverified.
