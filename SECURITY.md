# Security policy

Status: **pre-release policy draft**  
Security contact: `[PRIVATE SECURITY EMAIL OR INTAKE FORM]`  
PGP key / secure upload: `[OPTIONAL DETAILS]`

The reviewed build is a local development application, not a hardened public
service. Do not expose it to a LAN or the internet. A commercial release needs a
formal threat model, security owner, supported-version policy, incident plan,
penetration test, and qualified review.

## Supported versions

Until a public release process exists, only the latest internally approved build
is in scope and no security support period or response-time guarantee is made.
The final policy must publish supported versions, end-of-life dates, update
delivery, code-signing details, and minimum operating-system/runtime versions.

## Reporting a vulnerability

Do not place secrets, voice recordings, memories, personal information, or an
unfixed exploit in a public issue. Send a private report to `[SECURITY CONTACT]`
with:

* affected version and environment;
* reproduction steps and expected versus observed behaviour;
* realistic impact and required attacker access;
* logs or proof of concept with personal data and credentials removed; and
* a safe way to contact you.

The Operator should acknowledge reports and coordinate remediation and
disclosure, but exact targets must be set only after staffing an incident
process. No bug bounty, safe-harbour promise, or payment is offered unless a
separate written programme says so. Researchers must comply with law, avoid
privacy invasion and service disruption, and stop after demonstrating impact.

## Current security model

The local build includes useful defensive controls:

* the Node gateway binds to `127.0.0.1` by default;
* local Ollama, OpenAI-compatible, and Chatterbox endpoints are restricted to
  loopback addresses;
* API routes check same-origin browser requests when an `Origin` header is
  present;
* security headers include frame denial, no-sniff, no-referrer, same-origin
  opener/resource policy, microphone-only permissions, and a restrictive
  Content Security Policy;
* API responses use `Cache-Control: no-store`;
* request and response body sizes, upload sizes, model output sizes, timeouts,
  memory counts, and field lengths are bounded;
* provider keys pasted into the interface use browser `sessionStorage`, while
  server-managed keys come from the process environment;
* logged errors pass through secret-redaction patterns, and memory item IDs are
  removed from logged paths; and
* durable memory writes use validation, limits, queuing, and atomic replacement.

These controls reduce risk; they are not a hosted-service security boundary.

## Known limitations and trust boundaries

### Loopback service

The gateway has no user authentication or TLS because it is designed for one
local user. `HOST` can be changed to a non-loopback address and currently emits
only a warning. Requests without an `Origin` header are permitted for local
clients. Local malware, another process under the same account, a compromised
browser extension, DNS-rebinding mistakes, or an accidentally exposed host may
reach sensitive routes. Never publish the port directly.

### Secrets and local data

Browser session storage, `.env`, `data/memories.json`, voice recordings,
conditioning `.pt` files, local model prompts, and logs are not encrypted by the
application. Operating-system users or processes with filesystem/profile access
may read them. Redaction is pattern based and cannot guarantee that every secret
or personal datum is removed from an unexpected error.

### Cloud and local providers

OpenAI and Google receive selected data in cloud modes. Ollama, Chatterbox, model
weights, browser speech implementations, CUDA, and other locally installed
software execute with the user's operating-system permissions. A malicious or
compromised model package, native library, endpoint, or update can escape the
application's assumptions. Model files are not pinned or signature verified by
this project.

### Agents, memory, and prompt injection

Model instructions are not authorisation. Web content, memories, tool output,
and uploaded files can contain prompt injection or misleading instructions.
Approval modes are product logic, not an OS sandbox. The current application
does not provide a production credential broker, isolated worker, capability
token system, or per-tool network/filesystem sandbox.

### Voice and media processing

Voice uploads and generated audio pass through complex native and machine-
learning dependencies. File-type labels and size limits do not prove a file is
safe. Voice conditionings are sensitive and may enable impersonation if stolen.
Chatterbox-generated audio is expected to contain a PerTh provenance watermark;
the release process must not disable or misrepresent it.

### Browser policy

The current Content Security Policy permits unused Google Fonts domains and
`'unsafe-inline'` styles. The HTML currently uses system fonts, but the allowlist
should be narrowed before release. Browser security also depends on the selected
browser, extensions, profile, and operating system.

## Commercial deployment gates

Before any multi-user, paid, remotely accessible, or auto-updating release:

1. **Architecture:** keep local and hosted products separate; document trust
   boundaries, data flows, assets, abuse cases, and administrator powers.
2. **Network:** refuse non-loopback binding in the local edition. Put any hosted
   edition behind TLS, strong authentication, CSRF protection, origin/host
   allowlists, secure session management, rate limits, request isolation, and a
   supported reverse proxy.
3. **Authorisation:** implement least-privilege tool capabilities, explicit
   scopes, short-lived credentials, per-user isolation, server-enforced approval
   rules, egress controls, and immutable high-risk-action receipts.
4. **Secrets:** use a managed secret store, key rotation, environment separation,
   tenant isolation, revocation, and leak monitoring. Never ship `.env` or a
   provider key.
5. **Data:** encrypt sensitive data at rest and in transit, minimise collection,
   separate voice/biometric data, test export/deletion, protect backups, and set
   retention limits for logs and consent evidence.
6. **Uploads:** perform content-type validation, safe decoding, malware scanning,
   quarantine, filename/path controls, resource limits, and isolated processing.
7. **Supply chain:** create locked Node and Python manifests, pin model revisions
   and checksums, generate an SBOM, preserve third-party notices, scan code and
   containers, review native/CUDA components, sign builds, and protect release
   credentials. Do not package the developer virtual environment.
8. **Web:** remove unused CSP sources, eliminate inline-style exceptions where
   practical, add a tested Host allowlist, and test loopback threats, XSS, CSRF,
   DNS rebinding, request smuggling, cache behaviour, and browser permissions.
9. **AI safety:** test prompt injection, memory poisoning, cross-user leakage,
   tool-confusion attacks, voice impersonation, adult/minor boundary failures,
   provider routing, hallucinated approvals, and malicious model output.
10. **Operations:** centralise security logs without recording raw conversation
    content by default; monitor abuse and anomalies; maintain tested incident,
    breach-notification, rollback, key-revocation, backup-restore, and business-
    continuity procedures.
11. **Assurance:** commission independent penetration testing and privacy/open-
    source reviews before launch and after material architecture changes.

The workflow in `.github/workflows/commercialization-gate.yml` catches basic
syntax errors and accidentally tracked runtime data. It is a packaging tripwire,
not a security test suite.

## Security advisories and disclosure

The final Operator should use private advisories or an equivalent confidential
process, assign severity consistently, publish affected versions and mitigations,
and credit reporters when requested and lawful. Legal, privacy, and safety teams
must be included when an incident involves voice cloning, minors, explicit
content, provider keys, memory, or user-controlled tools.
