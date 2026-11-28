Last refreshed: 2026-11-27

# API Design Principles (HTTP / REST)

Scope: HTTP APIs consumed by other programs. Scale it to the project: a small internal API needs the basics below (methods, status codes, errors, pagination), not every guideline at once.

## Contract first
- Write the contract (OpenAPI) before or alongside the code, and get it reviewed. Reason: design problems are cheapest to fix before clients exist (Zalando #100).
- Publish the spec as one self-contained file and keep it in version control with the code. Reason: clients and tooling need a single source of truth (Zalando #101, #192).
- Use the current OpenAPI version your tooling supports (3.2.x is latest; 3.1 is widely supported). Reason: 3.2 adds the QUERY method, a `querystring` location and streaming media types (SSE); older tools may lag.
- Document every success and error response per operation. Reason: undocumented responses become accidental contract (Zalando #151).

## Resources and naming
- Model the API as resources and collections, not as a mirror of the database schema. Reason: the schema will change; the contract should not (AIP-121).
- Use plural nouns for collections and no verbs in paths (`/orders/{id}`, not `/getOrder`). Reason: the HTTP method already carries the verb (Zalando #134, #141).
- Prefer standard methods (Get, List, Create, Update, Delete); use a custom action (usually POST) only when none fits. Reason: uniform behaviour is learnable and tool-friendly (AIP-121).
- Pick one casing convention and apply it everywhere: kebab-case paths; JSON properties either snake_case (Zalando #118) or camelCase (Microsoft). Reason: consistency matters more than which style.
- Keep resource relationships acyclic, each resource with one canonical parent. Reason: simpler URLs and permissions (AIP-121).
- Ensure a Get after a successful Create returns the resource. Reason: clients depend on read-your-writes (AIP-121 strong consistency).

## HTTP method semantics (RFC 9110)
- Use GET/HEAD/OPTIONS only for read-only operations. Reason: they are defined as safe; caches, crawlers and retries assume no side effects.
- Treat PUT and DELETE as idempotent: repeating them must have the same effect as one call. Reason: clients and proxies may retry them automatically.
- Treat POST and PATCH as not idempotent unless you add an idempotency mechanism. Reason: a blind retry can create duplicates.
- Return 201 Created (with Location) when POST or PUT creates a resource; 200 or 204 when PUT replaces one. Reason: RFC 9110 requires 201 for PUT-create and recommends it for POST.
- For PATCH, use a defined patch format such as JSON Merge Patch (RFC 7396). Reason: in merge patch, null means "remove field"; ad hoc formats are ambiguous (Microsoft).
- Return 202 Accepted plus a status URL for long-running work. Reason: lets clients poll instead of holding connections (Microsoft LRO guidance).

## Status codes
- Use official codes with their defined meaning; do not invent codes or return 200 with an error body. Reason: clients and intermediaries act on the code (Zalando #243).
- 400 malformed request; 422 well-formed but semantically invalid; 415 unsupported media type. Reason: tells the client what to fix (RFC 9110).
- 401 when not authenticated, and send WWW-Authenticate (MUST); 403 when authenticated but not allowed. Reason: RFC 9110 requirement; different client actions.
- Consider 404 instead of 403 to hide whether a resource exists; check permission before existence. Reason: avoids leaking existence (RFC 9110, AIP-193).
- 405 must include an Allow header; 409 for conflict with current state; 412 for failed preconditions. Reason: RFC 9110.
- 429 for rate limiting (RFC 6585) and 503 for overload, with Retry-After where possible. Reason: tells clients when to back off (Zalando #153).

## Errors
- Return errors as Problem Details, `application/problem+json` (RFC 9457) with `type`, `title`, `status`, `detail`, `instance`. Reason: one standard machine-readable shape; RFC 9457 replaces RFC 7807.
- Give each error type a stable identifier (problem `type` URI, or a stable code/reason) that clients can branch on. Reason: clients must never parse human text (RFC 9457 `detail`; AIP-193 ErrorInfo reason).
- Put request-specific values in extension fields, not only in the message. Reason: machine-usable without string parsing (AIP-193 metadata, RFC 9457 extensions).
- Make messages brief and actionable: say what went wrong and how to fix it. Reason: AIP-193.
- Never expose stack traces or internal details. Reason: security; RFC 9457 security considerations, Zalando #177.
- Treat error codes as part of the contract; add new ones carefully. Reason: clients branch on them (Microsoft).

## Pagination and lists
- Paginate any collection that can grow, from the first version. Reason: adding pagination later is a breaking change (AIP-158, Microsoft).
- Prefer cursor (opaque token) pagination over offset. Reason: stable under inserts/deletes and scales better (Zalando #160).
- Make page tokens opaque and not merely base64 of internal state; re-check authorisation on every page. Reason: tokens must not be parsed or grant access (AIP-158).
- Accept a page size with a documented default and cap; clamp oversize values, reject negatives. Reason: protects the server (AIP-158).
- Return the next-page link/token and omit it on the last page. Reason: unambiguous end signal (Microsoft `nextLink`, AIP-158 `next_page_token`).
- Optionally expose next/prev links via the `Link` header (RFC 8288). Reason: standard, discoverable navigation.
- Document that items may be skipped or duplicated across pages if data changes. Reason: sets honest expectations (Microsoft).

## Idempotency and concurrency
- Support an `Idempotency-Key` request header on POST/PATCH that create or charge. Reason: lets clients retry safely after timeouts (IETF draft; Zalando #230).
- For that header: unique random key (UUID), 422 if reused with a different payload, 409 if the original is still in progress, 400 if a required key is missing; publish key expiry. Reason: draft-ietf-httpapi-idempotency-key-header-09.
- Return an ETag and honour If-Match / If-None-Match; answer 412 on mismatch and 304 on matching conditional GET. Reason: prevents lost updates (RFC 9110 conditional requests, Microsoft).

## Versioning, compatibility and retirement
- Do not break existing clients; add fields and endpoints rather than changing or removing them. Reason: Zalando #106, Microsoft.
- Build clients as tolerant readers that ignore unknown fields. Reason: lets the API extend compatibly (Zalando #108; RFC 9457 extensions).
- Version only when a break is unavoidable, using one scheme consistently (Microsoft: `api-version=YYYY-MM-DD` query param; Zalando: media-type versioning, no URL versions). Reason: the sources disagree on scheme but agree on avoiding breaks.
- Signal deprecation with the `Deprecation` header (RFC 9745, Structured Date like `@1688169599`) plus `Link rel="deprecation"` to docs. Reason: standard machine-readable warning.
- Announce removal with the `Sunset` header (RFC 8594, HTTP-date), not earlier than the Deprecation date. Reason: clients treat it as a hint and can plan.
- Monitor usage of deprecated endpoints and agree timelines with consumers before shutdown. Reason: Zalando #185, #188.

## Security basics
- Use HTTPS everywhere, authenticate every request, and authorise per resource. Reason: OWASP API Security; AIP-158 re-check on every page.
- Validate all input against the schema and enforce limits (page size, body size, rate limits). Reason: defence against abuse and injection.

## Calling rate-limited APIs (GitHub as the worked case)
- Plan the request budget before building anything that calls an API in a loop, from CI or from an agent. GitHub allows 5,000 requests an hour to an authenticated user, 1,000 an hour per repository to `GITHUB_TOKEN` in Actions, and 60 an hour to an unauthenticated caller. Reason: a cap hit mid-task stops the work until the window resets (GitHub rate limits page).
- Read `x-ratelimit-remaining` and `x-ratelimit-reset` on every response and stop at zero. Do not retry before the reset time. Reason: a limited call returns 403 or 429, and carrying on may get the integration banned (GitHub rate limits page).
- Treat the secondary limits as separate from the hourly budget. They cover concurrent requests, requests to one endpoint per minute, CPU time, and content created in a short time (about 80 a minute and 500 an hour). GitHub says they can change and can trip for reasons it does not disclose. Reason: a caller inside its hourly budget can still be limited (GitHub rate limits page).
- Send requests one at a time through a queue, not in parallel, and wait at least a second between writes. Reason: concurrency is what trips the secondary limits (GitHub best practices page).
- When limited, wait by this order: `retry-after` if present, else until `x-ratelimit-reset` if remaining is zero, else at least a minute. Then back off exponentially and give up after a set number of tries. Reason: GitHub's stated retry rule (GitHub best practices page).
- Prefer webhooks to polling. If you must poll, poll on a fixed schedule, honour `x-poll-interval`, and send `If-None-Match` with the saved ETag. Reason: a 304 on an authenticated request does not count against the primary limit (GitHub best practices page).
- Follow `Link` headers and response URLs rather than building pagination queries by hand, and ask only for the data you need. Reason: fewer and smaller requests (GitHub best practices page).
- Reducing cost without losing quality: cache what you read, batch reads into fewer calls, and skip repeats of a request that keeps returning 404 or an error. Quality is unchanged because the data is the same.

## Changed since last refresh
Added the section on calling rate-limited APIs, from the two GitHub pages listed under Sources; the other sections were not re-checked on 2026-11-28.
First version of this file (no previous refresh).
Notable: OpenAPI 3.2.1 published 2026-09-10; Idempotency-Key header is still an Internet-Draft (-09, 2026-11-21), not an RFC; RFC 9745 (Deprecation header) is a Proposed Standard since March 2025; Microsoft guidelines last updated 2026-10-22.

## Sources
- https://www.rfc-editor.org/rfc/rfc9110.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc9457.html (fetched 2026-11-27)
- https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc8288.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc9745.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc8594.html (fetched 2026-11-27)
- https://google.aip.dev/121 (fetched 2026-11-27)
- https://google.aip.dev/158 (fetched 2026-11-27)
- https://google.aip.dev/193 (fetched 2026-11-27)
- https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md (fetched 2026-11-27)
- https://opensource.zalando.com/restful-api-guidelines/ (fetched 2026-11-27)
- https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api (fetched 2026-11-28)
- https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api (fetched 2026-11-28)
- https://spec.openapis.org/oas/latest.html (fetched 2026-11-27)
- Not fetched, cited from the sources above: RFC 6585 (429), RFC 7396 (JSON Merge Patch), OWASP API Security Top 10.
