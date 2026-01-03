"""Speed Parameter Normalization

Standard range: 0.25 - 4.0 (1.0 = normal)

Engine mapping strategies:
- OpenAI: Direct use (0.25-4.0)
- Azure: Rate percentage (-50% ~ +200%)
- Google: speaking_rate (0.25-4.0)
- ElevenLabs: stability + similarity_boost combination
- Edge-TTS: Rate percentage string ("-50%" ~ "+200%")
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple


@dataclass
class SpeedNormalizer:
    """Speed normalizer"""

    # Standard range
    STANDARD_MIN: float = 0.25
    STANDARD_MAX: float = 4.0
    STANDARD_DEFAULT: float = 1.0

    # Engine configurations
    ENGINE_CONFIGS: Dict[str, Dict[str, Any]] = None

    def __post_init__(self):
        if self.ENGINE_CONFIGS is None:
            self.ENGINE_CONFIGS = {
                "openai": {
                    "param_name": "speed",
                    "range": (0.25, 4.0),
                    "transform": lambda x: x,  # Direct use
                },
                "azure": {
                    "param_name": "rate",
                    "range": (-50, 200),  # Percentage
                    "transform": lambda x: int((x - 1.0) * 100),
                },
                "google": {
                    "param_name": "speaking_rate",
                    "range": (0.25, 4.0),
                    "transform": lambda x: x,
                },
                "elevenlabs": {
                    "param_name": "stability",
                    "range": (0.0, 1.0),
                    "transform": lambda x: 1.0 - min(0.5, abs(x - 1.0)),
                },
                "edge-tts": {
                    "param_name": "rate",
                    "range": (-50, 200),
                    "transform": lambda x: f"{int((x - 1.0) * 100):+d}%",
                },
                "amazon": {
                    "param_name": "prosody_rate",
                    "range": (20, 200),  # Percentage
                    "transform": lambda x: int(x * 100),
                },
                "ibm": {
                    "param_name": "rate_percentage",
                    "range": (-100, 100),
                    "transform": lambda x: int((x - 1.0) * 100),
                },
                "coqui": {
                    "param_name": "speed",
                    "range": (0.5, 2.0),
                    "transform": lambda x: max(0.5, min(2.0, x)),
                },
                "piper": {
                    "param_name": "length_scale",
                    "range": (0.5, 2.0),
                    "transform": lambda x: 1.0 / x,  # Inverse
                },
                "bark": {
                    "param_name": None,  # Not supported
                    "range": None,
                    "transform": None,
                },
            }

    def normalize(
        self,
        speed: float,
        engine: str,
        *,
        clamp: bool = True,
    ) -> Dict[str, Any]:
        """Convert standard speed value to engine-native parameters

        Args:
            speed: Standard speed value (0.25-4.0)
            engine: Target engine
            clamp: Whether to clamp to engine range

        Returns:
            Engine-native parameter dict, e.g., {"speed": 1.5} or {"rate": "+50%"}
        """
        if engine not in self.ENGINE_CONFIGS:
            # Unknown engine, try direct use
            return {"speed": speed}

        config = self.ENGINE_CONFIGS[engine]

        if config["param_name"] is None:
            # Engine doesn't support speed control
            return {}

        # Clamp to standard range
        if clamp:
            speed = max(self.STANDARD_MIN, min(speed, self.STANDARD_MAX))

        # Transform
        value = config["transform"](speed)

        # Clamp to engine range
        if clamp and config["range"]:
            min_val, max_val = config["range"]
            if isinstance(value, (int, float)):
                value = max(min_val, min(value, max_val))

        return {config["param_name"]: value}

    def denormalize(
        self,
        engine_value: Any,
        engine: str,
    ) -> float:
        """Convert engine-native value back to standard speed

        Args:
            engine_value: Engine-native value
            engine: Source engine

        Returns:
            Standard speed value (0.25-4.0)
        """
        if engine not in self.ENGINE_CONFIGS:
            return float(engine_value) if engine_value else 1.0

        config = self.ENGINE_CONFIGS[engine]

        if config["param_name"] is None:
            return 1.0

        # Reverse transform (simplified implementation)
        if engine in ("azure", "edge-tts", "ibm"):
            # Percentage conversion
            if isinstance(engine_value, str):
                engine_value = int(engine_value.replace("%", "").replace("+", ""))
            return 1.0 + engine_value / 100.0
        elif engine == "amazon":
            return engine_value / 100.0
        elif engine == "piper":
            return 1.0 / engine_value
        else:
            return float(engine_value)

    def get_range(self, engine: str) -> Optional[Tuple[float, float]]:
        """Get engine-supported speed range (normalized)"""
        if engine not in self.ENGINE_CONFIGS:
            return (self.STANDARD_MIN, self.STANDARD_MAX)

        config = self.ENGINE_CONFIGS[engine]
        if config["range"] is None:
            return None

        return (self.STANDARD_MIN, self.STANDARD_MAX)

    def supports_speed(self, engine: str) -> bool:
        """Check if engine supports speed control"""
        if engine not in self.ENGINE_CONFIGS:
            return True  # Assume supported

        return self.ENGINE_CONFIGS[engine]["param_name"] is not None
