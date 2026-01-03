"""Fish Audio TTS Adapter"""
from typing import AsyncIterator, List, Optional
import os

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities
from ..exceptions import TTSAuthenticationError, TTSRateLimitError


class FishAudioAdapter(BaseAdapter):
    """Fish Audio TTS Adapter - Chinese-optimized TTS with voice cloning"""

    ENGINE_NAME = "fish"
    ENGINE_DISPLAY_NAME = "Fish Audio"

    CAPABILITIES = EngineCapabilities(
        name="fish",
        type="cloud",
        streaming=True,
        voice_cloning=True,
        ssml_support=False,
        word_timestamps=False,
        speed_control=True,
        speed_range=(0.5, 2.0),
        pitch_support=False,
        output_formats=[AudioFormat.MP3, AudioFormat.WAV, AudioFormat.PCM, AudioFormat.OPUS],
        sample_rates=[44100],
        default_sample_rate=44100,
        default_format=AudioFormat.MP3,
        languages=["en", "zh", "ja", "ko", "fr", "de", "ar", "es"],
        max_text_length=10000,
        min_latency_ms=150,
    )

    def __init__(self, api_key: Optional[str] = None, **config):
        super().__init__(**config)
        self._api_key = api_key or os.environ.get("FISH_AUDIO_API_KEY")
        self._client = None
        self._voices_cache = None

    def _get_client(self):
        if self._client is None:
            try:
                from fishaudio import FishAudio
            except ImportError:
                raise ImportError("fish-audio-sdk required: pip install standard-tts[fish]")
            if not self._api_key:
                raise TTSAuthenticationError(message="Fish Audio API key required", engine=self.ENGINE_NAME)
            self._client = FishAudio(api_key=self._api_key)
        return self._client

    def _get_format_str(self, output_format: AudioFormat) -> str:
        return {AudioFormat.MP3: "mp3", AudioFormat.WAV: "wav", AudioFormat.PCM: "pcm", AudioFormat.OPUS: "opus"}.get(output_format, "mp3")

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        client = self._get_client()

        kwargs = {"text": text, "format": self._get_format_str(output_format)}
        if voice:
            kwargs["reference_id"] = voice
        prosody = {}
        if speed != 1.0:
            prosody["speed"] = speed
        if volume is not None:
            prosody["volume"] = volume
        if prosody:
            kwargs["prosody"] = prosody
        for key in ["temperature", "top_p", "latency"]:
            if key in engine_params:
                kwargs[key] = engine_params[key]

        try:
            audio = client.tts.convert(**kwargs)
            if hasattr(audio, "read"):
                audio_data = audio.read()
            elif hasattr(audio, "__iter__") and not isinstance(audio, bytes):
                audio_data = b"".join(audio)
            else:
                audio_data = bytes(audio)
        except Exception as e:
            error_str = str(e).lower()
            if "auth" in error_str or "401" in error_str:
                raise TTSAuthenticationError(message="Fish Audio authentication failed", engine=self.ENGINE_NAME)
            if "rate" in error_str or "429" in error_str or "credit" in error_str:
                raise TTSRateLimitError(message="Fish Audio rate limit exceeded", engine=self.ENGINE_NAME)
            raise

        return AudioResult(audio=audio_data, format=output_format, sample_rate=sample_rate or 44100,
                           duration=len(audio_data) / 16000.0)

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        self.validate_text(text)
        client = self._get_client()
        kwargs = {"text": text, "format": self._get_format_str(output_format), "latency": engine_params.get("latency", "balanced")}
        if voice:
            kwargs["reference_id"] = voice
        if speed != 1.0:
            kwargs["prosody"] = {"speed": speed}

        try:
            index = 0
            last_chunk = None
            for chunk in client.tts.stream(**kwargs):
                if last_chunk is not None:
                    yield AudioChunk(data=last_chunk, index=index, is_final=False)
                    index += 1
                last_chunk = chunk
            if last_chunk is not None:
                yield AudioChunk(data=last_chunk, index=index, is_final=True)
        except Exception as e:
            if "rate" in str(e).lower() or "credit" in str(e).lower():
                raise TTSRateLimitError(message="Fish Audio rate limit exceeded", engine=self.ENGINE_NAME)
            raise

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        if self._voices_cache is None:
            try:
                client = self._get_client()
                raw_voices = client.voices.list()
                self._voices_cache = []
                for v in raw_voices:
                    voice_id = v.id if hasattr(v, 'id') else v.get('_id', v.get('id'))
                    voice_name = v.title if hasattr(v, 'title') else v.get('title', voice_id)
                    self._voices_cache.append(Voice(id=voice_id, name=voice_name, engine="fish", language="multilingual",
                                                    description=getattr(v, 'description', None) or v.get('description')))
            except Exception:
                self._voices_cache = []
        return self._voices_cache

    def clone_voice(self, audio, name: str, **params) -> Voice:
        client = self._get_client()
        if isinstance(audio, str):
            with open(audio, "rb") as f:
                audio_data = f.read()
        elif isinstance(audio, bytes):
            audio_data = audio
        else:
            audio_data = audio.read() if hasattr(audio, "read") else bytes(audio)

        description = params.get("description", f"Cloned voice: {name}")
        try:
            voice = client.voices.create(title=name, voices=[audio_data], description=description)
            voice_id = voice.id if hasattr(voice, 'id') else voice.get('_id', voice.get('id'))
            return Voice(id=voice_id, name=name, engine="fish", language="multilingual", is_cloned=True, description=description)
        except Exception as e:
            if "auth" in str(e).lower():
                raise TTSAuthenticationError(message="Fish Audio authentication failed", engine=self.ENGINE_NAME)
            raise
