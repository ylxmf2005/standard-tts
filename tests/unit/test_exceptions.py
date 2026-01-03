"""Standard-TTS Exception Hierarchy Tests"""
import pytest
from datetime import datetime

from standard_tts import (
    TTSError,
    TTSConfigError,
    TTSAuthenticationError,
    TTSConnectionError,
    TTSModelNotFoundError,
    TTSRequestError,
    TTSParameterError,
    TTSTextTooLongError,
    TTSVoiceNotFoundError,
    TTSUnsupportedError,
    TTSServerError,
    TTSRateLimitError,
    TTSQuotaExceededError,
    TTSServiceUnavailableError,
    TTSTimeoutError,
    TTSStreamingError,
    TTSStreamInterruptedError,
    TTSStreamDecodeError,
    TTSCloningError,
    TTSCloningAudioError,
    TTSCloningQuotaError,
)
from standard_tts.exceptions import HTTP_STATUS_MAP, exception_from_http_status


class TestTTSErrorBase:
    """TTSError base class tests"""

    def test_basic_creation(self):
        """Basic creation"""
        err = TTSError(message="Test error")
        assert err.message == "Test error"
        assert str(err) == "Test error"

    def test_with_engine(self):
        """With engine info"""
        err = TTSError(message="Error", engine="openai")
        assert err.engine == "openai"
        assert "[engine=openai]" in str(err)

    def test_with_error_code(self):
        """With error code"""
        err = TTSError(message="Error", error_code="AUTH_001")
        assert err.error_code == "AUTH_001"
        assert "[code=AUTH_001]" in str(err)

    def test_retryable_default_false(self):
        """Default not retryable"""
        err = TTSError(message="Error")
        assert err.retryable is False

    def test_retryable_with_retry_after(self):
        """Retryable with retry_after"""
        err = TTSError(message="Error", retryable=True, retry_after=5.0)
        assert err.retryable is True
        assert err.retry_after == 5.0
        assert "[retryable]" in str(err)
        assert "[retry_after=5.0s]" in str(err)

    def test_timestamp_auto_set(self):
        """Timestamp auto-set"""
        before = datetime.now()
        err = TTSError(message="Error")
        after = datetime.now()
        assert before <= err.timestamp <= after

    def test_to_dict(self):
        """Convert to dict"""
        err = TTSError(
            message="Test",
            error_code="TEST_001",
            engine="openai",
            retryable=True,
            retry_after=3.0,
        )
        d = err.to_dict()
        assert d["type"] == "TTSError"
        assert d["message"] == "Test"
        assert d["error_code"] == "TEST_001"
        assert d["engine"] == "openai"
        assert d["retryable"] is True
        assert d["retry_after"] == 3.0

    def test_to_json(self):
        """Convert to JSON"""
        err = TTSError(message="Test", engine="azure")
        json_str = err.to_json()
        assert '"message": "Test"' in json_str
        assert '"engine": "azure"' in json_str


class TestConfigErrors:
    """Config exception tests"""

    def test_config_error_not_retryable(self):
        """Config error not retryable by default"""
        err = TTSConfigError(message="Config error")
        assert err.retryable is False

    def test_authentication_error(self):
        """Authentication error"""
        err = TTSAuthenticationError(message="Invalid API key", engine="openai")
        assert err.error_code == "AUTH_FAILED"
        assert err.retryable is False

    def test_connection_error_retryable(self):
        """Connection error is retryable"""
        err = TTSConnectionError(message="Network error", engine="azure")
        assert err.error_code == "CONNECTION_FAILED"
        assert err.retryable is True

    def test_model_not_found(self):
        """Model not found"""
        err = TTSModelNotFoundError(
            message="Model not found",
            engine="coqui",
            model_path="/path/to/model",
        )
        assert err.error_code == "MODEL_NOT_FOUND"
        assert err.model_path == "/path/to/model"


class TestRequestErrors:
    """Request exception tests"""

    def test_parameter_error(self):
        """Parameter error"""
        err = TTSParameterError(
            message="Invalid speed",
            engine="openai",
            parameter_name="speed",
            parameter_value=10.0,
        )
        assert err.error_code == "INVALID_PARAMETER"
        assert err.parameter_name == "speed"
        assert err.parameter_value == 10.0
        assert err.retryable is False

    def test_text_too_long(self):
        """Text too long"""
        err = TTSTextTooLongError(
            message="Text exceeds limit",
            engine="openai",
            text_length=5000,
            max_length=4096,
        )
        assert err.error_code == "TEXT_TOO_LONG"
        assert err.text_length == 5000
        assert err.max_length == 4096

    def test_voice_not_found(self):
        """Voice not found"""
        err = TTSVoiceNotFoundError(
            message="Voice not found",
            engine="azure",
            voice_id="invalid_voice",
        )
        assert err.error_code == "VOICE_NOT_FOUND"
        assert err.voice_id == "invalid_voice"

    def test_unsupported_feature(self):
        """Unsupported feature"""
        err = TTSUnsupportedError(
            message="Streaming not supported",
            engine="piper",
            feature="streaming",
        )
        assert err.error_code == "UNSUPPORTED"
        assert err.feature == "streaming"


class TestServerErrors:
    """Server exception tests"""

    def test_server_error_retryable(self):
        """Server error is retryable by default"""
        err = TTSServerError(message="Internal error", engine="openai")
        assert err.retryable is True

    def test_rate_limit_error(self):
        """Rate limit error"""
        err = TTSRateLimitError(
            message="Rate limited",
            engine="openai",
            retry_after=60.0,
        )
        assert err.error_code == "RATE_LIMITED"
        assert err.retryable is True
        assert err.retry_after == 60.0

    def test_quota_exceeded_not_retryable(self):
        """Quota exceeded is not retryable"""
        err = TTSQuotaExceededError(message="Quota exceeded", engine="elevenlabs")
        assert err.error_code == "QUOTA_EXCEEDED"
        assert err.retryable is False

    def test_service_unavailable(self):
        """Service unavailable"""
        err = TTSServiceUnavailableError(message="Service down", engine="azure")
        assert err.error_code == "SERVICE_UNAVAILABLE"
        assert err.retryable is True

    def test_timeout_error(self):
        """Timeout error"""
        err = TTSTimeoutError(
            message="Request timeout",
            engine="google",
            timeout_seconds=30.0,
        )
        assert err.error_code == "TIMEOUT"
        assert err.retryable is True
        assert err.timeout_seconds == 30.0


class TestStreamingErrors:
    """Streaming exception tests"""

    def test_stream_interrupted(self):
        """Stream interrupted"""
        err = TTSStreamInterruptedError(
            message="Stream interrupted",
            engine="openai",
            chunks_received=5,
        )
        assert err.error_code == "STREAM_INTERRUPTED"
        assert err.retryable is True
        assert err.chunks_received == 5

    def test_stream_decode_error(self):
        """Stream decode error"""
        err = TTSStreamDecodeError(
            message="Decode failed",
            engine="azure",
            chunk_index=3,
        )
        assert err.error_code == "STREAM_DECODE_ERROR"
        assert err.chunk_index == 3


class TestCloningErrors:
    """Cloning exception tests"""

    def test_cloning_audio_error(self):
        """Invalid cloning audio"""
        err = TTSCloningAudioError(message="Invalid audio", engine="elevenlabs")
        assert err.error_code == "CLONING_AUDIO_INVALID"

    def test_cloning_quota_error(self):
        """Cloning quota exceeded"""
        err = TTSCloningQuotaError(message="Cloning quota exceeded", engine="elevenlabs")
        assert err.error_code == "CLONING_QUOTA_EXCEEDED"


class TestHTTPStatusMapping:
    """HTTP status code mapping tests"""

    def test_status_map_coverage(self):
        """Status code mapping coverage"""
        expected_codes = [400, 401, 403, 404, 408, 413, 429, 500, 502, 503, 504]
        for code in expected_codes:
            assert code in HTTP_STATUS_MAP, f"Missing HTTP status: {code}"

    def test_exception_from_status_400(self):
        """400 -> TTSParameterError"""
        err = exception_from_http_status(400, "Bad request", "openai")
        assert isinstance(err, TTSParameterError)

    def test_exception_from_status_401(self):
        """401 -> TTSAuthenticationError"""
        err = exception_from_http_status(401, "Unauthorized", "openai")
        assert isinstance(err, TTSAuthenticationError)

    def test_exception_from_status_429(self):
        """429 -> TTSRateLimitError with retry_after"""
        err = exception_from_http_status(
            429, "Rate limited", "openai", retry_after=60.0
        )
        assert isinstance(err, TTSRateLimitError)
        assert err.retry_after == 60.0
        assert err.retryable is True

    def test_exception_from_status_500(self):
        """500 -> TTSServerError"""
        err = exception_from_http_status(500, "Server error", "azure")
        assert isinstance(err, TTSServerError)
        assert err.retryable is True

    def test_exception_from_status_unknown(self):
        """Unknown status code -> TTSServerError"""
        err = exception_from_http_status(599, "Unknown error", "test")
        assert isinstance(err, TTSServerError)

    def test_exception_preserves_details(self):
        """Exception preserves details"""
        original = ValueError("Original")
        err = exception_from_http_status(
            500,
            "Server error",
            "openai",
            original_error=original,
            request_id="req_123",
        )
        assert err.original_error == original
        assert err.details["http_status"] == 500
        assert err.details["request_id"] == "req_123"
