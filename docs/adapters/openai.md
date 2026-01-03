# OpenAI TTS Adapter

## Installation

```bash
pip install standard-tts[openai]
```

## Quick Start

```python
from standard_tts import TTS

tts = TTS("openai", api_key="sk-...")
result = tts.synthesize("Hello world", voice="alloy")
result.save("output.mp3")
```

## Configuration

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `api_key` | str | None | OpenAI API key (or set `OPENAI_API_KEY` env var) |
| `base_url` | str | None | Custom API endpoint |
| `timeout` | float | 30.0 | Request timeout in seconds |
| `model` | str | `gpt-4o-mini-tts` | Default model |

## Models

```python
# Standard model (faster)
result = tts.synthesize("Hello", voice="alloy", model="tts-1")

# HD model (higher quality)
result = tts.synthesize("Hello", voice="alloy", model="tts-1-hd")

# Latest model with instructions
result = tts.synthesize(
    "Hello",
    voice="alloy",
    model="gpt-4o-mini-tts",
    instructions="Speak in a cheerful tone"
)
```

## Voices

<Voices engine="openai" />

## Audio Formats

<Formats engine="openai" />

```python
from standard_tts import AudioFormat

result = tts.synthesize("Hello", voice="alloy", output_format=AudioFormat.WAV)
```

## Speed Control

```python
# Range: 0.25x - 4.0x (default: 1.0)
result = tts.synthesize("Hello", voice="alloy", speed=1.5)
```

## Streaming

```python
async for chunk in tts.stream("Long text...", voice="alloy"):
    play_audio(chunk.data)
    if chunk.is_final:
        print("Done")
```

## Limitations

<Limitations engine="openai" />

## Capabilities

<Capabilities engine="openai" />

## Error Handling

```python
from standard_tts import (
    TTSAuthenticationError,
    TTSRateLimitError,
    TTSTextTooLongError,
    TTSError,
)

try:
    result = tts.synthesize("Hello", voice="alloy")
except TTSRateLimitError as e:
    print(f"Rate limited. Retry after {e.retry_after}s")
except TTSError as e:
    print(f"Error: {e}")
```

## References

- [OpenAI TTS Guide](https://platform.openai.com/docs/guides/text-to-speech)
- [OpenAI Pricing](https://openai.com/pricing)
