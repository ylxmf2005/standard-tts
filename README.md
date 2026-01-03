# Standard-TTS

> Unified Python TTS library supporting multiple cloud and local speech synthesis engines

[![PyPI](https://img.shields.io/pypi/v/standard-tts)](https://pypi.org/project/standard-tts/)
[![Python](https://img.shields.io/pypi/pyversions/standard-tts)](https://pypi.org/project/standard-tts/)
[![License](https://img.shields.io/github/license/standard-tts/standard-tts)](LICENSE)

## Features

- **Unified Interface**: One API for all TTS engines
- **Plugin Architecture**: Install only the adapters you need
- **Type Safe**: Complete type hints support
- **Streaming**: Real-time audio stream output
- **Voice Cloning**: Clone voices with ElevenLabs, Fish Audio, and Coqui
- **Parameter Normalization**: Unified speed/pitch control across engines
- **Caching**: Built-in synthesis result caching
- **CLI Tool**: Command-line interface for batch conversion

## Quick Start

```bash
# Install core package
pip install standard-tts

# Install engine adapters (pick what you need)
pip install standard-tts-openai       # OpenAI TTS
pip install standard-tts-azure        # Azure Cognitive Services
pip install standard-tts-edge         # Edge TTS (free, no API key)
pip install standard-tts-elevenlabs   # ElevenLabs (voice cloning)
pip install standard-tts-google       # Google Cloud TTS
pip install standard-tts-polly        # Amazon Polly
pip install standard-tts-coqui        # Coqui TTS (local, open-source)
pip install standard-tts-fish         # Fish Audio (Chinese TTS)
```

## Basic Usage

```python
from standard_tts import TTS

# Initialize with any engine
tts = TTS("openai", api_key="sk-...")

# Synthesize speech
result = tts.synthesize("Hello world", voice="alloy")
result.save("output.mp3")

# Check available voices
voices = tts.list_voices(language="en")
for v in voices:
    print(f"{v.id}: {v.name}")
```

## Streaming Synthesis

```python
async for chunk in tts.stream("Long text to synthesize...", voice="alloy"):
    play_audio(chunk.data)
    if chunk.is_final:
        print("Done!")
```

## Voice Cloning

```python
# ElevenLabs voice cloning
tts = TTS("elevenlabs", api_key="...")
cloned = tts.clone_voice("reference.wav", name="MyVoice")
result = tts.synthesize("Hello in my voice", voice=cloned.id)

# Coqui local voice cloning (no API key needed)
tts = TTS("coqui")
result = tts.synthesize("Hello", voice="reference.wav", language="en")
```

## CLI Usage

```bash
# Basic synthesis
standard-tts "Hello world" -o output.mp3

# Use specific engine and voice
standard-tts "Hello" -e openai -v alloy -o output.mp3 --api-key sk-...

# Batch convert from file
standard-tts -f input.txt -o output.mp3

# List available engines
standard-tts --list-engines

# List voices for an engine
standard-tts --list-voices -e edge-tts --language en
```

## Supported Engines

| Engine | Package | Type | Streaming | Cloning | API Key |
|--------|---------|------|-----------|---------|---------|
| OpenAI | `standard-tts-openai` | Cloud | ✅ | ❌ | Required |
| Azure | `standard-tts-azure` | Cloud | ✅ | ❌ | Required |
| Google Cloud | `standard-tts-google` | Cloud | ✅ | ❌ | Required |
| ElevenLabs | `standard-tts-elevenlabs` | Cloud | ✅ | ✅ | Required |
| Amazon Polly | `standard-tts-polly` | Cloud | ✅ | ❌ | Required |
| Fish Audio | `standard-tts-fish` | Cloud | ✅ | ✅ | Required |
| Edge-TTS | `standard-tts-edge` | Free | ✅ | ❌ | Not needed |
| Coqui | `standard-tts-coqui` | Local | ✅ | ✅ | Not needed |
| Sherpa-ONNX | `standard-tts-sherpa-onnx` | Local | ✅ | ❌ | Not needed |

## Unified Parameters

All engines use unified parameter ranges, automatically converted to native formats:

| Parameter | Range | Description |
|-----------|-------|-------------|
| `speed` | 0.25 - 4.0 | Speech rate (1.0 = normal) |
| `pitch` | -20.0 - +20.0 | Pitch adjustment (0.0 = normal) |
| `volume` | -96.0 - +16.0 | Volume in dB (0.0 = normal) |
| `output_format` | AudioFormat | Output format enum |

```python
# Cross-engine consistent parameters
result = tts.synthesize("Hello", voice="alloy", speed=1.5)

# Engine-specific parameters (pass-through)
result = tts.synthesize("Hello", voice="alloy", model="tts-1-hd")
```

## Exception Handling

Unified exception hierarchy with retry support:

```python
from standard_tts import (
    TTSError,
    TTSRateLimitError,
    TTSAuthenticationError,
    TTSVoiceNotFoundError,
)

try:
    result = tts.synthesize("Hello", voice="alloy")
except TTSRateLimitError as e:
    if e.retryable:
        time.sleep(e.retry_after or 1)
        # retry...
except TTSAuthenticationError as e:
    print(f"Auth failed: {e.message}")
except TTSVoiceNotFoundError as e:
    print(f"Voice not found: {e}")
except TTSError as e:
    print(f"TTS error: {e}")
```

## Caching

Built-in caching to avoid redundant synthesis:

```python
from standard_tts import TTSCache, get_cache

# Use global cache
cache = get_cache()

# Check cache before synthesis
cached = cache.get("Hello world", "openai", "alloy")
if cached:
    return cached

# Synthesize and cache
result = tts.synthesize("Hello world", voice="alloy")
cache.set("Hello world", "openai", "alloy", result)

# Cache statistics
print(cache.stats())
```

## Audio Utilities

```python
from standard_tts import (
    detect_format,
    pcm_to_wav,
    wav_to_pcm,
    split_audio,
    concatenate_audio,
)

# Detect audio format
fmt = detect_format(audio_bytes)  # Returns AudioFormat.MP3, etc.

# Convert PCM to WAV
wav_data = pcm_to_wav(pcm_bytes, sample_rate=24000)

# Split audio into chunks
chunks = split_audio(wav_data, chunk_duration=10.0)

# Concatenate audio
combined = concatenate_audio(chunks)
```

## Developing New Adapters

```python
from standard_tts import BaseAdapter, EngineCapabilities, AudioFormat

class MyAdapter(BaseAdapter):
    ENGINE_NAME = "my-engine"
    CAPABILITIES = EngineCapabilities(
        name="my-engine",
        type="cloud",
        streaming=True,
        voice_cloning=False,
        output_formats=[AudioFormat.MP3, AudioFormat.WAV],
        # ...
    )

    def synthesize(self, text, voice, **kwargs):
        # Implement synthesis logic
        pass

    def list_voices(self, language=None, gender=None):
        # Return voice list
        pass
```

Register in `pyproject.toml`:

```toml
[project.entry-points."standard_tts.adapters"]
my-engine = "my_package:MyAdapter"
```

## Project Structure

```
standard-tts/
├── packages/
│   ├── core/           # Core library
│   ├── openai/         # OpenAI adapter
│   ├── azure/          # Azure adapter
│   ├── edge-tts/       # Edge-TTS adapter
│   ├── elevenlabs/     # ElevenLabs adapter
│   ├── google/         # Google Cloud adapter
│   ├── polly/          # Amazon Polly adapter
│   ├── coqui/          # Coqui TTS adapter
│   ├── fish/           # Fish Audio adapter
│   └── sherpa-onnx/    # Sherpa-ONNX adapter
├── docs/
│   └── design/         # Design documents
├── examples/           # Example code
└── tests/              # Tests
```

## Environment Variables

| Variable | Engine | Description |
|----------|--------|-------------|
| `OPENAI_API_KEY` | OpenAI | OpenAI API key |
| `AZURE_SPEECH_KEY` | Azure | Azure Speech key |
| `AZURE_SPEECH_REGION` | Azure | Azure region |
| `ELEVENLABS_API_KEY` | ElevenLabs | ElevenLabs API key |
| `GOOGLE_APPLICATION_CREDENTIALS` | Google | Path to service account JSON |
| `AWS_ACCESS_KEY_ID` | Polly | AWS access key |
| `AWS_SECRET_ACCESS_KEY` | Polly | AWS secret key |
| `FISH_AUDIO_API_KEY` | Fish Audio | Fish Audio API key |

## License

MIT License - See [LICENSE](LICENSE)
