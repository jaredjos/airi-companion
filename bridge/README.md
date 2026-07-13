# Airi Chatterbox Turbo bridge

This loopback-only FastAPI service lets Airi use a local Chatterbox Turbo
installation without changing it. It loads the model once on the selected device,
caches every voice conditional on disk and in memory, and serializes voice
selection plus generation to prevent concurrent requests from mixing voices.
Missing, stale, or corrupt uploaded-voice caches are rebuilt from Airi's private
reference copy during startup.

Configure these private values in the app root's ignored `.env` file:

- `CHATTERBOX_PYTHON` — Python 3.11 executable containing the bridge dependencies
- `CHATTERBOX_MODEL_DIR` — folder containing the Chatterbox Turbo model files
- `CHATTERBOX_GIRLFRIEND_REFERENCE` — optional private reference recording you own or have permission to use
- Bridge: `http://127.0.0.1:4123`

When path variables are blank, the bridge looks for model files under
`bridge/model` and an optional reference under `bridge/voices/girlfriend.wav`.
Both folders are ignored and must never be committed. The launcher also checks
`bridge/.venv` and then a compatible `python` on `PATH`.

Double-click `Start Chatterbox Bridge.cmd` to run it independently. The main
`Start Airi.cmd` launcher also starts it automatically unless
`CHATTERBOX_AUTO_START=0` is set.

The launcher validates the loopback endpoint, recognizes an already-running Airi
bridge, prefers `CHATTERBOX_PYTHON`, discovers the installed Chatterbox virtual
environment, and falls back to a compatible `python` on `PATH`. The main launcher
writes hidden bridge startup logs to `bridge/data/logs` and continues without
Turbo voice if the optional engine cannot start.

## Frontend contract through Airi's Node gateway

- `GET /api/chatterbox/health`
- `GET /api/chatterbox/voices`
- `POST /api/chatterbox/voices?id=my_voice&name=My%20Voice&consent=true`
  with the raw audio file as the request body and its real `Content-Type`.
- `DELETE /api/chatterbox/voices/:id`
- `POST /api/chatterbox/speech` with JSON such as:

```json
{
  "model": "chatterbox-turbo",
  "input": "Hello! I'm happy to see you.",
  "voice": "builtin",
  "response_format": "wav",
  "temperature": 0.8,
  "baseUrl": "http://127.0.0.1:4123"
}
```

The speech response is `audio/wav`. The always-available built-in voice ID is
`builtin`; an installed private `girlfriend` voice is reported only when its
ignored reference file is present. Neither installed voice can be deleted. A voice upload may instead provide
`X-Voice-Id`, `X-Voice-Name`, and `X-Voice-Consent: true` headers.
Health, list, upload, and delete routes also accept an optional URL-encoded
`baseUrl` query parameter. The speech route accepts `baseUrl` (or `endpoint`) in
its JSON body. The gateway rejects non-loopback hosts, credentials, fragments,
and query strings in a configured base URL.

### Low-latency streaming contract

The original `POST /v1/audio/speech` endpoint remains unchanged and returns one
complete in-memory WAV response. The bridge also exposes:

- `POST /v1/audio/speech/stream`
- Response body: headerless mono signed PCM16 little-endian
- Response header: `Content-Type: audio/pcm;rate=24000;channels=1;format=s16le`
- Stable metadata headers: `X-Airi-Sample-Rate`, `X-Airi-Channels`,
  `X-Airi-Synthesis-Chunks`, `X-Airi-Stream-Protocol: raw-pcm-s16le-v1`,
  `X-Airi-Streaming-Mode: sentence-pipelined`, and
  `X-Airi-Native-Model-Streaming: false`

Example request:

```json
{
  "model": "chatterbox-turbo",
  "input": "A complete reply can be sent once. Airi starts after the first phrase while later phrases synthesize.",
  "voice": "builtin",
  "response_format": "pcm",
  "first_chunk_chars": 110,
  "chunk_chars": 180,
  "minimum_chunk_chars": 48,
  "temperature": 0.78,
  "top_p": 0.92,
  "top_k": 250,
  "repetition_penalty": 1.2
}
```

HTTP response chunks are transport fragments, not WAV files or sentence
boundaries. A client should read `response.body`, retain an odd trailing byte if
one ever arrives, decode successive little-endian `Int16` samples using the
reported sample rate, and schedule them in order on one audio queue. Aborting
the request cancels delivery; any synthesis already running finishes its current
phrase before the GPU lock is released.

The installed `ChatterboxTurboTTS.generate()` method is not a generator and
returns a complete waveform tensor. Consequently, this endpoint uses the safest
available low-latency strategy: it splits one reply at natural sentence/phrase
boundaries, generates the short first phrase, streams its raw PCM immediately,
then synthesizes later phrases while the client is playing prior audio. No
temporary speech files are written. This is phrase-pipelined streaming rather
than native token-level model streaming.

Speech text goes directly to Chatterbox Turbo after trimming outer whitespace.
There is no Ollama call, LLM voice direction, paraphrase, or response rewrite in
this bridge. Chatterbox's own punctuation normalizer still runs inside the
installed package.

Uploads accept raw WAV, FLAC, MP3, M4A, OGG, or WebM up to 20 MiB by default.
The reference must be longer than five seconds. Six to fifteen seconds of clean,
single-speaker audio is recommended. Only upload a voice you own or have clear
permission to clone.

## Configuration

The main `.env.example` documents all supported variables. The most useful are
`CHATTERBOX_MODEL_DIR`, `CHATTERBOX_GIRLFRIEND_REFERENCE`,
`CHATTERBOX_MAX_UPLOAD_BYTES`, and `CHATTERBOX_GENERATION_TIMEOUT_MS`.

## Latency behavior

- The model and any installed private reference conditioning are loaded only once.
- Built-in, installed private, and uploaded conditionals remain resident on the CUDA
  device, so switching voices does not re-encode a reference clip.
- RTX TF32 matmul is enabled by default. Inference mode is always used. Forced
  autocast and `torch.compile` remain disabled because the installed Turbo
  package does not declare those paths safe.
- `CHATTERBOX_WARMUP=1` performs one short generation after all caches load. This
  increases startup time but removes much of the first spoken turn's cold cost.
- The default sampling profile uses top-k 250, top-p 0.92, temperature 0.78, and
  repetition penalty 1.2. Requests can still override these fields.
- Keep spoken turns near `CHATTERBOX_RECOMMENDED_TURN_CHARS` (420 by default) for
  responsive conversation. The bridge accepts longer requests up to the normal
  configured limit. For the streaming endpoint, defaults can be tuned with
  `CHATTERBOX_STREAM_FIRST_CHUNK_CHARS` (110),
  `CHATTERBOX_STREAM_CHUNK_CHARS` (180),
  `CHATTERBOX_STREAM_MIN_CHUNK_CHARS` (48), and
  `CHATTERBOX_STREAM_TRANSPORT_CHUNK_BYTES` (32768). Smaller synthesis chunks
  reduce time-to-first-audio but can make prosody less continuous.

`GET /health` reports startup phases, cache hits/rebuilds, queue depth, CUDA
memory, generation defaults, and the latest generation's queue, synthesis,
encoding, total, audio-duration, throughput, and real-time-factor measurements.
Direct `POST /v1/audio/speech` responses also include `Server-Timing` plus:

- `X-Airi-Queue-Ms`
- `X-Airi-Generation-Ms`
- `X-Airi-Encoding-Ms`
- `X-Airi-Total-Ms`
- `X-Airi-Audio-Duration-Ms`
- `X-Airi-Real-Time-Factor`
- `X-Airi-Text-Policy: direct-exact-no-llm-rewrite`

If the launcher cannot use the configured environment on the host PC, point
`CHATTERBOX_PYTHON` at a compatible Python 3.11 environment containing FastAPI,
Uvicorn, Torch, Torchaudio, Librosa, and Chatterbox Turbo.
