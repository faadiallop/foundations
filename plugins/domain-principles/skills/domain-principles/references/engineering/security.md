Last refreshed: 2026-11-29

Seats: OWASP; NIST; CISA

# Security design principles (application and infrastructure)

Scope: the design of a web application and the infrastructure it runs on. Scale it to the project: a small site needs the basics below done well, not a compliance programme. Each point ends with who holds it: two or more seats make a rule; one witness is marked. Where a seat gives a number, it is quoted; otherwise the point is guidance. API contracts: see `apis.md`.

## Know the current risk list (OWASP Top 10:2025)
- Check designs and reviews against OWASP's ten, in its own names: A01 Broken Access Control; A02 Security Misconfiguration; A03 Software Supply Chain Failures; A04 Cryptographic Failures; A05 Injection; A06 Insecure Design; A07 Authentication Failures; A08 Software or Data Integrity Failures; A09 Security Logging and Alerting Failures; A10 Mishandling of Exceptional Conditions. Reason: one shared list of the failures seen most. (one witness: OWASP)
- Use OWASP's Application Security Verification Standard as the checklist of testable requirements. Reason: a design is proved by a measure set beforehand. (one witness: OWASP)

## Design and access control
- Treat security as a core requirement of the product, designed in early, and own the result for those who use it. Reason: flaws designed out before release cost least. (CISA, OWASP)
- Model threats at design time and keep the model up to date: what are we working on, what can go wrong, what will we do about it, did we do well enough. Reason: security built in, not bolted on. (OWASP, NIST)
- Have someone who did not make the design review it against the security requirements and the risk model. Reason: the builder is not his own measure. (one witness: NIST)
- Check authorisation on the server for every request and deny by default. Reason: broken access control is OWASP's first risk; a valid account identifier does not mean the caller may use that account. (one witness: OWASP)
- Give each user, service, token and pipeline only the access it needs. Reason: limits the damage of one compromise. (OWASP, NIST)
- Layer defences so that one failed control is not a breach; trust no request because of where it came from. Reason: OWASP's defence-in-depth and zero-trust principles. (one witness: OWASP)
- Treat outbound requests built from user input (URLs, hosts, webhooks, document renderers) as a risk: allow only known targets where they are known, turn off redirects, and limit what the server can reach on the network. Reason: SSRF is now under A01. (one witness: OWASP)
- Handle errors and exceptions explicitly and fail closed; return a generic response to the user and keep the detail in the server's log. Reason: A10 names mishandled exceptional conditions, and stack traces help an attacker. (one witness: OWASP)

## Input, output and data
- Validate all input on the server by what is allowed, in syntax and meaning, and encode all output for where it lands. Reason: the base of the defences against injection and cross-site scripting. (OWASP, NIST, CISA)
- Bind data to queries as parameters, and map any table, column or sort choice to a fixed list kept by the application. Reason: keeps data from changing the query's structure; escaping by hand is error-prone. (OWASP, CISA)
- Use a framework that escapes output by default, and treat its escape hatches (raw HTML, trusted-type bypasses) as risks. Reason: coverage is what matters; one missed place is a hole. (OWASP, CISA)
- Set limits on request size and parser depth before parsing, and test a pattern against near-matching input before relying on it. Reason: a schema check cannot save a parser already out of memory. (one witness: OWASP)
- Pass user-authored HTML through a maintained sanitiser. Reason: validation and patterns do not replace it. (one witness: OWASP)
- Build links in email and reset messages from configuration, and accept only the host names the application serves. Reason: the Host and forwarded headers are chosen by the client. (one witness: OWASP)
- Protect each state-changing request on a cookie-authenticated site with the framework's CSRF defence, or a token, and mark session cookies `Secure`, `HttpOnly` and with a `SameSite` value. Reason: browsers send cookies on forged requests. (one witness: OWASP)
- Give sessions an unpredictable identifier made by the framework or a cryptographic random generator, an expiry, and a new identifier after sign-in. Reason: the session identifier is as strong as the password it stands for. (one witness: OWASP)
- Serve all traffic over TLS 1.3, allowing 1.2 for compatibility, with TLS 1.0, 1.1 and the SSL versions turned off and only authenticated-encryption suites. Reason: OWASP's stated floor. (one witness: OWASP)
- Do not store what you need not store. Reason: the safest data is the data you do not hold. (one witness: OWASP)
- Encrypt stored data with a vetted library and an authenticated mode (AES-GCM or CCM, key of at least 128 bits and ideally 256); never invent a cipher. Reason: OWASP's stated preference. (one witness: OWASP)
- Keep encryption keys apart from the data they protect, and encrypted themselves where you can. Reason: one leak should not expose both. (one witness: OWASP)

## Authentication and passwords
- Require at least 15 characters for a password used alone, and at least 8 when it is only one part of multi-factor authentication. Reason: NIST's stated minimums. (one witness: NIST)
- Accept at least 64 characters, all printable ASCII and the space, and Unicode counted by code point (NFC-normalised before hashing). Reason: lets people use passphrases. (one witness: NIST)
- Do not impose composition rules and do not require periodic changes; force a change only on evidence of compromise. Reason: NIST says verifiers SHALL NOT. (one witness: NIST)
- Check new passwords against a blocklist of compromised, common, expected and context-specific values, and say why one is refused. Reason: blocks the guessable ones. (one witness: NIST)
- Allow paste, password managers and autofill. Reason: NIST SHALL allow managers; they lead to stronger passwords. (one witness: NIST)
- Offer a phishing-resistant way to sign in (passkeys, cryptographic authenticators with channel binding) and push MFA use. Reason: passwords, out-of-band and one-time codes are not phishing-resistant. (NIST, CISA)
- Limit failed authentication attempts, and give no hint or security-question route to recovery. Reason: slows guessing; NIST forbids hints and knowledge-based questions. (one witness: NIST)
- Give the same response, status and timing for an unknown user, a wrong password and a locked account. Reason: stops account enumeration; OWASP says generic messages cost some usability. (one witness: OWASP)
- Ask for sign-in again before a password or email change or another high-risk act, and after account recovery. Reason: protects a hijacked session. (one witness: OWASP)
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

## Supply chain and build integrity
- Check what you take in: assess a dependency's upkeep, security history and way of reporting flaws; list what you use (an SBOM, made and read automatically); watch it against vulnerability databases; check each component's provenance; build from source after checking it if a binary's cannot be confirmed. Reason: every dependency is code you now trust. (OWASP, NIST)
- Fix a known flaw in a dependency by updating to the patched version, tested first, acting on the direct dependency; if no patch exists, mitigate and press the provider. Reason: OWASP's stated order of cases. (one witness: OWASP)
- Keep a lockfile and pin versions to ones already verified. Reason: stops a compromised version arriving unnoticed. (one witness: OWASP)
- Keep code, configuration and pipeline definitions in a repository with access limited by role, protected branches, signed commits where you can, and required review that cannot be skipped; avoid auto-merge. Reason: source control abuse is a leading supply chain risk. (OWASP, NIST)
- Have a peer review code before it merges, using someone who knows the technology and secure coding. Reason: a low-cost check that also deters. (OWASP, NIST)
- Separate and protect each environment (development, build, test, release) with multi-factor sign-in, harden build and development hosts, and run builds in isolated nodes. Reason: the build is an attack target. (OWASP, NIST)
- Give the pipeline only the secrets and access each step needs, and keep one pipeline's credentials from another's; run it as no root user; never run it privileged. Reason: least privilege in CI. (one witness: OWASP)
- Require manual approval before a production deployment, and take heed of untrusted code in a pipeline (poisoned pipeline execution is CICD-SEC-4). Reason: a merge must not become an unreviewed release. (one witness: OWASP)
- Sign releases and publish integrity information (hashes, signatures) where users can check it, and store release files and their provenance securely. Reason: lets a consumer confirm it is authentic. (OWASP, NIST)
- Log what happens in the version control, build and artifact systems, and watch the logs. Reason: logs that nobody reads do not detect. (one witness: OWASP)
- Scan images and dependencies in the pipeline; analyse code statically but verify the results by hand. Reason: scanners give false positives and false negatives. (one witness: OWASP)

## Secure development lifecycle
- Organise practice under NIST's four SSDF groups (SP 800-218 v1.1, final): Prepare the Organization; Protect the Software; Produce Well-Secured Software; Respond to Vulnerabilities. Reason: security designed in, not bolted on. (one witness: NIST)
- Follow secure coding practice for the language: validate inputs and encode outputs, avoid unsafe functions, use current compilers and build tools with warnings on. Reason: NIST PW.5 and PW.6. (one witness: NIST)
- Test the executable code, including the security features, and add dynamic vulnerability testing to the pipeline; test the shipped defaults. Reason: a thing is proved against a measure. (NIST, OWASP)
- Choose well-secured components in preference to writing your own, above all for cryptography. Reason: lower cost, fewer flaws. (NIST, OWASP)
- Publish a vulnerability disclosure policy that permits good-faith testing and gives a reporting channel; report vulnerabilities with accurate CVE, CWE and CPE data. Reason: CISA pledge goals 5 and 6; NIST RV.1.3. (CISA, NIST)
- Find the root cause of each vulnerability, look for the same flaw elsewhere, and show measurable progress against whole classes of vulnerability, not only single bugs. Reason: NIST RV.3 and CISA pledge goal 3. (CISA, NIST)
- Show progress against a class by a roadmap and a number: for memory safety, a roadmap to memory-safe languages. Reason: CISA pledge goal 3. (one witness: CISA)

## Secure by default
- Ship secure out of the box: define a secure baseline, ship it as the default, and test that the defaults hold. Reason: NIST PW.9 and CISA's secure-by-design statement. (CISA, NIST)
- Make multi-factor sign-in and single sign-on available at no extra cost, and enable multi-factor by default where you can. Reason: CISA pledge goal 1. (one witness: CISA)
- Ship no default passwords: give each instance a random first password or a setup password that expires. Reason: CISA pledge goal 2. (one witness: CISA)
- Make patching easy, with automatic installation on by default where it fits, and say when support ends. Reason: CISA pledge goal 4; OWASP's container rule to keep host and engine up to date. (CISA, OWASP)
- Give customers the means to gather evidence of intrusions: logs of configuration changes, sign-ins and data access, kept for a stated period. Reason: CISA pledge goal 7; OWASP A09 names alerting. (CISA, OWASP)

## Infrastructure and operations
- Harden configuration: remove default accounts, sample apps, debug modes and unused services. Reason: misconfiguration is A02, now second. (one witness: OWASP)
- Log security events (sign-ins, access denials, admin changes) with who, what, when and the outcome, and alert on them; never log passwords, tokens, session identifiers, keys or payment data. Reason: A09 names alerting; the sensitive items are on OWASP's exclusion list. (one witness: OWASP)
- Protect the logs: detect tampering, copy them to read-only storage soon, record and limit access to them, and send them over a secure channel. Reason: logs are evidence and can hold sensitive data. (one witness: OWASP)
- Set `Content-Security-Policy` (with `frame-ancestors`), `Strict-Transport-Security`, `X-Content-Type-Options: nosniff` and a `Referrer-Policy`, and a correct `Content-Type` everywhere. Reason: cheap protection the browser enforces. (one witness: OWASP)
- Run containers as an unprivileged user with a read-only filesystem and only the capabilities needed, never expose the container engine's socket, and limit memory, processor and process counts. Reason: OWASP's container rules. (one witness: OWASP)

## Rulings
- NIST allows 8 characters inside MFA and OWASP's cheat sheets do not set a length. Take NIST's 15 and 8. Ground: the standards body on its own subject, and a stated figure over none.
- NIST asks for a keyed step with a secret stored apart; OWASP calls the pepper optional. Take it as advised, not required. Ground: the lower cost that still meets the quality bar.

## Reducing cost without losing quality
- Prefer a managed identity service to building your own. Reason: less to get wrong; NIST's rules still apply to it. (one witness: NIST)
- Skip pepper, composition rules and periodic resets unless a rule requires them. Reason: they cost effort and NIST finds them not worth it. (one witness: NIST)
- Choose Argon2id and the library's defaults rather than tuning by hand. Reason: OWASP gives equal-strength figures. (one witness: OWASP)

## Changed since last refresh
- Repaired after the first rebuild lost sections. Restored from the pre-rebuild file, each point only where a seat's own page was read this run and holds it: input and output handling (OWASP input validation, SQL injection, XSS, CSRF, session, TLS, cryptographic storage cheat sheets; NIST SP 800-218 PW.5), supply chain and build integrity (OWASP software supply chain and CI/CD cheat sheets; NIST SP 800-218 PS, PW.4), the rest of authentication (OWASP Authentication cheat sheet), logging, headers and containers (OWASP).
- Left out because no seat's page read holds the point: SLSA build levels and Scorecard check names (OpenSSF, not a seat), ASVS level descriptions (the ASVS page read gave only its title and menu), Twelve-Factor and Azure design principles (not seats), a standing patch schedule, and backups with tested restores (the OWASP sheets read mention backups only of logs and keys).
- Read as raw pages: the OWASP cheat sheets named above and NIST SP 800-218 (PDF), most in full; the sources list marks those read in part (the Authentication, Session, XSS, CSRF, Logging, Headers and Supply Chain sheets were read for the sections cited, not to the end). Read only as a summary: CISA's pledge page; CISA's secure-by-design page named its three principles (take ownership of customer security outcomes, radical transparency and accountability, lead from the top) and nothing more, and its PDF was not reached. NIST SP 800-63B-4 was not read again; its points are as in the first rebuild.
- Challenge (OWASP against the UK NCSC's cyber security design principles), judged under the merit rules: Scripture, the sitting seat stays; Fruit, a tie, which favours the sitting seat; Reasons, the challenger. Two of three do not find for the challenger, so OWASP stays.
- Why each seat sits: OWASP, on its reasons and Scripture findings (each control names the failure it stops, with measured parameters). NIST, on its reasons (its rules say SHALL and SHALL NOT with the ground stated), not yet challenged. CISA, on its reasons (its goals ask for measurable progress), not yet challenged.

## Sources
- https://top10.owasp.org/2025 (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html (fetched 2026-11-29)
- https://pages.nist.gov/800-63-4/sp800-63b.html (first 100,000 characters; fetched 2026-11-29)
- https://csrc.nist.gov/projects/ssdf (fetched 2026-11-29)
- https://www.cisa.gov/securebydesign (fetched 2026-11-29)
- https://www.cisa.gov/securebydesign/pledge (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html (first 5,500 characters and key-storage lines; fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html (opening; fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html (rule headings and rules 1, 2, 8; fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html (opening; fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Secure_Product_Design_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Software_Supply_Chain_Security_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/CI_CD_Security_Cheat_Sheet.html (fetched 2026-11-29)
- https://cheatsheetseries.owasp.org/cheatsheets/Vulnerable_Dependency_Management_Cheat_Sheet.html (opening; fetched 2026-11-29)
- https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf (fetched 2026-11-29)
