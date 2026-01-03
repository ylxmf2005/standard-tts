"""Pitch Parameter Normalization

Standard range: -1.0 ~ +1.0 (0.0 = normal)

Engine mapping strategies:
- Azure: pitch semitones (-10 ~ +10 st)
- Google: pitch semitones (-20.0 ~ +20.0)
- Amazon: prosody pitch percentage
- IBM: pitch_percentage
- Note: OpenAI/ElevenLabs/Edge-TTS don't support pitch control
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple


@dataclass
class PitchNormalizer:
    """Pitch normalizer"""

    # Standard range
    STANDARD_MIN: float = -1.0
    STANDARD_MAX: float = 1.0
    STANDARD_DEFAULT: float = 0.0

    # Engine configurations
    ENGINE_CONFIGS: Dict[str, Dict[str, Any]] = None

    def __post_init__(self):
        if self.ENGINE_CONFIGS is None:
            self.ENGINE_CONFIGS = {
                "openai": {
                    "param_name": None,  # Not supported
                    "range": None,
                    "transform": None,
                },
                "azure": {
                    "param_name": "pitch",
                    "range": (-10, 10),  # Semitones
                    "transform": lambda x: f"{int(x * 10):+d}st",
                },
                "google": {
                    "param_name": "pitch",
                    "range": (-20.0, 20.0),  # Semitones
                    "transform": lambda x: x * 20.0,
                },
                "elevenlabs": {
                    "param_name": None,  # Not supported
                    "range": None,
                    "transform": None,
                },
                "edge-tts": {
                    "param_name": "pitch",
                    "range": (-50, 50),  # Hz offset
                    "transform": lambda x: f"{int(x * 50):+d}Hz",
                },
                "amazon": {
                    "param_name": "prosody_pitch",
                    "range": (-33.3, 50),  # Percentage
                    "transform": lambda x: f"{int(x * 50):+d}%",
                },
                "ibm": {
                    "param_name": "pitch_percentage",
                    "range": (-100, 100),
                    "transform": lambda x: int(x * 100),
                },
                "coqui": {
                    "param_name": None,  # Not supported
                    "range": None,
                    "transform": None,
                },
                "piper": {
                    "param_name": None,  # Not supported
                    "range": None,
                    "transform": None,
                },
                "bark": {
                    "param_name": None,  # Not supported
                    "range": None,
                    "transform": None,
                },
            }

    def normalize(
        self,
        pitch: float,
        engine: str,
        *,
        clamp: bool = True,
    ) -> Dict[str, Any]:
        """Convert standard pitch value to engine-native parameters

        Args:
            pitch: Standard pitch value (-1.0 ~ +1.0)
            engine: Target engine
            clamp: Whether to clamp to engine range

        Returns:
            Engine-native parameter dict, e.g., {"pitch": "+5st"} or {}
        """
        if engine not in self.ENGINE_CONFIGS:
            return {}

        config = self.ENGINE_CONFIGS[engine]

        if config["param_name"] is None:
            return {}

        # Clamp to standard range
        if clamp:
            pitch = max(self.STANDARD_MIN, min(pitch, self.STANDARD_MAX))

        # Transform
        value = config["transform"](pitch)

        return {config["param_name"]: value}

    def denormalize(
        self,
        engine_value: Any,
        engine: str,
    ) -> float:
        """Convert engine-native value back to standard pitch

        Args:
            engine_value: Engine-native value
            engine: Source engine

        Returns:
            Standard pitch value (-1.0 ~ +1.0)
        """
        if engine not in self.ENGINE_CONFIGS:
            return 0.0

        config = self.ENGINE_CONFIGS[engine]

        if config["param_name"] is None:
            return 0.0

        # Reverse transform
        if engine == "azure":
            # "+5st" -> 0.5
            if isinstance(engine_value, str):
                engine_value = int(engine_value.replace("st", "").replace("+", ""))
            return engine_value / 10.0
        elif engine == "google":
            return engine_value / 20.0
        elif engine == "edge-tts":
            if isinstance(engine_value, str):
                engine_value = int(engine_value.replace("Hz", "").replace("+", ""))
            return engine_value / 50.0
        elif engine in ("amazon",):
            if isinstance(engine_value, str):
                engine_value = int(engine_value.replace("%", "").replace("+", ""))
            return engine_value / 50.0
        elif engine == "ibm":
            return engine_value / 100.0
        else:
            return 0.0

    def get_range(self, engine: str) -> Optional[Tuple[float, float]]:
        """Get engine-supported pitch range (normalized)"""
        if engine not in self.ENGINE_CONFIGS:
            return None

        config = self.ENGINE_CONFIGS[engine]
        if config["range"] is None:
            return None

        return (self.STANDARD_MIN, self.STANDARD_MAX)

    def supports_pitch(self, engine: str) -> bool:
        """Check if engine supports pitch control"""
        if engine not in self.ENGINE_CONFIGS:
            return False

        return self.ENGINE_CONFIGS[engine]["param_name"] is not None
