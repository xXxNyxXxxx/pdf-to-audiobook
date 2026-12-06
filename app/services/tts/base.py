from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


class TTSProviderError(Exception):
    """Raised when an external TTS API fails, rejects auth, or exceeds quota."""
    pass


@dataclass(frozen=True)
class VoiceOption:
    id: str
    name: str
    description: str


class BaseTTSProvider(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable name for UI attribution (e.g., 'ElevenLabs')."""
        pass

    @abstractmethod
    def get_available_voices(self) -> list[VoiceOption]:
        """Return voices available for the frontend selector."""
        pass

    @abstractmethod
    def synthesize(self, text: str, voice_id: str, output_path: Path) -> Path:
        """Convert text to an MP3 file at output_path and return the Path."""
        pass

    @abstractmethod
    def get_remaining_quota(self) -> int | None:
        """Return remaining free character quota, or None if unavailable."""
        pass