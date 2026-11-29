Last refreshed: 2026-11-29

Seats: OWASP; NIST; CISA

# Security design principles (application and infrastructure)

Scope: the design of a web application and the infrastructure it runs on. Scale it to the project: a small site needs the basics below done well, not a compliance programme. Each point ends with who holds it: two or more seats make a rule; one witness is marked. Where a seat gives a number, it is quoted; otherwise the point is guidance. API contracts: see `apis.md`.

## Know the current risk list (OWASP Top 10:2025)
- Check designs and reviews against OWASP's ten, in its own names: A01 Broken Access Control; A02 Security Misconfiguration; A03 Software Supply Chain Failures; A04 Cryptographic Failures; A05 Injection; A06 Insecure Design; A07 Authentication Failures; A08 Software or Data Integrity Failures; A09 Security Logging and Alerting Failures; A10 Mishandling of Exceptional Conditions. Reason: one shared list of the failures seen most. (one witness: OWASP)

## Design and access control
- Treat security as a core requirement of the product, designed in early, and own the result for those who use it. Reason: flaws designed out before release cost least. (CISA, OWASP)
- Check authorisation on the server for every request and deny by default. Reason: broken access control is OWASP's first risk. (one witness: OWASP)
- Give each user, service and token only the access it needs. Reason: limits the damage of one compromise; OWASP's secrets guidance applies least privilege so engineers cannot read every secret. (one witness: OWASP)
- Handle errors and exceptions explicitly and fail closed. Reason: A10 names mishandled exceptional conditions. (one witness: OWASP)

## Authentication and passwords
- Require at least 15 characters for a password used alone, and at least 8 when it is only one part of multi-factor authentication. Reason: NIST's stated minimums. (one witness: NIST)
- Accept at least 64 characters, all printable ASCII and the space, and Unicode counted by code point (NFC-normalised before hashing). Reason: lets people use passphrases. (one witness: NIST)
- Do not impose composition rules and do not require periodic changes; force a change only on evidence of compromise. Reason: NIST says verifiers SHALL NOT. (one witness: NIST)
- Check new passwords against a blocklist of compromised, common, expected and context-specific values, and say why one is refused. Reason: blocks the guessable ones. (one witness: NIST)
- Allow paste, password managers and autofill. Reason: NIST SHALL allow managers; they lead to stronger passwords. (one witness: NIST)
- Offer a phishing-resistant way to sign in (passkeys, cryptographic authenticators with channel binding) and push MFA use. Reason: passwords, out-of-band and one-time codes are not phishing-resistant. (NIST, CISA)
- Limit failed authentication attempts, and give no hint or security-question route to recovery. Reason: slows guessing; NIST forbids hints and knowledge-based questions. (one witness: NIST)
- Salt and hash passwords with a password-hashing scheme, and add a keyed step with a secret kept apart from the hashes (a pepper). Reason: a stolen database alone is not enough. (OWASP, NIST)
- Hash with Argon2id (at least 19 MiB, 2 iterations, parallelism 1); else scrypt (N=2^17, r=8, p=1); bcrypt (cost 10 or more, 72-byte password limit) only for legacy; PBKDF2-HMAC-SHA256 at 600,000 iterations where FIPS-140 is required. Reason: OWASP's order and figures; rehash at the next login when you raise them. (one witness: OWASP)
- Keep the pepper in a secrets vault or HSM, not the password database. Reason: it protects only while kept apart. (OWASP, NIST)

## Secrets management
- Keep secrets in one managed system that stores, audits and rotates them; never in source code, Docker `ENV` or `ARG`. Reason: one place to rotate and revoke. (one witness: OWASP)
- Prefer short-lived, job-scoped credentials, and OIDC federation in pipelines over static cloud keys. Reason: a stolen short-lived token expires. (one witness: OWASP)
- Prefer mounted secret files or in-memory retrieval to environment variables. Reason: environment variables leak; use them only where nothing else is possible. (one witness: OWASP)
- Scan for secrets with more than one tool, at the developer's machine and in CI. Reason: catches leaks before they spread. (one witness: OWASP)
- If a secret leaks: revoke it at once, rotate it by an automated process, remove it from code, history and logs, and find who used it. Reason: deleting the commit is not enough. (one witness: OWASP)
- Automate rotation of static secrets. Reason: manual rotation gets skipped. (one witness: OWASP)

## Secure development lifecycle
- Organise practice under NIST's four SSDF groups (SP 800-218 v1.1, final): Prepare the Organization; Protect the Software; Produce Well-Secured Software; Respond to Vulnerabilities. Reason: security designed in, not bolted on. (one witness: NIST)
- Publish a vulnerability disclosure policy that permits good-faith testing and gives a reporting channel; report vulnerabilities with accurate CVE, CWE and CPE data. Reason: CISA pledge goals 5 and 6. (one witness: CISA)
- Show measurable progress against whole classes of vulnerability, not only single bugs. Reason: CISA pledge goal 3. (one witness: CISA)

## Secure by default
- Ship secure out of the box: MFA, logging and single sign-on available at no extra cost. Reason: CISA's secure-by-design statement. (one witness: CISA)
- Ship no default passwords. Reason: CISA pledge goal 2. (one witness: CISA)
- Make patching easy so customers install patches. Reason: CISA pledge goal 4. (one witness: CISA)
- Give customers the means to gather evidence of intrusions (logging that alerts, not only records). Reason: CISA pledge goal 7; OWASP A09 names alerting. (CISA, OWASP)

## Rulings
- NIST allows 8 characters inside MFA and OWASP's cheat sheets do not set a length. Take NIST's 15 and 8. Ground: the standards body on its own subject, and a stated figure over none.
- NIST asks for a keyed step with a secret stored apart; OWASP calls the pepper optional. Take it as advised, not required. Ground: the lower cost that still meets the quality bar.

## Reducing cost without losing quality
- Prefer a managed identity service to building your own. Reason: less to get wrong; NIST's rules still apply to it. (one witness: NIST)
- Skip pepper, composition rules and periodic resets unless a rule requires them. Reason: they cost effort and NIST finds them not worth it. (one witness: NIST)
- Choose Argon2id and the library's defaults rather than tuning by hand. Reason: OWASP gives equal-strength figures. (one witness: OWASP)

## Changed since last refresh
- Rebuilt on three seats; the seats' pages were fetched on 2026-11-29. Points whose source was not a seat (SLSA, Scorecard, ASVS levels, Twelve-Factor, Azure design principles, security headers, backups and patch cadence) are left out;  read those pages directly if needed.
- Points on seats' pages not read this run (the rest of NIST SP 800-63B-4 beyond its first 100,000 characters) are not included.
- Challenge (OWASP against the UK NCSC's cyber security design principles), judged under the merit rules: Scripture, the sitting seat stays (OWASP's A06 and cheat sheets keep the measure set before building, the cost counted and the user guarded; NCSC's pages that were read kept order and design before building, but cost and testing against a measure could not be confirmed, and its secure-design page returned 404); Fruit, a tie, which favours the sitting seat (no measured outcome found for either); Reasons, the challenger (NCSC gives a ground for each principle and covers detection, disruption and recovery, which OWASP's design item does not; OWASP is stronger on specific controls). Two of three do not find for the challenger, so OWASP stays. NCSC's first principle pages (only its fifth category was read in full) are a candidate for a point or two on recovery when read.
- Why each seat sits: OWASP, on its reasons and Scripture findings (each control names the failure it stops, with measured parameters). NIST, on its reasons (its rules say SHALL and SHALL NOT with the ground stated), not yet challenged. CISA, on its reasons (its goals ask for measurable progress), not yet challenged.

## Sources
- https://top10.owasp.org/2025 (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html (fetched 2026-11-29)
- https://pages.nist.gov/800-63-4/sp800-63b.html (first 100,000 characters; fetched 2026-11-29)
- https://csrc.nist.gov/projects/ssdf (fetched 2026-11-29)
- https://www.cisa.gov/securebydesign (fetched 2026-11-29)
- https://www.cisa.gov/securebydesign/pledge (fetched 2026-11-29)
