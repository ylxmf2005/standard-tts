"""Standard-TTS Unified Exception System"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional
import json


@dataclass
class TTSError(Exception):
    """TTS exception base class"""
    message: str
    error_code: Optional[str] = None
    engine: Optional[str] = None
    retryable: bool = False
    retry_after: Optional[float] = None  # seconds
    details: Dict[str, Any] = field(default_factory=dict)
    original_error: Optional[Exception] = None
    timestamp: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        super().__init__(self.message)

    def __str__(self) -> str:
        parts = [self.message]
        if self.engine:
            parts.append(f"[engine={self.engine}]")
        if self.error_code:
            parts.append(f"[code={self.error_code}]")
        if self.retryable:
            parts.append("[retryable]")
            if self.retry_after:
                parts.append(f"[retry_after={self.retry_after}s]")
        return " ".join(parts)

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"message={self.message!r}, "
            f"engine={self.engine!r}, "
            f"error_code={self.error_code!r}, "
            f"retryable={self.retryable})"
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (for logging)"""
        return {
            "type": self.__class__.__name__,
            "message": self.message,
            "error_code": self.error_code,
            "engine": self.engine,
            "retryable": self.retryable,
            "retry_after": self.retry_after,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
            "original_error": str(self.original_error) if self.original_error else None,
        }

    def to_json(self) -> str:
        """Convert to JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


# ===== Configuration Errors =====

@dataclass
class TTSConfigError(TTSError):
    """Configuration/initialization error"""
    retryable: bool = False


@dataclass
class TTSAuthenticationError(TTSConfigError):
    """API key/credential invalid"""
    error_code: str = "AUTH_FAILED"


@dataclass
class TTSConnectionError(TTSConfigError):
    """Network/connection issue"""
    error_code: str = "CONNECTION_FAILED"
    retryable: bool = True


@dataclass
class TTSModelNotFoundError(TTSConfigError):
    """Local model file not found"""
    error_code: str = "MODEL_NOT_FOUND"
    model_path: Optional[str] = None


# ===== Request Errors =====

@dataclass
class TTSRequestError(TTSError):
    """Request-time error"""
    retryable: bool = False


@dataclass
class TTSParameterError(TTSRequestError):
    """Invalid parameter value"""
    error_code: str = "INVALID_PARAMETER"
    parameter_name: Optional[str] = None
    parameter_value: Optional[Any] = None


@dataclass
class TTSTextTooLongError(TTSRequestError):
    """Text exceeds engine limit"""
    error_code: str = "TEXT_TOO_LONG"
    text_length: Optional[int] = None
    max_length: Optional[int] = None


@dataclass
class TTSVoiceNotFoundError(TTSRequestError):
    """Voice ID not found"""
    error_code: str = "VOICE_NOT_FOUND"
    voice_id: Optional[str] = None


@dataclass
class TTSUnsupportedError(TTSRequestError):
    """Feature not supported"""
    error_code: str = "UNSUPPORTED"
    feature: Optional[str] = None


# ===== Server Errors =====

@dataclass
class TTSServerError(TTSError):
    """Server/service error"""
    retryable: bool = True


@dataclass
class TTSRateLimitError(TTSServerError):
    """Rate limit exceeded"""
    error_code: str = "RATE_LIMITED"
    retryable: bool = True


@dataclass
class TTSQuotaExceededError(TTSServerError):
    """Quota exhausted"""
    error_code: str = "QUOTA_EXCEEDED"
    retryable: bool = False


@dataclass
class TTSServiceUnavailableError(TTSServerError):
    """Service unavailable"""
    error_code: str = "SERVICE_UNAVAILABLE"
    retryable: bool = True


@dataclass
class TTSTimeoutError(TTSServerError):
    """Request timeout"""
    error_code: str = "TIMEOUT"
    retryable: bool = True
    timeout_seconds: Optional[float] = None


# ===== Streaming Errors =====

@dataclass
class TTSStreamingError(TTSError):
    """Streaming synthesis error"""
    retryable: bool = False


@dataclass
class TTSStreamInterruptedError(TTSStreamingError):
    """Stream connection interrupted"""
    error_code: str = "STREAM_INTERRUPTED"
    retryable: bool = True
    chunks_received: Optional[int] = None


@dataclass
class TTSStreamDecodeError(TTSStreamingError):
    """Audio chunk decode failed"""
    error_code: str = "STREAM_DECODE_ERROR"
    chunk_index: Optional[int] = None


# ===== Cloning Errors =====

@dataclass
class TTSCloningError(TTSError):
    """Voice cloning error"""
    retryable: bool = False


@dataclass
class TTSCloningAudioError(TTSCloningError):
    """Cloning audio input invalid"""
    error_code: str = "CLONING_AUDIO_INVALID"


@dataclass
class TTSCloningQuotaError(TTSCloningError):
    """Cloning quota exhausted"""
    error_code: str = "CLONING_QUOTA_EXCEEDED"


# ===== HTTP Status Code Mapping =====

HTTP_STATUS_MAP = {
    400: TTSParameterError,
    401: TTSAuthenticationError,
    403: TTSAuthenticationError,
    404: TTSVoiceNotFoundError,
    408: TTSTimeoutError,
    413: TTSTextTooLongError,
    429: TTSRateLimitError,
    500: TTSServerError,
    502: TTSServiceUnavailableError,
    503: TTSServiceUnavailableError,
    504: TTSTimeoutError,
}


def exception_from_http_status(
    status_code: int,
    message: str,
    engine: str,
    *,
    retry_after: Optional[float] = None,
    original_error: Optional[Exception] = None,
    **details,
) -> TTSError:
    """Create exception from HTTP status code"""
    exc_class = HTTP_STATUS_MAP.get(status_code, TTSServerError)
    return exc_class(
        message=message,
        engine=engine,
        retry_after=retry_after,
        original_error=original_error,
        details={"http_status": status_code, **details},
    )
