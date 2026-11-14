# Speech I/O configuration

Speech I/O uses configured endpoints. DeepSeek and MiniMax domestic and international deployments share the same provider adapters; there is no cross-provider failover or automatic retry.

TTS uses `TTS_MODE=deepseek_http` or `TTS_MODE=minimax_http`, `TTS_PROVIDER_ENDPOINT`, `TTS_PROVIDER_API_KEY`, `TTS_PROVIDER_TIMEOUT_SECONDS`, `TTS_OUTPUT_SAMPLE_RATE_HZ` and the existing voice map. MiniMax also requires `TTS_PROVIDER_MODEL`. DeepSeek has no model request field, requires 24000 Hz and accepts `stella` or `tide`; its raw PCM is wrapped as WAV. MiniMax requests mono WAV and validates its contents. DeepSeek's content moderation can reject text, including war-related dialogue, with `provider_content_rejected`. Existing TTS fallback behavior still applies unless real TTS is required.

For DeepSeek voice profiles, the existing catalog requires a nonempty model label matching `TTS_PROVIDER_MODEL`; this label is configuration metadata and is not sent to DeepSeek.

`TTS_AIGC_WATERMARK` defaults to false. When true it is sent for non-streaming MiniMax synthesis; DeepSeek rejects this configuration. The effect of watermarking on WAV structure, duration and existing validation is unverified.

ASR uses `ASR_MODE=disabled|deepseek_http|minimax_http` (default disabled), `ASR_PROVIDER_ENDPOINT`, `ASR_PROVIDER_API_KEY`, `ASR_PROVIDER_MODEL` (MiniMax), `ASR_PROVIDER_TIMEOUT_SECONDS`, `ASR_MAX_AUDIO_BYTES` and `ASR_MAX_AUDIO_SECONDS`. Defaults for the limits are 8 MiB and 120 seconds. Provider maxima are DeepSeek 8 MiB / 120 seconds and MiniMax international 50 MB / 500 seconds. Audio must be 16-bit mono PCM WAV, at 8000, 16000, 22050, 24000, 32000, 44100 or 48000 Hz. DeepSeek ignores language hints; MiniMax receives the hint as a header. Both return unknown detected language.

Send a `player_input` envelope whose `intent_type` is `dialogue_audio_submit`, with the usual player input fields plus `target_actor_id`, `audio_base64`, `audio_format: "wav"`, `sample_rate_hz`, optional `language_hint` and `context_hint`. ASR acknowledgement contains the transcript and provider metadata; the existing dialogue path follows it. A rejected transcription returns an error code.

For a real smoke test, configure the endpoint and credentials from the provider's own console without sharing them, select a supported voice and a short consented audio sample, and send one request through the application. Confirm the acknowledgement and dialogue result; do not place credentials, audio or full transcripts in logs. Real provider access, account-region entitlement, and returned audio have not been verified by the fake HTTP tests. A DeepSeek response that ends cleanly after a partial PCM stream cannot be distinguished from a complete response with the available contract.

Example domestic configuration (credentials supplied separately):

```dotenv
TTS_MODE=minimax_http
TTS_PROVIDER_ENDPOINT=https://api.minimax.cn/v1/t2a_v2
TTS_PROVIDER_MODEL=speech-2.8-hd
TTS_AIGC_WATERMARK=true
ASR_MODE=minimax_http
ASR_PROVIDER_ENDPOINT=https://api.minimax.cn/v1/speech_to_text
ASR_PROVIDER_MODEL=asr-1.0
```

Example international configuration (credentials supplied separately):

```dotenv
TTS_MODE=minimax_http
TTS_PROVIDER_ENDPOINT=https://api.minimax.io/v1/t2a_v2
TTS_PROVIDER_MODEL=speech-2.8-hd
TTS_AIGC_WATERMARK=false
ASR_MODE=minimax_http
ASR_PROVIDER_ENDPOINT=https://api.minimax.io/v1/speech_to_text
ASR_PROVIDER_MODEL=asr-1.0
```
