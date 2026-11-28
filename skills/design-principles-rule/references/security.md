Last refreshed: 2026-11-27

# Security design principles (application and infrastructure)

Scale to the project: a small site needs the basics below done well, not a compliance programme.
Where a source gives a number, it is quoted; otherwise the bullet is guidance.

## Know the current risk list (OWASP Top 10:2025)

Check designs and reviews against these ten, in OWASP's own names:
- A01:2025 Broken Access Control — still #1; now includes Server-Side Request Forgery (SSRF).
- A02:2025 Security Misconfiguration — rose from #5 to #2.
- A03:2025 Software Supply Chain Failures — widens 2021's "Vulnerable and Outdated Components".
- A04:2025 Cryptographic Failures
- A05:2025 Injection
- A06:2025 Insecure Design
- A07:2025 Authentication Failures
- A08:2025 Software or Data Integrity Failures
- A09:2025 Security Logging and Alerting Failures
- A10:2025 Mishandling of Exceptional Conditions — new in 2025.

## Design and access control

- Deny by default and check authorisation on the server for every request: broken access control is the top risk.
- Grant each user, service and token the least privilege it needs: limits the damage of any one compromise.
- Layer defences (input validation, authz, network limits, monitoring): one failed control should not mean breach.
- Threat-model new features at design time, briefly: insecure design cannot be fixed by perfect code.
- Treat outbound requests built from user input (URLs, hosts) as an access-control risk: SSRF now sits under A01.
- Fail closed and handle errors and exceptions explicitly; never leak stack traces to users: A10 covers this.

## Input, output and data

- Validate input on the server against an allow-list; use parameterised queries and safe APIs: stops injection.
- Encode output for its context (HTML, attribute, URL, JS): stops cross-site scripting.
- Use TLS for all traffic, and vetted libraries for crypto; never write your own: cryptographic failures are A04.
- Encrypt secrets and sensitive data with authenticated encryption (AES-256-GCM or ChaCha20-Poly1305): OWASP's stated choice.
- Never store encryption keys beside the data they protect, unless the keys are themselves encrypted: one leak should not expose both.

## Authentication and passwords (NIST SP 800-63B-4, OWASP cheat sheets)

- Prefer a managed identity service over building your own: less to get wrong (also Azure design principles).
- Require at least 15 characters for a password used alone, 8 when it is only part of MFA: NIST 800-63B-4 minimums.
- Accept at least 64 characters, spaces and Unicode: lets people use passphrases.
- Do not impose composition rules (must include a digit, symbol...): NIST says verifiers SHALL NOT.
- Do not force periodic password changes; force a change only on evidence of compromise: NIST SHALL NOT.
- Check new passwords against a blocklist of common, expected and breached passwords, including the service name and username: blocks the guessable ones.
- Allow password managers, autofill and paste: NIST SHALL allow; they lead to stronger passwords.
- Offer MFA, and a phishing-resistant option such as passkeys (FIDO2/WebAuthn): passwords are not phishing-resistant; NIST AAL2 requires offering one.
- Hash passwords with Argon2id (min 19 MiB memory, 2 iterations, parallelism 1); else scrypt; bcrypt (cost 10+) only for legacy; PBKDF2-HMAC-SHA256 600,000 iterations where FIPS-140 is required: OWASP Password Storage Cheat Sheet.
- Give the same response and timing for "no such user", "wrong password" and "locked": stops account enumeration.
- Rate-limit and lock out per account, not per IP, without letting lockout deny service to others: slows guessing safely.
- Re-authenticate before changing password or email or approving high-risk actions: protects hijacked sessions.

## Secrets management (OWASP Secrets Management Cheat Sheet)

- Never put secrets in source code, Dockerfiles or build logs; mask them in CI: repositories and logs leak.
- Keep secrets in one managed store with access control and audit (a cloud secret manager, or the host's encrypted settings on a small project): one place to rotate and revoke.
- Prefer short-lived, narrowly scoped credentials (e.g. CI OIDC tokens) over long-lived keys: a stolen short-lived token expires.
- Prefer injecting secrets via files or memory over environment variables where the platform allows: env vars leak through dumps and child processes. (This tightens the Twelve-Factor "config in env" rule for secrets.)
- Scan for secrets before commit and in CI, ideally with more than one tool: catches leaks before they spread.
- If a secret leaks: revoke it at once, rotate, then clean code and logs; deleting the commit is not enough: it may already be copied.
- Automate rotation where you can: manual rotation gets skipped.

## Supply chain and build integrity (SSDF, SLSA, Scorecard)

- Keep a lockfile and pin dependency versions; pin CI actions to a commit SHA: stops silent upstream changes (Scorecard "Pinned-Dependencies").
- Turn on automated dependency updates and vulnerability alerts: Scorecard "Dependency-Update-Tool" and "Vulnerabilities" checks.
- Give CI tokens read-only permissions by default and raise them per job: Scorecard "Token-Permissions".
- Avoid dangerous CI patterns such as running untrusted pull-request code with secrets: Scorecard "Dangerous-Workflow".
- Protect the main branch and require review before merge: Scorecard "Branch-Protection" and "Code-Review".
- Build releases on a hosted CI platform that produces signed provenance (SLSA Build L2); aim for L3 (isolated, hardened builds) for most releases: proves what was built from what.
- Do not commit binaries to the repository: unreviewable code (Scorecard "Binary-Artifacts").
- Add fewer, well-maintained dependencies: each one is code you now trust.
- Publish a SECURITY.md with a way to report vulnerabilities: Scorecard "Security-Policy"; CISA pledge goal.

## Secure development lifecycle (NIST SSDF SP 800-218 v1.1)

Organise practice under the four SSDF groups, at a scale that fits:
- Prepare the Organization (PO): define security requirements and roles up front, so they are designed in, not bolted on.
- Protect the Software (PS): guard code, builds and releases from tampering, and keep provenance.
- Produce Well-Secured Software (PW): design securely, reuse vetted components, review and test code, use secure defaults.
- Respond to Vulnerabilities (RV): find, fix and learn from vulnerabilities, including root-cause analysis.
- Use OWASP ASVS 5.0.0 (30 May 2025) as the checklist of testable requirements; cite requirements as `v5.0.0-<chapter>.<section>.<req>`: identifiers change between versions.
- Choose the ASVS level by risk: L1 for a baseline, L2 for apps handling sensitive data, L3 for critical systems (level descriptions from a secondary source, see Sources).

## Secure by default (CISA Secure by Design)

- Ship secure out of the box: MFA, logging and SSO available by default, not as paid add-ons.
- Never ship default passwords: CISA pledge goal.
- Eliminate whole classes of vulnerability (e.g. use memory-safe languages, safe query and templating APIs) rather than fixing bugs one by one.
- Make patching easy for users: the pledge asks for measurably higher patch uptake.
- Take ownership of customers' security outcomes and be transparent about vulnerabilities: CISA principles.

## Infrastructure and operations

- Harden configuration: remove default accounts, sample apps, debug modes and unused services: misconfiguration is now #2.
- Set security headers (CSP, HSTS, etc.) and secure cookie flags: cheap protection against common web attacks.
- Log security events (logins, access denials, admin changes) without logging secrets, and alert on them: A09 now names alerting, not only monitoring.
- Keep logs where an attacker on the app host cannot erase them: preserves evidence of intrusions (CISA pledge goal).
- Patch the OS, runtime and dependencies on a schedule: known vulnerabilities are the easiest way in.
- Back up data and test restores: ransomware and mistakes both need a recovery path.

## Changed since last refresh

First version of this file (no previous refresh).
Notable: OWASP Top 10:2025 replaced 2021 (release candidate 6 Nov 2025; final reported Jan 2026 by secondary sources); ASVS 5.0.0 (May 2025) replaced 4.0.3; NIST SP 800-63B-4 final July 2025 raised the single-factor password minimum to 15; SLSA spec at v1.2 with a new Source track.

## Sources

- https://top10.owasp.org/2025 (fetched 2026-11-27)
- https://top10.owasp.org/2025/0x00_2025-Introduction/ (fetched 2026-11-27)
- https://asvs.owasp.org/ (fetched 2026-11-27)
- https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html (fetched 2026-11-27)
- https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html (fetched 2026-11-27)
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (fetched 2026-11-27)
- https://pages.nist.gov/800-63-4/sp800-63b.html (fetched 2026-11-27)
- https://csrc.nist.gov/pubs/sp/800/63/b/4/final (fetched 2026-11-27)
- https://csrc.nist.gov/projects/ssdf (fetched 2026-11-27)
- https://slsa.dev/spec/ (fetched 2026-11-27)
- https://slsa.dev/spec/v1.2/build-track-basics (fetched 2026-11-27)
- https://scorecard.dev/ (fetched 2026-11-27)
- https://www.cisa.gov/securebydesign (fetched 2026-11-27)
- https://www.cisa.gov/securebydesign/pledge (fetched 2026-11-27)
- https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/ (fetched 2026-11-27)
- https://12factor.net/ (fetched 2026-11-27)
- Secondary, to fill gaps: Top 10:2025 release dates from https://semgrep.dev/blog/2026/owasp-top-10-2025-whats-new and https://www.securityweek.com/two-new-web-application-risk-categories-added-to-owasp-top-10/ (search results, fetched 2026-11-27); ASVS 5.0 level descriptions from https://softwaremill.com/whats-new-in-asvs-5-0/ (search result, fetched 2026-11-27).
- General web guidance not tied to a single fetched page (output encoding, security headers, backups) is standard OWASP practice; check the relevant OWASP cheat sheet before relying on specifics.
