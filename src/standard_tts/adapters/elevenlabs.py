"""ElevenLabs TTS Adapter"""
from typing import AsyncIterator, List, Optional
import os

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities
from ..exceptions import TTSAuthenticationError, TTSRateLimitError


class ElevenLabsAdapter(BaseAdapter):
    """ElevenLabs TTS Adapter with voice cloning support"""

    ENGINE_NAME = "elevenlabs"
    ENGINE_DISPLAY_NAME = "ElevenLabs"

    CAPABILITIES = EngineCapabilities(
        name="elevenlabs",
        type="cloud",
        streaming=True,
        voice_cloning=True,
        ssml_support=False,
        word_timestamps=False,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=False,
        output_formats=[AudioFormat.MP3, AudioFormat.PCM, AudioFormat.OGG],
        sample_rates=[22050, 24000, 44100],
        default_sample_rate=24000,
        default_format=AudioFormat.MP3,
        languages=["en", "de", "pl", "es", "it", "fr", "pt", "hi", "ar", "zh", "ja", "ko"],
        max_text_length=5000,
        min_latency_ms=200,
    )

    def __init__(self, api_key: Optional[str] = None, model_id: str = "eleven_multilingual_v2", **config):
        super().__init__(**config)
        self._api_key = api_key or os.environ.get("ELEVENLABS_API_KEY")
        if not self._api_key:
            raise TTSAuthenticationError(message="ElevenLabs API key required", engine=self.ENGINE_NAME)
        self._model_id = model_id
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from elevenlabs.client import ElevenLabs
                self._client = ElevenLabs(api_key=self._api_key)
            except ImportError:
                raise ImportError("elevenlabs required: pip install standard-tts[elevenlabs]")
        return self._client

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        client = self._get_client()
        model = engine_params.get("model_id", self._model_id)
        voice_settings = {"stability": engine_params.get("stability", 0.5),
                          "similarity_boost": engine_params.get("similarity_boost", 0.75)}
        if speed != 1.0:
            voice_settings["speed"] = speed

        try:
            audio = client.text_to_speech.convert(text=text, voice_id=voice, model_id=model, voice_settings=voice_settings)
            if hasattr(audio, "read"):
                audio_data = audio.read()
            elif hasattr(audio, "__iter__") and not isinstance(audio, bytes):
                audio_data = b"".join(audio)
            else:
                audio_data = bytes(audio)
        except Exception as e:
            if "401" in str(e) or "auth" in str(e).lower():
                raise TTSAuthenticationError(message="ElevenLabs authentication failed", engine=self.ENGINE_NAME)
            if "429" in str(e) or "quota" in str(e).lower():
                raise TTSRateLimitError(message="ElevenLabs rate limit exceeded", engine=self.ENGINE_NAME)
            raise

        return AudioResult(audio=audio_data, format=output_format, sample_rate=sample_rate or 24000,
                           duration=len(audio_data) / 16000.0)

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        self.validate_text(text)
        client = self._get_client()
        model = engine_params.get("model_id", self._model_id)
        voice_settings = {"stability": 0.5, "similarity_boost": 0.75}
        if speed != 1.0:
            voice_settings["speed"] = speed

        stream = client.text_to_speech.convert_as_stream(text=text, voice_id=voice, model_id=model, voice_settings=voice_settings)
        index = 0
        last_chunk = None
        for chunk in stream:
            if last_chunk is not None:
                yield AudioChunk(data=last_chunk, index=index, is_final=False)
                index += 1
            last_chunk = chunk
        if last_chunk is not None:
            yield AudioChunk(data=last_chunk, index=index, is_final=True)

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        client = self._get_client()
        response = client.voices.get_all()
        voices = []
        for v in response.voices:
            labels = v.labels or {}
            voice = Voice(id=v.voice_id, name=v.name, engine="elevenlabs",
                          language=labels.get("language", "en"), gender=labels.get("gender"),
                          description=v.description, is_cloned=v.category == "cloned")
            if language and voice.language and not voice.language.startswith(language):
                continue
            if gender and voice.gender != gender:
                continue
            voices.append(voice)
        return voices

    def clone_voice(self, audio, name: str, **params) -> Voice:
        client = self._get_client()
        if isinstance(audio, str):
            with open(audio, "rb") as f:
                audio_data = f.read()
        elif isinstance(audio, bytes):
            audio_data = audio
        else:
            audio_data = audio.read() if hasattr(audio, "read") else bytes(audio)

        voice = client.clone(name=name, files=[audio_data], description=params.get("description", f"Cloned voice: {name}"))
        return Voice(id=voice.voice_id, name=name, engine="elevenlabs", language="multilingual", is_cloned=True)
