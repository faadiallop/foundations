Last refreshed: 2026-11-29

Seats: Google AIP; Microsoft; Zalando

# API Design Principles (HTTP / REST)

Scope: HTTP APIs consumed by other programs. Scale it to the project: a small internal API needs the basics below (methods, status codes, errors, pagination), not every guideline at once. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about HTTP, OpenAPI or GitHub comes from that platform's own documents. Security of an API: see `security.md`.

## Contract first
- Write the contract (OpenAPI) before or alongside the code, and get it reviewed. Reason: design problems are cheapest to fix before clients exist. (one witness: Zalando)
- Publish the spec as one self-contained file in version control with the code. Reason: clients and tooling need a single source of truth. (one witness: Zalando)
- Use the current OpenAPI version your tooling supports (3.2.x is latest; 3.1 is widely supported). Reason: 3.2 adds the QUERY method and streaming media types; older tools may lag. (platform: OpenAPI Initiative)
- Document every success and error response per operation. Reason: undocumented responses become accidental contract. (one witness: Zalando)

## Resources and naming
- Model the API as resources and collections, not as a mirror of the database schema. Reason: the schema will change; the contract should not. (one witness: Google AIP)
- Use plural nouns for collections. Reason: one convention is learnable. (Microsoft, Zalando)
- Keep URLs verb-free and write path segments in kebab-case. Reason: the HTTP method carries the verb; one path style. (one witness: Zalando)
- Prefer standard methods (Get, List, Create, Update, Delete); use a custom action (usually POST) only when none fits, and keep verbs out of paths for what a standard method covers. Reason: uniform behaviour is learnable and tool-friendly. (Google AIP, Microsoft, Zalando)
- Pick one casing convention for JSON properties and apply it everywhere. Reason: consistency matters more than which style (see Rulings). (Microsoft, Zalando)
- Keep resource relationships acyclic, each resource with one canonical parent. Reason: simpler URLs and permissions. (one witness: Google AIP)
- Ensure a Get after a successful Create returns the resource. Reason: clients rely on the end of a call as the signal to start the next. (one witness: Google AIP)

## HTTP method semantics
- Use GET, HEAD and OPTIONS only for read-only operations. Reason: caches, crawlers and retries assume no side effects. (platform: IETF RFC 9110)
- Treat PUT and DELETE as idempotent: repeating them has the same effect as one call. Reason: clients and proxies may retry them. (platform: IETF RFC 9110)
- Treat POST and PATCH as not idempotent unless you add an idempotency mechanism. Reason: a blind retry can create duplicates. (platform: IETF RFC 9110)
- Return 201 Created with Location when POST or PUT creates a resource; 200 or 204 when PUT replaces one. Reason: RFC 9110 requires 201 for PUT-create. (platform: IETF RFC 9110)
- For PATCH, use JSON Merge Patch (RFC 7396). Reason: in merge patch, null means "remove field"; ad hoc formats are ambiguous. (Microsoft, Zalando)
- Return 202 Accepted for long-running work and give the client a status location to poll. Reason: clients poll instead of holding connections. (Microsoft, Zalando)

## Status codes
- Use official codes with their defined meaning; never return 200 with an error body. Reason: clients and intermediaries act on the code. (platform: IETF RFC 9110)
- 400 malformed request; 422 well-formed but semantically invalid; 415 unsupported media type. Reason: tells the client what to fix. (platform: IETF RFC 9110)
- 401 when not authenticated, with WWW-Authenticate; 403 when authenticated but not allowed. Reason: different client actions. (platform: IETF RFC 9110)
- Check permission before checking that the resource exists. Reason: existence must not leak to a caller without access. (one witness: Google AIP)
- 405 includes an Allow header; 409 for conflict with current state; 412 for failed preconditions. Reason: each tells the client its next step. (platform: IETF RFC 9110)
- 429 for rate limiting and 503 for overload, with Retry-After where possible. Reason: tells clients when to back off. (platform: IETF RFC 9110, RFC 6585)

## Errors
- Return errors as Problem Details, `application/problem+json` (RFC 9457), for 4xx and 5xx. Reason: one machine-readable shape; RFC 9457 replaces RFC 7807 (see Rulings). (one witness: Zalando)
- Give each error a stable identifier clients branch on (a problem `type`, a code or a reason), and treat it as part of the contract; add new ones carefully. Reason: clients must never parse human text. (Google AIP, Microsoft)
- Put request-specific values in extension fields, not only in the message. Reason: machine-usable without string parsing. (one witness: Google AIP)
- Make messages brief and actionable: say what went wrong and how to fix it. Reason: the reader is a developer who knows nothing of your internals. (one witness: Google AIP)
- Never expose stack traces. Reason: security (see Rulings). (one witness: Zalando)

## Pagination and lists
- Paginate any collection that can grow, from the first version. Reason: adding pagination later is a breaking change. (Google AIP, Microsoft)
- Prefer cursor pagination over offset, with an opaque token the client never builds or reads. Reason: stable under inserts and deletes; the server can change its internals. (Google AIP, Zalando)
- Do not treat base64 of internal state as opaque, and re-check authorisation on every page. Reason: a token must not grant access. (one witness: Google AIP)
- Accept a page size with a documented default. Reason: clients get predictable pages. (Google AIP, Microsoft)
- Clamp an oversize page size to the cap and reject a negative one. Reason: protects the server. (one witness: Google AIP)
- Return a next-page link or token, and omit it on the last page. Reason: unambiguous end signal. (Google AIP, Microsoft)
- Expose next and prev links with the `Link` header (RFC 8288) when you want standard navigation. Reason: standard and discoverable. (platform: IETF RFC 8288)
- Document that items may be skipped or duplicated across pages if data changes. Reason: sets honest expectations. (one witness: Microsoft)

## Idempotency and concurrency
- Let clients retry creates and charges safely with a client-supplied key. Reason: a timeout leaves the client not knowing whether the call ran. (Google AIP, Microsoft, Zalando)
- Carry that key in the `Idempotency-Key` request header (see Rulings): a unique random key, 422 if reused with a different payload, 409 if the original is still running, 400 if a required key is missing, and a published expiry. Reason: the Internet-Draft draft-ietf-httpapi-idempotency-key-header-09 sets these. (platform: IETF draft-ietf-httpapi-idempotency-key-header-09)
- Return an ETag and honour If-Match and If-None-Match; answer 412 on mismatch and 304 on a matching conditional GET. Reason: prevents lost updates. (Microsoft, Zalando)

## Versioning, compatibility and retirement
- Do not break existing clients; add fields and endpoints rather than changing or removing them. Reason: clients you cannot see depend on them. (Microsoft, Zalando)
- Build clients as tolerant readers that ignore unknown fields. Reason: lets the API extend compatibly. (one witness: Zalando)
- Version only when a break is unavoidable, with one scheme used consistently (see Rulings). Reason: the seats differ on scheme but agree on avoiding breaks. (Microsoft, Zalando)
- Signal deprecation with the `Deprecation` header (RFC 9745, a date like `@1688169599`) and removal with the `Sunset` header (RFC 8594, an HTTP-date, not before the Deprecation date). Reason: standard machine-readable warnings. (platform: IETF RFC 9745, RFC 8594)
- Monitor use of a deprecated endpoint and get consumers' agreement to the timeline before shutdown. Reason: a header alone is not consent. (one witness: Zalando)

## Security basics
- Protect every endpoint with authentication and authorisation, and define in the spec how it is protected. Reason: an unprotected endpoint is open to all. (one witness: Zalando)
- Re-check authorisation on every page of a list. Reason: a page token must not grant access. (one witness: Google AIP)
- Validate all query parameters and header values and fail with 400 when one is invalid. Reason: invalid input stops at the edge. (one witness: Microsoft)

## Calling rate-limited APIs (GitHub as the worked case)
- Plan the request budget before building anything that calls an API in a loop, from CI or from an agent. GitHub allows 5,000 requests an hour to an authenticated user, 1,000 an hour per repository to `GITHUB_TOKEN` in Actions, and 60 an hour unauthenticated. Reason: a cap hit mid-task stops the work until the window resets. (platform: GitHub)
- Read `x-ratelimit-remaining` and `x-ratelimit-reset` on every response and stop at zero; do not retry before the reset time. Reason: carrying on may get the integration banned. (platform: GitHub)
- Treat the secondary limits as separate from the hourly budget: concurrent requests, requests to one endpoint a minute, CPU time, and content created in a short time (about 80 a minute and 500 an hour). They can change and can trip for undisclosed reasons. Reason: a caller inside its hourly budget can still be limited. (platform: GitHub)
- Send requests one at a time, and wait at least a second between writes. Reason: concurrency is what trips the secondary limits. (platform: GitHub)
- When limited, wait by this order: `retry-after`, else until `x-ratelimit-reset` if remaining is zero, else at least a minute; then back off exponentially and give up after a set number of tries. Reason: GitHub's stated retry rule. (platform: GitHub)
- Prefer webhooks to polling; if you must poll, honour `x-poll-interval` and send `If-None-Match` with the saved ETag. Reason: a 304 on an authenticated request does not count against the primary limit. (platform: GitHub)
- Follow `Link` headers and response URLs rather than building pagination queries by hand, and ask only for the data you need. Reason: fewer and smaller requests. (platform: GitHub)

## Rulings
- Property casing: Zalando requires snake_case and Microsoft camelCase. Require one convention, and follow the API's existing one. Ground: lower cost (no migration).
- Error format: Google uses google.rpc.Status, Microsoft its own error object and Zalando RFC 9457. Use RFC 9457 for a new HTTP API. Ground: the platform's owner (RFC 9457 is HTTP's own standard).
- Idempotent methods: Microsoft calls all methods idempotent, POST included, by adding repeatable-request headers. Treat POST as not idempotent until a key is added. Ground: the platform's owner (RFC 9110).
- Existence versus permission: AIP-193 returns 403 and RFC 9110 lets a server answer 404 to hide a resource. Check permission first and use 403; use 404 only where hiding existence matters. Ground: the platform's owner on 404 (RFC 9110), two steps in the file's order.
- Idempotency mechanism: Google puts a `request_id` in the body, Microsoft uses repeatability headers, Zalando the `Idempotency-Key` header; a payload mismatch is 400 to Zalando and 422 in the draft. Use the header and the draft's codes. Ground: the platform's owner (the IETF draft), then lower cost (a header works for any client without changing schemas).
- Stack traces: Microsoft puts downstream errors in an inner-error section. Do not expose internals now; add detail later if clients need it. Ground: easier to undo.
- Versioning scheme: Google puts a major version in the path, Microsoft a date in `api-version`, Zalando a media type. Keep the scheme the API already has; for a new small API, add none until a break is unavoidable. Ground: lower cost.
- Deprecation link: Zalando rule 189 discourages `Link` headers for deprecation; RFC 9745 defines the `deprecation` link relation. Send the `Deprecation` header, and add the link only if clients use it. Ground: the platform's owner permits it, and the cheaper course omits it.

## Reducing cost without losing quality
- Use a standard method in place of a custom action where it fits. Reason: fewer endpoints to document, test and teach; quality is unchanged. (Google AIP, Microsoft)
- Add pagination in the first version. Reason: adding it later is a breaking change and costs every client a rewrite. (Google AIP, Microsoft)
- Cache what you read from a rate-limited API, batch reads, and skip repeats of a request that keeps returning 404 or an error. Reason: the data is the same. (platform: GitHub)

## Changed since last refresh
- Rebuilt on three seats: every point names who holds it, and the 16 points that only one seat holds are marked as one witness.
- Challenge, judged again under the merit rules (Google AIP against Stripe): Scripture, the sitting seat stays (both keep honest measure, the user's good and a kept promise; AIP is plainer and written, Stripe better at counting the cost); Fruit, the challenger (Stripe reports about six years of compatibility with every version since 2011, its own claim and unaudited; AIP's pages report no outcome); Reasons, the sitting seat stays (better argued on pagination and errors, Stripe on idempotency). Two of three: Google AIP stays. Reach played no part.
- Why each seat sits: Google AIP, on its reasons (each rule names the breakage it prevents, and its compatibility and idempotency rules are written plain). Microsoft, on its reasons (its rules give a rationale and a repeatable-request mechanism), not yet tried by a challenger. Zalando, on its reasons (numbered rules that give the ground and an RFC-based error format), not yet tried by a challenger. The Microsoft and Zalando lines rest on this file's rulings, not on a fruit or Scripture finding; the next refreshes test them.
- Removed the claim that AIP-193 prefers 404 to 403: it requires 403 when permission fails (see Rulings).
- Removed the Link relation from the deprecation point (see Rulings). Restored after the first rebuild lost them: the security basics (authenticate and authorise every endpoint: Zalando; validate parameters and headers: Microsoft) and verb-free kebab-case paths (Zalando), each as one witness. Left out because the seats' pages read hold no such point: HTTPS everywhere (the Zalando and Microsoft pages read do not require it), OpenAPI 3.2 details beyond the platform's page, and rate limits and body-size limits as a general rule (Zalando requires 429 with headers, kept under status codes).
- The seats' pages were fetched on 2026-11-29. The RFC, IETF draft, OpenAPI and GitHub points are carried from the fetches of 2026-11-27 and 2026-11-28 and were not fetched again.

## Sources
- https://google.aip.dev/121 (fetched 2026-11-29)
- https://google.aip.dev/158 (fetched 2026-11-29)
- https://google.aip.dev/193 (fetched 2026-11-29)
- https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md (fetched 2026-11-29)
- https://opensource.zalando.com/restful-api-guidelines/ (fetched 2026-11-29)
- https://www.rfc-editor.org/rfc/rfc9110.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc9457.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc8288.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc9745.html (fetched 2026-11-27)
- https://www.rfc-editor.org/rfc/rfc8594.html (fetched 2026-11-27)
- https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/ (fetched 2026-11-27)
- https://spec.openapis.org/oas/latest.html (fetched 2026-11-27)
- https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api (fetched 2026-11-28)
- https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api (fetched 2026-11-28)
- Not fetched, cited from the sources above: RFC 6585 (429), RFC 7396 (JSON Merge Patch).
