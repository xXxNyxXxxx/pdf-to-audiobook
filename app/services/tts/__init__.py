import os
from .base import BaseTTSProvider, TTSProviderError, VoiceOption
from .elevenlabs_tts import ElevenLabsProvider
from .google_tts import GoogleCloudProvider


def get_tts_provider() -> BaseTTSProvider:
    provider_name = os.getenv("TTS_PROVIDER", "elevenlabs").strip().lower()

    if provider_name == "elevenlabs":
        return ElevenLabsProvider()

    if provider_name == "google":
        return GoogleCloudProvider()

    raise TTSProviderError(f"Unsupported TTS_PROVIDER configured: '{provider_name}'")


__all__ = [
    "BaseTTSProvider",
    "TTSProviderError",
    "VoiceOption",
    "get_tts_provider",
]