"""Google Cloud TTS Adapter"""
from typing import AsyncIterator, List, Optional
import os

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities
from ..exceptions import TTSAuthenticationError


class GoogleCloudTTSAdapter(BaseAdapter):
    """Google Cloud Text-to-Speech Adapter"""

    ENGINE_NAME = "google"
    ENGINE_DISPLAY_NAME = "Google Cloud TTS"

    CAPABILITIES = EngineCapabilities(
        name="google",
        type="cloud",
        streaming=True,
        voice_cloning=False,
        ssml_support=True,
        word_timestamps=True,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=True,
        pitch_range=(-20.0, 20.0),
        output_formats=[AudioFormat.MP3, AudioFormat.WAV, AudioFormat.OGG],
        sample_rates=[8000, 16000, 22050, 24000, 32000, 44100, 48000],
        default_sample_rate=24000,
        default_format=AudioFormat.MP3,
        languages=["en-US", "en-GB", "zh-CN", "zh-TW", "ja-JP", "ko-KR", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-BR", "ru-RU", "ar-XA", "hi-IN"],
        max_text_length=5000,
        min_latency_ms=100,
    )

    def __init__(self, credentials_path: Optional[str] = None, project_id: Optional[str] = None, **config):
        super().__init__(**config)
        self._credentials_path = credentials_path or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        self._project_id = project_id or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self._client = None
        self._voices_cache = None

    def _get_client(self):
        if self._client is None:
            try:
                from google.cloud import texttospeech
                if self._credentials_path:
                    self._client = texttospeech.TextToSpeechClient.from_service_account_json(self._credentials_path)
                else:
                    self._client = texttospeech.TextToSpeechClient()
            except ImportError:
                raise ImportError("google-cloud-texttospeech required: pip install standard-tts[google]")
            except Exception as e:
                raise TTSAuthenticationError(message=f"Google Cloud authentication failed: {e}", engine=self.ENGINE_NAME)
        return self._client

    def _get_audio_encoding(self, output_format: AudioFormat):
        from google.cloud import texttospeech
        mapping = {
            AudioFormat.MP3: texttospeech.AudioEncoding.MP3,
            AudioFormat.WAV: texttospeech.AudioEncoding.LINEAR16,
            AudioFormat.OGG: texttospeech.AudioEncoding.OGG_OPUS,
        }
        return mapping.get(output_format, texttospeech.AudioEncoding.MP3)

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        from google.cloud import texttospeech

        client = self._get_client()
        language_code = engine_params.get("language_code", voice.rsplit("-", 1)[0] if "-" in voice else "en-US")

        synthesis_input = texttospeech.SynthesisInput(text=text)
        voice_params = texttospeech.VoiceSelectionParams(language_code=language_code, name=voice)
        audio_config = texttospeech.AudioConfig(
            audio_encoding=self._get_audio_encoding(output_format),
            speaking_rate=speed,
            pitch=pitch or 0.0,
            sample_rate_hertz=sample_rate or 24000,
        )

        response = client.synthesize_speech(input=synthesis_input, voice=voice_params, audio_config=audio_config)
        return AudioResult(audio=response.audio_content, format=output_format,
                           sample_rate=sample_rate or 24000, duration=len(response.audio_content) / 16000.0)

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        result = self.synthesize(text, voice, speed=speed, output_format=output_format, **engine_params)
        chunk_size = 4096
        for i, start in enumerate(range(0, len(result.audio), chunk_size)):
            chunk_data = result.audio[start:start + chunk_size]
            yield AudioChunk(data=chunk_data, index=i, is_final=start + chunk_size >= len(result.audio))

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        if self._voices_cache is None:
            from google.cloud import texttospeech
            client = self._get_client()
            response = client.list_voices(language_code=language) if language else client.list_voices()
            self._voices_cache = []
            for v in response.voices:
                gender_map = {texttospeech.SsmlVoiceGender.MALE: "male", texttospeech.SsmlVoiceGender.FEMALE: "female",
                              texttospeech.SsmlVoiceGender.NEUTRAL: "neutral"}
                voice_gender = gender_map.get(v.ssml_gender, "neutral")
                for lang in v.language_codes:
                    self._voices_cache.append(Voice(id=v.name, name=v.name, engine="google", language=lang, gender=voice_gender))

        voices = self._voices_cache
        if language:
            voices = [v for v in voices if v.language.startswith(language)]
        if gender:
            voices = [v for v in voices if v.gender == gender]
        return voices
