# Standard-TTS Design Document

## Overview

Standard-TTS is a unified Python TTS library providing a consistent interface across multiple TTS engines (cloud APIs and local models).

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        User Code                            │
│                   TTS("openai", api_key=...)                │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                      Core Package                           │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │    TTS      │  │  Normalizers │  │    Exceptions     │  │
│  │  (facade)   │  │ speed/pitch  │  │   (hierarchy)     │  │
│  └──────┬──────┘  └──────────────┘  └───────────────────┘  │
│         │                                                   │
│  ┌──────▼──────────────────────────────────────────────┐   │
│  │              Adapter Registry                        │   │
│  │         (entry_points discovery)                     │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌───────▼───────┐ ┌───────▼───────┐
│ OpenAIAdapter │ │ AzureAdapter  │ │SherpaOnnxAdapter│
│   (cloud)     │ │   (cloud)     │ │    (local)    │
└───────────────┘ └───────────────┘ └───────────────┘
```

## Package Structure

```
packages/
├── core/                    # pip install standard-tts
│   └── standard_tts/
│       ├── types.py         # AudioResult, Voice, Capabilities
│       ├── exceptions.py    # Exception hierarchy
│       ├── adapters/
│       │   ├── base.py      # BaseAdapter contract
│       │   └── registry.py  # Plugin discovery
│       └── normalizers/     # Parameter normalization
├── openai/                  # pip install standard-tts-openai
├── azure/                   # pip install standard-tts-azure
└── sherpa-onnx/             # pip install standard-tts-sherpa-onnx
```

## Core Interfaces

### BaseAdapter Contract

```python
class BaseAdapter(ABC):
    ENGINE_NAME: str           # e.g., "openai"
    CAPABILITIES: EngineCapabilities

    @abstractmethod
    def synthesize(self, text: str, voice: str, **kwargs) -> AudioResult:
        """Synchronous synthesis"""

    @abstractmethod
    def list_voices(self, language: str = None) -> List[Voice]:
        """List available voices"""

    async def synthesize_stream(self, text: str, voice: str, **kwargs) -> AsyncIterator[AudioChunk]:
        """Streaming synthesis (optional)"""

    def _translate_exception(self, e: Exception, context: dict) -> TTSError:
        """Translate engine errors to standard exceptions"""
```

### Core Types

```python
@dataclass
class AudioResult:
    audio: bytes              # Raw audio data
    format: AudioFormat       # mp3, wav, opus, etc.
    sample_rate: int          # e.g., 22050, 24000
    duration: float           # seconds

@dataclass
class AudioChunk:
    data: bytes
    index: int
    is_final: bool            # Last chunk marker

@dataclass
class Voice:
    id: str                   # Engine-specific ID
    name: str
    engine: str
    language: str
    gender: Optional[str]

@dataclass
class EngineCapabilities:
    name: str
    type: Literal["cloud", "local"]
    streaming: bool
    speed_control: bool
    speed_range: Tuple[float, float]  # e.g., (0.25, 4.0)
    pitch_support: bool
    ssml_support: bool
    voice_cloning: bool
```

## Exception Hierarchy

```
TTSError (base)
├── TTSConfigError                 # Initialization errors
│   ├── TTSAuthenticationError     # Invalid credentials
│   ├── TTSConnectionError         # Network issues
│   └── TTSModelNotFoundError      # Local model missing
│
├── TTSRequestError                # Request-time errors
│   ├── TTSParameterError          # Invalid parameters
│   ├── TTSTextTooLongError        # Text exceeds limit
│   ├── TTSVoiceNotFoundError      # Voice not found
│   └── TTSUnsupportedError        # Feature unsupported
│
├── TTSServerError                 # Server-side errors
│   ├── TTSRateLimitError          # Rate limited (retryable)
│   ├── TTSQuotaExceededError      # Quota exhausted
│   ├── TTSServiceUnavailableError # Temporary outage
│   └── TTSTimeoutError            # Request timeout
│
├── TTSStreamingError              # Streaming errors
│   ├── TTSStreamInterruptedError  # Connection lost
│   └── TTSStreamDecodeError       # Decode failure
│
└── TTSCloningError                # Voice cloning errors
    ├── TTSCloningAudioError       # Invalid audio sample
    └── TTSCloningQuotaError       # Clone limit reached
```

### HTTP Status Mapping

| Status | Exception |
|--------|-----------|
| 400 | TTSParameterError |
| 401 | TTSAuthenticationError |
| 403 | TTSQuotaExceededError |
| 404 | TTSVoiceNotFoundError |
| 429 | TTSRateLimitError |
| 500+ | TTSServerError |

### Retry Semantics

```python
class TTSError:
    retryable: bool           # Can retry this error?
    retry_after: Optional[int] # Seconds to wait (rate limit)
```

## Parameter Normalization

### Speed
- Standard range: `0.25 - 4.0` (1.0 = normal)
- Engine mappings handled by `SpeedNormalizer`

| Engine | Native Format | Transform |
|--------|---------------|-----------|
| OpenAI | 0.25-4.0 | Direct |
| Azure | -50% to +200% | `(speed - 1.0) * 100` |
| Edge-TTS | "-50%" to "+200%" | String format |
| Sherpa-ONNX | 0.25-4.0 | Direct |

### Pitch
- Standard range: `-1.0 to +1.0` (0.0 = normal)
- Only supported by: Azure, Google, Edge-TTS

## Streaming Protocol

### Chunk Contract
```python
@dataclass
class AudioChunk:
    data: bytes       # Non-empty audio bytes
    index: int        # 0-based, monotonically increasing
    is_final: bool    # True only on last chunk
```

### Invariants
1. `data` is never empty
2. `index` starts at 0, increments by 1
3. Exactly one chunk has `is_final=True`
4. `is_final=True` chunk is always last

### FinalChunkBuffer
For engines without native termination markers:
```python
class FinalChunkBuffer:
    async def wrap_stream(self, source: AsyncIterator[AudioChunk]) -> AsyncIterator[AudioChunk]:
        """Buffers last chunk to set is_final=True"""
```

## Plugin Discovery

Adapters register via `pyproject.toml` entry points:

```toml
[project.entry-points."standard_tts.adapters"]
openai = "standard_tts_openai:OpenAIAdapter"
azure = "standard_tts_azure:AzureAdapter"
sherpa-onnx = "standard_tts_sherpa_onnx:SherpaOnnxAdapter"
```

Discovery at runtime:
```python
from importlib.metadata import entry_points
eps = entry_points(group="standard_tts.adapters")
```

## Model Management (Local Adapters)

```python
class ModelManager:
    def download(model_name: str) -> Path
    def get_config(model_name: str) -> dict
    def is_downloaded(model_name: str) -> bool
    def list_available() -> List[ModelInfo]
```

Cache location: `~/.cache/standard-tts/{engine}/`
