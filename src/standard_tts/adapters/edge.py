"""Edge-TTS Adapter (Free)"""
from typing import AsyncIterator, List, Optional
import asyncio

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities


class EdgeTTSAdapter(BaseAdapter):
    """Edge-TTS Adapter - Free TTS using Microsoft Edge's speech synthesis"""

    ENGINE_NAME = "edge-tts"
    ENGINE_DISPLAY_NAME = "Microsoft Edge TTS"

    CAPABILITIES = EngineCapabilities(
        name="edge-tts",
        type="free",
        streaming=True,
        voice_cloning=False,
        ssml_support=False,
        word_timestamps=True,
        speed_control=True,
        speed_range=(0.5, 2.0),
        pitch_support=True,
        pitch_range=(-1.0, 1.0),
        output_formats=[AudioFormat.MP3],
        sample_rates=[24000],
        default_sample_rate=24000,
        default_format=AudioFormat.MP3,
        languages=["en-US", "en-GB", "zh-CN", "zh-TW", "ja-JP", "ko-KR", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-BR", "ru-RU"],
        max_text_length=None,
        min_latency_ms=500,
    )

    def __init__(self, **config):
        super().__init__(**config)
        self._voices_cache = None

    def _format_rate(self, speed: float) -> str:
        return f"{int((speed - 1.0) * 100):+d}%"

    def _format_pitch(self, pitch: float) -> str:
        return f"{int(pitch * 50):+d}Hz"

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)

        async def _synthesize():
            try:
                import edge_tts
            except ImportError:
                raise ImportError("edge-tts required: pip install standard-tts[edge]")
            communicate = edge_tts.Communicate(text, voice, rate=self._format_rate(speed), pitch=self._format_pitch(pitch or 0.0))
            audio_chunks = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.append(chunk["data"])
            return b"".join(audio_chunks)

        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        audio_data = loop.run_until_complete(_synthesize())
        return AudioResult(audio=audio_data, format=AudioFormat.MP3, sample_rate=24000, duration=len(audio_data) / 16000.0)

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        self.validate_text(text)
        try:
            import edge_tts
        except ImportError:
            raise ImportError("edge-tts required: pip install standard-tts[edge]")

        pitch = engine_params.get("pitch", 0.0)
        communicate = edge_tts.Communicate(text, voice, rate=self._format_rate(speed), pitch=self._format_pitch(pitch))
        index = 0
        last_chunk_data = None
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                if last_chunk_data is not None:
                    yield AudioChunk(data=last_chunk_data, index=index, is_final=False)
                    index += 1
                last_chunk_data = chunk["data"]
        if last_chunk_data is not None:
            yield AudioChunk(data=last_chunk_data, index=index, is_final=True)

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        async def _list_voices():
            try:
                import edge_tts
            except ImportError:
                raise ImportError("edge-tts required: pip install standard-tts[edge]")
            return await edge_tts.list_voices()

        if self._voices_cache is None:
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            raw_voices = loop.run_until_complete(_list_voices())
            self._voices_cache = [
                Voice(id=v["ShortName"], name=v["FriendlyName"], engine="edge-tts",
                      language=v["Locale"], gender=v.get("Gender", "").lower() or None)
                for v in raw_voices
            ]

        voices = self._voices_cache
        if language:
            voices = [v for v in voices if v.language.startswith(language)]
        if gender:
            voices = [v for v in voices if v.gender == gender]
        return voices
