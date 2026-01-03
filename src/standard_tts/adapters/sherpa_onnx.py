"""Sherpa-ONNX TTS Adapter - Local ONNX-based TTS"""
from pathlib import Path
from typing import List, Optional
import io
import wave

from ..adapters.base import BaseAdapter
from ..types import AudioResult, AudioFormat, Voice, EngineCapabilities
from ..exceptions import TTSModelNotFoundError, TTSParameterError


class SherpaOnnxAdapter(BaseAdapter):
    """Sherpa-ONNX local TTS adapter supporting VITS, Piper, and other ONNX models"""

    ENGINE_NAME = "sherpa-onnx"
    ENGINE_DISPLAY_NAME = "Sherpa-ONNX"

    CAPABILITIES = EngineCapabilities(
        name="sherpa-onnx",
        type="local",
        streaming=False,
        voice_cloning=False,
        ssml_support=False,
        word_timestamps=False,
        speed_control=True,
        speed_range=(0.25, 4.0),
        pitch_support=False,
        output_formats=[AudioFormat.WAV, AudioFormat.PCM],
        sample_rates=[16000, 22050, 24000, 44100, 48000],
        default_sample_rate=22050,
        default_format=AudioFormat.WAV,
        languages=["en", "zh", "es", "fr", "de", "it", "ja", "ko", "ru", "multi"],
        max_text_length=10000,
    )

    def __init__(self, model_path: str, tokens_path: str, data_dir: str = "", lexicon: str = "",
                 dict_dir: str = "", model_type: str = "auto", num_threads: int = 4, debug: bool = False, **config):
        super().__init__(**config)

        try:
            import sherpa_onnx
            self._sherpa = sherpa_onnx
        except ImportError:
            raise ImportError("sherpa-onnx required: pip install standard-tts[sherpa-onnx]")

        model_path = Path(model_path)
        tokens_path = Path(tokens_path)

        if not model_path.exists():
            raise TTSModelNotFoundError(message=f"Model file not found: {model_path}",
                                        engine=self.ENGINE_NAME, model_path=str(model_path))
        if not tokens_path.exists():
            raise TTSModelNotFoundError(message=f"Tokens file not found: {tokens_path}",
                                        engine=self.ENGINE_NAME, model_path=str(tokens_path))

        self._model_path = str(model_path)
        self._tokens_path = str(tokens_path)
        self._data_dir = data_dir
        self._lexicon = lexicon
        self._dict_dir = dict_dir
        self._num_threads = num_threads
        self._debug = debug

        # Auto-detect model type
        if model_type == "auto":
            path_lower = str(model_path).lower()
            if "matcha" in path_lower:
                model_type = "matcha"
            elif "kokoro" in path_lower:
                model_type = "kokoro"
            else:
                model_type = "vits"
        self._model_type = model_type

        # Initialize TTS engine
        self._tts = self._create_engine()
        self._sample_rate = self._tts.sample_rate

    def _create_engine(self):
        sherpa = self._sherpa
        if self._model_type == "vits":
            model_config = sherpa.OfflineTtsModelConfig(
                vits=sherpa.OfflineTtsVitsModelConfig(
                    model=self._model_path, tokens=self._tokens_path,
                    data_dir=self._data_dir, lexicon=self._lexicon, dict_dir=self._dict_dir,
                ),
                num_threads=self._num_threads, debug=self._debug,
            )
        else:
            # Default to VITS for other types
            model_config = sherpa.OfflineTtsModelConfig(
                vits=sherpa.OfflineTtsVitsModelConfig(
                    model=self._model_path, tokens=self._tokens_path,
                    data_dir=self._data_dir, lexicon=self._lexicon, dict_dir=self._dict_dir,
                ),
                num_threads=self._num_threads, debug=self._debug,
            )
        return sherpa.OfflineTts(sherpa.OfflineTtsConfig(model=model_config))

    def synthesize(self, text: str, voice: str, *, speed: float = 1.0, pitch: Optional[float] = None,
                   volume: Optional[float] = None, output_format: AudioFormat = AudioFormat.WAV,
                   sample_rate: Optional[int] = None, **engine_params) -> AudioResult:
        self.validate_text(text)
        import numpy as np

        try:
            sid = int(engine_params.get("sid", voice))
        except (ValueError, TypeError):
            raise TTSParameterError(message=f"Invalid speaker ID: {voice} (must be integer)",
                                    engine=self.ENGINE_NAME, parameter_name="voice", parameter_value=voice)

        speed_param = max(0.25, min(4.0, speed))
        audio_data = self._tts.generate(text=text, sid=sid, speed=speed_param)

        samples = audio_data.samples
        native_sr = audio_data.sample_rate

        if isinstance(samples, list):
            samples = np.array(samples, dtype=np.float32)
        if samples.dtype != np.int16:
            if samples.max() > 1.0 or samples.min() < -1.0:
                samples = samples / max(abs(samples.max()), abs(samples.min()))
            samples = (samples * 32767).astype(np.int16)

        output_sr = sample_rate if sample_rate and sample_rate != native_sr else native_sr
        if sample_rate and sample_rate != native_sr:
            samples = self._resample(samples, native_sr, sample_rate)

        pcm_data = samples.tobytes()
        duration = len(samples) / output_sr

        if output_format == AudioFormat.PCM:
            return AudioResult(audio=pcm_data, format=AudioFormat.PCM, sample_rate=output_sr, duration=duration)

        wav_data = self._create_wav(pcm_data, output_sr)
        return AudioResult(audio=wav_data, format=AudioFormat.WAV, sample_rate=output_sr, duration=duration)

    def _resample(self, samples, orig_sr: int, target_sr: int):
        import numpy as np
        try:
            import librosa
            samples_float = samples.astype(np.float32) / 32767.0
            resampled = librosa.resample(samples_float, orig_sr=orig_sr, target_sr=target_sr)
            return (resampled * 32767).astype(np.int16)
        except ImportError:
            ratio = target_sr / orig_sr
            new_length = int(len(samples) * ratio)
            indices = np.linspace(0, len(samples) - 1, new_length)
            return np.interp(indices, np.arange(len(samples)), samples).astype(np.int16)

    def _create_wav(self, pcm_data: bytes, sample_rate: int) -> bytes:
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm_data)
        return wav_buffer.getvalue()

    def list_voices(self, language: Optional[str] = None, gender: Optional[str] = None) -> List[Voice]:
        num_speakers = self._tts.num_speakers
        model_name = Path(self._model_path).stem

        path_lower = self._model_path.lower()
        if "en_us" in path_lower or "en-us" in path_lower:
            lang = "en-US"
        elif "_zh" in path_lower or "-zh" in path_lower:
            lang = "zh"
        elif "_ja" in path_lower or "-ja" in path_lower:
            lang = "ja"
        else:
            lang = "multi"

        return [
            Voice(id=str(sid), name=f"{model_name} Speaker {sid}" if num_speakers > 1 else model_name,
                  engine=self.ENGINE_NAME, language=lang, description=f"Speaker ID {sid}")
            for sid in range(num_speakers)
        ]
