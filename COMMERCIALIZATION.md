# Commercialization readiness audit

Audit date: 13 July 2026  
Product reviewed: Airi Companion local source build 0.1.0  
Overall status: **RED — not cleared for sale, public distribution, or hosted use**

This is an engineering and issue-spotting audit, not legal advice or a freedom-
to-operate opinion. Qualified counsel must approve the product, licence,
consumer terms, privacy programme, adult-content design, voice use, and target
countries before launch.

## Executive decision

The code is a strong local prototype, but commercialization is blocked by
unresolved character and voice rights, an unreviewed GPL/LGPL Python dependency
chain, provider-policy conflicts with the advertised adult mode, placeholder
legal identity/jurisdiction, and the absence of production privacy/security/
distribution operations.

The lowest-risk first product is a **single-user desktop edition with bring-your-
own provider keys**, no bundled local model, no bundled Chatterbox environment,
no preset cloned voice until released, and provider-aware content routing. A
hosted multi-user service should be a later, separately reviewed product.

## Stop-ship findings

| Finding | Why it blocks launch | Required evidence to close |
| --- | --- | --- |
| Character/reference chain of title is missing | `character-reference.webp` is user supplied and 38 production sprites were generated from it. The project does not identify the original artist, character owner, source licence, or commercial derivative permission. | Source provenance, signed assignment/licence covering derivatives and commercial media, generation records and applicable provider terms, trademark search, and counsel sign-off |
| Preset voice rights are missing | The machine-local `girlfriend.wav` and derived `girlfriend.pt` may encode an identifiable voice. A checkbox does not establish the preset speaker's consent or commercial synthetic-voice/publicity rights. | Signed voice release covering cloning/conditioning, product and explicit-content contexts, territory, term, payment, revocation/deletion, marketing, and auditable consent; remove all copies if unavailable |
| Google route conflicts with NSFW positioning | Google's current policy expressly prohibits sexually explicit use and its Gemini terms prohibit bypassing safety features. | Disable adult explicit routing to Google; make the UI/provider matrix clear; add automated routing tests and policy monitoring; counsel/product approval |
| Chatterbox distribution is not licence-cleared | The observed `chatterbox-tts` environment includes `pykakasi` under GPL-3.0-or-later and `soxr` under LGPL-2.1-or-later, plus many unlisted transitives. There is no project Python lockfile or SBOM. | Decide not to bundle or obtain open-source counsel's packaging design; create locked manifests, exact SBOM, licence texts/notices, source-compliance plan, and clean reproducible build |
| The legal contracting party is undefined | Licence, Terms, Privacy Notice, security contact, governing law, consumer rights, and dispute terms cannot be finalised without an entity and markets. | Form/name the operator, addresses and contacts; select countries and sales channels; counsel-approved final documents and acceptance records |
| Adult-only control is insufficiently specified | The UI relies on self-attestation while the art direction and voice are youthful and the character is exactly 18. Google's current Gemini terms require users to be 18+ and prohibit API clients directed to or likely accessed by under-18s. | Written age-assurance and age-ambiguity assessment, jurisdiction/platform/payment rules, test evidence, restricted marketing, and escalation/reporting process |
| Sensitive-data programme does not exist | Memories, intimate chats, voice recordings, conditioning files, provider keys, and adult-content data can be stored locally or sent to providers. There is no commercial retention schedule, rights-request process, consent ledger, or breach programme. | Data map, legal bases, retention/deletion schedule, voice/biometric assessment, DPAs/transfers, rights workflow, privacy notice, security controls, and incident exercises |

## High-priority product changes

1. Replace unconditional words such as **"unfiltered," "private," "does
   anything,"** and **"without approvals"** with accurate, mode-specific claims.
   Local model behaviour, cloud provider policy, law, and tool permissions always
   apply. Cloud mode is not offline or solely local.
2. Separate **companion content policy** from **tool authority**. A permissive
   fictional conversation setting must never grant filesystem, message,
   purchase, account, security, or deletion authority.
3. Route by capability and policy. Google must not receive sexually explicit
   prompts; provider-side refusals must not be described as a defect or bypassed.
   Do not promise that another provider will accept all lawful adult content.
4. Treat exactly-18 presentation plus a "youthful girl" voice as a heightened
   age-ambiguity and platform risk. Keep the adult disclosure, prohibit age-
   regression/minor roleplay, test images/prompts, and obtain counsel/platform
   review. Consider an unambiguously older adult presentation for a public
   product.
5. Remove the preset voice, conditioning cache, runtime logs, memories, and
   machine-local paths from every release artifact. Offer custom voice upload
   only after implementing verifiable consent, provenance, purpose limits, and
   deletion.
6. Ship Chatterbox as an optional user-installed loopback service until an exact
   distribution architecture passes open-source review. Do not copy the current
   virtual environment or multi-gigabyte model directory into the app.
7. Make provider/data disclosure visible before microphone connection, including
   which company receives audio, whether transcription is enabled, whether the
   plan is paid or unpaid, and how to stop/delete the session.
8. Refuse non-loopback binding in the desktop edition. A hosted edition needs a
   separate authenticated, encrypted, multi-tenant architecture.

## Distribution-scenario comparison

| Scenario | Relative burden | Minimum additions |
| --- | --- | --- |
| Private internal evaluation | Lowest, not zero | Evaluation licence, rights to test assets/voices, provider compliance, secret handling, no external users |
| Paid desktop app, BYOK, user-installed local models | Recommended first commercial scope | Cleared IP/voice, final EULA/Privacy, installer/uninstaller, code signing, secure updates, consumer/refund/support terms, exact dependency notices, age controls |
| Paid desktop app with bundled Chatterbox/models/voice | High | All above plus model and full transitive licence compliance, source obligations, large-file delivery/security, model updates, voice release, hardware/support matrix |
| Hosted SaaS using Operator provider accounts | Very high | Authentication, tenant isolation, TLS, abuse/age controls, provider enterprise contracts, DPAs/transfers, metering, billing, data rights, moderation/reporting, uptime/support and incident operations |
| Mobile/app-store product | Channel dependent and potentially incompatible with adult positioning | Store content/AI/privacy/payment review, device permissions, in-app purchase rules, moderation, age rating/assurance, deletion, SDK disclosures and store-specific terms |

## Provider and model checklist

### OpenAI

* [ ] Confirm the contracting entity, supported countries, intended API account,
  end-user model, billing/resale design, data controls, and any required DPA.
* [ ] Review the current [Services
  Agreement](https://openai.com/policies/services-agreement/), [service
  terms](https://openai.com/policies/service-terms/), [usage
  policies](https://openai.com/policies/usage-policies/), and [API data
  controls](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint).
* [ ] Validate every production model/voice name, endpoint status, region,
  retention behaviour, output disclosure, and safety setting. Preview/beta
  models need an availability and migration plan.
* [ ] Preserve proof that inputs and reference assets were authorised; provider
  output terms do not cure infringing inputs or grant trademark/voice rights.

### Google Gemini

* [ ] Review the current [Gemini API Additional
  Terms](https://ai.google.dev/gemini-api/terms), [Google APIs
  Terms](https://developers.google.com/terms), and [Prohibited Use
  Policy](https://policies.google.com/terms/generative-ai/use-policy).
* [ ] Enforce 18+ access and available-region rules. The terms reviewed here
  require paid services for API clients made available in the EEA, Switzerland,
  or the UK; recheck this at launch.
* [ ] Block sexually explicit use and any safeguard-circumvention workflow.
* [ ] Distinguish unpaid from paid data treatment. Do not send intimate,
  confidential, sensitive, or personal content through an unpaid route.

### Ollama and local models

* [ ] Ollama application code is [MIT
  licensed](https://github.com/ollama/ollama/blob/main/LICENSE); preserve its
  notice if bundled.
* [ ] For `dolphin3:8b` and every selectable model, record the exact digest,
  model card, base-model lineage, licence, use policy, attribution, dataset
  restrictions, output terms, and commercial/hosted redistribution rights.
* [ ] Do not equate local or minimally filtered with lawful, accurate, secure,
  commercially licensed, or suitable for every task.

### Chatterbox and device voices

* [ ] Pin Chatterbox code and weights revisions; preserve the [MIT code
  licence](https://github.com/resemble-ai/chatterbox/blob/master/LICENSE) and
  [model card](https://huggingface.co/ResembleAI/chatterbox-turbo).
* [ ] Complete GPL/LGPL and native-library review described in
  `THIRD_PARTY_NOTICES.md`.
* [ ] Preserve and disclose PerTh watermark/provenance behaviour; do not promise
  it is tamper-proof.
* [ ] Review browser, Windows, Apple, Google, Microsoft, or other operating-
  system voice terms for each shipped platform. Browser speech recognition may
  use a remote vendor even when labelled a device feature.

## Rights and legal checklist

### Entity, contracts, and consumer law

* [ ] Fill legal entity, address, contacts, tax registrations, governing law,
  venue/disputes, and contracting capacity.
* [ ] Convert `LICENSE`, `TERMS.md`, and `PRIVACY.md` from marked drafts into
  counsel-approved documents for each country and channel.
* [ ] Implement click-through acceptance with version, timestamp, locale, and a
  retrievable copy; do not rely on a buried file alone.
* [ ] Add pricing, taxes, trials, renewals, cancellation, refunds, withdrawal
  rights, support level, service changes, and account closure.
* [ ] Review app-store, payment-processor, advertising, adult-content, dating/
  companionship, consumer-protection, export/sanctions, and accessibility rules.

### Intellectual property and publicity rights

* [ ] Establish authorship/assignment for all application code, design, copy,
  prompts, generated assets, and contractor contributions.
* [ ] Clear the Airi name, logo, character appearance, outfits, backgrounds, and
  trade dress through trademark and rights searches.
* [ ] Clear the source image and every derivative frame; record hashes, source,
  generation date, provider/account, prompt, edits, and approval.
* [ ] Obtain music, sound-effect, font, icon, and stock-media licences if added.
* [ ] Establish copyright, trademark, personality/publicity, synthetic voice,
  and consent complaint/takedown processes.
* [ ] Do not claim generated output is exclusive, non-infringing, or
  copyrightable without a specific review.

### Open-source and model supply chain

* [ ] Create a Python manifest and hash-locked environment; the current project
  has none. Keep npm dependency-free or add a lockfile when dependencies appear.
* [ ] Produce CycloneDX or SPDX SBOMs for source and the actual installer,
  including native DLLs, CUDA, media codecs, model files, and updater code.
* [ ] Preserve complete licence texts, notices, modifications, source offers,
  attribution, and relinking/source requirements where applicable.
* [ ] Run automated licence and vulnerability scans, then review results by a
  human. Automation does not replace counsel.
* [ ] Pin actions and release tools, use reproducible builds, sign artifacts and
  update metadata, and protect the signing keys.

### Privacy, age, adult content, and safety

* [ ] Complete a data-protection impact/risk assessment covering intimate
  conversation, memory, adult content, voice/biometric data, age assurance,
  provider routing, agents, and tools.
* [ ] Define legal bases, consent evidence, retention, deletion, export, rights
  requests, subprocessors, international transfers, breach response, and law-
  enforcement handling.
* [ ] Implement age assurance proportionate to countries/channels and prevent
  minor/age-ambiguous sexual content. Establish mandatory reporting and evidence
  preservation with specialist counsel.
* [ ] Make adult content opt-in and locally controllable; provide clear exit,
  block/report, deletion, and non-consensual-content complaint routes.
* [ ] Test emotional-dependency, deceptive-human, coercion, self-harm, crisis,
  professional-advice, and harassment scenarios. Keep the AI disclosure visible.

### Security and operations

* [ ] Close every gate in `SECURITY.md`, commission penetration testing, and
  document remediation.
* [ ] Add unit/integration/e2e tests for memory, deletion, provider routing,
  audio overlap, approval boundaries, prompt injection, privacy toggles, and
  failure recovery. Current CI is only a syntax/privacy packaging tripwire.
* [ ] Build a supported installer/uninstaller, code-signed updates, rollback,
  crash policy, hardware matrix, diagnostics consent, and clean removal.
* [ ] Staff support, privacy, security, abuse, rights complaints, billing,
  incident response, and provider-policy monitoring.
* [ ] Obtain appropriate insurance and maintain accounting, tax, records,
  business-continuity, vendor, and disaster-recovery controls.
* [ ] Complete an accessibility audit for keyboard, screen reader, captions,
  contrast, motion, voice-only alternatives, and relevant accessibility law.

## Engineering audit snapshot

* `package.json` is marked `private` and uses no npm dependencies. This is good
  for the current prototype but is not a commercial distribution mechanism.
* The Python bridge has direct imports but no `requirements.txt`, `pyproject.toml`,
  lockfile, build definition, or supported clean-install test.
* `.env.example` contains development-machine absolute Chatterbox paths. A
  release needs discovery/configuration without a named user's filesystem.
* `.gitignore` excludes secrets, live memories, Chatterbox voice/model data, and
  logs. Runtime `bridge/data` files nevertheless exist on the development disk,
  so archive creation must use an allowlist or clean checkout.
* The local gateway has useful validation and loopback controls but no hosted
  authentication, TLS, tenancy, rate-limiting system, or production audit trail.
* The reviewed UI uses system fonts; remove the unused Google Fonts CSP
  allowances to prevent an accidental external request later.
* There is no installer, updater, code signing, SBOM, telemetry policy, support
  lifecycle, release provenance, or automated behavioural test suite yet.

## Release sign-off record

No commercial release should occur until every mandatory owner signs a dated,
versioned record tied to an exact artifact hash.

| Gate | Owner | Evidence | Status |
| --- | --- | --- | --- |
| Character/art/brand rights | `[IP COUNSEL / OWNER]` | Chain of title, releases, searches | OPEN |
| Preset and user voice programme | `[PRIVACY + IP COUNSEL]` | Releases, consent ledger, deletion test | OPEN |
| Open-source/model licences | `[OSS COUNSEL / ENGINEERING]` | Locked SBOM, notices, architecture opinion | OPEN |
| Provider contracts/policies | `[LEGAL / PRODUCT]` | Account contracts, routing tests, policy matrix | OPEN |
| Adult/age/online-safety compliance | `[SPECIALIST COUNSEL / TRUST & SAFETY]` | Assessment, controls, test report | OPEN |
| Privacy | `[PRIVACY OWNER / DPO]` | Data map, DPIA, DPA/transfers, final notice | OPEN |
| Security | `[SECURITY OWNER]` | Threat model, pen test, incident exercise | OPEN |
| Consumer/commercial terms | `[COMMERCIAL COUNSEL / FINANCE]` | Final Terms, pricing/refunds/tax/channel approval | OPEN |
| Accessibility and QA | `[QA / ACCESSIBILITY OWNER]` | Audit and regression evidence | OPEN |
| Executive release approval | `[AUTHORISED OFFICER]` | Signed artifact/hash record | OPEN |

## Documents in this package

* `LICENSE` — proprietary internal-evaluation licence draft
* `THIRD_PARTY_NOTICES.md` — observed dependency/provider/asset inventory
* `TERMS.md` — adult-only end-user terms template
* `PRIVACY.md` — current-build data-flow notice template
* `SECURITY.md` — local threat model and hosted-release gates
* `.github/workflows/commercialization-gate.yml` — syntax and privacy packaging
  tripwire for use when this folder is the repository root

Provider and legal requirements change. Recheck every linked source immediately
before launch and on a scheduled basis after launch.
