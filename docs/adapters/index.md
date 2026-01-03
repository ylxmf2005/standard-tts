# Adapters

Standard-TTS supports multiple TTS engines through adapters.

## Cloud

| Engine | Description | Streaming | Cloning |
|--------|-------------|-----------|---------|
| [OpenAI](/adapters/openai) | High-quality TTS | ✓ | - |
| [Azure](/adapters/azure) | Microsoft Cognitive Services | ✓ | - |
| [Google Cloud](/adapters/google) | Google Cloud TTS | ✓ | - |
| [ElevenLabs](/adapters/elevenlabs) | AI voice generation | ✓ | ✓ |
| [Amazon Polly](/adapters/polly) | AWS TTS service | ✓ | - |
| [Fish Audio](/adapters/fish) | Chinese-focused TTS | ✓ | ✓ |

## Free / Local

| Engine | Description | Streaming | Cloning |
|--------|-------------|-----------|---------|
| [Edge TTS](/adapters/edge) | Microsoft Edge's free TTS | ✓ | - |
| [Coqui TTS](/adapters/coqui) | Open-source local TTS | ✓ | ✓ |
| [Sherpa-ONNX](/adapters/sherpa-onnx) | Fast local ONNX inference | - | - |
