"""Standard-TTS Adapter Base Class Contract Tests"""
import pytest
from typing import List, Optional
from unittest.mock import MagicMock

from standard_tts import (
    BaseAdapter,
    AudioResult,
    AudioChunk,
    Voice,
    AudioFormat,
    EngineCapabilities,
    TTSUnsupportedError,
    TTSParameterError,
    TTSTextTooLongError,
)


class MinimalAdapter(BaseAdapter):
    """Minimal implementation test adapter"""

    ENGINE_NAME = "minimal"
    ENGINE_DISPLAY_NAME = "Minimal Test Adapter"
    ENGINE_WEBSITE = "https://test.example.com"
    ENGINE_MAINTAINER = "Test"

    CAPABILITIES = EngineCapabilities(
        name="minimal",
        type="test",
        streaming=False,
        voice_cloning=False,
        speed_control=False,
        pitch_support=False,
        max_text_length=100,
    )

    def synthesize(self, text, voice, **kwargs):
        return AudioResult(
            audio=b"test_audio",
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=1.0,
        )

    def list_voices(self, language=None, gender=None):
        return [
            Voice(id="test_voice", name="Test", engine="minimal", language="en")
        ]


class FullAdapter(BaseAdapter):
    """Full-featured test adapter"""

    ENGINE_NAME = "full"
    ENGINE_DISPLAY_NAME = "Full Test Adapter"
    ENGINE_WEBSITE = "https://test.example.com"
    ENGINE_MAINTAINER = "Test"

    CAPABILITIES = EngineCapabilities(
        name="full",
        type="test",
        streaming=True,
        voice_cloning=True,
        speed_control=True,
        speed_range=(0.5, 2.0),
        pitch_support=True,
        pitch_range=(-1.0, 1.0),
        max_text_length=1000,
    )

    def synthesize(self, text, voice, **kwargs):
        return AudioResult(
            audio=b"test_audio",
            format=AudioFormat.MP3,
            sample_rate=24000,
            duration=1.0,
        )

    def list_voices(self, language=None, gender=None):
        return []

    async def synthesize_stream(self, text, voice, **kwargs):
        yield AudioChunk(data=b"chunk1", index=0, is_final=False)
        yield AudioChunk(data=b"chunk2", index=1, is_final=True)

    def clone_voice(self, audio, name, **params):
        return Voice(id="cloned", name=name, engine="full", language="en", is_cloned=True)


class TestBaseAdapterContract:
    """BaseAdapter contract tests"""

    def test_required_class_attributes(self):
        """Must define class attributes"""
        assert MinimalAdapter.ENGINE_NAME == "minimal"
        assert MinimalAdapter.ENGINE_DISPLAY_NAME == "Minimal Test Adapter"
        assert MinimalAdapter.ENGINE_WEBSITE is not None
        assert MinimalAdapter.ENGINE_MAINTAINER is not None
        assert isinstance(MinimalAdapter.CAPABILITIES, EngineCapabilities)

    def test_synthesize_returns_audio_result(self):
        """synthesize() returns AudioResult"""
        adapter = MinimalAdapter()
        result = adapter.synthesize("Hello", voice="test_voice")
        assert isinstance(result, AudioResult)
        assert result.audio == b"test_audio"
        assert result.format == AudioFormat.MP3

    def test_list_voices_returns_list(self):
        """list_voices() returns Voice list"""
        adapter = MinimalAdapter()
        voices = adapter.list_voices()
        assert isinstance(voices, list)
        assert all(isinstance(v, Voice) for v in voices)


class TestStreamingBehavior:
    """Streaming synthesis behavior tests"""

    def test_streaming_disabled_raises_unsupported(self):
        """streaming=False raises TTSUnsupportedError when calling stream"""
        adapter = MinimalAdapter()
        assert adapter.CAPABILITIES.streaming is False

        with pytest.raises(TTSUnsupportedError) as exc_info:
            # Need to test in async context
            import asyncio

            async def test_stream():
                async for _ in adapter.synthesize_stream("test", "voice"):
                    pass

            asyncio.get_event_loop().run_until_complete(test_stream())

        assert exc_info.value.feature == "streaming"

    @pytest.mark.asyncio
    async def test_streaming_enabled_yields_chunks(self):
        """streaming=True yields AudioChunk normally"""
        adapter = FullAdapter()
        assert adapter.CAPABILITIES.streaming is True

        chunks = []
        async for chunk in adapter.synthesize_stream("test", "voice"):
            chunks.append(chunk)

        assert len(chunks) == 2
        assert chunks[0].index == 0
        assert chunks[0].is_final is False
        assert chunks[1].index == 1
        assert chunks[1].is_final is True


class TestVoiceCloningBehavior:
    """Voice cloning behavior tests"""

    def test_cloning_disabled_raises_unsupported(self):
        """voice_cloning=False raises TTSUnsupportedError when calling clone_voice"""
        adapter = MinimalAdapter()
        assert adapter.CAPABILITIES.voice_cloning is False

        with pytest.raises(TTSUnsupportedError) as exc_info:
            adapter.clone_voice(b"audio", "my_voice")

        assert exc_info.value.feature == "voice_cloning"

    def test_cloning_enabled_returns_voice(self):
        """voice_cloning=True returns cloned Voice"""
        adapter = FullAdapter()
        assert adapter.CAPABILITIES.voice_cloning is True

        voice = adapter.clone_voice(b"audio", "my_voice")
        assert isinstance(voice, Voice)
        assert voice.is_cloned is True
        assert voice.name == "my_voice"


class TestParameterNormalization:
    """Parameter normalization tests"""

    def test_normalize_speed_disabled(self):
        """speed_control=False returns empty dict"""
        adapter = MinimalAdapter()
        assert adapter.CAPABILITIES.speed_control is False

        result = adapter.normalize_speed(1.5)
        assert result == {}

    def test_normalize_speed_enabled(self):
        """speed_control=True returns normalized params"""
        adapter = FullAdapter()
        assert adapter.CAPABILITIES.speed_control is True

        result = adapter.normalize_speed(1.5)
        assert "speed" in result
        assert result["speed"] == 1.5

    def test_normalize_speed_clamps_to_range(self):
        """Speed out of range is clamped"""
        adapter = FullAdapter()
        # Range is (0.5, 2.0)

        result_low = adapter.normalize_speed(0.1)
        assert result_low["speed"] == 0.5

        result_high = adapter.normalize_speed(5.0)
        assert result_high["speed"] == 2.0

    def test_normalize_pitch_disabled(self):
        """pitch_support=False returns empty dict"""
        adapter = MinimalAdapter()
        assert adapter.CAPABILITIES.pitch_support is False

        result = adapter.normalize_pitch(0.5)
        assert result == {}

    def test_normalize_pitch_enabled(self):
        """pitch_support=True returns normalized params"""
        adapter = FullAdapter()
        assert adapter.CAPABILITIES.pitch_support is True

        result = adapter.normalize_pitch(0.5)
        assert "pitch" in result


class TestTextValidation:
    """Text validation tests"""

    def test_validate_text_empty_raises(self):
        """Empty text raises TTSParameterError"""
        adapter = MinimalAdapter()

        with pytest.raises(TTSParameterError) as exc_info:
            adapter.validate_text("")

        assert exc_info.value.parameter_name == "text"

    def test_validate_text_whitespace_raises(self):
        """Whitespace-only text raises TTSParameterError"""
        adapter = MinimalAdapter()

        with pytest.raises(TTSParameterError):
            adapter.validate_text("   ")

    def test_validate_text_too_long_raises(self):
        """Too-long text raises TTSTextTooLongError"""
        adapter = MinimalAdapter()
        assert adapter.CAPABILITIES.max_text_length == 100

        long_text = "x" * 200

        with pytest.raises(TTSTextTooLongError) as exc_info:
            adapter.validate_text(long_text)

        assert exc_info.value.text_length == 200
        assert exc_info.value.max_length == 100

    def test_validate_text_valid_passes(self):
        """Valid text passes validation"""
        adapter = MinimalAdapter()
        # Should not raise
        adapter.validate_text("Hello world")


class TestVoiceValidation:
    """Voice validation tests"""

    def test_validate_voice_empty_raises(self):
        """Empty voice ID raises TTSParameterError"""
        adapter = MinimalAdapter()

        with pytest.raises(TTSParameterError) as exc_info:
            adapter.validate_voice("")

        assert exc_info.value.parameter_name == "voice"

    def test_validate_voice_whitespace_raises(self):
        """Whitespace-only voice ID raises TTSParameterError"""
        adapter = MinimalAdapter()

        with pytest.raises(TTSParameterError):
            adapter.validate_voice("   ")

    def test_validate_voice_valid_passes(self):
        """Valid voice ID passes validation"""
        adapter = MinimalAdapter()
        # Should not raise
        adapter.validate_voice("alloy")


class TestAdapterRepr:
    """Adapter string representation tests"""

    def test_repr_format(self):
        """__repr__ format is correct"""
        adapter = MinimalAdapter()
        repr_str = repr(adapter)
        assert "MinimalAdapter" in repr_str
        assert "engine=minimal" in repr_str
