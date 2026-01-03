"""OpenAI TTS Adapter for Standard-TTS"""

from typing import AsyncIterator, List, Optional
import os

from ..adapters.base import BaseAdapter
from ..types import (
    AudioResult,
    AudioChunk,
    Voice,
    AudioFormat,
    EngineCapabilities,
)
from ..exceptions import (
    TTSAuthenticationError,
    TTSParameterError,
    TTSVoiceNotFoundError,
)


class OpenAIAdapter(BaseAdapter):
    """OpenAI TTS Adapter"""

    ENGINE_NAME = "openai"
    ENGINE_DISPLAY_NAME = "OpenAI TTS"

    CAPABILITIES = EngineCapabilities(
        name="openai",
        type="cloud",
        streaming=True,
        voice_cloning=False,
        ssml_support=False,
        word_timestamps=False,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=False,
        output_formats=[
            AudioFormat.MP3, AudioFormat.OPUS, AudioFormat.AAC,
            AudioFormat.FLAC, AudioFormat.WAV, AudioFormat.PCM,
        ],
        sample_rates=[24000],
        default_sample_rate=24000,
        default_format=AudioFormat.MP3,
        languages=["en", "zh", "ja", "ko", "de", "fr", "es", "it", "pt", "ru"],
        max_text_length=4096,
        min_latency_ms=200,
    )

    VOICES = {
        "alloy": Voice(id="alloy", name="Alloy", engine="openai", language="en", gender="neutral"),
        "ash": Voice(id="ash", name="Ash", engine="openai", language="en", gender="neutral"),
        "ballad": Voice(id="ballad", name="Ballad", engine="openai", language="en", gender="neutral"),
        "coral": Voice(id="coral", name="Coral", engine="openai", language="en", gender="female"),
        "echo": Voice(id="echo", name="Echo", engine="openai", language="en", gender="male"),
        "fable": Voice(id="fable", name="Fable", engine="openai", language="en", gender="neutral"),
        "onyx": Voice(id="onyx", name="Onyx", engine="openai", language="en", gender="male"),
        "nova": Voice(id="nova", name="Nova", engine="openai", language="en", gender="female"),
        "sage": Voice(id="sage", name="Sage", engine="openai", language="en", gender="neutral"),
        "shimmer": Voice(id="shimmer", name="Shimmer", engine="openai", language="en", gender="female"),
        "verse": Voice(id="verse", name="Verse", engine="openai", language="en", gender="neutral"),
    }

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini-tts",
                 base_url: Optional[str] = None, timeout: float = 30, **config):
        super().__init__(**config)
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise TTSAuthenticationError(
                message="OpenAI API key required. Set OPENAI_API_KEY or pass api_key",
                engine=self.ENGINE_NAME,
            )
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout)
            except ImportError:
                raise ImportError("openai package required: pip install standard-tts[openai]")
        return self._client

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        format_map = {
            AudioFormat.MP3: "mp3", AudioFormat.OPUS: "opus", AudioFormat.AAC: "aac",
            AudioFormat.FLAC: "flac", AudioFormat.WAV: "wav", AudioFormat.PCM: "pcm",
        }
        if output_format not in format_map:
            raise TTSParameterError(message=f"Unsupported format: {output_format}", engine=self.ENGINE_NAME,
                                    parameter_name="output_format", parameter_value=output_format)

        request_params = {
            "model": engine_params.get("model", self.model),
            "voice": voice, "input": text, "speed": speed,
            "response_format": format_map[output_format],
        }
        if "instructions" in engine_params and request_params["model"] == "gpt-4o-mini-tts":
            request_params["instructions"] = engine_params["instructions"]

        response = self._get_client().audio.speech.create(**request_params)
        audio_data = response.content
        return AudioResult(audio=audio_data, format=output_format, sample_rate=24000,
                           duration=len(audio_data) / 2000.0, characters_billed=len(text))

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        self.validate_text(text)
        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise ImportError("openai package required: pip install standard-tts[openai]")

        client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout)
        format_map = {AudioFormat.MP3: "mp3", AudioFormat.OPUS: "opus", AudioFormat.AAC: "aac",
                      AudioFormat.FLAC: "flac", AudioFormat.WAV: "wav", AudioFormat.PCM: "pcm"}

        request_params = {"model": engine_params.get("model", self.model), "voice": voice,
                          "input": text, "speed": speed, "response_format": format_map.get(output_format, "mp3")}
        if "instructions" in engine_params and request_params["model"] == "gpt-4o-mini-tts":
            request_params["instructions"] = engine_params["instructions"]

        response = await client.audio.speech.create(**request_params)
        audio_data = response.content
        chunk_size = 4096
        for i, start in enumerate(range(0, len(audio_data), chunk_size)):
            chunk_data = audio_data[start:start + chunk_size]
            yield AudioChunk(data=chunk_data, index=i, is_final=start + chunk_size >= len(audio_data))

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        voices = list(self.VOICES.values())
        if gender:
            voices = [v for v in voices if v.gender and v.gender.lower() == gender.lower()]
        return voices
