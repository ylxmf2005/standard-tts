"""Adapter Base Class"""
from abc import ABC, abstractmethod
from typing import AsyncIterator, List, Optional, Union
from pathlib import Path

from ..types import AudioResult, AudioChunk, Voice, EngineCapabilities, AudioFormat
from ..exceptions import TTSUnsupportedError


class BaseAdapter(ABC):
    """Base class for all TTS adapters"""

    # ===== Required class attributes =====
    ENGINE_NAME: str                    # Engine identifier (e.g., "openai")
    ENGINE_DISPLAY_NAME: str            # Display name (e.g., "OpenAI TTS")
    ENGINE_WEBSITE: str                 # Website URL
    ENGINE_MAINTAINER: str              # Maintainer

    CAPABILITIES: EngineCapabilities    # Engine capability declaration

    # ===== Optional class attributes =====
    CONFIG_SCHEMA: dict = {}            # Configuration parameter schema

    def __init__(self, **config):
        """Initialize adapter"""
        self._config = config

    # ===== Required methods =====

    @abstractmethod
    def synthesize(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        volume: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
        sample_rate: Optional[int] = None,
        **engine_params,
    ) -> AudioResult:
        """Synchronous speech synthesis"""
        pass

    @abstractmethod
    def list_voices(
        self,
        language: Optional[str] = None,
        gender: Optional[str] = None,
    ) -> List[Voice]:
        """List available voices"""
        pass

    # ===== Optional methods =====

    async def synthesize_stream(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params,
    ) -> AsyncIterator[AudioChunk]:
        """Streaming synthesis (must implement if capabilities.streaming=True)"""
        raise TTSUnsupportedError(
            message=f"{self.ENGINE_NAME} does not support streaming",
            engine=self.ENGINE_NAME,
            feature="streaming",
        )
        yield  # Make this a generator

    def clone_voice(
        self,
        audio: Union[bytes, Path, str],
        name: str,
        **params,
    ) -> Voice:
        """Voice cloning (must implement if capabilities.voice_cloning=True)"""
        raise TTSUnsupportedError(
            message=f"{self.ENGINE_NAME} does not support voice cloning",
            engine=self.ENGINE_NAME,
            feature="voice_cloning",
        )

    # ===== Parameter normalization methods =====

    def normalize_speed(self, speed: float) -> dict:
        """Convert unified speed to engine-native parameters"""
        if not self.CAPABILITIES.speed_control:
            return {}

        if self.CAPABILITIES.speed_range:
            min_speed, max_speed = self.CAPABILITIES.speed_range
            speed = max(min_speed, min(speed, max_speed))

        return {"speed": speed}

    def normalize_pitch(self, pitch: float) -> dict:
        """Convert unified pitch to engine-native parameters"""
        if not self.CAPABILITIES.pitch_support:
            return {}

        if self.CAPABILITIES.pitch_range:
            min_pitch, max_pitch = self.CAPABILITIES.pitch_range
            pitch = max(min_pitch, min(pitch, max_pitch))

        return {"pitch": pitch}

    def normalize_params(
        self,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        **kwargs,
    ) -> dict:
        """Normalize all parameters"""
        params = {}

        if speed != 1.0:
            params.update(self.normalize_speed(speed))

        if pitch is not None and pitch != 0.0:
            params.update(self.normalize_pitch(pitch))

        return params

    # ===== Utility methods =====

    def validate_text(self, text: str) -> None:
        """Validate text"""
        from ..exceptions import TTSTextTooLongError, TTSParameterError

        if not text or not text.strip():
            raise TTSParameterError(
                message="Text cannot be empty",
                engine=self.ENGINE_NAME,
                parameter_name="text",
                parameter_value=text,
            )

        max_len = self.CAPABILITIES.max_text_length
        if max_len and len(text) > max_len:
            raise TTSTextTooLongError(
                message=f"Text length ({len(text)}) exceeds maximum ({max_len})",
                engine=self.ENGINE_NAME,
                text_length=len(text),
                max_length=max_len,
            )

    def validate_voice(self, voice: str) -> None:
        """Validate voice ID (subclasses can override)"""
        if not voice or not voice.strip():
            from ..exceptions import TTSParameterError
            raise TTSParameterError(
                message="Voice cannot be empty",
                engine=self.ENGINE_NAME,
                parameter_name="voice",
                parameter_value=voice,
            )

    def _translate_exception(
        self,
        e: Exception,
        context: Optional[dict] = None,
    ) -> "TTSError":
        """Translate engine-specific exception to Standard-TTS exception

        Args:
            e: Original exception
            context: Additional context information

        Returns:
            Appropriate TTSError subclass
        """
        from ..exceptions import (
            TTSError,
            TTSServerError,
            TTSConnectionError,
            TTSTimeoutError,
            exception_from_http_status,
        )

        # HTTP error handling
        if hasattr(e, "response") and hasattr(e.response, "status_code"):
            return exception_from_http_status(
                status_code=e.response.status_code,
                message=str(e),
                engine=self.ENGINE_NAME,
                original_error=e,
                **(context or {}),
            )

        # Network error
        if isinstance(e, ConnectionError):
            return TTSConnectionError(
                message=f"Connection failed: {e}",
                engine=self.ENGINE_NAME,
                original_error=e,
            )

        # Timeout error
        if isinstance(e, TimeoutError):
            return TTSTimeoutError(
                message=f"Request timeout: {e}",
                engine=self.ENGINE_NAME,
                original_error=e,
            )

        # Generic fallback
        return TTSServerError(
            message=f"Unexpected error: {e}",
            engine=self.ENGINE_NAME,
            details=context or {},
            original_error=e,
        )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} engine={self.ENGINE_NAME}>"
