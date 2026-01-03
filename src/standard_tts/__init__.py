"""Standard-TTS: Unified Python TTS Library

Support for multiple cloud and local TTS engines with a unified interface.

Basic usage:
    from standard_tts import TTS

    tts = TTS("openai", api_key="sk-...")
    result = tts.synthesize("Hello world", voice="alloy")
    result.save("output.mp3")

Streaming synthesis:
    async for chunk in tts.stream("Long text", voice="alloy"):
        play_audio(chunk.data)

Convenience functions:
    from standard_tts import synthesize, engines

    result = synthesize("Hello", voice="alloy", engine="openai", api_key="...")
    print(engines())  # ['openai', 'azure', 'edge-tts', ...]
"""

__version__ = "0.1.0"

# Main entry
from .tts import TTS, synthesize, engines, engine_info

# Core types
from .types import (
    AudioFormat,
    AudioResult,
    AudioChunk,
    Voice,
    WordTimestamp,
    EngineCapabilities,
)

# Exceptions
from .exceptions import (
    TTSError,
    # Configuration
    TTSConfigError,
    TTSAuthenticationError,
    TTSConnectionError,
    TTSModelNotFoundError,
    # Request
    TTSRequestError,
    TTSParameterError,
    TTSTextTooLongError,
    TTSVoiceNotFoundError,
    TTSUnsupportedError,
    # Server
    TTSServerError,
    TTSRateLimitError,
    TTSQuotaExceededError,
    TTSServiceUnavailableError,
    TTSTimeoutError,
    # Streaming
    TTSStreamingError,
    TTSStreamInterruptedError,
    TTSStreamDecodeError,
    # Cloning
    TTSCloningError,
    TTSCloningAudioError,
    TTSCloningQuotaError,
)

# Adapter infrastructure (advanced usage)
from .adapters import (
    BaseAdapter,
    discover_adapters,
    register_adapter,
    get_adapter,
    available_engines,
    list_all_engines,
    BUILTIN_ADAPTERS,
)

# Cache system
from .cache import TTSCache, get_cache, clear_cache

# Audio utilities
from .audio import (
    detect_format,
    get_audio_info,
    estimate_duration,
    pcm_to_wav,
    wav_to_pcm,
    resample_pcm,
    convert_sample_width,
    split_audio,
    concatenate_audio,
)

__all__ = [
    # Version
    "__version__",
    # Main entry
    "TTS",
    "synthesize",
    "engines",
    "engine_info",
    # Types
    "AudioFormat",
    "AudioResult",
    "AudioChunk",
    "Voice",
    "WordTimestamp",
    "EngineCapabilities",
    # Exceptions
    "TTSError",
    "TTSConfigError",
    "TTSAuthenticationError",
    "TTSConnectionError",
    "TTSModelNotFoundError",
    "TTSRequestError",
    "TTSParameterError",
    "TTSTextTooLongError",
    "TTSVoiceNotFoundError",
    "TTSUnsupportedError",
    "TTSServerError",
    "TTSRateLimitError",
    "TTSQuotaExceededError",
    "TTSServiceUnavailableError",
    "TTSTimeoutError",
    "TTSStreamingError",
    "TTSStreamInterruptedError",
    "TTSStreamDecodeError",
    "TTSCloningError",
    "TTSCloningAudioError",
    "TTSCloningQuotaError",
    # Adapters (advanced)
    "BaseAdapter",
    "discover_adapters",
    "register_adapter",
    "get_adapter",
    "available_engines",
    "list_all_engines",
    "BUILTIN_ADAPTERS",
    # Cache
    "TTSCache",
    "get_cache",
    "clear_cache",
    # Audio utilities
    "detect_format",
    "get_audio_info",
    "estimate_duration",
    "pcm_to_wav",
    "wav_to_pcm",
    "resample_pcm",
    "convert_sample_width",
    "split_audio",
    "concatenate_audio",
]
