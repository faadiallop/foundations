Last refreshed: 2026-12-12

Seats: Anthropic; pre-commit; Git

# Designing Claude Code Hooks, Permissions and Settings

Scope: Claude Code hooks, permission rules and modes, Bash sandboxing and settings files, with the principles they share with Git's own hooks and configuration and with the pre-commit framework. Each point ends with who holds it: two or more seats make a rule; one witness is marked; `platform: Anthropic` marks a fact about Claude Code that its owner settles. Anthropic owns the platform; pre-commit and the Git project stand beside it on what any hook or layered configuration must do. Scale it to the project: a personal repo needs a few deny rules and hooks, not managed policy. CLAUDE.md wording, agents and MCP servers have their own files.

## Choosing the layer
- Put a rule that must hold every time in a mechanism that runs by itself (a hook, a deny rule, a managed setting), not in a request the actor may judge not to apply. Reason: a request is weighed each time; a mechanism is not. (Anthropic, pre-commit, Git)
- Leave preferences to CLAUDE.md and delete a hook that only enforces one; every hook and deny rule sometimes misfires and needs upkeep, so keep the enforced set small. (one witness: Anthropic)
- Make each check pass or fail: a hook that only warns is noise, and a policy hook must use the exit that blocks. (Anthropic, pre-commit)
- Only a hook that runs before an action can stop it; a hook that runs after can report or notify, never undo. (Anthropic, pre-commit, Git)
- Keep the last word where the actor cannot skip it (the server, CI, a protected branch), and use local hooks to warn early; local hooks can be bypassed with `--no-verify` and are not copied on clone. (Anthropic, pre-commit, Git)
- Give Claude a pass/fail check it can run (tests, typecheck, lint), and enforce it with a `Stop` hook that exits 2 until the check passes. (platform: Anthropic)

## Hook design
- Choose the event on purpose: `PreToolUse` can block a call; `PostToolUse` runs after the tool and can only report to Claude. (platform: Anthropic)
- For real enforcement use `command`, `http` or `mcp_tool` handlers; `prompt` and `agent` handlers ask another model to judge, and agent hooks are experimental. (platform: Anthropic)
- A failing check exits with the code that blocks and writes its reason to stderr: exit 2 in Claude Code, any nonzero exit in Git and pre-commit. In Claude Code other nonzero codes are non-blocking errors. (Anthropic, pre-commit, Git)
- Add `"onFailure": "block"` to a policy hook (v2.1.295 or later; v2.1.328 for `mcp_tool`): by default a hook that crashes or times out lets the action through, so a stalled hook is no gate. (platform: Anthropic)
- Per hook, use exit codes or exit 0 with JSON, not both; print only the JSON object to stdout, build it with a JSON tool rather than string joins, and put decisions in `hookSpecificOutput`, since a misplaced field is ignored without warning. (platform: Anthropic)
- `PreToolUse` decisions are allow, ask, deny and defer; when several hooks answer, the most restrictive wins, in the order deny, defer, ask, allow. (platform: Anthropic)
- Write matchers as plain names or `|` lists for exact matches; any other character makes an unanchored regex (`Edit.*` also matches NotebookEdit, so write `^Edit$`), matching is case-sensitive, and MCP tools match as `mcp__<server>__<tool>`. (platform: Anthropic)
- A matcher on `Edit|Write` misses files changed through Bash; to guard the working tree, also match Bash, use `FileChanged`, or scan the tree in a `Stop` hook. (platform: Anthropic)
- Keep hooks fast, since the person or the agent waits for them; move long work to a background or async job, which cannot block. (Anthropic, pre-commit, Git)
- Default timeouts are 600 seconds for command, HTTP and MCP hooks (30 for `UserPromptSubmit`), 30 for prompt hooks and 60 for agent hooks. (platform: Anthropic)
- Do not depend on the order of hooks that may run together: Claude Code runs one event's hooks in parallel, so one hook's deny cannot stop another's side effects, and two hooks must not rewrite the same tool input. (Anthropic, Git)
- In a `Stop` hook, check `stop_hook_active`; Claude Code ends the turn after 8 blocks in a row whatever the hook says. (platform: Anthropic)
- Write `additionalContext` as plain facts, not commands, within 10,000 characters; past that the text goes to a file Claude is not asked to read, and standing instructions belong in CLAUDE.md. (platform: Anthropic)
- Test a hook by itself before relying on it: feed it sample input, or try its repository before adding it. (Anthropic, pre-commit)

## Hook security
- Treat hook code and hook configuration as programs that run with your rights: review them before they run, and do not run hooks from a repository you do not trust. (Anthropic, pre-commit, Git)
- Pin hook sources to an immutable tag or commit and update them on purpose; pre-commit offers no unpinned latest version. (one witness: pre-commit)
- In hook scripts, validate input, quote variables, block `..` in paths, use absolute paths or `${CLAUDE_PROJECT_DIR}` (exec form with `args` needs no quoting), and skip `.env`, `.git` and key files. (platform: Anthropic)
- Interactive sessions hold back hooks until workspace trust is accepted, but `claude -p` and the SDK treat the folder as trusted; before `-p` in a repo you did not write, use `--setting-sources user`, `--bare`, or `--settings '{"disableAllHooks": true}'`, since the project can turn hooks back on over a user-level `disableAllHooks`. (platform: Anthropic)
- Limit HTTP hooks with `allowedHttpHookUrls` and `httpHookAllowedEnvVars`, and set `allowManagedHooksOnly` where only the organization's hooks should run; `disableAllHooks` outside managed settings cannot turn managed hooks off. (platform: Anthropic)
- Claude Code treats `.git`, `.husky`, `.claude`, `.pre-commit-config.yaml` and lefthook files as protected paths, and a sandboxed command that plants files in `.git` can make Git run programs outside the sandbox later; block writes to `.git` where that matters. (platform: Anthropic)

## Permissions
- Rules are checked deny, then ask, then allow, and the first match wins; specificity does not change the order, and a deny at any level cannot be allowed at another. (platform: Anthropic)
- Give sensitive repositories their own stricter permission settings, and audit the rules regularly with `/permissions`. (one witness: Anthropic)
- Bash argument patterns are not a security boundary (`/usr/bin/curl`, `sh -c` and `git -C` slip past them); enforce with the sandbox or a `PreToolUse` hook, and put `*` after the subcommand, since `Bash(git *)` allows every git command. (platform: Anthropic)
- A compound command runs only if every part is allowed, and a deny or ask fires on any part, command substitutions and subshells included. (platform: Anthropic)
- Hide secrets with Read deny rules such as `Read(./.env)`: they hold in every mode and also block Edit and Write; `.claudeignore` does nothing, and Bash can still read the file unless the sandbox hides it. (platform: Anthropic)
- In a rule, `/path` is relative to the settings file's source and `//path` is absolute; a WebFetch deny does not stop `curl` unless the sandbox enforces the host list. (platform: Anthropic)
- Fit the mode to the risk: Manual (`default`) for sensitive or unfamiliar code, `acceptEdits` when reviewing diffs afterwards, `plan` to explore, `auto` (the built-in start mode from v2.1.283) for long tasks whose direction you trust, `dontAsk` for CI with pre-approved tools, and `bypassPermissions` only in isolated containers or VMs, never as root. (platform: Anthropic)
- Auto mode's classifier can be wrong, and a boundary stated in chat is lost if compaction removes it; write each "never" as a deny rule or a hook. (platform: Anthropic)
- Deny rules block in every mode, `bypassPermissions` included; allow rules do nothing there, and no allow rule or hook approves a recognized `rm` of a critical path. (platform: Anthropic)
- Hooks tighten and do not loosen: a hook's allow does not get past a deny or ask rule, a hook's deny holds even in `bypassPermissions`, and an allow rule plus a `PreToolUse` hook that rejects named commands is a sound pattern. Without managed settings, a mod can still approve a call a hook blocked. (platform: Anthropic)
- Lock risky modes from managed settings with `disableBypassPermissionsMode` and `disableAutoMode` set to "disable". (platform: Anthropic)
- Before an unattended run, settle what it may touch and what stops it: `--allowedTools`, `--permission-mode dontAsk`, and a branch rule the run cannot bypass. (platform: Anthropic)

## Sandboxing
- Turn on the Bash sandbox (`/sandbox`) as a second layer: the operating system limits where commands write and which hosts they reach. It is not a security boundary, since whoever chooses the commands can get round it; to contain Claude Code itself, run it in a container or VM. (platform: Anthropic)
- The sandbox runs on macOS, Linux and WSL2; native Windows needs WSL2. (platform: Anthropic)
- It covers Bash, PowerShell, Monitor and their child processes; Read, Edit, Write, WebFetch, command hooks and local MCP servers run outside it and need permission rules or managed controls. (platform: Anthropic)
- For a strict sandbox set `allowUnsandboxedCommands` to false (no unsandboxed retry) and `failIfUnavailable` to true (refuse to start without it). (platform: Anthropic)
- Keep `excludedCommands` and `allowWrite` narrow, and keep allowed write folders off `$PATH` and away from shell startup files, since a program written there can later run outside the sandbox. (platform: Anthropic)
- Reads reach most of the machine by default: deny credential files and variables in `sandbox.credentials` (from v2.1.341 common ones such as `~/.ssh` and `~/.aws` are hidden), and set `blockReadsOutsideWorkingDirectories` where needed. (platform: Anthropic)
- The network allowlist starts empty, but the permission mode decides on hosts not listed; set `strictAllowlist` to refuse them, and allow only narrow hosts, since a command can send what it reads to any allowed host. (platform: Anthropic)

## Settings
- Layer configuration from broad to narrow and let the narrower scope win a single value. (Anthropic, pre-commit, Git)
- List values from every scope combine rather than replace each other. (Anthropic, Git)
- Claude Code's precedence is managed, then command line (`--settings`), then local, then shared project, then user. (platform: Anthropic)
- Honor security-sensitive settings only from scopes the person or the administrator controls, so a repository can tighten them but not loosen them. (Anthropic, Git)
- In Claude Code, project allow rules, `additionalDirectories` and most `env` wait for workspace trust while deny and ask rules apply at once; a project file cannot start a session in `auto` or `bypassPermissions`; a tracked `settings.local.json` counts as repo-supplied. (platform: Anthropic)
- Share hook configuration through version control so everyone runs the same checks. (Anthropic, pre-commit)
- Commit team rules in `.claude/settings.json`, keep personal overrides in `settings.local.json`, and put security policy in managed settings, the one scope users cannot override. (platform: Anthropic)
- Check configuration before trusting it: `git config` fails on an invalid file and pre-commit has `validate-config`; Claude Code reads strict JSON, so use `$schema`, `/status` and `claude doctor`. (Anthropic, pre-commit, Git)
- Skip one check narrowly rather than all hooks: pre-commit's `SKIP` names one hook where `--no-verify` skips them all, and Git's `hook.<name>.enabled` turns off one hook while an empty `core.hooksPath` is for experts on one command. (pre-commit, Git)
- Audit settings with `/permissions`, the setting sources in `/status`, `ConfigChange` hooks that log or block edits, and OpenTelemetry. (platform: Anthropic)

## Reducing cost without losing quality
- Use a permission rule where one can express the check, and a hook only where it cannot; a hook's `if` field is best-effort, and the permission system is the place to enforce allow and deny. (platform: Anthropic)
- Prefer a command hook to a prompt or agent hook where a script can decide, since those ask another model on every event. (platform: Anthropic)
- Check only what is being committed, not the whole working tree, on each commit; it is faster and avoids false results from unstaged work, and the whole tree can run in CI. (pre-commit, Git)
- Pin hook versions so their environments can be cached and reused. (one witness: pre-commit)
- Cap unattended runs with `--max-turns` or `--max-budget-usd`. (platform: Anthropic)
- Let routine safe commands run through allow rules or the sandbox's auto-allow, and keep ask rules for the risky ones. (platform: Anthropic)

## Rulings
- Where the final check lives: Anthropic gates the agent's tool calls on the machine with hooks and deny rules; Git and pre-commit warn that local hooks can be skipped and put policy on the server or in CI. Ruled: gate tool calls locally, and keep the last word on the shared branch in CI or a branch rule the agent cannot change. Ground: step 3, all three seats keep the server or CI as the backstop, and Anthropic asks for a branch rule the task cannot bypass.
- A hook that crashes or times out: Git and pre-commit stop the action on any nonzero exit; Claude Code lets it through unless `onFailure` is "block". Ruled: in Claude Code set `onFailure` to "block" on policy hooks and block with exit 2. Ground: step 2, the platform owner settles how its own hooks fail.
- The sandbox against prompt injection: the last version said the sandbox holds even when injection gets past Claude's judgment; Anthropic now says it is not a security boundary. Ruled: use it as a second layer and contain untrusted work in a container or VM. Ground: step 2, the platform owner on a platform fact.
- Turning hooks off: Claude Code offers only `disableAllHooks`; pre-commit and Git skip one hook at a time. Ruled: narrow or remove the one hook, and turn all off only for a `-p` run in a repo you did not write. Ground: step 3, two seats hold the narrow skip and the platform does not oppose it.

## Changed since last refresh
- Rebuilt on three seats chosen by an agent: Anthropic, pre-commit and Git. Every page was fetched again on 2026-12-12, and each point now names who holds it in place of numbered citations.
- Why each seat sits: Anthropic owns the platform and settles its facts; pre-commit writes the working rules of a hook framework (fast, pinned, staged files only, skip one hook); the Git project defines the hook model and layered configuration that Claude Code's hooks and settings echo.
- Challenge: pre-commit, the narrowest seat, was weighed against OWASP and lefthook; neither site could be read this session, so no judge found for a challenger and pre-commit stays.
- Headings kept: Choosing the layer, Hook design, Hook security, Permissions, Sandboxing, Settings. "Sources (all fetched 2026-11-27)" is now "Sources". Added: Scope, Reducing cost without losing quality, Rulings.
- Corrected: the sandbox is no longer said to hold against prompt injection; `disableAllHooks` for a `-p` run goes through `--settings`; credential reads are denied through `sandbox.credentials` rather than `denyRead`; `onFailure` for `mcp_tool` needs v2.1.328.
- Added: the shared principles (enforce in a mechanism, before-hooks only, block with a reason, a backstop in CI or on the server, untrusted repos, fast hooks, layered settings, narrow skips, checked config), protected paths, timeouts, sandbox coverage, network and write limits, unattended runs.
- Dropped: none.
- Not read in full: the per-event sections of the hooks reference other than Stop, parts of the permission-modes page (switching modes, classifier internals, critical-path details), and the git-config variables other than those on hooks, scopes and protected configuration.

## Sources
1. https://code.claude.com/docs/en/best-practices (fetched 2026-12-12)
2. https://code.claude.com/docs/en/hooks (fetched 2026-12-12, partly read)
3. https://code.claude.com/docs/en/hooks-guide (fetched 2026-12-12)
4. https://code.claude.com/docs/en/settings (fetched 2026-12-12)
5. https://code.claude.com/docs/en/permissions (fetched 2026-12-12)
6. https://code.claude.com/docs/en/permission-modes (fetched 2026-12-12, partly read)
7. https://code.claude.com/docs/en/sandboxing (fetched 2026-12-12)
8. https://code.claude.com/docs/en/sandbox-setup (fetched 2026-12-12)
9. https://code.claude.com/docs/en/sandbox-reference (fetched 2026-12-12)
10. https://code.claude.com/docs/en/sandbox-admin-config (fetched 2026-12-12)
11. https://code.claude.com/docs/en/security (fetched 2026-12-12)
12. https://pre-commit.com/ (fetched 2026-12-12)
13. https://git-scm.com/docs/githooks (fetched 2026-12-12)
14. https://git-scm.com/docs/git-hook (fetched 2026-12-12)
15. https://git-scm.com/docs/git-config (fetched 2026-12-12, partly read)
16. https://git-scm.com/book/en/v2/Customizing-Git-Git-Hooks (fetched 2026-12-12)
17. https://git-scm.com/book/en/v2/Customizing-Git-An-Example-Git-Enforced-Policy (fetched 2026-12-12)
