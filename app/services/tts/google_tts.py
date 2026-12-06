import base64
import os
from pathlib import Path
import requests
from .base import BaseTTSProvider, TTSProviderError, VoiceOption


class GoogleCloudProvider(BaseTTSProvider):
    """
    Drop-in Google Cloud Text-to-Speech REST implementation.
    Activate by setting TTS_PROVIDER=google and GOOGLE_TTS_API_KEY in .env.
    """

    SYNTHESIZE_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"

    DEFAULT_VOICES = [
        VoiceOption("en-US-Neural2-F", "Neural2 Female (US)", "Natural American female voice"),
        VoiceOption("en-US-Neural2-D", "Neural2 Male (US)", "Deep American male voice"),
        VoiceOption("en-GB-Neural2-B", "Neural2 Male (UK)", "Clear British male narrator"),
        VoiceOption("en-AU-Neural2-A", "Neural2 Female (AU)", "Warm Australian female voice"),
    ]

    def __init__(self) -> None:
        self.api_key = os.getenv("GOOGLE_TTS_API_KEY", "").strip()
        if not self.api_key:
            raise TTSProviderError(
                "GOOGLE_TTS_API_KEY is missing. Add it to your .env file."
            )

    @property
    def provider_name(self) -> str:
        return "Google Cloud TTS"

    def get_available_voices(self) -> list[VoiceOption]:
        return self.DEFAULT_VOICES

    def get_remaining_quota(self) -> int | None:
        # Google Cloud TTS tracks usage in GCP Console rather than a simple balance endpoint
        return None

    def synthesize(self, text: str, voice_id: str, output_path: Path) -> Path:
        if not text.strip():
            raise TTSProviderError("Cannot synthesize empty text.")

        # Extract language code prefix (e.g., "en-US-Neural2-F" -> "en-US")
        parts = voice_id.split("-")
        language_code = f"{parts[0]}-{parts[1]}" if len(parts) >= 2 else "en-US"

        payload = {
            "input": {"text": text},
            "voice": {
                "languageCode": language_code,
                "name": voice_id,
            },
            "audioConfig": {
                "audioEncoding": "MP3",
            },
        }

        try:
            response = requests.post(
                self.SYNTHESIZE_URL,
                params={"key": self.api_key},
                json=payload,
                timeout=60,
            )
        except requests.Timeout as exc:
            raise TTSProviderError("Google Cloud TTS request timed out.") from exc
        except requests.RequestException as exc:
            raise TTSProviderError(f"Network error contacting Google Cloud TTS: {exc}") from exc

        if not response.ok:
            raise TTSProviderError(
                f"Google Cloud TTS API error ({response.status_code}): {response.text[:200]}"
            )

        audio_b64 = response.json().get("audioContent")
        if not audio_b64:
            raise TTSProviderError("Google Cloud TTS returned empty audio content.")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(base64.b64decode(audio_b64))
        return output_path