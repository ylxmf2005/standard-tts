"""TTS Adapters Module

All adapters are lazily loaded - they're only imported when accessed.
Install specific adapters with: pip install standard-tts[openai,azure,...]
"""
from .base import BaseAdapter
from .registry import (
    discover_adapters,
    register_adapter,
    get_adapter,
    available_engines,
    list_all_engines,
    clear_cache,
    BUILTIN_ADAPTERS,
)


def __getattr__(name: str):
    """Lazy loading for adapter classes."""
    adapter_map = {
        "OpenAIAdapter": "openai",
        "AzureAdapter": "azure",
        "GoogleCloudTTSAdapter": "google",
        "ElevenLabsAdapter": "elevenlabs",
        "PollyAdapter": "polly",
        "EdgeTTSAdapter": "edge",
        "CoquiAdapter": "coqui",
        "FishAudioAdapter": "fish",
        "SherpaOnnxAdapter": "sherpa-onnx",
    }

    if name in adapter_map:
        engine = adapter_map[name]
        try:
            return get_adapter(engine)
        except ValueError as e:
            raise ImportError(str(e)) from None

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    # Base class
    "BaseAdapter",
    # Registry functions
    "discover_adapters",
    "register_adapter",
    "get_adapter",
    "available_engines",
    "list_all_engines",
    "clear_cache",
    "BUILTIN_ADAPTERS",
    # Adapter classes (lazy loaded)
    "OpenAIAdapter",
    "AzureAdapter",
    "GoogleCloudTTSAdapter",
    "ElevenLabsAdapter",
    "PollyAdapter",
    "EdgeTTSAdapter",
    "CoquiAdapter",
    "FishAudioAdapter",
    "SherpaOnnxAdapter",
]
