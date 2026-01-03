"""Adapter Registration and Discovery

Supports both built-in adapters (via extras) and external plugins (via entry_points).
"""
from importlib.metadata import entry_points
from typing import Dict, Optional, Type
import warnings

from .base import BaseAdapter


_adapter_cache: Dict[str, Type[BaseAdapter]] = {}
_discovered: bool = False

# Built-in adapters with their module paths and required dependencies
BUILTIN_ADAPTERS = {
    "openai": ("standard_tts.adapters.openai", "OpenAIAdapter", "openai"),
    "azure": ("standard_tts.adapters.azure", "AzureAdapter", "azure-cognitiveservices-speech"),
    "google": ("standard_tts.adapters.google", "GoogleCloudTTSAdapter", "google-cloud-texttospeech"),
    "elevenlabs": ("standard_tts.adapters.elevenlabs", "ElevenLabsAdapter", "elevenlabs"),
    "polly": ("standard_tts.adapters.polly", "PollyAdapter", "boto3"),
    "edge": ("standard_tts.adapters.edge", "EdgeTTSAdapter", "edge-tts"),
    "coqui": ("standard_tts.adapters.coqui", "CoquiAdapter", "TTS"),
    "fish": ("standard_tts.adapters.fish", "FishAudioAdapter", "fish-audio-sdk"),
    "sherpa-onnx": ("standard_tts.adapters.sherpa_onnx", "SherpaOnnxAdapter", "sherpa-onnx"),
}


def _load_builtin_adapter(name: str) -> Optional[Type[BaseAdapter]]:
    """Lazily load a built-in adapter by name."""
    if name not in BUILTIN_ADAPTERS:
        return None

    module_path, class_name, _ = BUILTIN_ADAPTERS[name]
    try:
        import importlib
        module = importlib.import_module(module_path)
        return getattr(module, class_name)
    except ImportError:
        return None
    except Exception as e:
        warnings.warn(f"Failed to load built-in adapter {name}: {e}")
        return None


def discover_adapters() -> Dict[str, Type[BaseAdapter]]:
    """Auto-discover all available adapters (built-in + plugins)."""
    global _discovered

    if _discovered:
        return _adapter_cache

    # 1. Discover built-in adapters (those with installed dependencies)
    for name in BUILTIN_ADAPTERS:
        if name not in _adapter_cache:
            adapter_class = _load_builtin_adapter(name)
            if adapter_class is not None:
                _adapter_cache[name] = adapter_class

    # 2. Discover external plugins via entry_points
    try:
        eps = entry_points(group="standard_tts.adapters")
    except TypeError:
        eps = entry_points().get("standard_tts.adapters", [])

    for ep in eps:
        if ep.name not in _adapter_cache:
            try:
                adapter_class = ep.load()
                if isinstance(adapter_class, type) and issubclass(adapter_class, BaseAdapter):
                    _adapter_cache[ep.name] = adapter_class
            except Exception as e:
                warnings.warn(f"Failed to load adapter plugin {ep.name}: {e}")

    _discovered = True
    return _adapter_cache


def register_adapter(name: str, adapter_class: Type[BaseAdapter]) -> None:
    """Manually register an adapter."""
    if not isinstance(adapter_class, type) or not issubclass(adapter_class, BaseAdapter):
        raise TypeError(f"{adapter_class} must be a subclass of BaseAdapter")
    _adapter_cache[name] = adapter_class


def get_adapter(engine: str) -> Type[BaseAdapter]:
    """Get adapter class for specified engine."""
    adapters = discover_adapters()

    if engine not in adapters:
        # Check if it's a known adapter that's not installed
        if engine in BUILTIN_ADAPTERS:
            _, _, dep = BUILTIN_ADAPTERS[engine]
            raise ValueError(
                f"Engine '{engine}' requires additional dependencies. "
                f"Install with: pip install standard-tts[{engine}]"
            )
        available = ", ".join(sorted(adapters.keys())) or "none"
        raise ValueError(f"Unknown engine '{engine}'. Available: {available}")

    return adapters[engine]


def available_engines() -> list:
    """Return all available engine names."""
    return sorted(discover_adapters().keys())


def list_all_engines() -> Dict[str, bool]:
    """List all known engines and whether they're available."""
    discover_adapters()
    return {name: name in _adapter_cache for name in BUILTIN_ADAPTERS}


def clear_cache() -> None:
    """Clear adapter cache (mainly for testing)."""
    global _discovered
    _adapter_cache.clear()
    _discovered = False
