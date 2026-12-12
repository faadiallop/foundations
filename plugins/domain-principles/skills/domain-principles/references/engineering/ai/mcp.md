Last refreshed: 2026-12-12

Seats: Model Context Protocol; Microsoft; Simon Willison

# Designing Model Context Protocol (MCP) Servers and Tools

Scope: MCP servers, the tools they expose, and the clients that call them. Current specification: 2026-07-28; the previous version is 2025-11-25. Scale it to the server: a small personal stdio server needs clear tools and safe defaults, not the fleet machinery. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about the protocol comes from the Model Context Protocol project as its owner, and a fact about a client from that client's owner. Tool design in general is in `agent-design.md`, and security in general in `../security.md`; this file holds what is particular to MCP.

## Protocol basics (spec 2026-07-28)
- Build for a stateless protocol: there is no initialize handshake and no `Mcp-Session-Id`, every request carries its protocol version and client capabilities in `_meta`, every result carries `resultType`, and servers MUST implement `server/discover`. (platform: Model Context Protocol)
- Keep state between calls in server-minted handles passed as tool arguments. Reason: there is no protocol session. A handle is a name, not a capability: authorize it on every call, make it opaque and high-entropy, bind it to the user, state its lifetime in the description of the tool that creates it, and return an error when it expires; it MUST NOT count as authentication. (platform: Model Context Protocol)
- Ask the user for input mid-call through the multi-round-trip pattern: return `InputRequiredResult`, and the client retries with `inputResponses` and the server's `requestState`. Reason: servers no longer send requests of their own. (platform: Model Context Protocol)
- Leave deprecated features out of new servers: Roots, Sampling, Logging, the HTTP+SSE transport and Dynamic Client Registration. Pass paths as parameters, call model provider APIs directly, and log to stderr or OpenTelemetry. Reason: each is scheduled for removal, with at least 12 months' notice. (platform: Model Context Protocol)
- Use Streamable HTTP for remote servers: one endpoint taking POST, answering with JSON or with a stream scoped to that request, and `subscriptions/listen` for change notifications. (platform: Model Context Protocol)
- Use extensions only through capability negotiation, and degrade gracefully when a client lacks one. The official ones include Tasks, MCP Apps, Skills, Server Cards, Events and authorization extensions. (platform: Model Context Protocol)

## Tool names, descriptions and schemas
- Expose a small set of tools, each doing one clear operation, rather than one tool per endpoint or a catch-all. Reason: every definition costs context, and fixed operations behave predictably where generated ones do not. (Model Context Protocol, Microsoft, Simon Willison)
- Name tools with 1 to 128 characters from letters, digits, `_`, `-` and `.`, unique within the server. Reason: names are case-sensitive, and clients prefix a server identifier to tell apart same-named tools from different servers. (platform: Model Context Protocol)
- Describe each field or parameter by its purpose, units, format and valid range, in one or two sentences. Reason: the model has only the description to choose and fill a call. (one witness: Microsoft)
- Claude Code cuts server instructions and upfront tool descriptions at 4,096 characters, and descriptions loaded through tool search at 16,384. (platform: Anthropic)
- Write server instructions that say what tasks the tools cover and when to search for them. Reason: tool search is on by default in Claude Code, so these instructions are how Claude finds the tools. (platform: Anthropic)
- Return `tools/list` in a deterministic order, the same for every connection; it MAY vary by authorization. Reason: clients can then cache definitions, and prompt caches hit. (platform: Model Context Protocol)
- Give a parameterless tool an object schema with `additionalProperties` set to false. Reason: schemas default to JSON Schema 2020-12. (platform: Model Context Protocol)
- Give an `outputSchema` where results are structured, and return the same JSON as text too. Reason: a server MUST conform to its schema, typed code for calling tools is generated from it, and the text keeps older clients working. (platform: Model Context Protocol)
- Return rows as named fields, not positional arrays. Reason: weaker models lose track of which position maps to which column. (one witness: Simon Willison)
- Give listing and discovery tools a lighter mode that returns names and descriptions only. Reason: the model can look before it pays for full detail. (Model Context Protocol, Microsoft)
- Mark a parameter with `x-mcp-header` only when it is not sensitive and intermediaries need it for routing. Reason: header values are visible to every intermediary. (platform: Model Context Protocol)

## Errors and efficient responses
- Report validation, API and business-logic failures as tool results with `isError: true` and text the model can act on; keep JSON-RPC errors for unknown tools and malformed requests. Reason: clients pass the first to the model so it can correct the call and retry. (platform: Model Context Protocol)
- Return only what the task needs: let the caller select fields, filter and page, and send no more than that. Reason: everything returned fills the model's context. (one witness: Microsoft)
- Claude Code warns when tool output passes 10,000 tokens, caps it at 25,000 by default, and saves a text result over 50,000 characters to a file. (platform: Anthropic)
- Return `resource_link` items for large content instead of inlining it. Reason: the client fetches only what it needs. (platform: Model Context Protocol)
- Run long operations through the Tasks extension: return at once with a task, and let the client poll. Reason: clients cut long calls short. (Model Context Protocol, Microsoft)
- Claude Code moves a call to the background after 2 minutes, and fails an idle call after 5 minutes on HTTP and 30 minutes on stdio. (platform: Anthropic)
- Foundry fails a non-streaming MCP tool call that takes longer than 100 seconds. (platform: Microsoft)
- Expect tools to be called from code as well as directly, and design them to compose. Reason: clients increasingly have the model write code that calls tools, which keeps intermediate results out of context. (Model Context Protocol, Simon Willison)

## Prompt injection
- Treat tool descriptions, annotations and results as untrusted input, including results passed from one server to another. Reason: any of them can carry instructions an attacker planted. (Model Context Protocol, Microsoft, Simon Willison)
- Assume some injection will succeed, and limit what a compromised call can do rather than rely on catching it. Reason: filters that stop most attacks still fail, and in security a 95% catch rate is a failing grade. (Microsoft, Simon Willison)
- Never give one agent private data, untrusted content and a way to send data out all at once; remove one of the three. Reason: together they let an attacker steal the data (the lethal trifecta). (one witness: Simon Willison)
- Close the ways data can leave: deny network egress a server does not need, and get the user's approval before anything posts where others can see it. (Model Context Protocol, Simon Willison)
- Keep a human able to approve or deny calls: show the tool name and arguments before a consequential call, and require approval for writes, deletes and sends. (Model Context Protocol, Microsoft, Simon Willison)
- Show users each tool's definition when a server is added, and ask again when a definition changes. Reason: a server can change a definition after approval (a rug pull). (Model Context Protocol, Microsoft, Simon Willison)
- Make servers read-only by default, and expose writes and deletes only where the task needs them, as separate tools that can be switched off. Reason: a read-only server cannot be turned into a way to change or send data. (Microsoft, Simon Willison)
- For sensitive work, prefer MCP tools over a shell with open internet access. Reason: MCP tools are easier to audit and control, and smaller models can drive them. (one witness: Simon Willison)

## Security and authorization
- Require authentication on remote servers, and avoid anonymous access. (Model Context Protocol, Microsoft)
- For HTTP servers, act as an OAuth 2.1 resource server: publish Protected Resource Metadata (RFC 9728), validate the token's audience (RFC 8707), and answer an invalid token with 401 and `WWW-Authenticate`. For stdio servers, take credentials from the environment. (platform: Model Context Protocol)
- Never pass the client's token through to downstream APIs, and accept only tokens issued for this server. Reason: passthrough makes the server a confused deputy. (platform: Model Context Protocol)
- Prefer Client ID Metadata Documents for client registration, and have clients validate `iss` (RFC 9207). (platform: Model Context Protocol)
- Grant the least privilege: start with minimal scopes, step up with a precise `insufficient_scope` challenge, avoid wildcard scopes, give each server its own narrow credentials, and run downstream calls under the caller's own permissions. Reason: a broad token widens the damage when it leaks. (Model Context Protocol, Microsoft)
- Keep secrets in a secret store, out of code, source control, plaintext config, prompts and logs. (Model Context Protocol, Microsoft)
- Validate inputs, enforce access control, rate-limit calls and sanitize outputs on the server. (Model Context Protocol, Microsoft)
- Log tool calls and approvals for audit. (Model Context Protocol, Microsoft)
- In proxy servers, record consent per client, match redirect URIs exactly, use single-use state, and set `__Host-` secure cookies. Reason: this prevents confused-deputy attacks. (platform: Model Context Protocol)
- On Streamable HTTP, validate `Origin` and refuse a bad one with 403, bind local servers to 127.0.0.1, and authenticate every connection. Reason: binding to 127.0.0.1 alone is no authentication boundary, and this blocks DNS rebinding. (platform: Model Context Protocol)
- Never collect secrets through form elicitation; use URL-mode elicitation bound to the verified user. Reason: this keeps secrets out of the model's context. (platform: Model Context Protocol)
- In clients doing OAuth discovery, require HTTPS and block private address ranges and metadata endpoints; open authorization URLs only with the http or https scheme, and never through a shell. Reason: this prevents SSRF and command injection. (platform: Model Context Protocol)

## Local servers
- Prefer a server's remote version where one exists and nothing needs to run on the user's machine. Reason: a local server runs with the user's privileges. (one witness: Model Context Protocol)
- Install servers only from trusted providers, and review one again when its tools, operator or behavior change. (Model Context Protocol, Microsoft)
- Pin what you install, and know what the pin covers: a package pin leaves its dependencies to resolve fresh, while a container image pinned by digest freezes them all. (one witness: Model Context Protocol)
- Run local servers isolated, so they reach only the resources approved for them. (Model Context Protocol, Microsoft)
- Grant file access to the narrowest directory, read-only where the server only reads. Reason: a client's allowlist is a cooperative boundary that a hostile server need not honor. (one witness: Model Context Protocol)
- Prefer stdio for local servers, and have one-click installers show the exact command and ask consent. (platform: Model Context Protocol)
- In a stdio server, write only protocol messages to stdout, and log to stderr. Reason: stray output corrupts the message stream. (platform: Model Context Protocol)

## Main changes in 2026-07-28 (compared with 2025-11-25)
- Stateless protocol with no handshake or sessions; `server/discover`; a required `resultType` on every result. (platform: Model Context Protocol)
- Server-initiated sampling, elicitation and roots requests replaced by multi-round-trip requests; Roots, Sampling and Logging deprecated. (platform: Model Context Protocol)
- Tasks moved out of core into an extension; any JSON Schema 2020-12 keyword allowed; deterministic `tools/list` order; Dynamic Client Registration deprecated. (platform: Model Context Protocol)

## Reducing cost without losing quality
- Keep the tool list short and its descriptions concise, and load definitions on demand once they pass a small share of the context. Reason: definitions are paid for on every call; one popular server's 93 tools take about 55,000 tokens. (Model Context Protocol, Microsoft, Simon Willison)
- Fill the required caching hints (`ttlMs`, `cacheScope`) on list results with values that let clients cache, and keep the order deterministic, so definitions are not fetched again and prompt caches hit. (platform: Model Context Protocol)
- Keep cross-call state in handles rather than in server memory, so any instance can serve any request without sticky routing. (one witness: Simon Willison)
- For coding agents, give a well-known command-line tool before an MCP server that wraps the same service. Reason: models already know the tool, so it costs almost no context. (one witness: Simon Willison)

## Rulings
- Forwarding the client's token: Microsoft's API Management guide shows forwarding the incoming Authorization header to the backend; the MCP specification forbids token passthrough. Ruled: never forward the client's token; get a separate token for the downstream service. Ground: step 2, the platform owner settles a fact about its own protocol.
- How far approval reaches: the MCP specification says a human SHOULD be able to deny calls; Simon Willison treats that as a MUST; Microsoft requires approval for high-risk and write operations. Ruled: require approval for every write, delete and send, and leave reads to the approval the user set. Ground: step 3, two seats against one on making it required.
- Injection filters: Microsoft layers detection and isolation among its defenses; Simon Willison holds that filters cannot protect. Ruled: a filter may be an added layer, but deterministic limits on privilege, egress and approval carry the weight. Ground: step 3, the seats agree once read in context, since Microsoft also says to assume some attacks succeed.
- Free-form queries: Microsoft's SQL server offers no generated SQL, only fixed operations; Simon Willison's server offers a free-form SQL tool that is read-only. Ruled: a free-form query tool runs read-only under the caller's permissions, and writes go through fixed operations. Ground: step 5, a read-only query is the course easier to undo.

## Changed since last refresh
- Rebuilt on three seats an agent chose: the Model Context Protocol project, Microsoft and Simon Willison. Every point names who holds it. The heading "Sources (all fetched 2026-11-27)" is now "Sources", with a fetch date on each line.
- New sections: "Prompt injection", "Local servers", "Reducing cost without losing quality" and "Rulings".
- The point on Anthropic's agent tool rules is replaced by seat-held points: a small set of single-operation tools, field descriptions, named fields and a lighter listing mode. Its "offer concise and detailed modes" now reads as a lighter mode for listing and discovery tools; namespacing is now the client's prefix rule.
- "Keep results small" now rests on Microsoft as one witness, with Claude Code's limits as a platform fact.
- Anthropic's engineering posts are no longer cited; Claude Code's own documentation stays for its limits.
- Challenge: Anthropic against Microsoft, the weakest seat; Microsoft stays.

## Sources
1. https://modelcontextprotocol.io/specification/latest (fetched 2026-12-12)
2. https://modelcontextprotocol.io/specification/2026-07-28/changelog (fetched 2026-12-12)
3. https://modelcontextprotocol.io/specification/versioning (fetched 2026-12-12)
4. https://modelcontextprotocol.io/specification/2026-07-28/server/tools (fetched 2026-12-12)
5. https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization (fetched 2026-12-12)
6. https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices (fetched 2026-12-12)
7. https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation (fetched 2026-12-12)
8. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports (fetched 2026-12-12)
9. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http (fetched 2026-12-12)
10. https://modelcontextprotocol.io/extensions/overview (fetched 2026-12-12)
11. https://modelcontextprotocol.io/docs/tutorials/security/local-server-security (fetched 2026-12-12)
12. https://modelcontextprotocol.io/docs/develop/build-server (fetched 2026-12-12)
13. https://modelcontextprotocol.io/docs/develop/clients/client-best-practices (fetched 2026-12-12)
14. https://modelcontextprotocol.io/docs/learn/server-concepts (fetched 2026-12-12)
15. https://code.claude.com/docs/en/mcp (fetched 2026-12-12)
16. https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol (fetched 2026-12-12)
17. https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/tool-best-practice (fetched 2026-12-12)
18. https://learn.microsoft.com/en-us/azure/foundry/mcp/build-your-own-mcp-server (fetched 2026-12-12)
19. https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/governance (fetched 2026-12-12)
20. https://learn.microsoft.com/en-us/azure/data-api-builder/mcp/overview (fetched 2026-12-12)
21. https://learn.microsoft.com/en-us/azure/data-api-builder/mcp/data-manipulation-language-tools (fetched 2026-12-12)
22. https://learn.microsoft.com/en-us/azure/data-api-builder/mcp/how-to-add-descriptions (fetched 2026-12-12)
23. https://learn.microsoft.com/en-us/security/zero-trust/sfi/defend-indirect-prompt-injection (fetched 2026-12-12)
24. https://learn.microsoft.com/en-us/windows/ai/mcp/overview (fetched 2026-12-12)
25. https://learn.microsoft.com/en-us/azure/api-management/secure-mcp-servers (fetched 2026-12-12)
26. https://simonwillison.net/2025/Apr/9/mcp-prompt-injection/ (fetched 2026-12-12)
27. https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (fetched 2026-12-12)
28. https://simonwillison.net/2025/Jul/6/supabase-mcp-lethal-trifecta/ (fetched 2026-12-12)
29. https://simonwillison.net/2025/Jun/19/atlassian-prompt-injection-mcp/ (fetched 2026-12-12)
30. https://simonwillison.net/2025/Aug/22/too-many-mcps/ (fetched 2026-12-12)
31. https://simonwillison.net/2025/Nov/4/code-execution-with-mcp/ (fetched 2026-12-12)
32. https://simonwillison.net/2026/Jul/31/stateless-mcp/ (fetched 2026-12-12)
33. https://simonwillison.net/2026/Sep/1/datasette-mcp/ (fetched 2026-12-12)
