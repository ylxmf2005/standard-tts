"""Amazon Polly TTS Adapter"""
from typing import AsyncIterator, List, Optional
import os

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities
from ..exceptions import TTSAuthenticationError, TTSRateLimitError


class PollyAdapter(BaseAdapter):
    """Amazon Polly TTS Adapter"""

    ENGINE_NAME = "polly"
    ENGINE_DISPLAY_NAME = "Amazon Polly"

    CAPABILITIES = EngineCapabilities(
        name="polly",
        type="cloud",
        streaming=True,
        voice_cloning=False,
        ssml_support=True,
        word_timestamps=True,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=True,
        pitch_range=(-20.0, 20.0),
        output_formats=[AudioFormat.MP3, AudioFormat.OGG, AudioFormat.PCM],
        sample_rates=[8000, 16000, 22050, 24000],
        default_sample_rate=24000,
        default_format=AudioFormat.MP3,
        languages=["en-US", "en-GB", "en-AU", "zh-CN", "ja-JP", "ko-KR", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-BR", "ru-RU", "ar-XA", "hi-IN", "nl-NL", "pl-PL", "tr-TR"],
        max_text_length=3000,
        min_latency_ms=100,
    )

    ENGINE_STANDARD = "standard"
    ENGINE_NEURAL = "neural"
    ENGINE_GENERATIVE = "generative"

    def __init__(self, aws_access_key_id: Optional[str] = None, aws_secret_access_key: Optional[str] = None,
                 region_name: str = "us-east-1", engine: str = "neural", **config):
        super().__init__(**config)
        self._access_key = aws_access_key_id or os.environ.get("AWS_ACCESS_KEY_ID")
        self._secret_key = aws_secret_access_key or os.environ.get("AWS_SECRET_ACCESS_KEY")
        self._region = region_name
        self._engine = engine
        self._client = None
        self._voices_cache = None

    def _get_client(self):
        if self._client is None:
            try:
                import boto3
                self._client = boto3.client("polly", region_name=self._region,
                                            aws_access_key_id=self._access_key, aws_secret_access_key=self._secret_key)
            except ImportError:
                raise ImportError("boto3 required: pip install standard-tts[polly]")
            except Exception as e:
                raise TTSAuthenticationError(message=f"AWS authentication failed: {e}", engine=self.ENGINE_NAME)
        return self._client

    def _get_output_format(self, format: AudioFormat) -> str:
        return {"mp3": "mp3", "ogg_vorbis": "ogg_vorbis", "pcm": "pcm"}.get(
            {AudioFormat.MP3: "mp3", AudioFormat.OGG: "ogg_vorbis", AudioFormat.PCM: "pcm"}.get(format, "mp3"), "mp3")

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        client = self._get_client()
        engine = engine_params.get("engine", self._engine)

        # Build SSML for prosody
        if speed != 1.0 or pitch:
            rate_percent = int((speed - 1.0) * 100)
            pitch_str = f"{int(pitch)}%" if pitch else "0%"
            ssml_text = f'<speak><prosody rate="{rate_percent:+d}%" pitch="{pitch_str}">{text}</prosody></speak>'
            text_type = "ssml"
        else:
            ssml_text = text
            text_type = "text"

        try:
            response = client.synthesize_speech(
                Text=ssml_text, TextType=text_type, VoiceId=voice, Engine=engine,
                OutputFormat=self._get_output_format(output_format),
                SampleRate=str(sample_rate or 24000)
            )
            audio_data = response["AudioStream"].read()
        except Exception as e:
            error_str = str(e).lower()
            if "credential" in error_str or "access" in error_str:
                raise TTSAuthenticationError(message="AWS authentication failed", engine=self.ENGINE_NAME)
            if "throttl" in error_str or "rate" in error_str:
                raise TTSRateLimitError(message="AWS Polly rate limit exceeded", engine=self.ENGINE_NAME)
            raise

        return AudioResult(audio=audio_data, format=output_format, sample_rate=sample_rate or 24000,
                           duration=len(audio_data) / 16000.0)

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        result = self.synthesize(text, voice, speed=speed, output_format=output_format, **engine_params)
        chunk_size = 4096
        for i, start in enumerate(range(0, len(result.audio), chunk_size)):
            chunk_data = result.audio[start:start + chunk_size]
            yield AudioChunk(data=chunk_data, index=i, is_final=start + chunk_size >= len(result.audio))

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        if self._voices_cache is None:
            client = self._get_client()
            response = client.describe_voices(LanguageCode=language) if language else client.describe_voices()
            self._voices_cache = [
                Voice(id=v["Id"], name=v["Name"], engine="polly", language=v["LanguageCode"],
                      gender=v["Gender"].lower(), description=v.get("AdditionalLanguageCodes", []))
                for v in response["Voices"]
            ]

        voices = self._voices_cache
        if language:
            voices = [v for v in voices if v.language.startswith(language)]
        if gender:
            voices = [v for v in voices if v.gender == gender]
        return voices
