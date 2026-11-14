"""Non-streaming speech recognition; audio stays in memory."""
import io
import json
import time
import wave
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from http.client import IncompleteRead
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.config import Settings
from app.services.multipart_form import encode_multipart


class ASRProviderError(RuntimeError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class ASRResult:
    text: str
    provider: str
    duration_ms: int
    request_id: str | None
    language: None
    model: str | None
    language_hint_applied: bool
    elapsed_ms: int


class ASRProvider(Protocol):
    def transcribe(self, *, audio: bytes, audio_format: str, sample_rate_hz: int,
                   language_hint: str | None) -> ASRResult: ...


class _HttpASRProvider:
    provider_name: str
    max_bytes: int
    max_seconds: int

    def __init__(self, configuration: Settings):
        if not configuration.asr_provider_endpoint or not configuration.asr_provider_api_key:
            raise ASRProviderError("provider_configuration_invalid")
        if configuration.asr_max_audio_bytes > self.max_bytes or configuration.asr_max_audio_seconds > self.max_seconds:
            raise ASRProviderError("provider_limits_invalid")
        self._config = configuration

    def transcribe(self, *, audio: bytes, audio_format: str, sample_rate_hz: int,
                   language_hint: str | None) -> ASRResult:
        duration_ms = validate_audio(audio, audio_format, sample_rate_hz, self._config)
        fields = {}
        if self.provider_name == "minimax_http":
            fields["model"] = self._config.asr_provider_model
        body, content_type = encode_multipart(fields, {"file": ("audio.wav", "audio/wav", audio)})
        headers = {"Authorization": f"Bearer {self._config.asr_provider_api_key}",
                   "Content-Type": content_type}
        applied = self.provider_name == "minimax_http" and bool(language_hint)
        if applied:
            headers["language"] = language_hint
        request = Request(self._config.asr_provider_endpoint, data=body, headers=headers, method="POST")
        start = time.monotonic()
        try:
            with urlopen(request, timeout=self._config.asr_provider_timeout_seconds) as response:
                payload = json.loads(response.read())
            text = payload["text"]
            if not isinstance(text, str) or not text.strip():
                raise ASRProviderError("provider_empty_transcript")
            request_id = payload.get("request_id" if self.provider_name == "deepseek_http" else "trace_id")
            if request_id is not None and not isinstance(request_id, str):
                raise ASRProviderError("provider_response_invalid")
            supplied_duration = payload["duration_ms" if self.provider_name == "deepseek_http" else "duration"]
            if isinstance(supplied_duration, bool) or not isinstance(supplied_duration, (int, float)) or supplied_duration < 0:
                raise ASRProviderError("provider_response_invalid")
            duration = Decimal(str(supplied_duration))
            if not duration.is_finite():
                raise ASRProviderError("provider_response_invalid")
            duration_ms = int((duration if self.provider_name == "deepseek_http" else duration * 1000)
                              .quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        except HTTPError as exc:
            raise ASRProviderError(f"provider_http_{exc.code}") from exc
        except (URLError, TimeoutError, OSError, IncompleteRead, ValueError, KeyError, TypeError, InvalidOperation) as exc:
            raise ASRProviderError("provider_request_failed") from exc
        return ASRResult(text=text, provider=self.provider_name, duration_ms=duration_ms, request_id=request_id,
                         language=None, model=self._config.asr_provider_model if self.provider_name == "minimax_http" else None,
                         language_hint_applied=applied, elapsed_ms=int((time.monotonic() - start) * 1000))


class DeepSeekHttpASRProvider(_HttpASRProvider):
    provider_name = "deepseek_http"
    max_bytes = 8 * 1024 * 1024
    max_seconds = 120


class MiniMaxHttpASRProvider(_HttpASRProvider):
    provider_name = "minimax_http"
    max_bytes = 50_000_000
    max_seconds = 500

    def __init__(self, configuration: Settings):
        super().__init__(configuration)
        if not configuration.asr_provider_model:
            raise ASRProviderError("provider_configuration_invalid")


def validate_audio(audio: bytes, audio_format: str, sample_rate_hz: int, configuration: Settings) -> int:
    if not audio or len(audio) > configuration.asr_max_audio_bytes:
        raise ASRProviderError("audio_size_invalid")
    if audio_format != "wav" or sample_rate_hz not in {8000, 16000, 22050, 24000, 32000, 44100, 48000}:
        raise ASRProviderError("audio_format_invalid")
    try:
        with wave.open(io.BytesIO(audio), "rb") as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or wav.getframerate() != sample_rate_hz or wav.getcomptype() != "NONE":
                raise ASRProviderError("audio_format_invalid")
            frames = wav.getnframes()
            if frames == 0 or len(wav.readframes(frames)) != frames * 2:
                raise ASRProviderError("audio_format_invalid")
            if frames > configuration.asr_max_audio_seconds * sample_rate_hz:
                raise ASRProviderError("audio_duration_exceeded")
            return frames * 1000 // sample_rate_hz
    except (wave.Error, EOFError) as exc:
        raise ASRProviderError("audio_format_invalid") from exc


class ASRService:
    def __init__(self, configuration: Settings, provider: ASRProvider | None = None):
        self._config = configuration
        self._provider = provider
        if provider is None and configuration.asr_mode != "disabled":
            cls = {"deepseek_http": DeepSeekHttpASRProvider, "minimax_http": MiniMaxHttpASRProvider}[configuration.asr_mode]
            self._provider = cls(configuration)

    def transcribe(self, *, audio: bytes, audio_format: str, sample_rate_hz: int,
                   language_hint: str | None) -> ASRResult:
        if self._provider is None:
            raise ASRProviderError("asr_disabled")
        validate_audio(audio, audio_format, sample_rate_hz, self._config)
        return self._provider.transcribe(audio=audio, audio_format=audio_format, sample_rate_hz=sample_rate_hz,
                                         language_hint=language_hint)
