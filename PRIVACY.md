# Airi Companion Privacy Notice

**Counsel-review draft — not yet effective**  
Proposed effective date: `[DATE]`  
Data controller/operator: `[FULL LEGAL NAME, ADDRESS, AND COUNTRY]`  
Privacy contact: `[EMAIL OR REQUEST FORM]`  
Data-protection representative/officer, if required: `[DETAILS]`

This notice describes the source build reviewed on 13 July 2026. It must be
rewritten if Airi is hosted, instrumented, sold through an app store, connected
to new tools, or packaged with different providers. It is not a substitute for
a jurisdiction-specific privacy assessment.

## 1. Current architecture in plain language

The reviewed build is a single-user, local-first web application served from a
loopback address. It has no Airi-operated user account service, advertising SDK,
or product-analytics SDK in the reviewed files. Local-first does **not** mean
fully offline: when you choose OpenAI, Google, a browser speech service, or
another integration, content is sent to that provider.

The local gateway is not designed to be exposed to a network. A commercial
hosted version would create materially different collection, security, cookie,
controller/processor, and retention obligations.

## 2. Data the application can process

Depending on the features you choose, Airi can process:

* microphone audio, synthesized audio, speech transcripts, typed messages, and
  model responses;
* companion settings, persona and system instructions, relationship style,
  provider/model selections, captions, scenes, outfits, and approval settings;
* saved memories, conversation history, local notes, agent tasks, tool requests,
  approval decisions, and activity records;
* uploaded voice-reference recordings, voice names, consent confirmations,
  derived conditioning/cache files, and generated audio;
* API keys or local endpoint credentials you enter, and server-side keys an
  operator places in `.env`;
* technical information such as request method, route, response status,
  latency, local IP/port, error details, model health, and GPU-memory status; and
* any personal information or sensitive information that you put into a prompt,
  memory, recording, system instruction, or tool call.

Voice recordings and derived voice representations may be regulated as
biometric, voiceprint, or other sensitive data in some jurisdictions. Do not
collect them commercially until counsel has identified a legal basis, consent
language, retention schedule, deletion process, and any registration or notice
requirements.

## 3. Where data goes

| Feature | Destination | Typical data | Current storage behaviour |
| --- | --- | --- | --- |
| Interface settings, notes, onboarding, optional history | Browser `localStorage` | Settings and text | Remains in that browser profile until cleared or removed by the browser |
| Pasted API keys | Browser `sessionStorage` | OpenAI, Google, or local key | Intended for the current tab/session; browser restore, extensions, or device compromise may still expose it |
| Server API keys | Local `.env`/process environment | Provider credentials | Remains on the device until the operator removes it |
| Durable memory | `data/memories.json` | User-approved facts/preferences and metadata | Remains until deleted through Memory or removed from disk |
| Chatterbox custom voice | `bridge/data/references`, `conditionals`, and `metadata` | Recording, derived `.pt` conditioning, name/metadata | Remains until deleted through the voice control or removed from disk |
| Local logs | Terminal and `bridge/data/logs` when launched that way | Route/status/timing, health, startup and error output | No automatic retention schedule is implemented |
| OpenAI Realtime | Browser-to-OpenAI media connection after local token exchange | Audio, instructions, optional transcripts, selected memory context, responses, metadata | Governed by the account, endpoint, and OpenAI data controls |
| OpenAI text/agent calls | Local gateway to OpenAI | Messages, instructions, selected memory context, tool/agent content | Governed by the account, endpoint, and OpenAI data controls |
| Gemini Live | Browser-to-Google WebSocket after local token exchange | Audio, instructions, optional transcripts, selected memory context, responses, metadata | Governed by the Google project/tier and Gemini terms |
| Gemini text | Local gateway to Google | Messages, instructions, selected memory context and responses | Governed by the Google project/tier and Gemini terms |
| Ollama/OpenAI-compatible local model | User-selected loopback endpoint | Messages, instructions, selected memory context and responses | Controlled by that local server and model |
| Chatterbox Turbo | User-selected loopback bridge | Reply text, voice ID/reference conditioning, generated audio | Local in the reviewed setup; the external Chatterbox environment has its own files and logs |
| Browser speech recognition or device speech | Browser/operating-system implementation | Microphone audio, transcript request, reply text/audio | May be local or may use the browser/OS vendor's service; offline operation is not guaranteed |

The current HTML uses system fonts and does not request Google Fonts, although
the server's Content Security Policy presently allows those domains. Remove that
unused permission before launch so a later markup change cannot silently add a
third-party font request.

## 4. Cloud-provider privacy differences

Provider terms change and endpoint-specific controls may differ. Verify the
actual account and region at launch.

* OpenAI states that API data is not used to train its models unless the
  customer opts in. Its standard API data controls describe abuse-monitoring
  logs that may contain prompts and responses and are generally retained for up
  to 30 days, subject to endpoint, legal, and approved retention controls. See
  [OpenAI API data controls](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint).
* Google's current [Gemini API Additional
  Terms](https://ai.google.dev/gemini-api/terms) distinguish unpaid and paid
  services. They state that content submitted to unpaid services may be used to
  improve Google products and may be reviewed by humans, and warn not to submit
  sensitive, confidential, or personal information. Paid-service treatment is
  different and references Google's data-processing terms and limited safety
  logging. Region-specific rules also apply.

The Operator must choose whether commercial users bring their own key or use an
Operator project. That decision determines contractual roles, billing, access,
support, abuse handling, and privacy disclosures. Do not describe cloud mode as
private or offline.

## 5. Purposes and legal bases to complete before launch

The reviewed local build processes data at the user's direction to provide the
selected conversation, memory, voice, and agent features; store preferences;
secure and troubleshoot the local service; and comply with approval choices.

A commercial Operator must document the legal basis for every purpose and
country, such as contract necessity, consent, legitimate interests, or legal
obligation. Sensitive data, voice data, adult-content data, age assurance,
fraud/abuse monitoring, and any future analytics require separate analysis. Do
not reuse conversation, voice, or memory data for training, advertising,
profiling, or product improvement unless the notice, consent, contracts, and law
clearly allow that purpose.

## 6. Retention and deletion

The current build has no central retention scheduler:

* browser settings/history/notes stay until the user clears them, the browser
  removes them, or the profile is deleted;
* durable memory stays in `data/memories.json` until deleted separately;
* custom Chatterbox voice deletion removes the application's reference,
  conditioning, and metadata files where available;
* local launcher and bridge logs stay until manually deleted; and
* provider copies follow the selected provider's account, endpoint, and legal
  retention rules.

Deletion is ordinary filesystem deletion, not secure erasure. Data may remain in
backups, snapshots, sync services, crash recovery, browser caches, provider logs,
or forensic storage. A commercial release needs written schedules for active
data, backups, security logs, legal holds, voice records, consent evidence, and
account closure, plus tested deletion and export procedures.

Before creating a release archive, remove `data/memories.json`, all
`bridge/data` content, `.env`, keys, voice recordings, voice conditionings, and
logs. The included CI packaging gate checks that these are not tracked, but it
does not sanitise arbitrary archives or the development computer.

## 7. Sharing, sales, and advertising

No advertising, data-broker, or product-analytics code was identified in the
reviewed build. The local application sends data only when needed for a
user-selected provider or local endpoint. Those provider transfers may have
specific legal classifications that depend on jurisdiction and contract; this
draft does not label them as or rule them out as a legal "sale" or "sharing."

A hosted Operator must list every processor, subprocesser, affiliate,
integration, payment provider, support provider, analytics provider, and lawful
disclosure category actually used, and provide any legally required opt-out.

## 8. International transfers

Cloud providers may process data in countries other than the user's. Before
launch, the Operator must identify hosting and provider regions, execute needed
data-processing agreements, select lawful transfer mechanisms, publish a
subprocessor list, and assess supplementary safeguards.

## 9. Security

The reviewed build uses loopback binding, same-origin routes, a restrictive
Content Security Policy, body limits, loopback allowlists for local endpoints,
session-scoped pasted keys, and redacted memory identifiers in request logs.
These measures reduce risk but cannot guarantee security. Anyone with access to
the device, browser profile, environment, logs, or local user account may be
able to read data. Browser extensions, malware, cloud providers, local models,
and tools create additional risk. See `SECURITY.md`.

## 10. Adult-only service and minors

The Service is intended only for adults and should not knowingly collect a
minor's data. If the Operator learns that a minor used the Service, it must have
a verified procedure to disable access, preserve evidence only where legally
required, delete data, and make any mandatory safety report. The final notice
must explain that procedure and provide a working contact.

## 11. Privacy choices and rights

The local build lets users toggle memory use, text/subtitles, captions, local
history, and some approval settings; inspect/delete individual memories; clear
local browser data; and delete custom voice references. These controls do not
automatically delete provider copies.

Depending on location, users may have rights to access, correct, delete, export,
restrict, object, withdraw consent, or complain to a regulator. Before launch,
the Operator must publish an authenticated request channel, response times,
appeal process, authorised-agent process, and regulator details. Withdrawing
consent does not make prior lawful processing unlawful.

## 12. Changes and contact

The final notice must state how material changes will be communicated and keep a
version history. Privacy requests should be sent to `[PRIVACY CONTACT]`. Security
issues should follow `SECURITY.md`; do not include secrets or sensitive user
content in a public issue.
