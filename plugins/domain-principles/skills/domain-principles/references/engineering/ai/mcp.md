Last refreshed: 2026-11-27

# Designing Model Context Protocol (MCP) Servers and Tools

Current specification: **2026-07-28** (status "Current"); the previous version is 2025-11-25. [1][2][3]

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.

## Protocol basics (spec 2026-07-28)
- Build for a stateless protocol: the initialize handshake and `Mcp-Session-Id` are gone, every request carries its version and capabilities in `_meta`, and servers MUST implement `server/discover`. [2][3]
- Keep state between calls in server-minted handles passed as tool arguments. Make them opaque, high-entropy and bound to the user, state their lifetime in the tool description, and return `isError` when one expires: there is no protocol session, and a handle MUST NOT count as authentication. [2][4][6]
- Use the multi-round-trip pattern (`InputRequiredResult`, then the client retries with answers) for elicitation instead of server-initiated requests: servers no longer send requests. [2][7]
- Do not adopt deprecated features in new servers (Roots, Sampling, Logging, HTTP+SSE transport, Dynamic Client Registration): pass paths as parameters, call model APIs directly, log to stderr or OpenTelemetry. Removal comes with at least 12 months' notice. [2][3]
- Use Streamable HTTP for remote servers: one POST endpoint, with JSON or a request-scoped SSE stream per response, and `subscriptions/listen` for change notifications. [8]
- Use extensions through capability negotiation and degrade gracefully when a client lacks one: Tasks, MCP Apps, Skills over MCP, Server Cards, Events, and auth extensions. [1][9]

## Tool names, descriptions and schemas
- Name tools with 1–128 characters from letters, digits, `_`, `-` and `.`, unique per server: names are case-sensitive and clients may prefix them. [4][10]
- Return `tools/list` in a deterministic order: it allows client caching and improves prompt-cache hits. [2][4]
- Give parameter-less tools `{"type":"object","additionalProperties":false}`: schemas default to JSON Schema 2020-12. [2][4]
- Provide `outputSchema` with `structuredContent` for machine-usable results, and also return the JSON as text: servers MUST conform to their schema, and the text keeps older clients working. [4]
- Keep descriptions within client limits: Claude Code truncates server instructions and tool descriptions at 4,096 characters (16,384 for tool-search-loaded ones). [10]
- Write server instructions that say what tasks your tools cover and when to search for them: tool search is on by default, so this is what Claude uses to find your tools. [10]
- Apply Anthropic's agent tool rules: consolidate, namespace, return readable fields, offer concise and detailed modes. [11][12]
- Mark parameters with `x-mcp-header` only when they are non-sensitive values that intermediaries need for routing: header values are visible on the network. [4][8]

## Errors and efficient responses
- Report validation, API and business-logic failures as tool results with `isError: true` and actionable text, and keep JSON-RPC errors for unknown tools or malformed requests: models recover from the first, rarely from the second. [4]
- Keep results small by paginating, filtering and truncating with guidance: Claude Code warns above 10,000 tokens and caps output at 25,000 by default (`MAX_MCP_OUTPUT_TOKENS`). [10][11]
- Return `resource_link` items for large content instead of inlining it: the client fetches only what it needs. [4]
- Use the Tasks extension for long operations (return a handle; the client polls): Claude Code moves calls over about 2 minutes to the background and drops idle calls after 5 minutes on HTTP. [2][10]
- Design tools to compose well in code: they are increasingly reached through code execution or tool search rather than loaded upfront. [12][13]

## Security and authorization
- For HTTP servers, act as an OAuth 2.1 resource server: publish Protected Resource Metadata (RFC 9728), validate the token audience (RFC 8707), and return 401 with `WWW-Authenticate`. For stdio servers, take credentials from the environment. These are MUST-level rules. [5]
- Never pass tokens through to downstream APIs, and accept only tokens issued to your server: passthrough creates confused-deputy risks. [5][6]
- Prefer Client ID Metadata Documents for client registration, and have clients validate `iss` (RFC 9207). [2][5]
- Start with minimal scopes and step up with precise `insufficient_scope` challenges, avoiding wildcard scopes: broad tokens widen the damage of theft. [5][6]
- In proxy servers, record per-client consent, match redirect URIs exactly, use single-use state, and use `__Host-` secure cookies: this prevents confused-deputy attacks. [6]
- On Streamable HTTP, validate `Origin`, bind local servers to 127.0.0.1, and authenticate every connection: this prevents DNS rebinding. [8]
- Prefer stdio for local servers, and have one-click installers show the exact command and ask consent: a local server runs with the user's privileges. [6]
- Never collect secrets through form elicitation; use URL-mode elicitation bound to the verified user: this keeps secrets out of the model's context. [7]
- Validate inputs, enforce access control, rate-limit and sanitise outputs, and treat tool annotations from untrusted servers as untrusted: tool output and descriptions can carry prompt injection. [1][4][14]
- In clients doing OAuth discovery, block private IP ranges and metadata endpoints and require HTTPS: this prevents SSRF. [6]

## Main changes in 2026-07-28 (compared with 2025-11-25)
- Stateless protocol (no handshake or sessions); `server/discover`; required `resultType` on every result.
- Server-initiated sampling, elicitation and roots requests replaced by multi-round-trip requests; Roots, Sampling and Logging deprecated.
- Tasks moved out of core into an extension; any JSON Schema 2020-12 keyword allowed; deterministic `tools/list` order; Dynamic Client Registration deprecated. [2]

## Sources (all fetched 2026-11-27)
1. https://modelcontextprotocol.io/specification/latest
2. https://modelcontextprotocol.io/specification/2026-07-28/changelog
3. https://modelcontextprotocol.io/specification/versioning
4. https://modelcontextprotocol.io/specification/2026-07-28/server/tools
5. https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
6. https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices
7. https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
8. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports and .../transports/streamable-http
9. https://modelcontextprotocol.io/extensions/overview
10. https://code.claude.com/docs/en/mcp
11. https://www.anthropic.com/engineering/writing-tools-for-agents
12. https://www.anthropic.com/engineering/code-execution-with-mcp
13. https://www.anthropic.com/engineering/advanced-tool-use
14. https://www.anthropic.com/engineering/how-we-contain-claude
