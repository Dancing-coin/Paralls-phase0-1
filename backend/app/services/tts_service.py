import base64
import io
import json
import os
import struct
import wave
from dataclasses import dataclass
from http.client import IncompleteRead
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from app.config import Settings, settings
from app.models.dialogue_audio import DialogueAudio
from app.services.tts_voice_profiles import (
    TTSProviderCapabilities,
    TTSVoiceBinding,
    TTSVoiceProfileError,
    TTSVoiceProfileResolver,
)


class TTSProviderError(RuntimeError):
    pass


class TTSProvider(Protocol):
    """Adapter boundary for a provider that returns one complete PCM WAV clip."""

    provider_name: str
    capabilities: TTSProviderCapabilities

    def synthesize(self, *, content: str, voice_id: str, presentation_instruction: str | None = None) -> bytes: ...


@dataclass(frozen=True)
class _PcmWavInfo:
    sample_rate_hz: int
    channels: int
    duration_ms: int


class OpenAICompatibleTTSProvider:
    """HTTP slot for providers accepting OpenAI's /audio/speech request shape."""

    provider_name = "openai_compatible"

    def __init__(self, configuration: Settings) -> None:
        if not configuration.tts_provider_endpoint or not configuration.tts_provider_api_key or not configuration.tts_provider_model:
            raise TTSProviderError("openai_compatible TTS requires endpoint, API key, and model")
        self._endpoint = configuration.tts_provider_endpoint
        self._api_key = configuration.tts_provider_api_key
        self._model = configuration.tts_provider_model
        self._sample_rate_hz = configuration.tts_output_sample_rate_hz
        self._timeout_seconds = configuration.tts_provider_timeout_seconds
        self.capabilities = TTSProviderCapabilities(
            provider_name=self.provider_name,
            supported_models=frozenset({self._model}),
            supported_catalog_contracts=frozenset({"tts_voice_catalog.v1"}),
            catalog_revision_policy="configuration_pinned",
            supports_presentation_instruction=False,
        )

    def synthesize(self, *, content: str, voice_id: str, presentation_instruction: str | None = None) -> bytes:
        if presentation_instruction is not None:
            raise TTSProviderError("openai_compatible TTS does not declare presentation-instruction support")
        body = json.dumps(
            {
                "model": self._model,
                "input": content,
                "voice": voice_id,
                "response_format": "wav",
                "sample_rate": self._sample_rate_hz,
            }
        ).encode("utf-8")
        request = Request(
            self._endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "Accept": "audio/wav",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            raise TTSProviderError("TTS provider request failed") from exc


class DashScopeHttpTTSProvider:
    """DashScope non-realtime TTS adapter returning the downloaded complete WAV clip."""

    provider_name = "dashscope_http"
    _SUPPORTED_MODELS = frozenset({"qwen-audio-3.0-tts-flash"})

    def __init__(self, configuration: Settings) -> None:
        if not configuration.tts_provider_endpoint or not configuration.tts_provider_api_key or not configuration.tts_provider_model:
            raise TTSProviderError("dashscope_http TTS requires endpoint, API key, and model")
        endpoint = urlparse(configuration.tts_provider_endpoint)
        if (
            endpoint.scheme != "https"
            or not endpoint.netloc
            or "{" in endpoint.netloc
            or "}" in endpoint.netloc
        ):
            raise TTSProviderError("dashscope_http TTS endpoint requires a configured Workspace ID")
        self._endpoint = configuration.tts_provider_endpoint
        self._api_key = configuration.tts_provider_api_key
        self._model = configuration.tts_provider_model
        if self._model not in self._SUPPORTED_MODELS:
            raise TTSProviderError("dashscope_http TTS model does not declare voice-profile support")
        self._sample_rate_hz = configuration.tts_output_sample_rate_hz
        self._timeout_seconds = configuration.tts_provider_timeout_seconds
        self.capabilities = TTSProviderCapabilities(
            provider_name=self.provider_name,
            supported_models=self._SUPPORTED_MODELS,
            supported_catalog_contracts=frozenset({"tts_voice_catalog.v1"}),
            catalog_revision_policy="configuration_pinned",
            supports_presentation_instruction=False,
        )

    def synthesize(self, *, content: str, voice_id: str, presentation_instruction: str | None = None) -> bytes:
        if presentation_instruction is not None:
            raise TTSProviderError("dashscope_http TTS does not declare presentation-instruction support")
        body = json.dumps(
            {
                "model": self._model,
                "input": {
                    "text": content,
                    "voice": voice_id,
                    "format": "wav",
                    "sample_rate": self._sample_rate_hz,
                },
            }
        ).encode("utf-8")
        request = Request(
            self._endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                response_payload = json.loads(response.read())
        except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            raise TTSProviderError("DashScope TTS synthesis request failed") from exc

        audio_url = self._extract_audio_url(response_payload)
        download_request = Request(audio_url, headers={"Accept": "audio/wav"}, method="GET")
        try:
            with urlopen(download_request, timeout=self._timeout_seconds) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            raise TTSProviderError("DashScope TTS audio download failed") from exc

    @staticmethod
    def _extract_audio_url(response_payload: object) -> str:
        if not isinstance(response_payload, dict):
            raise TTSProviderError("DashScope TTS response must be a JSON object")
        output = response_payload.get("output")
        if not isinstance(output, dict):
            raise TTSProviderError("DashScope TTS response is missing output")
        audio = output.get("audio")
        audio_url = audio.get("url") if isinstance(audio, dict) else output.get("audio_url")
        if not isinstance(audio_url, str):
            raise TTSProviderError("DashScope TTS response did not include an HTTPS audio URL")
        parsed = urlparse(audio_url)
        if parsed.scheme == "http" and parsed.hostname and parsed.hostname.endswith(".aliyuncs.com"):
            parsed = parsed._replace(scheme="https")
            return parsed.geturl()
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            raise TTSProviderError("DashScope TTS response did not include an HTTPS audio URL")
        return audio_url


class DeepSeekHttpTTSProvider:
    provider_name = "deepseek_http"

    def __init__(self, configuration: Settings) -> None:
        if not configuration.tts_provider_endpoint or not configuration.tts_provider_api_key:
            raise TTSProviderError("deepseek_http TTS requires endpoint and API key")
        if configuration.tts_output_sample_rate_hz != 24000:
            raise TTSProviderError("deepseek_http TTS requires 24000 Hz")
        if configuration.tts_aigc_watermark:
            raise TTSProviderError("deepseek_http TTS does not support watermark")
        self._endpoint = configuration.tts_provider_endpoint
        self._api_key = configuration.tts_provider_api_key
        self._timeout_seconds = configuration.tts_provider_timeout_seconds
        self.capabilities = TTSProviderCapabilities(
            provider_name=self.provider_name, supported_models=frozenset({configuration.tts_provider_model} if configuration.tts_provider_model else ()),
            supported_catalog_contracts=frozenset({"tts_voice_catalog.v1"}),
            catalog_revision_policy="configuration_pinned", supports_presentation_instruction=False,
        )

    def synthesize(self, *, content: str, voice_id: str, presentation_instruction: str | None = None) -> bytes:
        if presentation_instruction is not None or voice_id not in {"stella", "tide"}:
            raise TTSProviderError("invalid deepseek voice or presentation instruction")
        billed = sum(2 if "\u3400" <= ch <= "\u9fff" or "\U00020000" <= ch <= "\U000323af" else 1 for ch in content)
        body = json.dumps({"text": content, "voice_id": voice_id, "format": "pcm"}, ensure_ascii=False).encode("utf-8")
        if not content.strip() or billed > 10000 or len(body) > 65536:
            raise TTSProviderError("invalid deepseek TTS text")
        request = Request(self._endpoint, data=body, headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                pcm = response.read()
        except HTTPError as exc:
            if exc.code == 400 and b"Content Exists Risk" in exc.read():
                raise TTSProviderError("provider_content_rejected") from exc
            raise TTSProviderError(f"provider_http_{exc.code}") from exc
        except (URLError, TimeoutError, ValueError, IncompleteRead, OSError) as exc:
            raise TTSProviderError("provider_request_failed") from exc
        if not pcm or len(pcm) % 2:
            raise TTSProviderError("provider_invalid_audio")
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(24000)
            wav.writeframes(pcm)
        return output.getvalue()


class MiniMaxHttpTTSProvider:
    provider_name = "minimax_http"

    def __init__(self, configuration: Settings) -> None:
        if not configuration.tts_provider_endpoint or not configuration.tts_provider_api_key or not configuration.tts_provider_model:
            raise TTSProviderError("minimax_http TTS requires endpoint, API key, and model")
        if configuration.tts_output_sample_rate_hz not in {8000, 16000, 22050, 24000, 32000, 44100}:
            raise TTSProviderError("minimax_http TTS sample rate invalid")
        self._endpoint = configuration.tts_provider_endpoint
        self._api_key = configuration.tts_provider_api_key
        self._model = configuration.tts_provider_model
        self._watermark = configuration.tts_aigc_watermark
        self._sample_rate_hz = configuration.tts_output_sample_rate_hz
        self._timeout_seconds = configuration.tts_provider_timeout_seconds
        self.capabilities = TTSProviderCapabilities(
            provider_name=self.provider_name, supported_models=frozenset({self._model}),
            supported_catalog_contracts=frozenset({"tts_voice_catalog.v1"}),
            catalog_revision_policy="configuration_pinned", supports_presentation_instruction=False,
        )

    def synthesize(self, *, content: str, voice_id: str, presentation_instruction: str | None = None) -> bytes:
        if not content.strip() or len(content) >= 10000 or not voice_id.strip() or voice_id == "default" or presentation_instruction is not None:
            raise TTSProviderError("invalid minimax TTS input")
        payload = {"model": self._model, "text": content, "stream": False, "output_format": "hex",
                           "voice_setting": {"voice_id": voice_id},
                           "audio_setting": {"format": "wav", "sample_rate": self._sample_rate_hz, "channel": 1}}
        if self._watermark:
            payload["aigc_watermark"] = True
        body = json.dumps(payload).encode()
        request = Request(self._endpoint, data=body, headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                payload = json.loads(response.read())
            status = payload["base_resp"]["status_code"]
            if status != 0:
                code = {1004: "provider_authentication_failed", 1039: "provider_rate_limited",
                        1042: "provider_invalid_characters", 2013: "provider_invalid_parameters"}.get(status)
                raise TTSProviderError(code or f"provider_response_failed status_code={status} status_msg={payload['base_resp'].get('status_msg', '')}")
            audio = bytes.fromhex(payload["data"]["audio"])
            _inspect_pcm_wav(audio, expected_sample_rate_hz=self._sample_rate_hz)
            return audio
        except HTTPError as exc:
            raise TTSProviderError(f"provider_http_{exc.code}") from exc
        except (URLError, TimeoutError, ValueError, KeyError, TypeError, IncompleteRead, OSError) as exc:
            raise TTSProviderError("provider_response_invalid_or_failed") from exc


class TTSService:
    def __init__(self, *, configuration: Settings | None = None, provider: TTSProvider | None = None) -> None:
        self._configuration = configuration or settings
        self._provider = provider
        self._voice_profile_resolver = TTSVoiceProfileResolver(self._configuration)

    def synthesize(self, actor_id: str, content: str) -> DialogueAudio:
        voice_id = self._legacy_voice_id(actor_id)
        if self._configuration.tts_mode == "stub":
            if os.getenv("TTS_REQUIRE_REAL", "").strip() == "1":
                raise TTSProviderError("real TTS provider required; stub mode is disabled")
            return self._stub_audio(actor_id=actor_id, voice_id=voice_id)

        try:
            provider = self._provider or self._build_provider()
            voice_id = self.resolve_voice_id(actor_id, provider=provider)
            presentation_instruction = self.resolve_presentation_instruction(actor_id, provider=provider)
            wav_bytes = self._synthesize_provider(
                provider,
                content=content,
                voice_id=voice_id,
                presentation_instruction=presentation_instruction,
            )
            wav = _inspect_pcm_wav(wav_bytes, expected_sample_rate_hz=self._configuration.tts_output_sample_rate_hz)
            encoded_payload = base64.b64encode(wav_bytes).decode("ascii")
            if len(encoded_payload) > self._configuration.tts_max_encoded_payload_bytes:
                raise TTSProviderError("provider WAV exceeds the configured encoded payload budget")
        except (TTSProviderError, TTSVoiceProfileError):
            if os.getenv("TTS_REQUIRE_REAL", "").strip() == "1":
                raise
            return self._fallback_audio(actor_id=actor_id, voice_id=voice_id)

        return DialogueAudio(
            mode="clip",
            status="ready",
            provider=provider.provider_name,
            voice_id=voice_id,
            content_type="audio/wav",
            encoding="base64",
            payload=encoded_payload,
            sample_rate_hz=wav.sample_rate_hz,
            channels=wav.channels,
            sample_format="pcm_s16le",
            duration_ms=wav.duration_ms,
        )

    def resolve_voice_id(self, actor_id: str, *, provider: TTSProvider | None = None) -> str:
        """Resolve an approved presentation binding or retain the legacy map."""
        resolved = self._voice_profile_resolver.resolve(
            actor_id,
            provider_capabilities=self._profile_provider_capabilities(provider),
        )
        return resolved if resolved is not None else self._legacy_voice_id(actor_id)

    def resolve_voice_binding(self, actor_id: str, *, provider: TTSProvider | None = None) -> TTSVoiceBinding | None:
        """Return only a validated profile binding; legacy maps intentionally return None."""
        return self._voice_profile_resolver.resolve_binding(
            actor_id,
            provider_capabilities=self._profile_provider_capabilities(provider),
        )

    def resolve_presentation_instruction(self, actor_id: str, *, provider: TTSProvider | None = None) -> str | None:
        """Return an authored profile preset only; it has no dialogue or authority inputs."""
        return self._voice_profile_resolver.resolve_presentation_instruction(
            actor_id,
            provider_capabilities=self._profile_provider_capabilities(provider),
        )

    @staticmethod
    def _synthesize_provider(
        provider: TTSProvider,
        *,
        content: str,
        voice_id: str,
        presentation_instruction: str | None,
    ) -> bytes:
        if presentation_instruction is None:
            return provider.synthesize(content=content, voice_id=voice_id)
        if not provider.capabilities.supports_presentation_instruction:
            raise TTSProviderError("configured TTS provider does not declare presentation-instruction support")
        return provider.synthesize(
            content=content,
            voice_id=voice_id,
            presentation_instruction=presentation_instruction,
        )

    @staticmethod
    def _provider_capabilities(provider: TTSProvider | None) -> TTSProviderCapabilities | None:
        if provider is None:
            return None
        capabilities = getattr(provider, "capabilities", None)
        if not isinstance(capabilities, TTSProviderCapabilities):
            raise TTSVoiceProfileError("configured TTS provider has an invalid voice-profile capability declaration")
        return capabilities

    def _profile_provider_capabilities(self, provider: TTSProvider | None) -> TTSProviderCapabilities | None:
        if not self._configuration.tts_voice_profiles_enabled:
            return None
        active_provider = provider or self._provider or self._build_provider()
        return self._provider_capabilities(active_provider)

    def _legacy_voice_id(self, actor_id: str) -> str:
        return self._configuration.tts_voice_map.get(actor_id, self._configuration.tts_default_voice)

    def _build_provider(self) -> TTSProvider:
        if self._configuration.tts_mode == "deepseek_http":
            return DeepSeekHttpTTSProvider(self._configuration)
        if self._configuration.tts_mode == "minimax_http":
            return MiniMaxHttpTTSProvider(self._configuration)
        if self._configuration.tts_mode == "openai_compatible":
            return OpenAICompatibleTTSProvider(self._configuration)
        if self._configuration.tts_mode == "dashscope_http":
            return DashScopeHttpTTSProvider(self._configuration)
        raise TTSProviderError("unsupported TTS mode")

    @staticmethod
    def _stub_audio(*, actor_id: str, voice_id: str) -> DialogueAudio:
        return DialogueAudio(
            mode="stub",
            status="stub",
            provider="stub",
            voice_id=voice_id,
            fallback_reason=f"stub://{actor_id}",
        )

    @staticmethod
    def _fallback_audio(*, actor_id: str, voice_id: str) -> DialogueAudio:
        return DialogueAudio(
            mode="stub",
            status="fallback",
            provider="stub",
            voice_id=voice_id,
            fallback_reason=f"provider_unavailable:{actor_id}",
        )


def _inspect_pcm_wav(wav_bytes: bytes, *, expected_sample_rate_hz: int) -> _PcmWavInfo:
    if len(wav_bytes) < 12 or wav_bytes[:4] != b"RIFF" or wav_bytes[8:12] != b"WAVE":
        raise TTSProviderError("provider did not return a WAV file")

    offset = 12
    fmt: tuple[int, int, int, int] | None = None
    data_size: int | None = None
    while offset + 8 <= len(wav_bytes):
        chunk_id = wav_bytes[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", wav_bytes, offset + 4)[0]
        chunk_start = offset + 8
        chunk_end = chunk_start + chunk_size
        effective_chunk_size = chunk_size
        if chunk_end > len(wav_bytes):
            if chunk_id != b"data":
                raise TTSProviderError("provider returned a truncated WAV file")
            # DashScope WAV clips can retain a streaming placeholder here even
            # though the complete PCM payload ends at EOF.
            chunk_end = len(wav_bytes)
            effective_chunk_size = chunk_end - chunk_start
        if chunk_id == b"fmt ":
            if chunk_size < 16:
                raise TTSProviderError("provider returned an invalid WAV fmt chunk")
            fmt = struct.unpack_from("<HHII", wav_bytes, chunk_start)
        elif chunk_id == b"data":
            data_size = effective_chunk_size
        offset = chunk_end + (effective_chunk_size % 2)

    if fmt is None or data_size is None:
        raise TTSProviderError("provider WAV is missing fmt or data")
    audio_format, channels, sample_rate_hz, byte_rate = fmt
    if audio_format != 1 or channels != 1 or sample_rate_hz != expected_sample_rate_hz:
        raise TTSProviderError("provider WAV must be PCM mono at the configured sample rate")
    if byte_rate != sample_rate_hz * channels * 2 or data_size % 2 != 0:
        raise TTSProviderError("provider WAV must contain 16-bit PCM samples")
    return _PcmWavInfo(
        sample_rate_hz=sample_rate_hz,
        channels=channels,
        duration_ms=(data_size * 1000) // byte_rate,
    )
