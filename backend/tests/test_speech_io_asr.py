import io
import json
import wave

import pytest

from app.config import Settings
from app.services import asr_service as asr


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def read(self):
        return json.dumps(self.payload).encode()


def audio(channels=1, sample_rate=16000, width=2):
    data = io.BytesIO()
    with wave.open(data, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(width)
        wav.setframerate(sample_rate)
        wav.writeframes(b"\0" * channels * width * 160)
    return data.getvalue()


def config(mode="deepseek_http", **kwargs):
    return Settings(asr_mode=mode, asr_provider_endpoint="https://example.invalid/asr",
                    asr_provider_api_key="fake", asr_provider_model="asr-1.0", **kwargs)


@pytest.mark.parametrize("mode,response", [
    ("deepseek_http", {"text": "hello", "request_id": "r", "duration_ms": 10}),
    ("minimax_http", {"text": "hello", "trace_id": "r", "duration": 0.01}),
])
def test_asr_provider_transcribes_using_fake_http(monkeypatch, mode, response):
    requests = []
    def send(request, timeout):
        requests.append(request)
        return FakeResponse(response)
    monkeypatch.setattr(asr, "urlopen", send)
    result = asr.ASRService(config(mode)).transcribe(audio=audio(), audio_format="wav", sample_rate_hz=16000, language_hint="zh-CN")
    assert result.text == "hello" and result.request_id == "r" and result.language is None
    assert result.duration_ms == 10
    assert result.language_hint_applied is (mode == "minimax_http")
    assert requests[0].get_header("Language") == ("zh-CN" if mode == "minimax_http" else None)
    assert b'name="file"' in requests[0].data


@pytest.mark.parametrize("mode", ["deepseek_http", "minimax_http"])
@pytest.mark.parametrize("payload,rate", [(audio(channels=2), 16000), (audio(width=1), 16000), (audio(sample_rate=11025), 11025), (audio(), 24000), (b"", 16000)])
def test_asr_rejects_invalid_audio_before_http(monkeypatch, mode, payload, rate):
    monkeypatch.setattr(asr, "urlopen", lambda *a, **kw: pytest.fail("unexpected HTTP"))
    with pytest.raises(asr.ASRProviderError):
        asr.ASRService(config(mode)).transcribe(audio=payload, audio_format="wav", sample_rate_hz=rate, language_hint=None)


@pytest.mark.parametrize("mode", ["deepseek_http", "minimax_http"])
@pytest.mark.parametrize("response", [{"text": ""}, {"text": None}, {}])
def test_asr_rejects_empty_or_malformed_response(monkeypatch, mode, response):
    monkeypatch.setattr(asr, "urlopen", lambda *a, **kw: FakeResponse(response))
    with pytest.raises(asr.ASRProviderError):
        asr.ASRService(config(mode)).transcribe(audio=audio(), audio_format="wav", sample_rate_hz=16000, language_hint=None)


def test_asr_disabled_and_provider_limits():
    with pytest.raises(asr.ASRProviderError):
        asr.ASRService(Settings()).transcribe(audio=audio(), audio_format="wav", sample_rate_hz=16000, language_hint=None)
    with pytest.raises(asr.ASRProviderError):
        asr.ASRService(config(asr_max_audio_seconds=121))


def test_minimax_duration_seconds_rounds_to_milliseconds(monkeypatch):
    monkeypatch.setattr(asr, "urlopen", lambda *a, **kw: FakeResponse({"text": "hello", "duration": 26.3254}))
    result = asr.ASRService(config("minimax_http")).transcribe(audio=audio(), audio_format="wav", sample_rate_hz=16000, language_hint=None)
    assert result.duration_ms == 26325
