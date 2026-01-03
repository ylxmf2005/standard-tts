"""Standard-TTS Main Entry Class"""
from typing import AsyncIterator, List, Optional, Union
from pathlib import Path

from .types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities
from .adapters import get_adapter, discover_adapters, available_engines
from .adapters.base import BaseAdapter


class TTS:
    """Unified TTS Interface

    Example:
        # Basic usage
        tts = TTS("openai", api_key="sk-...")
        result = tts.synthesize("Hello world", voice="alloy")
        result.save("output.mp3")

        # Streaming synthesis
        async for chunk in tts.stream("Long text...", voice="alloy"):
            play_audio(chunk.data)

        # List voices
        voices = tts.list_voices(language="en")
    """

    def __init__(self, engine: str, **config):
        """Initialize TTS instance

        Args:
            engine: Engine name (e.g., "openai", "azure", "edge-tts")
            **config: Engine-specific configuration (e.g., api_key, region)
        """
        adapter_class = get_adapter(engine)
        self._adapter: BaseAdapter = adapter_class(**config)
        self._engine = engine

    @property
    def engine(self) -> str:
        """Current engine name"""
        return self._engine

    @property
    def capabilities(self) -> EngineCapabilities:
        """Current engine capabilities"""
        return self._adapter.CAPABILITIES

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
        """Synchronous speech synthesis

        Args:
            text: Text to synthesize
            voice: Voice ID
            speed: Speech rate (0.25-4.0, default 1.0)
            pitch: Pitch adjustment (engine-dependent, optional)
            volume: Volume adjustment (engine-dependent, optional)
            output_format: Output format (default MP3)
            sample_rate: Sample rate (optional, uses engine default)
            **engine_params: Engine-specific parameters

        Returns:
            AudioResult: Contains audio data and metadata

        Raises:
            TTSParameterError: Invalid parameter
            TTSTextTooLongError: Text too long
            TTSVoiceNotFoundError: Voice not found
            TTSAuthenticationError: Authentication failed
            TTSRateLimitError: Rate limited
        """
        return self._adapter.synthesize(
            text,
            voice,
            speed=speed,
            pitch=pitch,
            volume=volume,
            output_format=output_format,
            sample_rate=sample_rate,
            **engine_params,
        )

    async def stream(
        self,
        text: str,
        voice: str,
        *,
        speed: float = 1.0,
        output_format: AudioFormat = AudioFormat.MP3,
        **engine_params,
    ) -> AsyncIterator[AudioChunk]:
        """Streaming speech synthesis

        Args:
            text: Text to synthesize
            voice: Voice ID
            speed: Speech rate (0.25-4.0, default 1.0)
            output_format: Output format (default MP3)
            **engine_params: Engine-specific parameters

        Yields:
            AudioChunk: Audio chunks

        Raises:
            TTSUnsupportedError: Engine doesn't support streaming
            TTSStreamInterruptedError: Stream interrupted
        """
        async for chunk in self._adapter.synthesize_stream(
            text,
            voice,
            speed=speed,
            output_format=output_format,
            **engine_params,
        ):
            yield chunk

    def list_voices(
        self,
        language: Optional[str] = None,
        gender: Optional[str] = None,
    ) -> List[Voice]:
        """List available voices

        Args:
            language: Filter by language (e.g., "en", "zh-CN")
            gender: Filter by gender ("male", "female", "neutral")

        Returns:
            List[Voice]: List of voices
        """
        return self._adapter.list_voices(language=language, gender=gender)

    def clone_voice(
        self,
        audio: Union[bytes, Path, str],
        name: str,
        **params,
    ) -> Voice:
        """Clone a voice

        Args:
            audio: Audio data or file path
            name: Cloned voice name
            **params: Engine-specific parameters

        Returns:
            Voice: Cloned voice information

        Raises:
            TTSUnsupportedError: Engine doesn't support cloning
            TTSCloningAudioError: Invalid audio
        """
        return self._adapter.clone_voice(audio, name, **params)

    def __repr__(self) -> str:
        return f"<TTS engine={self._engine}>"


# Convenience functions
def synthesize(
    text: str,
    voice: str,
    engine: str = "openai",
    *,
    speed: float = 1.0,
    output_format: AudioFormat = AudioFormat.MP3,
    **config,
) -> AudioResult:
    """Quick speech synthesis (one-time use)

    Args:
        text: Text to synthesize
        voice: Voice ID
        engine: Engine name (default openai)
        speed: Speech rate
        output_format: Output format
        **config: Engine configuration

    Returns:
        AudioResult: Audio result
    """
    tts = TTS(engine, **config)
    return tts.synthesize(text, voice, speed=speed, output_format=output_format)


def engines() -> List[str]:
    """List all available engines"""
    return available_engines()


def engine_info(engine: str) -> EngineCapabilities:
    """Get engine capability information"""
    adapter_class = get_adapter(engine)
    return adapter_class.CAPABILITIES
