Last refreshed: 2026-11-27

# Designing Claude Code Hooks, Permissions and Settings

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.

## Choosing the layer
- Use the enforced layer (hooks, deny rules, managed settings) only for rules with no exceptions, and leave preferences to CLAUDE.md: the model may judge a guideline not to apply, but the harness always enforces. [1]
- Keep the enforced set small: every hook and deny rule sometimes misfires and needs upkeep. [1]
- Give Claude a pass/fail check (tests, typecheck, lint) and enforce it with a `Stop` hook if needed: otherwise "looks done" is all it has. [1]

## Hook design
- Choose the event deliberately (session, prompt, `PreToolUse`, `PermissionRequest`, `PostToolUse`, stop, compaction and others): `PostToolUse` cannot undo an action. [2][3]
- Use `command`, `http` or `mcp_tool` handlers for real enforcement: `prompt` and `agent` hooks are model judgments, and agent hooks are experimental. [1][2]
- Write matchers carefully: plain names or `|` lists match exactly, anything else is an unanchored regex, and MCP tools are `mcp__<server>__<tool>`. [2][3]
- Use exit codes correctly: 0 means success and the JSON is applied; 2 blocks, with stderr as the reason; any other code is a non-blocking error, so policy hooks must use exit 2. [2][3]
- Put decisions in `hookSpecificOutput.permissionDecision` (allow, ask, deny, defer): misplaced fields are silently ignored, and across hooks the most restrictive answer wins. [2][3]
- Remember that hooks can tighten policy but not loosen it: a hook's allow never overrides deny or ask rules, while its deny blocks even in `bypassPermissions`. [3][5]
- Set `onFailure: "block"` on policy hooks (v2.1.295+): by default a crashed or timed-out `PreToolUse` hook lets the call through. [1][2]
- Do not let two hooks rewrite the same tool's input: neither merging nor order is guaranteed. [3]
- Check `stop_hook_active` in `Stop` hooks to avoid endless loops: Claude Code overrides after 8 blocks in a row. [1][3]
- Write `additionalContext` as plain facts, not system-style commands: command-like text can trip prompt-injection defences. Output is capped at 10,000 characters. [2]

## Hook security
- Review every hook before adding it: command hooks run shell commands with your full user permissions. [2]
- Validate inputs, quote variables, block `..` path traversal, use absolute paths or `${CLAUDE_PROJECT_DIR}` (exec form with `args`), and skip sensitive files. [2]
- Restrict HTTP hooks with `allowedHttpHookUrls` and `httpHookAllowedEnvVars`, and centralise with `allowManagedHooksOnly`: this limits where data goes. [2]
- When running `claude -p` in a repository you did not write, use `--setting-sources user`, `--bare`, or `disableAllHooks`: `-p` and SDK runs trust the folder, so its hooks run. [2][5]

## Permissions
- Know the order: deny, then ask, then allow, first match wins: an allow rule cannot carve an exception out of a deny. [5]
- Protect secrets with `Read(...)` deny rules: they hold in every mode, and a Read deny also blocks Edit and Write. `.claudeignore` has no effect. [1][5]
- Do not rely on Bash argument patterns as a security boundary: full paths, `sh -c` and variables evade them; pair them with the sandbox or a `PreToolUse` hook. [5]
- Remember that compound commands need every part allowed, while a deny or ask rule fires on any part. [5]
- Fit the mode to the risk: default, `acceptEdits`, `plan`, `auto` (the default in terminal since v2.1.283), `dontAsk` for CI, and `bypassPermissions` only in isolated containers, since it offers no protection against prompt injection. [1][6]
- Treat auto mode as a classifier, not a guarantee: limits stated in chat can be lost at compaction, so lasting "never" rules belong in deny rules. [1][6]
- Lock risky modes in managed settings (`disableBypassPermissionsMode`, `disableAutoMode`): organisation policy should not depend on users. [5][6]

## Sandboxing
- Turn on the sandbox (`/sandbox`) as a second layer: it is enforced by the operating system, so it holds even if an injection gets past Claude's judgment. [5][7]
- On native Windows, commands are not sandboxed; use WSL2 for sandboxing. [7]
- For strict enforcement, set `allowUnsandboxedCommands: false` and `failIfUnavailable: true`, ideally in managed settings: this removes the retry-outside escape hatch. [1][7]
- Keep `excludedCommands` narrow and avoid weakening flags: each is a security trade-off. [7]
- Add `denyRead` rules for `~/.ssh` and cloud keys: the network allowlist starts empty, but reads default to almost the whole machine. [7]

## Settings
- Know the precedence, highest first: managed, then `--settings`, then `.claude/settings.local.json`, then `.claude/settings.json`, then `~/.claude/settings.json`. Lists such as `permissions.allow` merge across scopes. [4]
- Commit team rules to `.claude/settings.json`, keep personal overrides in `settings.local.json`, and put security policy in managed settings: only managed settings cannot be overridden. [1][4]
- Note that a project's allow rules wait for workspace trust while its deny and ask rules apply at once: a repository cannot grant itself power. [4][5]
- Project files cannot set `auto` or `bypassPermissions` as the default mode. [4]
- Add `$schema` and check loaded sources with `/status`: settings files are strict JSON. [4]
- Audit settings changes with `ConfigChange` hooks, review rules with `/permissions`, and monitor with OpenTelemetry. [8]

## Sources (all fetched 2026-11-27)
1. https://code.claude.com/docs/en/best-practices
2. https://code.claude.com/docs/en/hooks (partly read)
3. https://code.claude.com/docs/en/hooks-guide
4. https://code.claude.com/docs/en/settings
5. https://code.claude.com/docs/en/permissions
6. https://code.claude.com/docs/en/permission-modes (partly read)
7. https://code.claude.com/docs/en/sandboxing (partly read)
8. https://code.claude.com/docs/en/security
