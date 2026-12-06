import os
from pathlib import Path
import requests
from .base import BaseTTSProvider, TTSProviderError, VoiceOption


class ElevenLabsProvider(BaseTTSProvider):
    BASE_URL = "https://api.elevenlabs.io/v1"

    # Fallback premade voice if /v1/voices cannot be reached
    FALLBACK_VOICES = [
        VoiceOption("JBFqnCBsd6RMkjVDRZzb", "George", "Warm British male narrator"),
        VoiceOption("EXAVITQu4vr4xnSDxMaL", "Sarah", "Soft, clear female narration"),
        VoiceOption("TX3LPaxmHKxFdv7VOQHJ", "Liam", "Articulate young adult male"),
        VoiceOption("XB0fDUnXU5powFXDhCwa", "Charlotte", "Calm, expressive female voice"),
    ]

    def __init__(self) -> None:
        self.api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
        self.model_id = os.getenv("ELEVENLABS_MODEL_ID", "eleven_flash_v2_5").strip()
        self._cached_voices: list[VoiceOption] | None = None

        if not self.api_key:
            raise TTSProviderError(
                "ELEVENLABS_API_KEY is missing. Add it to your .env file."
            )

    @property
    def provider_name(self) -> str:
        return "ElevenLabs"

    def _headers(self, accept: str = "audio/mpeg") -> dict[str, str]:
        return {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": accept,
        }

    def get_available_voices(self) -> list[VoiceOption]:
        """Fetch free-tier-eligible voices from ElevenLabs /v1/voices and cache them."""
        if self._cached_voices is not None:
            return self._cached_voices

        try:
            response = requests.get(
                f"{self.BASE_URL}/voices",
                headers={"xi-api-key": self.api_key},
                timeout=10,
            )
            if response.ok:
                voices: list[VoiceOption] = []
                for item in response.json().get("voices", []):
                    # Free API keys can use premade, cloned, or generated voices (not paid library voices)
                    if item.get("category") in {"premade", "cloned", "generated"}:
                        labels = item.get("labels") or {}
                        desc_parts = [
                            labels.get("accent", ""),
                            labels.get("gender", ""),
                            labels.get("use_case", ""),
                        ]
                        desc = ", ".join(p for p in desc_parts if p).capitalize() or "Standard voice"
                        voices.append(
                            VoiceOption(
                                id=item["voice_id"],
                                name=item["name"],
                                description=desc,
                            )
                        )
                if voices:
                    self._cached_voices = voices
                    return self._cached_voices
        except requests.RequestException:
            pass

        self._cached_voices = self.FALLBACK_VOICES
        return self._cached_voices

    def get_remaining_quota(self) -> int | None:
        """Fetch remaining free characters from ElevenLabs /v1/user/subscription."""
        url = f"{self.BASE_URL}/user/subscription"
        try:
            response = requests.get(
                url,
                headers={"xi-api-key": self.api_key},
                timeout=10,
            )
            if response.status_code != 200:
                return None

            data = response.json()
            limit = int(data.get("character_limit", 0))
            used = int(data.get("character_count", 0))
            return max(0, limit - used)
        except requests.RequestException:
            return None

    def synthesize(self, text: str, voice_id: str, output_path: Path) -> Path:
        if not text.strip():
            raise TTSProviderError("Cannot synthesize empty text.")

        url = f"{self.BASE_URL}/text-to-speech/{voice_id}"
        params = {"output_format": "mp3_44100_128"}
        payload = {
            "text": text,
            "model_id": self.model_id,
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
            },
        }

        try:
            response = requests.post(
                url,
                params=params,
                headers=self._headers("audio/mpeg"),
                json=payload,
                timeout=60,
            )
        except requests.Timeout as exc:
            raise TTSProviderError("ElevenLabs API request timed out.") from exc
        except requests.RequestException as exc:
            raise TTSProviderError(f"Network error contacting ElevenLabs: {exc}") from exc

        if response.status_code == 401:
            raise TTSProviderError("Invalid ElevenLabs API key (401 Unauthorized).")
        if response.status_code == 402:
            raise TTSProviderError("Selected voice requires a paid ElevenLabs plan (402). Please pick a premade voice.")
        if response.status_code == 429:
            raise TTSProviderError("ElevenLabs rate limit or monthly character quota exceeded.")
        if not response.ok:
            detail = self._parse_error_detail(response)
            raise TTSProviderError(f"ElevenLabs API error ({response.status_code}): {detail}")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(response.content)
        return output_path

    @staticmethod
    def _parse_error_detail(response: requests.Response) -> str:
        try:
            data = response.json()
            detail = data.get("detail", {})
            if isinstance(detail, dict):
                return detail.get("message", str(detail))
            return str(detail)
        except ValueError:
            return response.text[:200]