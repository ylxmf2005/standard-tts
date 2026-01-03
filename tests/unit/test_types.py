"""Standard-TTS Core Type Tests"""
import pytest
from standard_tts import (
    AudioFormat,
    AudioChunk,
    AudioResult,
    WordTimestamp,
    Voice,
    EngineCapabilities,
)


class TestAudioFormat:
    """AudioFormat enum tests"""

    def test_all_formats_defined(self):
        """All format enums exist"""
        expected = ["mp3", "wav", "ogg", "opus", "flac", "aac", "pcm", "webm", "mulaw", "alaw"]
        actual = [f.value for f in AudioFormat]
        for fmt in expected:
            assert fmt in actual, f"Missing format: {fmt}"

    def test_format_is_string(self):
        """Format values are strings"""
        assert AudioFormat.MP3.value == "mp3"
        assert isinstance(AudioFormat.WAV.value, str)


class TestWordTimestamp:
    """WordTimestamp dataclass tests"""

    def test_valid_timestamp(self):
        """Valid timestamp creation"""
        ts = WordTimestamp(word="hello", start=0.0, end=0.5)
        assert ts.word == "hello"
        assert ts.start == 0.0
        assert ts.end == 0.5

    def test_end_before_start_raises(self):
        """end < start raises exception"""
        with pytest.raises(ValueError, match="end .* must >= start"):
            WordTimestamp(word="test", start=1.0, end=0.5)

    def test_negative_start_raises(self):
        """start < 0 raises exception"""
        with pytest.raises(ValueError, match="start .* must >= 0"):
            WordTimestamp(word="test", start=-0.1, end=0.5)

    def test_zero_duration_allowed(self):
        """Zero duration allowed (start == end)"""
        ts = WordTimestamp(word="", start=1.0, end=1.0)
        assert ts.start == ts.end


class TestAudioChunk:
    """AudioChunk dataclass tests"""

    def test_valid_chunk(self):
        """Valid audio chunk creation"""
        chunk = AudioChunk(data=b"audio", index=0, is_final=False)
        assert chunk.data == b"audio"
        assert chunk.index == 0
        assert chunk.is_final is False

    def test_empty_data_raises(self):
        """Empty data raises exception"""
        with pytest.raises(ValueError, match="data cannot be empty"):
            AudioChunk(data=b"", index=0, is_final=False)

    def test_negative_index_raises(self):
        """Negative index raises exception"""
        with pytest.raises(ValueError, match="index .* must >= 0"):
            AudioChunk(data=b"audio", index=-1, is_final=False)

    def test_final_chunk(self):
        """Final chunk marker"""
        chunk = AudioChunk(data=b"final", index=5, is_final=True)
        assert chunk.is_final is True

    def test_with_timestamp(self):
        """Chunk with timestamp"""
        ts = WordTimestamp(word="test", start=0.0, end=0.5)
        chunk = AudioChunk(data=b"audio", index=0, is_final=False, timestamp=ts)
        assert chunk.timestamp is not None
        assert chunk.timestamp.word == "test"


class TestAudioResult:
    """AudioResult dataclass tests"""

    def test_valid_result(self):
        """Valid result creation"""
        result = AudioResult(
            audio=b"audio_data",
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=1.5,
        )
        assert result.audio == b"audio_data"
        assert result.format == AudioFormat.MP3
        assert result.sample_rate == 24000
        assert result.duration == 1.5

    def test_optional_fields(self):
        """Optional fields default values"""
        result = AudioResult(
            audio=b"data",
            format=AudioFormat.WAV,
            sample_rate=16000,
            duration=2.0,
        )
        assert result.word_timestamps is None
        assert result.characters_billed is None

    def test_with_timestamps(self):
        """With word-level timestamps"""
        timestamps = [
            WordTimestamp(word="hello", start=0.0, end=0.3),
            WordTimestamp(word="world", start=0.3, end=0.6),
        ]
        result = AudioResult(
            audio=b"data",
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=0.6,
            word_timestamps=timestamps,
        )
        assert len(result.word_timestamps) == 2

    def test_save_method(self, tmp_path):
        """save() method correctly saves file"""
        result = AudioResult(
            audio=b"test_audio_content",
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=1.0,
        )
        filepath = tmp_path / "output.mp3"
        result.save(filepath)
        assert filepath.exists()
        assert filepath.read_bytes() == b"test_audio_content"


class TestVoice:
    """Voice dataclass tests"""

    def test_required_fields(self):
        """Required fields"""
        voice = Voice(id="alloy", name="Alloy", engine="openai", language="en")
        assert voice.id == "alloy"
        assert voice.name == "Alloy"
        assert voice.engine == "openai"
        assert voice.language == "en"

    def test_optional_fields(self):
        """Optional fields default values"""
        voice = Voice(id="test", name="Test", engine="test", language="en")
        assert voice.gender is None
        assert voice.description is None
        assert voice.preview_url is None
        assert voice.styles is None
        assert voice.is_cloned is False
        assert voice.created_at is None

    def test_cloned_voice(self):
        """Cloned voice marker"""
        voice = Voice(
            id="custom_1",
            name="My Voice",
            engine="elevenlabs",
            language="en",
            is_cloned=True,
        )
        assert voice.is_cloned is True


class TestEngineCapabilities:
    """EngineCapabilities dataclass tests"""

    def test_minimal_capabilities(self):
        """Minimal capability config"""
        caps = EngineCapabilities(name="test", type="cloud")
        assert caps.name == "test"
        assert caps.type == "cloud"
        assert caps.streaming is False
        assert caps.voice_cloning is False

    def test_full_capabilities(self):
        """Full capability config"""
        caps = EngineCapabilities(
            name="full",
            type="cloud",
            streaming=True,
            voice_cloning=True,
            ssml_support=True,
            word_timestamps=True,
            speed_control=True,
            speed_range=(0.25, 4.0),
            pitch_support=True,
            pitch_range=(-1.0, 1.0),
            output_formats=[AudioFormat.MP3, AudioFormat.WAV],
            sample_rates=[16000, 24000, 48000],
            max_text_length=5000,
        )
        assert caps.streaming is True
        assert caps.voice_cloning is True
        assert caps.speed_range == (0.25, 4.0)
        assert AudioFormat.MP3 in caps.output_formats

    def test_supports_speed(self):
        """supports_speed() method"""
        caps_with = EngineCapabilities(
            name="test", type="cloud", speed_control=True, speed_range=(0.5, 2.0)
        )
        caps_without = EngineCapabilities(name="test", type="cloud", speed_control=False)

        assert caps_with.supports_speed() is True
        assert caps_without.supports_speed() is False

    def test_supports_pitch(self):
        """supports_pitch() method"""
        caps_with = EngineCapabilities(
            name="test", type="cloud", pitch_support=True, pitch_range=(-1.0, 1.0)
        )
        caps_without = EngineCapabilities(name="test", type="cloud", pitch_support=False)

        assert caps_with.supports_pitch() is True
        assert caps_without.supports_pitch() is False
