# Getting Started

## Installation

```bash
# Core package
pip install standard-tts

# With specific engines
pip install standard-tts[openai]
pip install standard-tts[openai,azure,edge]

# All engines
pip install standard-tts[all]
```

## Quick Start

```python
from standard_tts import TTS

tts = TTS("openai", api_key="sk-...")
result = tts.synthesize("Hello world", voice="alloy")
result.save("output.mp3")
```

## Supported Engines

| Engine | Type | Extra | Streaming | Cloning |
|--------|------|-------|-----------|---------|
| OpenAI | Cloud | `openai` | ✓ | - |
| Azure | Cloud | `azure` | ✓ | - |
| Google | Cloud | `google` | ✓ | - |
| ElevenLabs | Cloud | `elevenlabs` | ✓ | ✓ |
| Polly | Cloud | `polly` | ✓ | - |
| Fish Audio | Cloud | `fish` | ✓ | ✓ |
| Edge TTS | Free | `edge` | ✓ | - |
| Coqui | Local | `coqui` | ✓ | ✓ |
| Sherpa-ONNX | Local | `sherpa-onnx` | - | - |
