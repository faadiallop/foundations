Last refreshed: 2026-11-27

# Designing Claude Code Plugins and Marketplaces

## Changed since last refresh
- First version of this file; there was no earlier refresh to compare against.

## When to make a plugin
- Keep standalone `.claude/` config while it serves one person or one project; make a plugin to share, reuse or version: plugins add namespacing and packaging overhead. [1][2]
- Keep components lean: an enabled plugin costs context every turn (descriptions of skills, agents and commands), and its hooks and MCP servers run in every session. [1]

## Manifest (`.claude-plugin/plugin.json`)
- Put only `plugin.json` in `.claude-plugin/`, and every component at the plugin root: components inside `.claude-plugin/` do not load. [2][3]
- Treat `name` as required, kebab-case and permanent, and use `displayName` for the visible label: components are namespaced `name:component`, so a rename breaks installs. [3][8][10]
- Do not use names that pass as Anthropic's (`claude-`, `anthropic-`, `cc-plugin-` prefixes, or "official"): the validator rejects them. [3]
- Fill in `description`, `author`, `homepage`, `repository`, `license` and `keywords`, and add a README: the validator warns when they are missing, and users see them in `/plugin`. [3][8]
- Make component paths relative, starting with `./`, inside the root: paths with `..` fail. [3]
- Know how manifest keys combine with default folders: `commands`, `agents` and `outputStyles` replace the folder; `skills` adds to it; `hooks`, `mcpServers` and `lspServers` merge. Setting a replacing key silently ignores the default folder. [3]
- Declare compatibility with `engines.claude-code` (semver, v2.1.323+), required plugins with `dependencies`, and outbound hosts with `network.hosts`: this makes requirements explicit. [3][8]

## Components
- Write new work as `skills/<name>/SKILL.md`, not `commands/`: commands are the older format, and skills can carry supporting files. [2][3][4]
- Put plugin-wide instructions in a skill: a root `CLAUDE.md` in a plugin is not loaded. [3][4]
- Use hooks, not skills, for rules that must always hold: hooks fire on events whenever the plugin is on. [4]
- Plugin agents ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt` in their frontmatter, so declare those at plugin level. [4]
- In hooks, prefer exec form (`args`) or quote `"${CLAUDE_PLUGIN_ROOT}"`, keep matchers narrow, and match plugin MCP tools as `mcp__plugin_<plugin>_<server>__<tool>`: paths may contain spaces, and hooks run often. [3][4]
- Reference bundled files through `${CLAUDE_PLUGIN_ROOT}` and keep state in `${CLAUDE_PLUGIN_DATA}`: the root path changes on every update. [3][4]
- Collect secrets through `userConfig` with `sensitive: true`, and never put `${user_config.*}` into shell-form hooks: secrets then go to secure storage and avoid shell re-parsing. [3][4]
- Keep executables in `scripts/`, not a top-level `bin/`, if the plugin should install on claude.ai or Cowork: those surfaces reject `bin/`. [3][7]
- Send language-server logs to stderr: stdout is for the protocol only. [4]

## Testing
- Develop with `--plugin-dir` and `/reload-plugins`, and scaffold with `claude plugin init`: this gives a fast loop without a marketplace. [2]
- Run `claude plugin validate --strict` in CI: it is the authoritative check, and `--strict` fails on warnings. [3][8]
- Run `claude plugin eval` before every release, grading both the result and the process (for example `tool_used: Skill`) against a baseline without the plugin: loading cleanly does not prove the plugin changes behaviour. [2][8][9]
- Install from a local marketplace before release: validation and install catch different errors. [5][8]

## Marketplace (`marketplace.json`)
- Include `name`, `owner.name` and `plugins`, each entry with `name` and `source`, plus a `description`. [5][6]
- Choose a distinctive marketplace name: a user can register only one marketplace per name. [5][6][7]
- Write relative sources from the marketplace root (`./plugins/x`), never with `..`, and keep each entry's `name` identical to its `plugin.json`: these are the most common install failures. [5][6]
- Pick the source type by where the files live (relative path, `github`, `git-subdir`, `url`, `npm`, `archive` with `sha256`), and use object sources when the marketplace is served from a bare URL. [5][6][7]
- Leave `strict` at its default (true) so `plugin.json` stays authoritative: declaring components in both places causes conflicts. [3][6]
- Keep plugin files out of Git LFS: clones do not fetch LFS content. [5][7]

## Versioning and distribution
- Either bump `version` on every release or omit it so that the commit SHA is the version, and never set it in both the manifest and the marketplace entry: an unchanged version means users never receive updates. [7][8]
- Pin entries with `ref` or `sha`, and run release channels as separate marketplaces on different refs: this gives control over reviewed commits. [6][7]
- Avoid renames; if one is unavoidable, add an append-only `renames` map: existing installs then migrate instead of breaking. [7][8][10]
- Tag releases `{name}--v{version}` (`claude plugin tag`) when others depend on version ranges. [7][8]
- Keep tokens out of `marketplace.json`; private repos rely on users' git credentials. Auto-update is off by default. [7]
- Treat plugins as code that runs with the user's privileges, and review them before installing. [1][10]
- Submit third-party plugins through the claude.ai developer portal: the official plugins repo no longer accepts PRs. [8][10]

## Sources (all fetched 2026-11-27)
1. https://code.claude.com/docs/en/plugins
2. https://code.claude.com/docs/en/plugins/create.md
3. https://code.claude.com/docs/en/plugins-reference
4. https://code.claude.com/docs/en/plugins/components.md
5. https://code.claude.com/docs/en/plugin-marketplaces
6. https://code.claude.com/docs/en/plugins/marketplace-reference.md
7. https://code.claude.com/docs/en/plugins/host-marketplace.md
8. https://code.claude.com/docs/en/plugins/publish.md
9. https://code.claude.com/docs/en/plugin-evals.md (only partly read)
10. https://github.com/anthropics/claude-plugins-official
