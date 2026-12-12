Last refreshed: 2026-12-12

Seats: Anthropic; Microsoft; JetBrains

# Designing Claude Code Plugins and Marketplaces

Scope: Claude Code plugins (skills, agents, hooks, MCP and LSP servers, monitors and commands packed to be shared) and the marketplaces that list them. Scale it to the plugin: a small personal plugin needs a valid manifest, lean components and one install test, not a release pipeline. Each point ends with who holds it: two or more seats make a rule; one witness is marked; a fact about Claude Code comes from Anthropic's own documents and is marked as a platform fact. Anthropic makes Claude Code. Microsoft (Visual Studio Code extensions) and JetBrains (IntelliJ Platform plugins and JetBrains Marketplace) run two other large plugin systems for developer tools, so where they agree with Anthropic a point is a general rule of shipping code into another's host. Skills inside a plugin: see `skills.md`; hooks and settings: `hooks-and-settings.md`; MCP servers: `mcp.md`.

## When to make a plugin
- Keep configuration for one person or one project as standalone files in `.claude/`; make a plugin when it is to be shared, reused across projects or released in versions. (platform: Anthropic)
- Use only the host's documented, stable interfaces, never internal or undocumented ones. Reason: those change without notice and break the plugin. (Microsoft, JetBrains)
- Make the plugin useful from the first install, with sensible defaults. Reason: a plugin that needs setup before it helps is left unused. (one witness: JetBrains)

## Manifest (`.claude-plugin/plugin.json`)
- The manifest is optional: without it, components load from the standard folders and the name comes from the marketplace entry or the folder. `name` is the only required key. (platform: Anthropic)
- `.claude-plugin/` holds only `plugin.json`; every component folder sits at the plugin root. (platform: Anthropic)
- Choose a permanent identifier at the first release and never change it; change the display name instead. Reason: installs, settings and dependencies are recorded under it. (Anthropic, Microsoft, JetBrains)
- Names are kebab-case. The prefixes `claude-`, `anthropic-`, `anthropics-` and `cc-plugin-`, and "official" beside claude or anthropic, are errors; the whole word claude elsewhere warns. (platform: Anthropic)
- Describe the plugin clearly and name who made it, so users can judge it before installing. (Anthropic, Microsoft, JetBrains)
- Before publishing, fill the description, author, homepage and repository, and ship a README. (platform: Anthropic)
- Ship a license. (Microsoft, JetBrains)
- Write the description plainly, with no claim a user cannot check and no marketing adjectives. (one witness: JetBrains)
- Keep change notes for every release. (Microsoft, JetBrains)
- Declare the host versions the plugin works on, so a host without the interfaces it needs does not install it. (Anthropic, Microsoft, JetBrains)
- `engines.claude-code` needs Claude Code v2.1.323 or later, and v2.0.15 to v2.1.75 reject a manifest that has it. (platform: Anthropic)
- Leave the upper host version open unless a new release is built for each major host version. Reason: a cap blocks the plugin on hosts that would run it, and can be set later. (one witness: JetBrains)
- Declare every dependency on another plugin in the manifest. (Anthropic, Microsoft, JetBrains)
- Make a dependency optional where the plugin can work without it. (one witness: JetBrains)
- Paths start with `./`, stay inside the plugin root and must exist; `..` is an error and backslashes fail on macOS and Linux. (platform: Anthropic)
- How keys combine with the default folders: commands, agents, output styles, workflows, themes and monitors replace them; skills adds; hooks, MCP and LSP servers merge. (platform: Anthropic)
- Unknown top-level keys are dropped with a warning; unknown keys inside `userConfig`, `channels`, `lspServers` or `monitors` stop the plugin loading. (platform: Anthropic)
- `network.hosts` lists the hosts the plugin reaches, for information only: it neither allows nor blocks them. (platform: Anthropic)
- Changing `defaultEnabled` in a later release does not change users who already installed. (platform: Anthropic)

## Components
- Write new work as skills, not commands; commands are the older format. (platform: Anthropic)
- Put instructions for the whole plugin in a skill: a `CLAUDE.md` at the plugin root is not loaded. (platform: Anthropic)
- Use a hook, not a skill, for a rule that must hold every time. (platform: Anthropic)
- Plugin agents ignore `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`. (platform: Anthropic)
- A plugin hook fires on its event in every session while the plugin is enabled, so narrow its matcher; hooks carry no name prefix, so a copy in settings runs twice. (platform: Anthropic)
- In a shell-form hook, wrap `"${CLAUDE_PLUGIN_ROOT}"` in double quotes so a path with spaces stays one word, or pass paths by exec-form `args`, which need no quoting. (platform: Anthropic)
- A plugin's MCP tools are named `mcp__plugin_<plugin>_<server>__<tool>`; match them by that name. (platform: Anthropic)
- Reach the plugin's files through `${CLAUDE_PLUGIN_ROOT}`, which changes with each version, and keep state in `${CLAUDE_PLUGIN_DATA}`, which is deleted at the last uninstall unless kept. (platform: Anthropic)
- Ask for secrets through `userConfig` with `sensitive: true`, which keeps them in the credential store. `${user_config.*}` is rejected in shell-form hooks, monitors and MCP `headersHelper`; pass it by exec-form `args` or `CLAUDE_PLUGIN_OPTION_<KEY>`. (platform: Anthropic)
- Put executables in `scripts/` and call them by `${CLAUDE_PLUGIN_ROOT}/scripts/`: `bin/` joins the Bash PATH after the user's own, and claude.ai and Cowork reject a top-level `bin/`. (platform: Anthropic)
- An LSP server writes only protocol to stdout and its logs to stderr; the plugin does not install the server's binary, and an official code-intelligence plugin is preferred where one exists. (platform: Anthropic)
- Monitors run with the user's full permissions outside the sandbox, and do not run under `-p`. (platform: Anthropic)
- Node dependencies install by themselves only with `package.json` and a supported lockfile; install scripts do not run, and registry packages are pinned exactly. (platform: Anthropic)

## Testing
- Load a plugin under work with `--plugin-dir` (a folder or zip, repeatable) and pick up edits with `/reload-plugins`; `claude plugin init` scaffolds one. (platform: Anthropic)
- Debug in this order: `claude plugin validate`, `/reload-plugins`, the Errors tab of `/plugin`, then `claude plugin list`. (platform: Anthropic)
- Run the host's own checks on every build in CI, and publish only from a build that passed. Reason: the host's rules are the measure the release is judged by. (Anthropic, Microsoft, JetBrains)
- `claude plugin validate` is the authority on the manifest, and `--strict` turns its warnings into failures; leave out `--strict` if the plugin omits `version`. (platform: Anthropic)
- Before release, install the built package as a user would, into a clean host: in Claude Code, from a local marketplace. Reason: validating and installing catch different faults. (Anthropic, Microsoft, JetBrains)
- Test the plugin's code inside the real host, not against mocks of it. (Microsoft, JetBrains)
- Run the tests on every operating system the plugin supports. (one witness: Microsoft)
- Test what the plugin does to Claude with `claude plugin eval` before release: realistic prompts, three runs by default, against a baseline without the plugin. (platform: Anthropic)
- Grade both result and process: one grader on the outcome and one on the path, such as `tool_used: Skill`; use the free graders (regex, tool_used, tool_order, file_exists) before a paid judge. (platform: Anthropic)
- In CI, pin the model and the judge model and set a threshold; every eval run is a real model call. (platform: Anthropic)

## Marketplace (`marketplace.json`)
- A marketplace needs `name`, `owner.name` and `plugins`, each entry with `name` and `source`; a missing description is warned. (platform: Anthropic)
- Give the marketplace a distinctive name: a user holds one marketplace per name, and some names are reserved. (platform: Anthropic)
- Relative sources start with `./` from the marketplace root and never use `..`; an entry's name must equal its plugin's manifest name. These are the most common failures. (platform: Anthropic)
- Choose the source type by where the files live: relative, github, git-subdir, url, npm, command, or an archive over https pinned by sha256. A marketplace served from a bare URL cannot use relative sources. (platform: Anthropic)
- Pin a source to a `ref` or `sha` where users need a fixed build; a marketplace can itself be pinned by full SHA from v2.1.324. (platform: Anthropic)
- Leave `strict` at its default of true, so `plugin.json` is the authority; `strict: false` with components in the entry as well is a conflict. (platform: Anthropic)
- Keep plugin files out of Git LFS, which is not fetched. Symlinks inside a plugin are kept, those within the marketplace are followed, and those outside are skipped. (platform: Anthropic)

## Versioning and distribution
- Give every release a new version number: a marketplace refuses the same version twice. (Microsoft, JetBrains)
- In Claude Code a set `version` holds users on it until it changes, so bump it every release or leave it out in a git-hosted marketplace, where each commit is a version. The manifest's version beats the entry's: set it in one place. (platform: Anthropic)
- Send test builds through a separate channel to a smaller group before release: in Claude Code, a second marketplace with another name on another ref. (Anthropic, Microsoft, JetBrains)
- Tag releases `{name}--v{version}` with `claude plugin tag` when others depend on version ranges, and keep a compatible release among the five highest tags. (platform: Anthropic)
- When retiring or replacing a plugin, take the course that leaves users a way forward rather than a broken install. (Anthropic, Microsoft)
- Never rename a published plugin; if it must be, add to the append-only `renames` map. To retire one, remove its entry, map its name to null and, to uninstall copies, set `forceRemoveDeletedPlugins`; there is no deprecation state. (platform: Anthropic)
- Keep tokens and keys out of the repository and the manifest: use the CI's secret store or the user's own credentials. (Anthropic, Microsoft, JetBrains)
- A private marketplace is reached with the user's git credentials; there is no token field. (platform: Anthropic)
- Auto-update is off by default for third-party marketplaces and on for the official one. (platform: Anthropic)
- Submit to Anthropic's directory through the developer portal on claude.ai, which needs a paid plan and applies rules beyond the CLI's. (platform: Anthropic)

## Security and trust
- An installed plugin runs with the user's own rights over files, network and processes, so it is reviewed before it is trusted: by the marketplace before listing and by the user before install. (Anthropic, Microsoft, JetBrains)
- Plugin hooks, monitors and servers run outside the sandbox and the permission rules; before installing, read the hooks, `.mcp.json` and `bin/`, with `claude plugin details` for the inventory. Auto-update can change what was reviewed. (platform: Anthropic)
- Packages are signed, and the signature is checked before install, so a change made after the build is caught. (Microsoft, JetBrains)
- Collect telemetry or personal data only with the user's consent, as little as the work needs, honouring the host's telemetry setting. (Microsoft, JetBrains)

## Reducing cost without losing quality
- Do work only when the user needs it, never at every start. Reason: a plugin's standing cost falls on every session, used or not. (Anthropic, Microsoft, JetBrains)
- The names, descriptions and when_to_use of a plugin's skills, agents and commands load in every session; `claude plugin details` shows the projected tokens. Shorten descriptions or split the plugin to lower it. (platform: Anthropic)
- After trimming a description, check that the skill still triggers with a `tool_used: Skill` grader. (platform: Anthropic)
- Ship only what runs: leave tests, sources and development files out of the package, and keep its size small. (Microsoft, JetBrains)
- Find unused components with "Not used recently" (14 days or 10 sessions), `/usage` and `/skill-doctor`, and remove them. (platform: Anthropic)
- Keep quick eval suites in CI to the free graders, and cap spend with `--max-cost-usd`. (platform: Anthropic)

## Rulings
- Microsoft and JetBrains require a version number on every release; Anthropic lets a git-hosted plugin leave it out so each commit is a version. For a Claude Code plugin both hold; set one when others pin to it or depend on a range. Ground: step 2, the platform's owner on a fact about its platform.
- JetBrains says test with real components, not mocks; Anthropic's evals substitute mocks for a plugin's MCP servers. Both stand: test the plugin's code inside the real host, and mock outside services only in an eval of what the plugin does to Claude. Ground: they cover different work, so the earlier steps leave no conflict.

## Changed since last refresh
- Rebuilt on three seats, pages fetched 2026-12-12 as raw text. The seats were chosen by an agent; none is locked.
- Headings kept: When to make a plugin; Manifest (`.claude-plugin/plugin.json`); Components; Testing; Marketplace (`marketplace.json`); Versioning and distribution. Added: Security and trust; Reducing cost without losing quality; Rulings. The heading "Sources (all fetched 2026-11-27)" is now "Sources", with a date on each line.
- Challenge (JetBrains, judged the weakest, against Mozilla's Firefox Extension Workshop, then Google's Chrome extension documentation): both challengers' sites were refused to this session, so neither met a seat's first condition, writing an agent can fetch. No judge could weigh them, and JetBrains stays. The Scripture judge read JetBrains alone and found it accords: every version proved before release, no listing that praises itself, no data taken without consent.
- Why each seat sits: Anthropic, as the platform's owner. Microsoft and JetBrains, on their reasons: their publishing and approval pages name the failure each rule prevents, and they are independent of Anthropic and of each other.
- Dropped, with reason: the claim that Anthropic's official plugins repository no longer accepts pull requests, with that repository as a source (it is on GitHub, which this rebuild did not read; the developer portal point stays, on Anthropic's publish page). `keywords` from the list of fields to fill (Anthropic's publish checklist does not ask for it; the manifest reference lists it only as a discovery field).
- Not read: Anthropic's troubleshooting and discover-plugins pages, and the early sections of its loading page; VS Code's remote extensions page.

## Sources
1. https://code.claude.com/docs/en/plugins (fetched 2026-12-12)
2. https://code.claude.com/docs/en/plugins/create (fetched 2026-12-12)
3. https://code.claude.com/docs/en/plugins/components (fetched 2026-12-12)
4. https://code.claude.com/docs/en/plugins/manifest-reference (fetched 2026-12-12)
5. https://code.claude.com/docs/en/plugins/create-marketplace (fetched 2026-12-12)
6. https://code.claude.com/docs/en/plugins/marketplace-reference (fetched 2026-12-12)
7. https://code.claude.com/docs/en/plugins/host-marketplace (fetched 2026-12-12)
8. https://code.claude.com/docs/en/plugins/publish (fetched 2026-12-12)
9. https://code.claude.com/docs/en/plugin-evals (fetched 2026-12-12)
10. https://code.claude.com/docs/en/plugins/security (fetched 2026-12-12)
11. https://code.claude.com/docs/en/plugins/measure (fetched 2026-12-12)
12. https://code.claude.com/docs/en/plugins/loading (fetched 2026-12-12)
13. https://code.visualstudio.com/api/working-with-extensions/publishing-extension (fetched 2026-12-12)
14. https://code.visualstudio.com/api/working-with-extensions/bundling-extension (fetched 2026-12-12)
15. https://code.visualstudio.com/api/working-with-extensions/testing-extension (fetched 2026-12-12)
16. https://code.visualstudio.com/api/working-with-extensions/continuous-integration (fetched 2026-12-12)
17. https://code.visualstudio.com/api/references/activation-events (fetched 2026-12-12)
18. https://code.visualstudio.com/api/references/extension-manifest (fetched 2026-12-12)
19. https://code.visualstudio.com/api/extension-capabilities/overview (fetched 2026-12-12)
20. https://code.visualstudio.com/api/advanced-topics/extension-host (fetched 2026-12-12)
21. https://code.visualstudio.com/docs/configure/extensions/extension-runtime-security (fetched 2026-12-12)
22. https://code.visualstudio.com/api/extension-guides/telemetry (fetched 2026-12-12)
23. https://plugins.jetbrains.com/docs/intellij/publishing-plugin.html (fetched 2026-12-12)
24. https://plugins.jetbrains.com/docs/intellij/build-number-ranges.html (fetched 2026-12-12)
25. https://plugins.jetbrains.com/docs/intellij/plugin-configuration-file.html (fetched 2026-12-12)
26. https://plugins.jetbrains.com/docs/intellij/plugin-dependencies.html (fetched 2026-12-12)
27. https://plugins.jetbrains.com/docs/intellij/testing-plugins.html (fetched 2026-12-12)
28. https://plugins.jetbrains.com/docs/intellij/verifying-plugin-compatibility.html (fetched 2026-12-12)
29. https://plugins.jetbrains.com/docs/intellij/plugin-signing.html (fetched 2026-12-12)
30. https://plugins.jetbrains.com/docs/intellij/plugin-user-experience.html (fetched 2026-12-12)
31. https://plugins.jetbrains.com/docs/marketplace/best-practices-for-listing.html (fetched 2026-12-12)
32. https://plugins.jetbrains.com/docs/marketplace/jetbrains-marketplace-approval-guidelines.html (fetched 2026-12-12)
