"""Standard-TTS Core Type Definitions"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import List, Optional, Tuple, Union
import io


class AudioFormat(str, Enum):
    """Supported audio formats"""
    MP3 = "mp3"
    WAV = "wav"
    OGG = "ogg"
    OPUS = "opus"
    FLAC = "flac"
    AAC = "aac"
    PCM = "pcm"
    WEBM = "webm"
    MULAW = "mulaw"
    ALAW = "alaw"


@dataclass
class WordTimestamp:
    """Word-level timestamp"""
    word: str
    start: float  # seconds
    end: float    # seconds

    def __post_init__(self):
        if self.end < self.start:
            raise ValueError(f"end ({self.end}) must >= start ({self.start})")
        if self.start < 0:
            raise ValueError(f"start ({self.start}) must >= 0")


@dataclass
class AudioChunk:
    """Streaming audio chunk"""
    data: bytes
    index: int
    is_final: bool
    timestamp: Optional[WordTimestamp] = None
    metadata: Optional[dict] = None

    def __post_init__(self):
        if not self.data:
            raise ValueError("AudioChunk.data cannot be empty")
        if self.index < 0:
            raise ValueError(f"AudioChunk.index ({self.index}) must >= 0")


@dataclass
class AudioResult:
    """Synthesis result"""
    audio: bytes
    format: AudioFormat
    sample_rate: int
    duration: float  # seconds
    word_timestamps: Optional[List[WordTimestamp]] = None
    characters_billed: Optional[int] = None

    def save(self, path: Union[str, Path]) -> None:
        """Save audio to file"""
        Path(path).write_bytes(self.audio)

    def to_numpy(self):
        """Convert to numpy array (requires pydub)"""
        try:
            from pydub import AudioSegment
            import numpy as np
        except ImportError:
            raise ImportError("Requires pydub and numpy: pip install pydub numpy")

        segment = AudioSegment.from_file(io.BytesIO(self.audio), format=self.format.value)
        return np.array(segment.get_array_of_samples(), dtype=np.float32)

    def to_segment(self):
        """Convert to pydub AudioSegment"""
        try:
            from pydub import AudioSegment
        except ImportError:
            raise ImportError("Requires pydub: pip install pydub")

        return AudioSegment.from_file(io.BytesIO(self.audio), format=self.format.value)


@dataclass
class Voice:
    """Voice information"""
    id: str
    name: str
    engine: str
    language: str
    gender: Optional[str] = None  # male/female/neutral
    description: Optional[str] = None
    preview_url: Optional[str] = None
    styles: Optional[List[str]] = None
    is_cloned: bool = False
    created_at: Optional[datetime] = None


@dataclass
class EngineCapabilities:
    """Engine capability declaration"""
    name: str
    type: str  # "cloud" | "local" | "free"

    # Feature support
    streaming: bool = False
    voice_cloning: bool = False
    ssml_support: bool = False
    word_timestamps: bool = False

    # Parameter support
    speed_control: bool = True
    speed_range: Optional[Tuple[float, float]] = None
    pitch_support: bool = False
    pitch_range: Optional[Tuple[float, float]] = None
    emotion_support: bool = False

    # Output configuration
    output_formats: List[AudioFormat] = field(default_factory=list)
    sample_rates: List[int] = field(default_factory=list)
    default_sample_rate: int = 24000
    default_format: AudioFormat = AudioFormat.MP3

    # Limits
    languages: List[str] = field(default_factory=list)
    max_text_length: Optional[int] = None

    # Performance metrics
    realtime_factor: Optional[float] = None  # Local: speed multiplier
    min_latency_ms: Optional[int] = None     # Cloud: first byte latency

    def supports_speed(self) -> bool:
        """Check if speed control is supported"""
        return self.speed_control and self.speed_range is not None

    def supports_pitch(self) -> bool:
        """Check if pitch control is supported"""
        return self.pitch_support and self.pitch_range is not None
