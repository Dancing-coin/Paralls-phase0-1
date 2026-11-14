import io
import json
import wave
from urllib.error import HTTPError

import pytest

from app.config import Settings
from app.services import tts_service as tts


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self):
        return self.body


def config(**kwargs):
    return Settings(tts_provider_endpoint="https://example.invalid/tts",
                    tts_provider_api_key="fake", **kwargs)


def wav_bytes():
    result = io.BytesIO()
    with wave.open(result, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\x00\x00" * 10)
    return result.getvalue()


def test_deepseek_pcm_to_wav_and_request(monkeypatch):
    calls = []
    def send(request, timeout):
        calls.append(json.loads(request.data))
        return FakeResponse(b"\x01\x00\x02\x00")
    monkeypatch.setattr(tts, "urlopen", send)
    provider = tts.DeepSeekHttpTTSProvider(config())
    result = provider.synthesize(content="你好", voice_id="stella")
    assert calls == [{"text": "你好", "voice_id": "stella", "format": "pcm"}]
    with wave.open(io.BytesIO(result)) as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 24000)
        assert wav.readframes(2) == b"\x01\x00\x02\x00"


def test_deepseek_voice_profile_model_is_optional_and_not_sent(monkeypatch):
    calls = []
    monkeypatch.setattr(tts, "urlopen", lambda request, timeout: calls.append(json.loads(request.data)) or FakeResponse(b"\0\0"))
    provider = tts.DeepSeekHttpTTSProvider(config(tts_provider_model="catalog-label"))
    assert provider.capabilities.supported_models == frozenset({"catalog-label"})
    provider.synthesize(content="hello", voice_id="stella")
    assert "model" not in calls[0]


@pytest.mark.parametrize("text,voice", [("", "stella"), ("中" * 5001, "stella"), ("hello", "unknown")])
def test_deepseek_rejects_invalid_input_without_http(monkeypatch, text, voice):
    monkeypatch.setattr(tts, "urlopen", lambda *a, **kw: pytest.fail("unexpected HTTP"))
    with pytest.raises(tts.TTSProviderError):
        tts.DeepSeekHttpTTSProvider(config()).synthesize(content=text, voice_id=voice)


def test_deepseek_configuration_and_content_rejection(monkeypatch):
    with pytest.raises(tts.TTSProviderError):
        tts.DeepSeekHttpTTSProvider(config(tts_output_sample_rate_hz=16000))
    def reject(request, timeout):
        raise HTTPError(request.full_url, 400, "bad request", {}, io.BytesIO(b"Content Exists Risk"))
    monkeypatch.setattr(tts, "urlopen", reject)
    with pytest.raises(tts.TTSProviderError, match="provider_content_rejected"):
        tts.DeepSeekHttpTTSProvider(config()).synthesize(content="hello", voice_id="tide")


def test_minimax_wav_request(monkeypatch):
    calls = []
    def send(request, timeout):
        calls.append(json.loads(request.data))
        return FakeResponse(json.dumps({"data": {"audio": wav_bytes().hex()}, "base_resp": {"status_code": 0}}).encode())
    monkeypatch.setattr(tts, "urlopen", send)
    provider = tts.MiniMaxHttpTTSProvider(config(tts_provider_model="speech-2.8-hd"))
    assert provider.synthesize(content="hello", voice_id="voice") == wav_bytes()
    assert calls[0]["audio_setting"]["format"] == "wav"
    assert calls[0]["audio_setting"]["sample_rate"] == 24000
    assert calls[0]["audio_setting"]["channel"] == 1
    assert calls[0]["output_format"] == "hex" and calls[0]["stream"] is False


@pytest.mark.parametrize("text", ["", "x" * 10000])
def test_minimax_rejects_invalid_text_without_http(monkeypatch, text):
    monkeypatch.setattr(tts, "urlopen", lambda *a, **kw: pytest.fail("unexpected HTTP"))
    with pytest.raises(tts.TTSProviderError):
        tts.MiniMaxHttpTTSProvider(config(tts_provider_model="model")).synthesize(content=text, voice_id="voice")


@pytest.mark.parametrize("body", [b"not json", b'{"base_resp":{"status_code":1002}}', b'{"base_resp":{"status_code":0},"data":{"audio":"xx"}}'])
def test_minimax_rejects_bad_responses(monkeypatch, body):
    monkeypatch.setattr(tts, "urlopen", lambda *a, **kw: FakeResponse(body))
    with pytest.raises(tts.TTSProviderError):
        tts.MiniMaxHttpTTSProvider(config(tts_provider_model="model")).synthesize(content="hello", voice_id="voice")


def test_watermark_and_sample_rate_requirements(monkeypatch):
    with pytest.raises(tts.TTSProviderError):
        tts.DeepSeekHttpTTSProvider(config(tts_aigc_watermark=True))
    with pytest.raises(tts.TTSProviderError):
        tts.MiniMaxHttpTTSProvider(config(tts_provider_model="m", tts_output_sample_rate_hz=48000))
    seen = []
    def send(request, timeout):
        seen.append(json.loads(request.data))
        return FakeResponse(json.dumps({"data": {"audio": wav_bytes().hex()}, "base_resp": {"status_code": 0}}).encode())
    monkeypatch.setattr(tts, "urlopen", send)
    provider = tts.MiniMaxHttpTTSProvider(config(tts_provider_model="m", tts_aigc_watermark=True))
    provider.synthesize(content="hello", voice_id="voice")
    assert seen[0]["aigc_watermark"] is True
    with pytest.raises(tts.TTSProviderError):
        provider.synthesize(content="hello", voice_id="default")


@pytest.mark.parametrize("status,code", [(1004,"provider_authentication_failed"), (1039,"provider_rate_limited"), (1042,"provider_invalid_characters"), (2013,"provider_invalid_parameters")])
def test_minimax_status_codes(monkeypatch, status, code):
    monkeypatch.setattr(tts, "urlopen", lambda *a, **k: FakeResponse(json.dumps({"base_resp": {"status_code": status, "status_msg": "bad"}}).encode()))
    with pytest.raises(tts.TTSProviderError, match=code):
        tts.MiniMaxHttpTTSProvider(config(tts_provider_model="m")).synthesize(content="hello", voice_id="voice")
