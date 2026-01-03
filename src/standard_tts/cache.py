"""Standard-TTS Caching System"""
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Optional, Dict, Any, Union

from .types import AudioResult, AudioFormat


class TTSCache:
    """Cache for TTS synthesis results

    Example:
        cache = TTSCache()

        # Check cache
        result = cache.get("Hello world", "openai", "alloy")
        if result:
            return result

        # Synthesize and cache
        result = tts.synthesize(text, voice)
        cache.set("Hello world", "openai", "alloy", result)
    """

    def __init__(
        self,
        cache_dir: Optional[Union[str, Path]] = None,
        max_size_mb: float = 500,
        ttl_hours: float = 168,  # 7 days default
    ):
        """Initialize cache

        Args:
            cache_dir: Cache directory path (default: ~/.cache/standard-tts)
            max_size_mb: Maximum cache size in MB
            ttl_hours: Time-to-live in hours
        """
        if cache_dir:
            self._cache_dir = Path(cache_dir)
        else:
            self._cache_dir = Path.home() / ".cache" / "standard-tts"

        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._max_size = max_size_mb * 1024 * 1024  # Convert to bytes
        self._ttl = ttl_hours * 3600  # Convert to seconds
        self._index_file = self._cache_dir / "index.json"
        self._index = self._load_index()

    def _load_index(self) -> Dict[str, Any]:
        """Load cache index"""
        if self._index_file.exists():
            try:
                return json.loads(self._index_file.read_text())
            except Exception:
                return {}
        return {}

    def _save_index(self) -> None:
        """Save cache index"""
        self._index_file.write_text(json.dumps(self._index, indent=2))

    def _compute_key(
        self,
        text: str,
        engine: str,
        voice: str,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
    ) -> str:
        """Compute cache key from parameters"""
        key_data = {
            "text": text,
            "engine": engine,
            "voice": voice,
            "speed": speed,
            "pitch": pitch,
            "format": output_format.value if isinstance(output_format, AudioFormat) else output_format,
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_str.encode()).hexdigest()[:32]

    def get(
        self,
        text: str,
        engine: str,
        voice: str,
        speed: float = 1.0,
        pitch: Optional[float] = None,
        output_format: AudioFormat = AudioFormat.MP3,
    ) -> Optional[AudioResult]:
        """Get cached result

        Args:
            text: Original text
            engine: Engine name
            voice: Voice ID
            speed: Speech rate
            pitch: Pitch adjustment
            output_format: Audio format

        Returns:
            AudioResult if cached, None otherwise
        """
        key = self._compute_key(text, engine, voice, speed, pitch, output_format)

        if key not in self._index:
            return None

        entry = self._index[key]

        # Check TTL
        if time.time() - entry["created"] > self._ttl:
            self._delete_entry(key)
            return None

        # Load audio file
        audio_file = self._cache_dir / entry["file"]
        if not audio_file.exists():
            self._delete_entry(key)
            return None

        try:
            audio_data = audio_file.read_bytes()
            return AudioResult(
                audio=audio_data,
                format=AudioFormat(entry["format"]),
                sample_rate=entry.get("sample_rate", 24000),
                duration=entry.get("duration", 0),
            )
        except Exception:
            self._delete_entry(key)
            return None

    def set(
        self,
        text: str,
        engine: str,
        voice: str,
        result: AudioResult,
        speed: float = 1.0,
        pitch: Optional[float] = None,
    ) -> None:
        """Cache synthesis result

        Args:
            text: Original text
            engine: Engine name
            voice: Voice ID
            result: Synthesis result
            speed: Speech rate
            pitch: Pitch adjustment
        """
        key = self._compute_key(text, engine, voice, speed, pitch, result.format)

        # Check size limit and clean if needed
        self._maybe_clean()

        # Save audio file
        audio_file = f"{key}.{result.format.value}"
        audio_path = self._cache_dir / audio_file
        audio_path.write_bytes(result.audio)

        # Update index
        self._index[key] = {
            "file": audio_file,
            "format": result.format.value,
            "sample_rate": result.sample_rate,
            "duration": result.duration,
            "size": len(result.audio),
            "created": time.time(),
            "text_preview": text[:100],
            "engine": engine,
            "voice": voice,
        }
        self._save_index()

    def _delete_entry(self, key: str) -> None:
        """Delete cache entry"""
        if key in self._index:
            entry = self._index[key]
            audio_file = self._cache_dir / entry["file"]
            if audio_file.exists():
                audio_file.unlink()
            del self._index[key]
            self._save_index()

    def _maybe_clean(self) -> None:
        """Clean cache if over size limit"""
        total_size = sum(e.get("size", 0) for e in self._index.values())

        if total_size <= self._max_size:
            return

        # Sort by creation time (oldest first)
        sorted_keys = sorted(
            self._index.keys(),
            key=lambda k: self._index[k].get("created", 0)
        )

        # Remove oldest entries until under limit
        for key in sorted_keys:
            if total_size <= self._max_size * 0.8:  # Clean to 80%
                break
            entry = self._index.get(key)
            if entry:
                total_size -= entry.get("size", 0)
                self._delete_entry(key)

    def clear(self) -> int:
        """Clear all cache entries

        Returns:
            Number of entries cleared
        """
        count = len(self._index)
        for key in list(self._index.keys()):
            self._delete_entry(key)
        return count

    def stats(self) -> Dict[str, Any]:
        """Get cache statistics

        Returns:
            Dict with cache stats
        """
        total_size = sum(e.get("size", 0) for e in self._index.values())
        return {
            "entries": len(self._index),
            "total_size_mb": total_size / 1024 / 1024,
            "max_size_mb": self._max_size / 1024 / 1024,
            "cache_dir": str(self._cache_dir),
        }

    def __len__(self) -> int:
        return len(self._index)

    def __contains__(self, key: str) -> bool:
        return key in self._index


# Global cache instance
_global_cache: Optional[TTSCache] = None


def get_cache(
    cache_dir: Optional[Union[str, Path]] = None,
    max_size_mb: float = 500,
    ttl_hours: float = 168,
) -> TTSCache:
    """Get or create global cache instance

    Args:
        cache_dir: Cache directory path
        max_size_mb: Maximum cache size
        ttl_hours: Time-to-live

    Returns:
        TTSCache instance
    """
    global _global_cache
    if _global_cache is None:
        _global_cache = TTSCache(cache_dir, max_size_mb, ttl_hours)
    return _global_cache


def clear_cache() -> int:
    """Clear global cache

    Returns:
        Number of entries cleared
    """
    cache = get_cache()
    return cache.clear()
