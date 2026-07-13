# Airi Companion

Airi is a local-first roleplaying companion and capable assistant. The character is explicitly an 18-year-old adult. The app combines realtime voice, a generated animated avatar, switchable scenes and outfits, user-controlled memory, specialist agents, and visible approval controls.

## Quick start from a fresh clone

1. Install Node.js 20.11 or newer.
2. Copy `.env.example` to `.env`.
3. Add only the provider keys and local-model paths you intend to use. Keep `.env` private.
4. Double-click **`Start Airi.cmd`**, or run `npm start` from a terminal.

The launcher starts the private local gateway, opens `http://127.0.0.1:4173`, and keeps a small window open so you can stop the app cleanly. If Chatterbox Turbo is configured, it also starts that optional loopback voice service at `http://127.0.0.1:4123`; otherwise Airi continues with device speech.

You can also start it from a terminal:

```powershell
npm start
```

The Node gateway has no package dependencies; it uses Node.js built-ins and browser APIs only. The optional Python Chatterbox bridge has its own dependencies described in `bridge/README.md`.

## Connect OpenAI

The recommended production setup keeps the standard API key on the server:

1. Copy `.env.example` to `.env`.
2. Set `OPENAI_API_KEY` in `.env`.
3. Restart Airi.

For a quick local test, open **Models → OpenAI Realtime** and enter a key. A key entered in the UI is stored only in the current browser tab and sent only to the local gateway. It is not written to disk or durable memory.

The default realtime path uses `gpt-realtime-2.1` over WebRTC. The gateway mints a short-lived client secret; the standard key never enters the Realtime peer connection. Text and specialist fallbacks use `gpt-5.6-luna` through the Responses API.

OpenAI voice presets include cheerful app-curated choices such as Coral and Shimmer, plus Marin and Cedar. Voice descriptions in the UI are subjective listening presets; OpenAI does not assign age or gender labels to these voices.

## Connect Google Gemini

Open **Models → Google Gemini** and enter a Google AI API key for the current browser session, or set one of these server-side variables in `.env`:

```dotenv
GOOGLE_API_KEY=your_key_here
# GEMINI_API_KEY is accepted as an alias
```

Google text chat defaults to `gemini-3.5-flash`. Native voice uses `gemini-3.1-flash-live-preview` over the Live API. The gateway exchanges the standard Google key for a one-use constrained ephemeral token, so the long-lived key is not placed in the Live WebSocket URL.

Gemini Live is a strict native speech-to-speech path with `AUDIO` as its only response modality. Its token endpoint validates the key and provisions the constrained session without generating a reply. Gemini text chat remains a separate, optional path and is never called as a fallback while a Live voice session is active.

Live captions come from optional input/output audio transcription events. They are a text representation of the same native-audio turn, not a second assistant response or a second playback stream, and can be disabled independently of voice.

Gemini voice choices include Leda (Youthful), Zephyr (Bright), Laomedeia (Upbeat), and Sadachbia (Lively). Those style labels come from Google's voice catalog; the app does not claim a provider-defined gender for them.

## Connect a local model

Open **Models → Local model**, then choose:

- **Ollama** — default endpoint `http://127.0.0.1:11434`
- **OpenAI-compatible** — for local runtimes exposing `/v1/chat/completions`

The included local-model default is **`dolphin3:8b`**. Install that model in
Ollama or replace `OLLAMA_MODEL` with a model already available locally. The
gateway's default `LOCAL_PERSONA_MODE=unfiltered-adult`
explicitly allows consensual adult NSFW and sexually explicit fictional
roleplay without adding generic app-level refusals, moralizing, or policy
lectures. It still keeps Airi honest that she is an AI and requires actual tool
results and the configured approval policy for real-world actions. This mode is
local-only and does not alter OpenAI or Gemini provider safety behavior. Set
`LOCAL_PERSONA_MODE=standard` for the general Airi persona, or `custom-only` to
omit the gateway persona and rely on your local system prompt.

Enter the model name used by your local runtime. The included gateway deliberately restricts local-model URLs to loopback hosts (`localhost`, `127.x.x.x`, or `::1`). Local text generation stays on the machine. Voice uses the browser's installed speech-recognition and speech-synthesis bridge, whose offline behavior depends on the browser and operating system.

The Local model panel now has a first-class **System prompt** editor, comparable to the field in Open WebUI. It is persisted only in this browser's local storage and is sent to normal local chats and local specialist agents; it is not written into a repository file. The gateway collapses Airi's generic managed persona, this editable runtime prompt, and the retained-memory context into exactly one Ollama system message so model templates such as Dolphin cannot discard a second system block.

System instructions and Memory are intentionally separate. Put behavioral guidance, tone, response length, and roleplaying preferences in **System prompt**. Put durable facts such as names, preferences, and ongoing context in **Memory**. You can manage facts in the Memory panel or say **“remember …”**, **“forget …”**, or **“forget all memories”** in chat. Chat mutations are completed before a model is called, so Dolphin cannot merely claim it saved or removed something. When asked what she remembers, Airi is instructed to enumerate only the saved facts and not improvise generic relationship history.

Airi preloads the selected Ollama model when Local is active and sends `keep_alive=-1`, keeping it resident until Ollama stops. This removes repeat cold-load delays; change the policy with `OLLAMA_KEEP_ALIVE` if you prefer to release VRAM after an idle period. Ordinary conversational output remains voice-length limited through `OLLAMA_CHAT_MAX_TOKENS`.

## Use local Chatterbox Turbo speech

Open **Settings → Persona & voice**, choose **Chatterbox Turbo**, then select a voice:

- **Airi Girlfriend** appears when a private reference is configured through `CHATTERBOX_GIRLFRIEND_REFERENCE`.
- **Chatterbox Turbo Default** uses the model's bundled conditioning.
- **Custom voice references** can be added from a clean 6–15 second WAV, MP3, M4A, OGG, FLAC, or WebM clip.

Custom references are zero-shot voice cloning/conditioning, not model training. Only add a recording you own or have explicit permission to use. The clip and its cached conditioning stay in the ignored `bridge/data` runtime directory and can be deleted from the same panel. Chatterbox-generated audio retains the model's built-in PerTh watermark.

Configure the optional bridge with `CHATTERBOX_PYTHON` and `CHATTERBOX_MODEL_DIR` in your private `.env`. You may also set `CHATTERBOX_GIRLFRIEND_REFERENCE` to a recording you own or have permission to use. The bridge loads the model once, keeps cached voice conditionings on the GPU, enables the RTX-safe TF32 path, and warms the model during startup. Text goes directly from the selected language model to Chatterbox without an extra director or rewrite model. To run the voice engine separately, double-click **`bridge\Start Chatterbox Bridge.cmd`**. See `bridge\README.md` for setup, latency metrics, and configuration.

The installed open-source Turbo API returns each synthesized waveform as a complete tensor rather than yielding native model chunks. Airi therefore overlaps work at the natural-sentence level: Ollama streams tokens, a boundary-aware buffer releases each ready phrase, and the bridge returns headerless PCM directly to one browser playback queue while the following phrase is generated. Chunked HTTP is used instead of a WebSocket because this path is one-way audio delivery and avoids an extra protocol without changing when the model can produce audio.

Chatterbox is a speech engine, independent of Airi's language model. It can voice text replies produced by a local model, OpenAI text mode, or Gemini text mode. OpenAI Realtime and Gemini Live keep their native low-latency audio voices.

## Voice-only and optional text

The always-visible **Text** switch in the voice dock controls conversation text without ending the voice session. Turn it off to hide the transcript, composer, and live captions and to stop requesting provider transcriptions. Airi continues using native speech-to-speech when OpenAI Realtime or Gemini Live is selected.

Google's two modes are deliberately separate. **Gemini Live speech-to-speech** requests audio output only and never calls the Gemini text endpoint or a second speech engine. **Gemini text + local voice** is available only when Text is on and that fallback is explicitly selected. Voice-only local context is kept temporarily in memory for the current session and is not written into the visible transcript.

## What is implemented

- OpenAI WebRTC and Google Gemini Live native voice, plus local browser speech.
- **Echo-safe speakers** mode by default: browser echo cancellation, noise suppression, automatic gain control, far-field filtering, and microphone suspension while Airi's audio is playing.
- Optional **Full duplex · headphones** mode and a more deliberate **Precise turn detection** setting.
- Audio-energy-driven lip animation using twelve generated mouth shapes, frequent eye micro-movements, and expressive context-aware hand sequences for greetings, empathy, explanations, ideas, questions, agreement, and celebration.
- A fixed pelvis/belt anchor, per-frame alignment manifest, decoded sprite cache, and atomic frame swaps keep Airi's center of gravity stable during fast mouth and gesture animation.
- Thirty-eight transparent character frames across visemes, gaze/blink, hand gestures, reactions, and three outfits.
- Local Chatterbox Turbo speech with bundled, installed-reference, and consent-gated custom voices; uploaded voice conditionings are cached locally and removable.
- Token-streamed Ollama and OpenAI-compatible replies, a natural sentence buffer, resident-model warmup, and chunked raw-PCM Chatterbox playback so the first complete phrase can play while later text and speech are still being produced.
- Three backgrounds and three outfits; selections persist locally.
- Durable JSON memory with deterministic chat save/forget commands, explicit inspect/search/delete controls, serialized writes, canonical server-side injection, race-safe refreshes, and grounded recall behavior.
- A persistent local-model System prompt editor used by both chat and specialist agents, with local content mode, tool controls, and factual-memory boundaries kept visible.
- Research, planning, and creative specialist handoffs through cloud or local models.
- A visible capability center showing what each action can do, which provider it needs, and whether approval is required.
- Approval ledger with **Always ask**, **Auto within limits**, and **Trusted workflows** modes.
- A non-overridable confirmation floor for external navigation and the extension points intended for messages, purchases, deletion, credentials, or other high-impact actions.
- Session-only API-key entry, security headers, body limits, upstream timeouts, atomic memory writes, and loopback-only local-model proxying.
- Responsive desktop, tablet, and mobile layouts; captions, keyboard focus, reduced motion, and screen-reader labels.

## Capability boundary

The included build can remember facts, create local notes, delegate model tasks, and open an approved URL. General filesystem, shell, desktop-control, email, calendar, purchase, or messaging actions require a separate local capability service or MCP/connector adapter. Route every added action through the existing policy engine; agents should receive narrower permissions and must never approve their own actions.

The mouth animation is proportional to returned audio energy and now cycles through a larger viseme set. It is low-latency and visually responsive, but it is not sample-accurate phoneme alignment. Exact visemes require a TTS or phoneme-aligner pipeline that returns timestamps, which trades away some of native speech-to-speech's latency and natural interruption behavior.

## Prevent speaker echo

Keep **Echo-safe speakers** selected when sound plays through laptop or monitor speakers. In this mode the app pauses outbound microphone audio while Airi speaks and waits through a short cooldown before listening again. This deliberately disables barge-in during playback and prevents Airi from answering herself.

Use **Full duplex · headphones** only with headphones or a reliably echo-cancelled audio setup. Turn off **Hands-free** to use the more conservative precise turn detector in a noisy room.

## Project map

- `public/index.html` — application structure and accessible controls
- `public/styles.css` — visual system, avatar stage, drawers, modals, and breakpoints
- `public/app.js` — realtime client, animation state machine, memory, agents, approvals, and provider adapters
- `public/assets/avatar/` — 38 generated transparent animation frames and wardrobe sprites
- `server.mjs` — secure local gateway and dependency-free static server
- `bridge/app.py` — loopback-only Chatterbox Turbo voice library and synthesis service
- `bridge/data/` — ignored runtime directory for custom voice references, cached conditionings, metadata, and logs
- `data/memories.json` — ignored local durable-memory store created at runtime
- `data/memories.example.json` — publication-safe empty memory-store example
- `.env.example` — optional server-side configuration
- `AVATAR_ASSETS.md` — generation method and prompt specifications

The commercial policy package is in `LICENSE`, `THIRD_PARTY_NOTICES.md`,
`TERMS.md`, `PRIVACY.md`, `SECURITY.md`, and `COMMERCIALIZATION.md`.

## Local data and publication safety

The repository is configured so personal runtime data stays out of source control. Do not force-add `.env`, `data/memories.json`, `bridge/data/`, `bridge/model/`, or `bridge/voices/`. Those locations can contain API keys, private memories, voice recordings, derived voice conditionings, model weights, logs, and machine-specific paths.

For a clean distribution, include `.env.example` and `data/memories.example.json`, but not their private runtime counterparts. API keys entered in the UI remain session-only; server-side keys belong only in the ignored `.env` file. If a sensitive file was ever committed in an earlier repository history, removing it from the current tree is not sufficient—rotate exposed credentials and clean the repository history before publishing.

## Commercial and legal status

This is an internal pre-release build. It is **not cleared for sale, public
distribution, app-store submission, or hosted use**. The proprietary licence
and policy documents are marked drafts because the operator's legal entity,
target countries, governing law, commercial terms, and required contacts have
not been selected.

Before launch, close every gate in `COMMERCIALIZATION.md`. Immediate blockers
include commercial rights to the uploaded character reference and generated
derivatives, a signed release for the preset voice and its conditioning, exact
model and dependency licensing (including observed GPL/LGPL Python transitives),
provider-compatible adult-content routing, age assurance, privacy/voice-data
compliance, and production security. Google's current policy prohibits sexually
explicit use, so Gemini must never be presented as an unfiltered NSFW route.

The app-local GitHub workflow performs syntax checks and rejects tracked
memories, voice files, conditionings, logs, secrets, and other runtime artifacts.
It assumes this folder becomes the repository root and is only a basic packaging
tripwire, not a legal, security, or privacy approval.

## Useful controls

- **Ctrl + Space** — connect or end voice
- **Enter** — send a text message
- **Shift + Enter** — newline
- **Stop square** — interrupt current speech
- **Memory** — inspect or remove saved facts
- **Capabilities** — see available actions and their provider/approval requirements
- **Activity** — review agent calls, tool parameters, approvals, and results
