"""Coqui TTS Adapter - Local open-source TTS"""
from typing import AsyncIterator, List, Optional
from pathlib import Path

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioChunk, Voice, AudioFormat, EngineCapabilities


class CoquiAdapter(BaseAdapter):
    """Coqui TTS Adapter - Open-source TTS with XTTS voice cloning"""

    ENGINE_NAME = "coqui"
    ENGINE_DISPLAY_NAME = "Coqui TTS"

    CAPABILITIES = EngineCapabilities(
        name="coqui",
        type="local",
        streaming=True,
        voice_cloning=True,
        ssml_support=False,
        word_timestamps=False,
        speed_control=True,
        speed_range=(0.5, 2.0),
        pitch_support=False,
        output_formats=[AudioFormat.WAV],
        sample_rates=[24000],
        default_sample_rate=24000,
        default_format=AudioFormat.WAV,
        languages=["en", "es", "fr", "de", "it", "pt", "pl", "tr", "ru", "nl", "cs", "ar", "zh-cn", "ja", "hu", "ko", "hi"],
        max_text_length=10000,
        min_latency_ms=500,
    )

    DEFAULT_MODEL = "tts_models/multilingual/multi-dataset/xtts_v2"

    def __init__(self, model_name: Optional[str] = None, gpu: bool = True, **config):
        super().__init__(**config)
        self._model_name = model_name or self.DEFAULT_MODEL
        self._gpu = gpu
        self._tts = None

    def _get_tts(self):
        if self._tts is None:
            try:
                from TTS.api import TTS
            except ImportError:
                raise ImportError("coqui-tts required: pip install standard-tts[coqui]")
            self._tts = TTS(self._model_name, gpu=self._gpu)
        return self._tts

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.WAV,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        import tempfile
        import os

        tts = self._get_tts()
        language = engine_params.get("language", "en")

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
        try:
            if Path(voice).exists():
                tts.tts_to_file(text=text, file_path=temp_path, speaker_wav=voice, language=language)
            elif tts.is_multi_speaker and voice in (tts.speakers or []):
                tts.tts_to_file(text=text, file_path=temp_path, speaker=voice, language=language)
            else:
                tts.tts_to_file(text=text, file_path=temp_path, language=language)
            with open(temp_path, "rb") as f:
                audio_data = f.read()
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

        duration = (len(audio_data) - 44) / (24000 * 2)
        return AudioResult(audio=audio_data, format=AudioFormat.WAV, sample_rate=24000, duration=max(0, duration))

    async def synthesize_stream(self, text: str, voice: str, *, speed: float = 1.0,
                                output_format: AudioFormat = AudioFormat.WAV, **engine_params) -> AsyncIterator[AudioChunk]:
        result = self.synthesize(text, voice, speed=speed, **engine_params)
        yield AudioChunk(data=result.audio, index=0, is_final=True)

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        tts = self._get_tts()
        voices = []
        if tts.is_multi_speaker and tts.speakers:
            for speaker in tts.speakers:
                voices.append(Voice(id=speaker, name=speaker, engine="coqui", language="multilingual"))
        if not voices:
            voices.append(Voice(id="default", name="Default XTTS Voice", engine="coqui", language="multilingual"))
        return voices

    def clone_voice(self, audio, name: str, **params) -> Voice:
        import shutil
        voices_dir = Path.home() / ".cache" / "standard-tts" / "coqui-voices"
        voices_dir.mkdir(parents=True, exist_ok=True)
        if isinstance(audio, str):
            audio_path = Path(audio)
        else:
            import tempfile
            audio_data = audio if isinstance(audio, bytes) else audio.read()
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio_data)
                audio_path = Path(f.name)
        voice_file = voices_dir / f"{name}.wav"
        shutil.copy(audio_path, voice_file)
        return Voice(id=str(voice_file), name=name, engine="coqui", language="multilingual", is_cloned=True)
