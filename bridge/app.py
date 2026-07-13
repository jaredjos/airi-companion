"""Loopback-only Chatterbox Turbo voice service owned by Airi Companion.

The model is loaded once. Voice conditionals are cached on disk and the selected
voice plus generation are protected by the same lock so concurrent requests can
never bleed one voice into another.
"""

from __future__ import annotations

import io
import json
import math
import os
import re
import threading
import time
import uuid
import wave
from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import librosa
import numpy as np
import torch
from chatterbox.tts_turbo import ChatterboxTurboTTS, Conditionals
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool


BRIDGE_ROOT = Path(__file__).resolve().parent
DATA_ROOT = Path(os.getenv("CHATTERBOX_DATA_DIR") or (BRIDGE_ROOT / "data")).resolve()
REFERENCE_ROOT = DATA_ROOT / "references"
CONDITIONALS_ROOT = DATA_ROOT / "conditionals"
METADATA_ROOT = DATA_ROOT / "metadata"
STAGING_ROOT = DATA_ROOT / "staging"

MODEL_DIR = Path(
    os.getenv("CHATTERBOX_MODEL_DIR") or (BRIDGE_ROOT / "model")
).resolve()
GIRLFRIEND_REFERENCE = Path(
    os.getenv("CHATTERBOX_GIRLFRIEND_REFERENCE")
    or (BRIDGE_ROOT / "voices" / "girlfriend.wav")
).resolve()
DEVICE = os.getenv("CHATTERBOX_DEVICE", "cuda").strip() or "cuda"


def _bounded_env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return min(maximum, max(minimum, value))


MAX_UPLOAD_BYTES = _bounded_env_int(
    "CHATTERBOX_MAX_UPLOAD_BYTES", 20 * 1024 * 1024, 1024 * 1024, 64 * 1024 * 1024
)
MAX_OUTPUT_BYTES = _bounded_env_int(
    "CHATTERBOX_MAX_OUTPUT_BYTES", 32 * 1024 * 1024, 1024 * 1024, 128 * 1024 * 1024
)
MAX_TEXT_CHARS = _bounded_env_int("CHATTERBOX_MAX_TEXT_CHARS", 3000, 250, 5000)


def _env_flag(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


def _bounded_env_float(
    name: str, default: float, minimum: float, maximum: float
) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        return default
    if not math.isfinite(value):
        return default
    return min(maximum, max(minimum, value))


WARMUP_ENABLED = _env_flag("CHATTERBOX_WARMUP", True)
WARMUP_TEXT = (os.getenv("CHATTERBOX_WARMUP_TEXT") or "Hi!").strip()[:80] or "Hi!"
ALLOW_TF32 = _env_flag("CHATTERBOX_ALLOW_TF32", True)
FAST_TEMPERATURE = _bounded_env_float(
    "CHATTERBOX_FAST_TEMPERATURE", 0.78, 0.05, 2.0
)
FAST_TOP_P = _bounded_env_float("CHATTERBOX_FAST_TOP_P", 0.92, 0.05, 1.0)
FAST_TOP_K = _bounded_env_int("CHATTERBOX_FAST_TOP_K", 250, 1, 2000)
FAST_REPETITION_PENALTY = _bounded_env_float(
    "CHATTERBOX_FAST_REPETITION_PENALTY", 1.2, 1.0, 2.0
)
RECOMMENDED_TURN_CHARS = _bounded_env_int(
    "CHATTERBOX_RECOMMENDED_TURN_CHARS", 420, 80, MAX_TEXT_CHARS
)
STREAM_FIRST_CHUNK_CHARS = _bounded_env_int(
    "CHATTERBOX_STREAM_FIRST_CHUNK_CHARS", 110, 40, 320
)
STREAM_CHUNK_CHARS = _bounded_env_int(
    "CHATTERBOX_STREAM_CHUNK_CHARS", 180, 80, 600
)
STREAM_MIN_CHUNK_CHARS = _bounded_env_int(
    "CHATTERBOX_STREAM_MIN_CHUNK_CHARS", 48, 20, 200
)
STREAM_TRANSPORT_CHUNK_BYTES = _bounded_env_int(
    "CHATTERBOX_STREAM_TRANSPORT_CHUNK_BYTES", 32 * 1024, 4096, 256 * 1024
)
# PCM16 samples are two bytes. Yield even bridge chunks while still requiring
# clients to tolerate arbitrary split/coalesced HTTP transport boundaries.
STREAM_TRANSPORT_CHUNK_BYTES -= STREAM_TRANSPORT_CHUNK_BYTES % 2

SAFE_VOICE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")
RESERVED_VOICE_IDS = frozenset({"builtin", "girlfriend"})
CONSENT_VALUES = frozenset(
    {"1", "true", "yes", "confirmed", "i-own-it", "i_have_permission"}
)
CONTENT_TYPES = {
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/flac": ".flac",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/ogg": ".ogg",
    "audio/webm": ".webm",
}
REQUIRED_MODEL_FILES = (
    "ve.safetensors",
    "t3_turbo_v1.safetensors",
    "s3gen_meanflow.safetensors",
    "vocab.json",
    "merges.txt",
    "added_tokens.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "conds.pt",
)

MODEL: ChatterboxTurboTTS | None = None
MODEL_LOCK = threading.RLock()
METRICS_LOCK = threading.Lock()
VOICE_CONDITIONALS: dict[str, Conditionals] = {}
VOICE_METADATA: dict[str, dict] = {}
STARTUP_METRICS: dict = {
    "startedAt": None,
    "readyAt": None,
    "modelLoadMs": None,
    "girlfriendConditioningMs": None,
    "uploadedVoiceCacheMs": None,
    "warmupMs": None,
    "totalMs": None,
}
VOICE_CACHE_METRICS: dict = {"hits": 0, "rebuilt": 0, "created": 0, "failed": 0}
LAST_GENERATION: dict | None = None
TOTAL_GENERATIONS = 0
WAITING_REQUESTS = 0
GENERATION_ACTIVE = False
FAST_PATH_METRICS: dict = {}


class SpeechRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str = "chatterbox-turbo"
    input: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)
    voice: str = "builtin"
    response_format: str = "wav"
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    temperature: float = Field(default=FAST_TEMPERATURE, ge=0.05, le=2.0)
    top_p: float = Field(default=FAST_TOP_P, ge=0.05, le=1.0)
    top_k: int = Field(default=FAST_TOP_K, ge=1, le=2000)
    repetition_penalty: float = Field(
        default=FAST_REPETITION_PENALTY, ge=1.0, le=2.0
    )


class StreamingSpeechRequest(SpeechRequest):
    """Sentence-pipelined raw PCM output for low time-to-first-audio."""

    response_format: str = "pcm"
    first_chunk_chars: int = Field(
        default=STREAM_FIRST_CHUNK_CHARS, ge=40, le=320
    )
    chunk_chars: int = Field(default=STREAM_CHUNK_CHARS, ge=80, le=600)
    minimum_chunk_chars: int = Field(
        default=STREAM_MIN_CHUNK_CHARS, ge=20, le=200
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _elapsed_ms(started: float, ended: float | None = None) -> float:
    return round(((ended if ended is not None else time.perf_counter()) - started) * 1000, 2)


def _configure_fast_paths() -> dict:
    settings = {
        "inferenceMode": True,
        "conditionalsResidentOnDevice": True,
        "tf32": False,
        "matmulPrecision": None,
        "autocast": False,
        "torchCompile": False,
    }
    if DEVICE.startswith("cuda") and torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = ALLOW_TF32
        torch.backends.cudnn.allow_tf32 = ALLOW_TF32
        torch.set_float32_matmul_precision("high" if ALLOW_TF32 else "highest")
        settings["tf32"] = ALLOW_TF32
        settings["matmulPrecision"] = "high" if ALLOW_TF32 else "highest"
    return settings


def _safe_voice_id(value: str | None) -> str:
    voice_id = (value or "").strip().lower()
    if not SAFE_VOICE_ID.fullmatch(voice_id):
        raise HTTPException(
            status_code=400,
            detail="Voice id must be 2-40 lowercase letters, numbers, hyphens, or underscores.",
        )
    return voice_id


def _safe_voice_name(value: str | None) -> str:
    name = " ".join((value or "").split())
    if not name or len(name) > 64 or any(ord(char) < 32 for char in name):
        raise HTTPException(
            status_code=400,
            detail="Voice name must contain 1-64 printable characters.",
        )
    return name


def _query_or_header(request: Request, query_names: tuple[str, ...], header: str) -> str | None:
    for name in query_names:
        value = request.query_params.get(name)
        if value is not None:
            return value
    return request.headers.get(header)


def _require_loopback(request: Request) -> None:
    client = request.client.host.lower().strip("[]") if request.client else ""
    if client == "::1" or client.startswith("::ffff:127.") or client.startswith("127."):
        return
    raise HTTPException(status_code=403, detail="Chatterbox is available only on this computer.")


def _audio_kind(data: bytes) -> str | None:
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data.startswith(b"fLaC"):
        return "flac"
    if data.startswith(b"ID3") or (len(data) >= 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0):
        return "mp3"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "mp4"
    if data.startswith(b"OggS"):
        return "ogg"
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm"
    return None


def _atomic_json(path: Path, payload: dict) -> None:
    temporary = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _atomic_conditionals(path: Path, conditionals: Conditionals) -> None:
    temporary = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
    conditionals.save(temporary)
    os.replace(temporary, path)


def _write_pcm16_wav(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    if not math.isfinite(peak) or peak <= 0:
        raise ValueError("The reference audio is silent or invalid.")
    normalized = np.clip(samples / max(1.0, peak), -1.0, 1.0)
    pcm = (normalized * 32767.0).astype("<i2")
    temporary = path.with_suffix(f".{uuid.uuid4().hex}.tmp")
    with wave.open(str(temporary), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(int(sample_rate))
        output.writeframes(pcm.tobytes())
    os.replace(temporary, path)


def _wav_bytes(wav_tensor: torch.Tensor, sample_rate: int) -> bytes:
    samples = wav_tensor.detach().float().cpu().numpy()
    if samples.ndim == 1:
        samples = samples[np.newaxis, :]
    samples = np.nan_to_num(samples, nan=0.0, posinf=1.0, neginf=-1.0)
    samples = np.clip(samples, -1.0, 1.0)
    interleaved = (samples.T * 32767.0).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(samples.shape[0])
        output.setsampwidth(2)
        output.setframerate(int(sample_rate))
        output.writeframes(interleaved.tobytes())
    result = buffer.getvalue()
    if len(result) > MAX_OUTPUT_BYTES:
        raise HTTPException(status_code=413, detail="Generated audio exceeded the output limit.")
    return result


def _pcm16_bytes(wav_tensor: torch.Tensor) -> bytes:
    """Encode a generated tensor as interleaved signed little-endian PCM16."""

    samples = wav_tensor.detach().float().cpu().numpy()
    if samples.ndim == 1:
        samples = samples[np.newaxis, :]
    samples = np.nan_to_num(samples, nan=0.0, posinf=1.0, neginf=-1.0)
    samples = np.clip(samples, -1.0, 1.0)
    return (samples.T * 32767.0).astype("<i2").tobytes()


def _stream_text_chunks(
    value: str,
    *,
    first_chunk_chars: int,
    chunk_chars: int,
    minimum_chunk_chars: int,
) -> list[str]:
    """Split on natural boundaries while keeping the first audible phrase short.

    Chatterbox Turbo's installed ``generate`` API returns a complete tensor and
    has no token/audio iterator. Pipelining bounded phrases is therefore the
    earliest safe point at which this bridge can release playable audio.
    """

    text = " ".join(value.strip().split())
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(text):
        maximum = first_chunk_chars if not chunks else chunk_chars
        remaining = len(text) - start
        if remaining <= maximum:
            chunks.append(text[start:].strip())
            break

        minimum = min(minimum_chunk_chars, maximum, remaining)
        minimum_end = min(len(text), start + minimum)
        maximum_end = min(len(text), start + maximum)
        # Do not create a tiny final synthesis call merely to obey the target
        # size. Leave at least one minimum-sized phrase whenever possible.
        # Reserve one boundary space as well; it is stripped from the next
        # phrase and therefore does not count toward its spoken length.
        tail_safe_end = len(text) - minimum - 1
        if tail_safe_end >= minimum_end:
            maximum_end = min(maximum_end, tail_safe_end)
        target_end = maximum_end
        candidates: list[tuple[int, int, int]] = []
        for end in range(minimum_end, maximum_end + 1):
            previous = text[end - 1] if end else ""
            following = text[end] if end < len(text) else ""
            if following and not following.isspace() and not previous.isspace():
                continue
            if previous in ".!?":
                priority = 0
            elif previous in ";:":
                priority = 1
            elif previous in ",—–-":
                priority = 2
            else:
                priority = 3
            candidates.append((priority, abs(end - target_end), end))

        _, _, end = min(candidates) if candidates else (4, 0, maximum_end)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end
        while start < len(text) and text[start].isspace():
            start += 1

    return chunks


def _metadata_for(voice_id: str) -> dict:
    metadata = dict(VOICE_METADATA[voice_id])
    metadata["ready"] = voice_id in VOICE_CONDITIONALS
    return metadata


def _load_uploaded_voices() -> None:
    if MODEL is None:
        raise RuntimeError("Chatterbox must be loaded before voice caches.")

    for metadata_path in sorted(METADATA_ROOT.glob("*.json")):
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            voice_id = _safe_voice_id(metadata.get("id"))
            if voice_id in RESERVED_VOICE_IDS or metadata.get("source") != "uploaded":
                continue
            reference = REFERENCE_ROOT / f"{voice_id}.wav"
            cache = CONDITIONALS_ROOT / f"{voice_id}.pt"
            if not reference.is_file():
                VOICE_CACHE_METRICS["failed"] += 1
                continue

            conditionals = None
            if cache.is_file() and cache.stat().st_mtime >= reference.stat().st_mtime:
                try:
                    conditionals = Conditionals.load(cache, map_location="cpu").to(DEVICE)
                    VOICE_CACHE_METRICS["hits"] += 1
                except Exception:
                    cache.unlink(missing_ok=True)
            elif cache.exists():
                cache.unlink(missing_ok=True)

            if conditionals is None:
                MODEL.prepare_conditionals(str(reference), norm_loudness=True)
                conditionals = MODEL.conds
                _atomic_conditionals(cache, conditionals)
                VOICE_CACHE_METRICS["rebuilt"] += 1

            VOICE_METADATA[voice_id] = {
                "id": voice_id,
                "name": _safe_voice_name(metadata.get("name")),
                "source": "uploaded",
                "deletable": True,
                "durationSeconds": float(metadata.get("durationSeconds", 0)),
                "createdAt": metadata.get("createdAt") or _utc_now(),
                "recommendedReference": "6-15 seconds of clean, single-speaker audio",
            }
            VOICE_CONDITIONALS[voice_id] = conditionals
        except Exception:
            # Ignore incomplete/corrupt user entries without making the model unavailable.
            VOICE_CACHE_METRICS["failed"] += 1
            continue


def _cuda_synchronize() -> None:
    if DEVICE.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.synchronize()


def _warm_up_model() -> None:
    STARTUP_METRICS["warmupEnabled"] = WARMUP_ENABLED
    if not WARMUP_ENABLED or MODEL is None:
        STARTUP_METRICS["warmupMs"] = 0.0
        return

    selected = VOICE_CONDITIONALS.get("builtin")
    if selected is None:
        STARTUP_METRICS["warmupMs"] = 0.0
        return

    MODEL.conds = selected
    started = time.perf_counter()
    try:
        _cuda_synchronize()
        with torch.inference_mode():
            warmed = MODEL.generate(
                WARMUP_TEXT,
                temperature=FAST_TEMPERATURE,
                top_p=FAST_TOP_P,
                top_k=FAST_TOP_K,
                repetition_penalty=FAST_REPETITION_PENALTY,
            )
        _cuda_synchronize()
        STARTUP_METRICS["warmupMs"] = _elapsed_ms(started)
        STARTUP_METRICS["warmupAudioDurationMs"] = round(
            warmed.shape[-1] / MODEL.sr * 1000, 2
        )
        del warmed
    except Exception:
        # Warm-up is an optimization; it must never make an otherwise valid
        # model unavailable.
        STARTUP_METRICS["warmupMs"] = _elapsed_ms(started)
        STARTUP_METRICS["warmupError"] = True


def _initialize_model() -> None:
    global MODEL, FAST_PATH_METRICS

    startup_started = time.perf_counter()
    STARTUP_METRICS["startedAt"] = _utc_now()
    FAST_PATH_METRICS = _configure_fast_paths()

    missing = [name for name in REQUIRED_MODEL_FILES if not (MODEL_DIR / name).is_file()]
    if missing:
        raise RuntimeError(f"Chatterbox model folder is missing: {', '.join(missing)}")
    if DEVICE == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable to Chatterbox Turbo.")

    for folder in (REFERENCE_ROOT, CONDITIONALS_ROOT, METADATA_ROOT, STAGING_ROOT):
        folder.mkdir(parents=True, exist_ok=True)

    model_started = time.perf_counter()
    MODEL = ChatterboxTurboTTS.from_local(MODEL_DIR, device=DEVICE)
    _cuda_synchronize()
    STARTUP_METRICS["modelLoadMs"] = _elapsed_ms(model_started)
    if MODEL.conds is None:
        raise RuntimeError("The built-in conds.pt voice could not be loaded.")

    VOICE_CONDITIONALS["builtin"] = MODEL.conds
    VOICE_METADATA["builtin"] = {
        "id": "builtin",
        "name": "Chatterbox Turbo Default",
        "source": "builtin",
        "deletable": False,
        "createdAt": None,
    }

    if GIRLFRIEND_REFERENCE.is_file():
        conditioning_started = time.perf_counter()
        girlfriend_cache = CONDITIONALS_ROOT / "girlfriend.pt"
        girlfriend_conds = None
        if (
            girlfriend_cache.is_file()
            and girlfriend_cache.stat().st_mtime
            >= GIRLFRIEND_REFERENCE.stat().st_mtime
        ):
            try:
                girlfriend_conds = Conditionals.load(
                    girlfriend_cache, map_location="cpu"
                ).to(DEVICE)
                STARTUP_METRICS["girlfriendCacheHit"] = True
            except Exception:
                girlfriend_cache.unlink(missing_ok=True)
        if girlfriend_conds is None:
            MODEL.prepare_conditionals(str(GIRLFRIEND_REFERENCE), norm_loudness=True)
            girlfriend_conds = MODEL.conds
            _atomic_conditionals(girlfriend_cache, girlfriend_conds)
            STARTUP_METRICS["girlfriendCacheHit"] = False
        _cuda_synchronize()
        STARTUP_METRICS["girlfriendConditioningMs"] = _elapsed_ms(
            conditioning_started
        )
        VOICE_CONDITIONALS["girlfriend"] = girlfriend_conds
        VOICE_METADATA["girlfriend"] = {
            "id": "girlfriend",
            "name": "Airi Girlfriend",
            "source": "installed-reference",
            "deletable": False,
            "createdAt": None,
        }
    else:
        STARTUP_METRICS["girlfriendCacheHit"] = None
        STARTUP_METRICS["girlfriendConditioningMs"] = 0.0

    uploaded_started = time.perf_counter()
    _load_uploaded_voices()
    _cuda_synchronize()
    STARTUP_METRICS["uploadedVoiceCacheMs"] = _elapsed_ms(uploaded_started)
    MODEL.conds = VOICE_CONDITIONALS["builtin"]
    _warm_up_model()
    STARTUP_METRICS["totalMs"] = _elapsed_ms(startup_started)
    STARTUP_METRICS["readyAt"] = _utc_now()


def _create_uploaded_voice(voice_id: str, name: str, staged_path: Path) -> dict:
    if MODEL is None:
        raise HTTPException(status_code=503, detail="Chatterbox is still loading.")

    reference_path = REFERENCE_ROOT / f"{voice_id}.wav"
    cache_path = CONDITIONALS_ROOT / f"{voice_id}.pt"
    metadata_path = METADATA_ROOT / f"{voice_id}.json"

    with MODEL_LOCK:
        if voice_id in RESERVED_VOICE_IDS or voice_id in VOICE_METADATA:
            raise HTTPException(status_code=409, detail="That voice id already exists.")
        try:
            samples, sample_rate = librosa.load(staged_path, sr=None, mono=True)
        except Exception as error:
            raise HTTPException(status_code=400, detail="The uploaded audio could not be decoded.") from error

        duration = len(samples) / float(sample_rate or 1)
        if not math.isfinite(duration) or duration <= 5.0:
            raise HTTPException(
                status_code=400,
                detail="Reference audio must be longer than 5 seconds; 6-15 seconds is recommended.",
            )
        if duration > 120:
            raise HTTPException(status_code=400, detail="Reference audio must be 120 seconds or shorter.")

        try:
            _write_pcm16_wav(reference_path, samples, int(sample_rate))
            MODEL.prepare_conditionals(str(reference_path), norm_loudness=True)
            conditionals = MODEL.conds
            _atomic_conditionals(cache_path, conditionals)
            with METRICS_LOCK:
                VOICE_CACHE_METRICS["created"] += 1
            metadata = {
                "id": voice_id,
                "name": name,
                "source": "uploaded",
                "deletable": True,
                "durationSeconds": round(duration, 2),
                "createdAt": _utc_now(),
                "recommendedReference": "6-15 seconds of clean, single-speaker audio",
            }
            _atomic_json(metadata_path, metadata)
            VOICE_CONDITIONALS[voice_id] = conditionals
            VOICE_METADATA[voice_id] = metadata
            return _metadata_for(voice_id)
        except HTTPException:
            raise
        except Exception as error:
            reference_path.unlink(missing_ok=True)
            cache_path.unlink(missing_ok=True)
            metadata_path.unlink(missing_ok=True)
            raise HTTPException(status_code=500, detail="Voice preparation failed.") from error


def _delete_uploaded_voice(voice_id: str) -> dict:
    with MODEL_LOCK:
        if voice_id in RESERVED_VOICE_IDS:
            raise HTTPException(status_code=409, detail="Installed voices cannot be deleted.")
        metadata = VOICE_METADATA.get(voice_id)
        if not metadata:
            raise HTTPException(status_code=404, detail="Voice not found.")
        if metadata.get("source") != "uploaded":
            raise HTTPException(status_code=409, detail="That voice cannot be deleted.")
        del VOICE_METADATA[voice_id]
        VOICE_CONDITIONALS.pop(voice_id, None)
        (REFERENCE_ROOT / f"{voice_id}.wav").unlink(missing_ok=True)
        (CONDITIONALS_ROOT / f"{voice_id}.pt").unlink(missing_ok=True)
        (METADATA_ROOT / f"{voice_id}.json").unlink(missing_ok=True)
        return metadata


def _generate_speech(payload: SpeechRequest) -> dict:
    global LAST_GENERATION, TOTAL_GENERATIONS, WAITING_REQUESTS, GENERATION_ACTIVE

    if MODEL is None:
        raise HTTPException(status_code=503, detail="Chatterbox is still loading.")
    voice_id = _safe_voice_id(payload.voice)
    if payload.response_format.lower() not in {"wav", "wave"}:
        raise HTTPException(status_code=400, detail="Only WAV output is supported.")
    text = payload.input.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Speech input cannot be empty.")

    request_started = time.perf_counter()
    waiting_registered = True
    with METRICS_LOCK:
        WAITING_REQUESTS += 1

    # Selection and generation intentionally share this one critical section.
    try:
        with MODEL_LOCK:
            lock_acquired = time.perf_counter()
            with METRICS_LOCK:
                WAITING_REQUESTS -= 1
                waiting_registered = False
                GENERATION_ACTIVE = True
            try:
                conditionals = VOICE_CONDITIONALS.get(voice_id)
                if conditionals is None:
                    raise HTTPException(
                        status_code=404, detail="Voice not found or not ready."
                    )
                MODEL.conds = conditionals

                generation_started = time.perf_counter()
                with torch.inference_mode():
                    generated = MODEL.generate(
                        text,
                        temperature=payload.temperature,
                        top_p=payload.top_p,
                        top_k=payload.top_k,
                        repetition_penalty=payload.repetition_penalty,
                    )
                _cuda_synchronize()
                generation_ended = time.perf_counter()

                audio_duration_ms = round(generated.shape[-1] / MODEL.sr * 1000, 2)
                encoding_started = time.perf_counter()
                audio = _wav_bytes(generated, MODEL.sr)
                completed = time.perf_counter()
                del generated

                generation_ms = _elapsed_ms(generation_started, generation_ended)
                metrics = {
                    "status": "ok",
                    "completedAt": _utc_now(),
                    "voice": voice_id,
                    "characters": len(text),
                    "inputTrimmed": text != payload.input,
                    "queueMs": _elapsed_ms(request_started, lock_acquired),
                    "generationMs": generation_ms,
                    "encodingMs": _elapsed_ms(encoding_started, completed),
                    "totalMs": _elapsed_ms(request_started, completed),
                    "audioDurationMs": audio_duration_ms,
                    "realTimeFactor": round(generation_ms / audio_duration_ms, 4)
                    if audio_duration_ms > 0
                    else None,
                    "charactersPerSecond": round(
                        len(text) / max(generation_ms / 1000, 0.001), 2
                    ),
                    "textPolicy": "direct-exact-no-llm-rewrite",
                    "profile": "turbo-fast",
                }
                with METRICS_LOCK:
                    TOTAL_GENERATIONS += 1
                    LAST_GENERATION = metrics
                return {"audio": audio, "metrics": metrics}
            finally:
                # Clear this request's busy flag before releasing MODEL_LOCK;
                # a prior request can therefore never clear a subsequent owner.
                with METRICS_LOCK:
                    GENERATION_ACTIVE = False
    except HTTPException:
        raise
    except Exception as error:
        failed = {
            "status": "error",
            "completedAt": _utc_now(),
            "voice": voice_id,
            "characters": len(text),
            "totalMs": _elapsed_ms(request_started),
            "textPolicy": "direct-exact-no-llm-rewrite",
        }
        with METRICS_LOCK:
            LAST_GENERATION = failed
        raise HTTPException(status_code=500, detail="Speech generation failed.") from error
    finally:
        with METRICS_LOCK:
            if waiting_registered and WAITING_REQUESTS > 0:
                WAITING_REQUESTS -= 1


def _prepare_stream_request(
    payload: StreamingSpeechRequest,
) -> tuple[str, str, list[str]]:
    if MODEL is None:
        raise HTTPException(status_code=503, detail="Chatterbox is still loading.")
    voice_id = _safe_voice_id(payload.voice)
    if payload.response_format.strip().lower() not in {
        "pcm",
        "pcm16",
        "pcm_s16le",
        "s16le",
    }:
        raise HTTPException(
            status_code=400,
            detail="The streaming endpoint supports raw PCM16 little-endian output only.",
        )
    text = payload.input.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Speech input cannot be empty.")
    # Validate before StreamingResponse sends HTTP 200. The generator checks
    # again under the same lock in case a deletable voice changes meanwhile.
    with MODEL_LOCK:
        if voice_id not in VOICE_CONDITIONALS:
            raise HTTPException(status_code=404, detail="Voice not found or not ready.")
    chunks = _stream_text_chunks(
        text,
        first_chunk_chars=payload.first_chunk_chars,
        chunk_chars=payload.chunk_chars,
        minimum_chunk_chars=min(
            payload.minimum_chunk_chars,
            payload.first_chunk_chars,
            payload.chunk_chars,
        ),
    )
    if not chunks:
        raise HTTPException(status_code=400, detail="Speech input cannot be empty.")
    return voice_id, text, chunks


def _stream_pcm_speech(
    payload: StreamingSpeechRequest,
    voice_id: str,
    text: str,
    text_chunks: list[str],
) -> Iterator[bytes]:
    """Generate phrase-by-phrase and release raw PCM as soon as each is ready."""

    global LAST_GENERATION, TOTAL_GENERATIONS, WAITING_REQUESTS, GENERATION_ACTIVE

    request_started = time.perf_counter()
    waiting_registered = True
    with METRICS_LOCK:
        WAITING_REQUESTS += 1

    try:
        with MODEL_LOCK:
            lock_acquired = time.perf_counter()
            with METRICS_LOCK:
                WAITING_REQUESTS -= 1
                waiting_registered = False
                GENERATION_ACTIVE = True
                LAST_GENERATION = {
                    "status": "streaming",
                    "startedAt": _utc_now(),
                    "voice": voice_id,
                    "characters": len(text),
                    "synthesisChunks": len(text_chunks),
                    "queueMs": _elapsed_ms(request_started, lock_acquired),
                    "transport": "chunked-http-pcm-s16le",
                    "textPolicy": "direct-exact-no-llm-rewrite",
                }
            try:
                if MODEL is None:
                    raise RuntimeError("Chatterbox stopped before streaming began.")
                conditionals = VOICE_CONDITIONALS.get(voice_id)
                if conditionals is None:
                    raise RuntimeError("The selected voice is no longer available.")
                MODEL.conds = conditionals
                sample_rate = int(MODEL.sr)
                generation_ms = 0.0
                encoding_ms = 0.0
                audio_duration_ms = 0.0
                total_audio_bytes = 0
                first_audio_ms: float | None = None

                for chunk_text in text_chunks:
                    generation_started = time.perf_counter()
                    with torch.inference_mode():
                        generated = MODEL.generate(
                            chunk_text,
                            temperature=payload.temperature,
                            top_p=payload.top_p,
                            top_k=payload.top_k,
                            repetition_penalty=payload.repetition_penalty,
                        )
                    _cuda_synchronize()
                    generation_ended = time.perf_counter()
                    generation_ms += _elapsed_ms(generation_started, generation_ended)
                    audio_duration_ms += generated.shape[-1] / sample_rate * 1000

                    encoding_started = time.perf_counter()
                    pcm = _pcm16_bytes(generated)
                    del generated
                    encoding_ms += _elapsed_ms(encoding_started)
                    total_audio_bytes += len(pcm)
                    if total_audio_bytes > MAX_OUTPUT_BYTES:
                        raise RuntimeError("Generated audio exceeded the output limit.")
                    if first_audio_ms is None:
                        first_audio_ms = _elapsed_ms(request_started)
                        with METRICS_LOCK:
                            LAST_GENERATION = {
                                **(LAST_GENERATION or {}),
                                "firstAudioMs": first_audio_ms,
                                "firstChunkCharacters": len(chunk_text),
                                "sampleRate": sample_rate,
                            }

                    # HTTP transport boundaries are deliberately not semantic;
                    # clients concatenate or schedule these PCM bytes in order.
                    for offset in range(0, len(pcm), STREAM_TRANSPORT_CHUNK_BYTES):
                        yield pcm[offset : offset + STREAM_TRANSPORT_CHUNK_BYTES]

                completed = time.perf_counter()
                metrics = {
                    "status": "ok",
                    "completedAt": _utc_now(),
                    "voice": voice_id,
                    "characters": len(text),
                    "inputTrimmed": text != payload.input,
                    "queueMs": _elapsed_ms(request_started, lock_acquired),
                    "firstAudioMs": first_audio_ms,
                    "generationMs": round(generation_ms, 2),
                    "encodingMs": round(encoding_ms, 2),
                    "totalMs": _elapsed_ms(request_started, completed),
                    "audioDurationMs": round(audio_duration_ms, 2),
                    "realTimeFactor": round(generation_ms / audio_duration_ms, 4)
                    if audio_duration_ms > 0
                    else None,
                    "charactersPerSecond": round(
                        len(text) / max(generation_ms / 1000, 0.001), 2
                    ),
                    "synthesisChunks": len(text_chunks),
                    "audioBytes": total_audio_bytes,
                    "sampleRate": sample_rate,
                    "transport": "chunked-http-pcm-s16le",
                    "textPolicy": "direct-exact-no-llm-rewrite",
                    "profile": "turbo-streaming",
                }
                with METRICS_LOCK:
                    TOTAL_GENERATIONS += 1
                    LAST_GENERATION = metrics
            finally:
                with METRICS_LOCK:
                    GENERATION_ACTIVE = False
    except GeneratorExit:
        with METRICS_LOCK:
            LAST_GENERATION = {
                "status": "cancelled",
                "completedAt": _utc_now(),
                "voice": voice_id,
                "characters": len(text),
                "totalMs": _elapsed_ms(request_started),
                "transport": "chunked-http-pcm-s16le",
                "textPolicy": "direct-exact-no-llm-rewrite",
            }
        raise
    except Exception as error:
        with METRICS_LOCK:
            LAST_GENERATION = {
                "status": "error",
                "completedAt": _utc_now(),
                "voice": voice_id,
                "characters": len(text),
                "totalMs": _elapsed_ms(request_started),
                "transport": "chunked-http-pcm-s16le",
                "textPolicy": "direct-exact-no-llm-rewrite",
            }
        raise RuntimeError("Speech stream generation failed.") from error
    finally:
        with METRICS_LOCK:
            if waiting_registered and WAITING_REQUESTS > 0:
                WAITING_REQUESTS -= 1


@asynccontextmanager
async def lifespan(_: FastAPI):
    _initialize_model()
    yield
    global MODEL
    with MODEL_LOCK:
        MODEL = None
        VOICE_CONDITIONALS.clear()
        VOICE_METADATA.clear()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


app = FastAPI(
    title="Airi Chatterbox Turbo Bridge",
    version="1.1.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)


@app.middleware("http")
async def loopback_only(request: Request, call_next):
    try:
        _require_loopback(request)
    except HTTPException as error:
        return JSONResponse(
            status_code=error.status_code,
            content={"detail": error.detail},
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health() -> dict:
    ready = MODEL is not None
    with METRICS_LOCK:
        startup = dict(STARTUP_METRICS)
        cache = dict(VOICE_CACHE_METRICS)
        last_generation = dict(LAST_GENERATION) if LAST_GENERATION else None
        queue = {
            "active": GENERATION_ACTIVE,
            "waiting": WAITING_REQUESTS,
            "completed": TOTAL_GENERATIONS,
        }
    gpu_memory = None
    if torch.cuda.is_available():
        gpu_memory = {
            "allocatedMiB": round(torch.cuda.memory_allocated() / 1024**2, 1),
            "reservedMiB": round(torch.cuda.memory_reserved() / 1024**2, 1),
        }
    return {
        "ok": ready,
        "status": "ready" if ready else "loading",
        "service": "airi-chatterbox-turbo",
        "model": "chatterbox-turbo",
        "device": DEVICE,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "gpuMemory": gpu_memory,
        "sampleRate": MODEL.sr if MODEL is not None else None,
        "voicesReady": len(VOICE_CONDITIONALS),
        "voicesPrecached": len(VOICE_CONDITIONALS),
        "voiceCache": cache,
        "startup": startup,
        "queue": queue,
        "lastGeneration": last_generation,
        "fastPaths": dict(FAST_PATH_METRICS),
        "generationDefaults": {
            "profile": "turbo-fast",
            "temperature": FAST_TEMPERATURE,
            "topP": FAST_TOP_P,
            "topK": FAST_TOP_K,
            "repetitionPenalty": FAST_REPETITION_PENALTY,
            "recommendedTurnCharacters": RECOMMENDED_TURN_CHARS,
            "maximumCharacters": MAX_TEXT_CHARS,
        },
        "streaming": {
            "supported": True,
            "mode": "sentence-pipelined",
            "endpoint": "/v1/audio/speech/stream",
            "transport": "chunked-http-pcm-s16le",
            "contentType": "audio/pcm;rate=<sampleRate>;channels=1;format=s16le",
            "firstChunkCharacters": STREAM_FIRST_CHUNK_CHARS,
            "chunkCharacters": STREAM_CHUNK_CHARS,
            "minimumChunkCharacters": STREAM_MIN_CHUNK_CHARS,
            "transportChunkBytes": STREAM_TRANSPORT_CHUNK_BYTES,
            "nativeModelStreaming": False,
        },
        "textPolicy": "direct-exact-no-llm-rewrite",
        "uploadLimitBytes": MAX_UPLOAD_BYTES,
        "referenceGuidance": "Use 6-15 seconds of clean, single-speaker audio.",
    }


@app.get("/v1/audio/voices")
def list_voices() -> dict:
    with MODEL_LOCK:
        voices = [_metadata_for(voice_id) for voice_id in sorted(VOICE_METADATA)]
    return {"object": "list", "voices": voices, "data": voices}


@app.post("/v1/audio/voices", status_code=status.HTTP_201_CREATED)
async def upload_voice(request: Request) -> dict:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    suffix = CONTENT_TYPES.get(content_type)
    if not suffix:
        raise HTTPException(
            status_code=415,
            detail="Upload raw WAV, FLAC, MP3, M4A, OGG, or WebM audio.",
        )

    voice_id = _safe_voice_id(
        _query_or_header(request, ("id", "voiceId", "voice_id"), "x-voice-id")
    )
    name = _safe_voice_name(
        _query_or_header(request, ("name", "voiceName", "voice_name"), "x-voice-name")
    )
    consent = (
        _query_or_header(request, ("consent",), "x-voice-consent") or ""
    ).strip().lower()
    if consent not in CONSENT_VALUES:
        raise HTTPException(
            status_code=400,
            detail="Confirm that you own or have permission to use this voice with consent=true.",
        )
    if voice_id in RESERVED_VOICE_IDS:
        raise HTTPException(status_code=409, detail="That voice id is reserved.")

    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Reference audio exceeds the upload limit.")

    chunks: list[bytes] = []
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Reference audio exceeds the upload limit.")
        chunks.append(chunk)
    audio = b"".join(chunks)
    if len(audio) < 1024:
        raise HTTPException(status_code=400, detail="Reference audio is empty or too small.")
    detected = _audio_kind(audio)
    expected = suffix.lstrip(".")
    if detected is None or (detected != expected and {detected, expected} != {"mp4", "m4a"}):
        raise HTTPException(status_code=400, detail="The audio bytes do not match the declared format.")

    STAGING_ROOT.mkdir(parents=True, exist_ok=True)
    staged = STAGING_ROOT / f"{uuid.uuid4().hex}{suffix}"
    try:
        staged.write_bytes(audio)
        voice = await run_in_threadpool(_create_uploaded_voice, voice_id, name, staged)
        return {"voice": voice}
    finally:
        staged.unlink(missing_ok=True)


@app.delete("/v1/audio/voices/{voice_id}")
def delete_voice(voice_id: str) -> dict:
    safe_id = _safe_voice_id(voice_id)
    deleted = _delete_uploaded_voice(safe_id)
    return {"deleted": True, "voice": deleted}


@app.post("/v1/audio/speech")
def speech(payload: SpeechRequest) -> Response:
    result = _generate_speech(payload)
    audio = result["audio"]
    metrics = result["metrics"]
    return Response(
        content=audio,
        media_type="audio/wav",
        headers={
            "Content-Disposition": 'inline; filename="airi-chatterbox.wav"',
            "X-Airi-Voice": payload.voice,
            "X-Airi-Queue-Ms": str(metrics["queueMs"]),
            "X-Airi-Generation-Ms": str(metrics["generationMs"]),
            "X-Airi-Encoding-Ms": str(metrics["encodingMs"]),
            "X-Airi-Total-Ms": str(metrics["totalMs"]),
            "X-Airi-Audio-Duration-Ms": str(metrics["audioDurationMs"]),
            "X-Airi-Real-Time-Factor": str(metrics["realTimeFactor"] or 0),
            "X-Airi-Text-Policy": "direct-exact-no-llm-rewrite",
            "Server-Timing": (
                f'queue;dur={metrics["queueMs"]}, '
                f'generate;dur={metrics["generationMs"]}, '
                f'encode;dur={metrics["encodingMs"]}, '
                f'total;dur={metrics["totalMs"]}'
            ),
        },
    )


@app.post("/v1/audio/speech/stream")
def speech_stream(payload: StreamingSpeechRequest) -> StreamingResponse:
    voice_id, text, chunks = _prepare_stream_request(payload)
    sample_rate = int(MODEL.sr) if MODEL is not None else 24000
    return StreamingResponse(
        _stream_pcm_speech(payload, voice_id, text, chunks),
        media_type=(
            f"audio/pcm;rate={sample_rate};channels=1;format=s16le"
        ),
        headers={
            "Content-Disposition": 'inline; filename="airi-chatterbox.pcm"',
            "X-Accel-Buffering": "no",
            "X-Airi-Voice": voice_id,
            "X-Airi-Audio-Format": "pcm_s16le",
            "X-Airi-Sample-Rate": str(sample_rate),
            "X-Airi-Channels": "1",
            "X-Airi-Synthesis-Chunks": str(len(chunks)),
            "X-Airi-Stream-Protocol": "raw-pcm-s16le-v1",
            "X-Airi-Streaming-Mode": "sentence-pipelined",
            "X-Airi-Native-Model-Streaming": "false",
            "X-Airi-Text-Policy": "direct-exact-no-llm-rewrite",
        },
    )
