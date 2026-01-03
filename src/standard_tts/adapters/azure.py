"""Azure Cognitive Services Speech TTS Adapter"""
from typing import AsyncIterator, List, Optional

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities
from ..exceptions import (
    TTSAuthenticationError, TTSConnectionError, TTSParameterError,
    TTSQuotaExceededError, TTSRateLimitError, TTSServerError,
)


class AzureAdapter(BaseAdapter):
    """Azure Cognitive Services Speech TTS Adapter"""

    ENGINE_NAME = "azure"
    ENGINE_DISPLAY_NAME = "Azure Cognitive Services Speech"

    CAPABILITIES = EngineCapabilities(
        name="azure",
        type="cloud",
        streaming=True,
        voice_cloning=False,
        ssml_support=True,
        word_timestamps=False,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=True,
        pitch_range=(-1.0, 1.0),
        output_formats=[AudioFormat.MP3, AudioFormat.WAV, AudioFormat.OGG, AudioFormat.OPUS, AudioFormat.PCM],
        sample_rates=[8000, 16000, 24000, 48000],
        default_sample_rate=24000,
        default_format=AudioFormat.MP3,
        languages=[
            "en-US", "en-GB", "en-AU", "zh-CN", "zh-TW", "ja-JP", "ko-KR",
            "de-DE", "fr-FR", "es-ES", "es-MX", "it-IT", "pt-BR", "ru-RU",
            "ar-EG", "ar-SA", "hi-IN", "nl-NL", "pl-PL", "tr-TR",
        ],
        max_text_length=10000,
        min_latency_ms=100,
    )

    def __init__(self, subscription_key: str, region: str, endpoint: Optional[str] = None, **config):
        super().__init__(**config)
        try:
            import azure.cognitiveservices.speech as speechsdk
            self._speechsdk = speechsdk
        except ImportError:
            raise ImportError("azure-cognitiveservices-speech required: pip install standard-tts[azure]")

        if not subscription_key:
            raise TTSParameterError(message="subscription_key is required", engine=self.ENGINE_NAME,
                                    parameter_name="subscription_key", parameter_value=subscription_key)
        if not region:
            raise TTSParameterError(message="region is required", engine=self.ENGINE_NAME,
                                    parameter_name="region", parameter_value=region)

        if endpoint:
            self._speech_config = speechsdk.SpeechConfig(subscription=subscription_key, endpoint=endpoint)
        else:
            self._speech_config = speechsdk.SpeechConfig(subscription=subscription_key, region=region)

    def _get_audio_format(self, fmt: AudioFormat, sample_rate: int):
        sdk = self._speechsdk
        mapping = {
            (AudioFormat.MP3, 24000): sdk.SpeechSynthesisOutputFormat.Audio24Khz48KBitRateMonoMp3,
            (AudioFormat.MP3, 16000): sdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3,
            (AudioFormat.MP3, 48000): sdk.SpeechSynthesisOutputFormat.Audio48Khz96KBitRateMonoMp3,
            (AudioFormat.WAV, 24000): sdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm,
            (AudioFormat.WAV, 16000): sdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm,
            (AudioFormat.WAV, 8000): sdk.SpeechSynthesisOutputFormat.Riff8Khz16BitMonoPcm,
            (AudioFormat.WAV, 48000): sdk.SpeechSynthesisOutputFormat.Riff48Khz16BitMonoPcm,
            (AudioFormat.OGG, 24000): sdk.SpeechSynthesisOutputFormat.Ogg24Khz16BitMonoOpus,
            (AudioFormat.OGG, 16000): sdk.SpeechSynthesisOutputFormat.Ogg16Khz16BitMonoOpus,
            (AudioFormat.OGG, 48000): sdk.SpeechSynthesisOutputFormat.Ogg48Khz16BitMonoOpus,
            (AudioFormat.OPUS, 24000): sdk.SpeechSynthesisOutputFormat.Ogg24Khz16BitMonoOpus,
            (AudioFormat.PCM, 24000): sdk.SpeechSynthesisOutputFormat.Raw24Khz16BitMonoPcm,
            (AudioFormat.PCM, 16000): sdk.SpeechSynthesisOutputFormat.Raw16Khz16BitMonoPcm,
        }
        return mapping.get((fmt, sample_rate), sdk.SpeechSynthesisOutputFormat.Audio24Khz48KBitRateMonoMp3)

    def _build_ssml(self, text: str, voice: str, speed: float, pitch: Optional[float], volume: Optional[float]) -> str:
        prosody_attrs = []
        if speed != 1.0:
            rate_percent = int((speed - 1.0) * 100)
            prosody_attrs.append(f'rate="{rate_percent:+d}%"')
        if pitch is not None:
            pitch_val = int(pitch * 50)  # -1.0 to 1.0 -> -50% to +50%
            prosody_attrs.append(f'pitch="{pitch_val:+d}%"')
        if volume is not None:
            prosody_attrs.append(f'volume="{int(volume * 100)}"')

        prosody_open = f'<prosody {" ".join(prosody_attrs)}>' if prosody_attrs else ""
        prosody_close = "</prosody>" if prosody_attrs else ""

        return f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
    <voice name="{voice}">{prosody_open}{text}{prosody_close}</voice>
</speak>'''

    def _translate_error(self, cancellation_details) -> Exception:
        sdk = self._speechsdk
        code = cancellation_details.error_code
        details = cancellation_details.error_details

        if code == sdk.CancellationErrorCode.AuthenticationFailure:
            return TTSAuthenticationError(message=f"Azure auth failed: {details}", engine=self.ENGINE_NAME)
        if code == sdk.CancellationErrorCode.TooManyRequests:
            return TTSRateLimitError(message=f"Rate limit: {details}", engine=self.ENGINE_NAME)
        if code == sdk.CancellationErrorCode.Forbidden:
            return TTSQuotaExceededError(message=f"Quota exceeded: {details}", engine=self.ENGINE_NAME)
        if code == sdk.CancellationErrorCode.ConnectionFailure:
            return TTSConnectionError(message=f"Connection failed: {details}", engine=self.ENGINE_NAME)
        return TTSServerError(message=f"Azure error: {details}", engine=self.ENGINE_NAME)

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.MP3,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        sdk = self._speechsdk
        sample_rate = sample_rate or 24000

        self._speech_config.set_speech_synthesis_output_format(self._get_audio_format(output_format, sample_rate))
        synthesizer = sdk.SpeechSynthesizer(speech_config=self._speech_config, audio_config=None)

        if speed != 1.0 or pitch is not None or volume is not None:
            ssml = self._build_ssml(text, voice, speed, pitch, volume)
            result = synthesizer.speak_ssml_async(ssml).get()
        else:
            self._speech_config.speech_synthesis_voice_name = voice
            result = synthesizer.speak_text_async(text).get()

        if result.reason == sdk.ResultReason.SynthesizingAudioCompleted:
            audio_data = bytes(result.audio_data)
            return AudioResult(audio=audio_data, format=output_format, sample_rate=sample_rate,
                               duration=len(audio_data) / (sample_rate * 2))
        elif result.reason == sdk.ResultReason.Canceled:
            raise self._translate_error(sdk.CancellationDetails(result))
        raise TTSServerError(message=f"Unexpected result: {result.reason}", engine=self.ENGINE_NAME)

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.MP3, **engine_params) -> AsyncIterator[AudioChunk]:
        result = self.synthesize(text, voice, speed=speed, output_format=output_format, **engine_params)
        chunk_size = 4096
        for i, start in enumerate(range(0, len(result.audio), chunk_size)):
            chunk_data = result.audio[start:start + chunk_size]
            yield AudioChunk(data=chunk_data, index=i, is_final=start + chunk_size >= len(result.audio))

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        sdk = self._speechsdk
        synthesizer = sdk.SpeechSynthesizer(speech_config=self._speech_config, audio_config=None)
        result = synthesizer.get_voices_async(language).get() if language else synthesizer.get_voices_async().get()

        if result.reason != sdk.ResultReason.VoicesListRetrieved:
            raise TTSServerError(message=f"Failed to retrieve voices: {result.reason}", engine=self.ENGINE_NAME)

        voices = []
        for v in result.voices:
            voice_gender = {1: "female", 2: "male"}.get(v.gender, "neutral")
            if gender and voice_gender != gender.lower():
                continue
            voices.append(Voice(id=v.short_name, name=v.local_name, engine="azure",
                                language=v.locale, gender=voice_gender,
                                description=f"{v.local_name} ({v.locale})"))
        return voices
